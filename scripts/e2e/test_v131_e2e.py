#!/usr/bin/env python3
"""v1.3.1 跨仓全链路零 Mock 闭环 E2E 验证脚本。

覆盖全部 6 项增强特性（真实 FastAPI ASGITransport + 真实 SQLAlchemy aiosqlite +
真实 EvolveWorker / EvolveEngine / RestStageReporter(HMAC) / RestTraceSource /
OpenAiCompatEvolveClient + httpx.MockTransport 模拟外部上游 + 真实 AgentRuntimeApp 离线回放）：
1. Item 1：`KEEP_BASE` 终态下 `eval_summary` 完整包含 `baseline`、`best_candidate`、`outcomes`、
   `token_breakdown` 及 `failure_breakdown`/`sample_notes`（且 `selected_eval` 与顶层得分维持基线）；
   `PROMOTE_CANDIDATE` 归档包 `eval_report.json` 与 `EVIDENCE.md` 均含清洗后明细且过 `CheckpointArchiver.verify()`；
2. Item 2：`EvolveBudgetGuard.assert_within_budget()` 只读预检、`charge_id` 幂等防双计（含多线程并发）；
   真实 `EvolveWorker` → `RestStageReporter(hmac)` → `POST /internal/evolve/runs` → `GET /evolve/runs`
   回读 `evalSummary["token_breakdown"]` 精确包含四项细项，且多次事件按单调 `max` 合并（较小值不回退）；
3. Item 3：`proposal_concurrency=1` 严格按 `INV -> DOM` 串行（实测并发峰值 `== 1`）+
   `SharedDiagnosisProposalGenerator` 单轮仅诊断一次且诊断成本只挂账一次 +
   `OpenAiCompatEvolveClient` 流式 SSE 解析 `reasoning_tokens`/`cached_tokens` 与 `504` `xhigh -> high`
   单次降档重试 + `strip_think_blocks` / `extract_json_object` / `apply_surgical_prompt_edits` 闭环；
4. Item 4：`TracePoolStore` 原子落盘与防软链、`max_pool_size` 高信号淘汰、`split_three_sets`
   跨轮确定性互斥且 `holdout >= 10`（两两交集为空）、`collect_with_backfill` 冷启动强制
   `persist_cursor=False` 不回退磁盘游标且 `min_new_cases` 零 Token 跳过；
5. Item 5：`ExperienceLibrary` 写入含 `pass_rate`/`rubric`/`EXPECTED_ANSWER` 批注及存量脏 JSONL 行
   触发 `rebuild_index()` 自愈后，下一轮 `EvolveEngine.build_evidence_tree()` 零 `LeakageError`；
   核验 `DEFAULT_SENSITIVE_TRACE_KEYS` / `SQL_BI_FORBIDDEN_TRACE_KEYS` 导出与组合过滤拦截；
6. Item 6：`agent_evolve` 再导出的 `TraceToReplayFixtureBuilder` 白名单跳过写工具、递归脱敏
   `apiKey`/`raw-token`、确定性截断超长输出并导出 `sha256` 统计摘要，搭配
   `ToolRecordReplayInterceptor(on_miss="fail_closed")` 离线回放零调真实 handler 且未命中返回
   `REPLAY_FIXTURE_MISS`。
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import shutil
import tarfile
import tempfile
import threading
import time
from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tidaltolabs.agent_core import (
    AgentContext,
    ShadowWriteInterceptor,
    SurfaceSpec,
    ToolRegistry,
    ToolSpec,
)
from tidaltolabs.agent_core.app import AgentRuntimeApp
from tidaltolabs.agent_core.checkpoint import HarnessBundle, ToolRecordReplayInterceptor
from tidaltolabs.agent_core.context import ToolResult, TurnInput
from tidaltolabs.agent_core.policy import ModeSpec, StandardRiskPolicy, ToolRiskLevel
from tidaltolabs.agent_core.testing import ScriptedLlmRouter, ScriptedReply, collect_turn_frames
from tidaltolabs.agent_core.tools import local_tool
from tidaltolabs.agent_eval import EvalSetSummary, ThreeSetGateConfig
from tidaltolabs.agent_evolve import (
    DEFAULT_SENSITIVE_TRACE_KEYS,
    SQL_BI_FORBIDDEN_TRACE_KEYS,
    CheckpointArchiver,
    EpochGitWorkspace,
    EvolveConfig,
    EvolveEngine,
    EvolveProposal,
    EvolveStageEvent,
    EvolveWorker,
    ExperienceLibrary,
    FileTraceCursorStore,
    OpenAiCompatConfig,
    OpenAiCompatEvolveClient,
    ProbeResult,
    ProposalDimension,
    ReplayFixtureBuildResult,
    RestStageReporter,
    RestTraceSource,
    RestTraceSourceConfig,
    SharedDiagnosisProposalGenerator,
    SurgicalReplaceBlock,
    ThreeSetEvaluation,
    ToolContractSummary,
    TraceCase,
    TracePoolStore,
    TraceToReplayFixtureBuilder,
    apply_surgical_prompt_edits,
    collect_with_backfill,
    extract_json_object,
    make_experience_entry,
    split_three_sets,
    strip_think_blocks,
)
from tidaltolabs.agent_llm import BudgetExceededError, EvolveBudgetGuard, TokenUsage, ToolCall
from tidaltolabs.agent_runtime_fastapi import create_evolve_admin_router, create_evolve_worker_router
from tidaltolabs.agent_runtime_sqlalchemy import (
    SqlAlchemyCheckpointStore,
    SqlAlchemyEvolveRunStore,
    build_checkpoint_tables,
)

# 仅限本机内存 ASGITransport 回环验证使用的非真实凭据常量
_ADMIN_TOKEN = "v131-e2e-admin-token"
_HMAC_KEY_ID = "v131-worker-key"
_HMAC_SECRET = "v131-e2e-hmac-secret"
_CP_BASE_URL = "https://control-plane.internal"
_LLM_BASE_URL = "https://llm.internal"
_TRACE_BASE_URL = "https://trace.internal"
_RUNTIME_KEY = "rt_v131_e2e"
_TENANT_SCOPE = "tenant_v131"


def _make_sqlite_engine(db_path: Path) -> AsyncEngine:
    """创建启用外键约束的 `aiosqlite` 异步 SQLAlchemy 引擎。"""
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn: Any, _record: Any) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def _build_admin_auth() -> Any:
    """构造管理端 Bearer Token 鉴权依赖。"""

    async def _require_admin(request: Request) -> dict[str, str]:
        if request.headers.get("X-Evolve-Signature"):
            raise HTTPException(status_code=403, detail="Worker 凭据禁止访问管理端接口")
        auth = request.headers.get("Authorization") or ""
        if not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="缺少管理端 Bearer Token")
        token = auth[len("Bearer ") :].strip()
        if not hmac.compare_digest(token, _ADMIN_TOKEN):
            raise HTTPException(status_code=403, detail="管理端 Token 无效")
        return {"user_id": "admin-v131", "username": "e2e-admin"}

    return _require_admin


def _build_worker_auth() -> Any:
    """构造 Worker HMAC-SHA256 签名校验依赖。"""

    async def _require_worker(request: Request) -> dict[str, str]:
        auth = request.headers.get("Authorization") or ""
        if auth.startswith("Bearer "):
            raise HTTPException(status_code=403, detail="管理端 Bearer Token 禁止访问 Worker 接口")
        key_id = (request.headers.get("X-Evolve-Key-Id") or "").strip()
        ts_raw = (request.headers.get("X-Evolve-Timestamp") or "").strip()
        sig_hdr = (request.headers.get("X-Evolve-Signature") or "").strip()
        if not key_id or not ts_raw or not sig_hdr:
            raise HTTPException(status_code=401, detail="缺少 HMAC 签名请求头")
        if not hmac.compare_digest(key_id, _HMAC_KEY_ID):
            raise HTTPException(status_code=403, detail="未知 Worker Key Id")
        try:
            ts_int = int(ts_raw)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="HMAC 时间戳非法") from exc
        if abs(int(time.time()) - ts_int) > 300:
            raise HTTPException(status_code=401, detail="HMAC 请求过期")
        body = await request.body()
        path_with_query = request.url.path
        if request.url.query:
            path_with_query = f"{path_with_query}?{request.url.query}"
        body_sha = hashlib.sha256(body).hexdigest()
        canonical = f"{request.method.upper()}\n{path_with_query}\n{ts_raw}\n{body_sha}"
        expected = "sha256=" + hmac.new(
            _HMAC_SECRET.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig_hdr, expected):
            raise HTTPException(status_code=403, detail="HMAC 签名无效")
        return {"worker_id": key_id}

    return _require_worker


def _make_bundle(prompt: str) -> HarnessBundle:
    return HarnessBundle(
        system_prompts={"system_0": prompt},
        surface_paths=("surface/prompt.md",),
        tool_refs=("read_kpi",),
    )


class _E2ETarget:
    """最小真实 `EvolveTarget` 宿主（仅使用只读工具 `read_kpi`）。"""

    def __init__(
        self,
        *,
        score_map: Mapping[str, ThreeSetEvaluation] | None = None,
        base_prompt: str = "规则A：只读查询 read_kpi\n规则B：按时间过滤",
        runtime_key: str = _RUNTIME_KEY,
    ) -> None:
        self.runtime_key = runtime_key
        self.app_version = "1.3.0"
        self.app_base_commit = "v131e2ebase001"
        self._score_map = dict(score_map or {})
        self.tool_registry = ToolRegistry()

        async def _read_kpi(args: dict[str, Any], ctx: AgentContext) -> ToolResult:
            _ = (args, ctx)
            return ToolResult(ok=True, text="kpi=ok")

        self.tool_registry.register(
            ToolSpec(
                name="read_kpi",
                description="读取只读 KPI 指标",
                parameters_schema={"type": "object"},
                handler=_read_kpi,
                risk_level=ToolRiskLevel.READ,
            )
        )
        self.mode_spec = ModeSpec(name="default", system_prompt=base_prompt)
        self.surface_spec = SurfaceSpec(
            runtime_key=self.runtime_key,
            always_on_keys=("system_0",),
            read_allowlist=("surface/**",),
            editable_surface=("surface/**",),
            max_risk_ceiling=ToolRiskLevel.READ,
            leak_globs=("secrets/**",),
        )
        self.base_bundle = _make_bundle(base_prompt)

    def list_tool_contracts(self) -> tuple[ToolContractSummary, ...]:
        return tuple(ToolContractSummary.from_tool_spec(s) for s in self.tool_registry.list_all_specs())

    def export_surface_files(self, bundle: HarnessBundle) -> Mapping[str, str]:
        return {"surface/prompt.md": bundle.system_prompts.get("system_0", "") + "\n"}

    async def run_probe(
        self,
        bundle: HarnessBundle,
        cases: Sequence[TraceCase],
        *,
        proposal_id: str,
        shadow_interceptor: ShadowWriteInterceptor,
    ) -> ProbeResult:
        _ = (bundle, cases, shadow_interceptor)
        return ProbeResult(
            proposal_id=proposal_id,
            passed_cases=1,
            total_cases=1,
            usage=TokenUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15, cached_tokens=2),
            cost_usd=0.001,
        )

    async def evaluate_three_sets(
        self,
        bundle: HarnessBundle,
        *,
        diag_cases: Sequence[TraceCase],
    ) -> ThreeSetEvaluation:
        _ = diag_cases
        prompt = bundle.system_prompts.get("system_0", "")
        if prompt in self._score_map:
            return self._score_map[prompt]
        return ThreeSetEvaluation(
            diag=EvalSetSummary(
                name="diag",
                pass_rate=0.5,
                sample_size=4,
                passed_count=2,
                failure_breakdown={"sql_syntax": 2},
                sample_notes=(
                    {
                        "case_id": "base-fail-1",
                        "passed": False,
                        "stage": "eval",
                        "reason": "CHECK pass_rate=0.5 rubric mismatch EXPECTED_ANSWER",
                    },
                ),
            ),
            regression=EvalSetSummary(name="regression", pass_rate=0.8, sample_size=10, passed_count=8),
            holdout=EvalSetSummary(name="holdout", pass_rate=0.7, sample_size=10, passed_count=7),
            usage=TokenUsage(
                prompt_tokens=30,
                completion_tokens=20,
                total_tokens=50,
                cached_tokens=5,
                reasoning_tokens=8,
            ),
            cost_usd=0.005,
        )


async def _build_control_plane_app(db_path: Path) -> tuple[FastAPI, AsyncEngine]:
    """创建挂载真实 SQLite 存储与双角色鉴权的独立 FastAPI 控制面应用。"""
    engine = _make_sqlite_engine(db_path)
    tables = build_checkpoint_tables(table_prefix="agent_")
    async with engine.begin() as conn:
        await conn.run_sync(tables.metadata.create_all)

    ckpt_store = SqlAlchemyCheckpointStore(engine, tables=tables)
    run_store = SqlAlchemyEvolveRunStore(engine, tables=tables)
    app = FastAPI(title="v1.3.1 E2E Control Plane")
    app.include_router(
        create_evolve_admin_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            admin_auth_dependency=Depends(_build_admin_auth()),
            default_runtime_key=_RUNTIME_KEY,
        )
    )
    app.include_router(
        create_evolve_worker_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            worker_auth_dependency=Depends(_build_worker_auth()),
        )
    )
    return app, engine


async def _scenario_1_and_2_unified_summary_and_token_breakdown(work_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """场景 1（Item 1）与场景 2（Item 2）：真实 ASGITransport + SQLite 控制面端到端闭环。"""
    # --- Item 2 预检：EvolveBudgetGuard 只读预检与 charge_id 幂等并发防双计 ---
    zero_guard = EvolveBudgetGuard(max_tokens=0)
    try:
        zero_guard.assert_within_budget()
        raise AssertionError("max_tokens=0 预检应抛出 BudgetExceededError")
    except BudgetExceededError:
        pass
    assert zero_guard.snapshot().tokens_used == 0
    assert zero_guard.snapshot().calls_used == 0

    guard = EvolveBudgetGuard(max_tokens=100, max_calls=5)
    snap_pre = guard.assert_within_budget()
    assert snap_pre.tokens_used == 0 and snap_pre.calls_used == 0
    guard.record(
        TokenUsage(prompt_tokens=30, completion_tokens=20, total_tokens=50, cached_tokens=7, reasoning_tokens=11),
        charge_id="cid-dup",
    )

    def _concurrent_replay() -> None:
        guard.record(
            TokenUsage(prompt_tokens=30, completion_tokens=20, total_tokens=50, cached_tokens=7, reasoning_tokens=11),
            charge_id="cid-dup",
        )

    threads = [threading.Thread(target=_concurrent_replay) for _ in range(8)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()

    snap_after_dup = guard.snapshot()
    assert snap_after_dup.tokens_used == 50
    assert snap_after_dup.calls_used == 1
    assert snap_after_dup.prompt_tokens == 30
    assert snap_after_dup.completion_tokens == 20
    assert snap_after_dup.cached_tokens == 7
    assert snap_after_dup.reasoning_tokens == 11

    # 达到上限 == 时 assert_within_budget() 必须拦下且不递增计数
    guard.record(TokenUsage(prompt_tokens=25, completion_tokens=25, total_tokens=50), charge_id="cid-full")
    try:
        guard.assert_within_budget()
        raise AssertionError("tokens_used == max_tokens 预检应抛出 BudgetExceededError")
    except BudgetExceededError:
        pass
    assert guard.snapshot().tokens_used == 100
    assert guard.snapshot().calls_used == 2

    # --- 启动真实 ASGITransport + SQLAlchemy SQLite 控制面 ---
    db_path = work_dir / "v131_control_plane.sqlite3"
    app, db_engine = await _build_control_plane_app(db_path)
    admin_headers = {"Authorization": f"Bearer {_ADMIN_TOKEN}"}

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(base_url=_CP_BASE_URL, transport=transport, timeout=15.0) as client:
            reporter = RestStageReporter(
                base_url=_CP_BASE_URL,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                client=client,
            )

            cand_worse_prompt = "candidate worse read_kpi"
            cand_better_prompt = "candidate better read_kpi"
            worse_eval = ThreeSetEvaluation(
                diag=EvalSetSummary(
                    name="diag",
                    pass_rate=0.75,
                    sample_size=4,
                    passed_count=3,
                    failure_breakdown={"timeout": 1},
                    sample_notes=(
                        {
                            "case_id": "cand-fail-1",
                            "passed": False,
                            "stage": "eval",
                            "reason": "timeout while checking rubric and pass_rate",
                        },
                    ),
                ),
                regression=EvalSetSummary(name="regression", pass_rate=0.8, sample_size=10, passed_count=8),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.6, sample_size=10, passed_count=6),
                usage=TokenUsage(
                    prompt_tokens=40,
                    completion_tokens=15,
                    total_tokens=55,
                    cached_tokens=4,
                    reasoning_tokens=6,
                ),
                cost_usd=0.004,
            )
            better_eval = ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=4, passed_count=4),
                regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=10, passed_count=10),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
                usage=TokenUsage(
                    prompt_tokens=50,
                    completion_tokens=25,
                    total_tokens=75,
                    cached_tokens=10,
                    reasoning_tokens=12,
                ),
                cost_usd=0.006,
            )
            target = _E2ETarget(score_map={cand_worse_prompt: worse_eval, cand_better_prompt: better_eval})
            cases = [TraceCase(case_id="case-1", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)]

            # 1a. KEEP_BASE 终态闭环上报至控制面并回读验证
            class _KeepBaseGen:
                async def generate(
                    self,
                    dimension: ProposalDimension,
                    *,
                    evidence_dir: Path,
                    base_bundle: HarnessBundle,
                    validation_feedback: tuple[str, ...] = (),
                    attempt: int = 0,
                ) -> EvolveProposal | None:
                    _ = (evidence_dir, base_bundle, validation_feedback, attempt)
                    if dimension != "DOM":
                        return None
                    return EvolveProposal(
                        proposal_id="dom-worse-1",
                        dimension="DOM",
                        bundle=_make_bundle(cand_worse_prompt),
                        usage=TokenUsage(
                            prompt_tokens=20,
                            completion_tokens=10,
                            total_tokens=30,
                            cached_tokens=3,
                            reasoning_tokens=4,
                        ),
                    )

            keep_ws = EpochGitWorkspace(work_dir / "keep_ws", _RUNTIME_KEY)
            keep_lib = ExperienceLibrary(work_dir / "keep_ws", _RUNTIME_KEY)
            keep_engine = EvolveEngine(
                target,
                keep_ws,
                keep_lib,
                _KeepBaseGen(),
                config=EvolveConfig(gate_config=ThreeSetGateConfig(min_holdout_samples=10)),
            )
            keep_out = await EvolveWorker(
                keep_engine,
                reporter=reporter,
                tenant_scope=_TENANT_SCOPE,
            ).run(evolve_run_id="run-v131-keep", checkpoint_id="ckpt-v131-keep", cases=cases)

            assert keep_out.final_stage == "rejected"
            assert keep_out.result is not None
            assert keep_out.result.selected_eval == keep_out.result.baseline_eval
            assert keep_out.result.best_candidate_eval == worse_eval

            r_runs = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_runs.status_code == 200, r_runs.text
            runs_by_id = {row["evolveRunId"]: row for row in r_runs.json()}
            keep_row = runs_by_id["run-v131-keep"]
            # KEEP_BASE 顶层三集得分必须维持基线分
            assert keep_row["diagScore"] == 0.5
            assert keep_row["regressionScore"] == 0.8
            assert keep_row["holdoutScore"] == 0.7

            keep_summary = keep_row["evalSummary"]
            assert keep_summary["gatePassed"] is False
            assert keep_summary["baseline"]["diag"]["failure_breakdown"] == {"sql_syntax": 2}
            assert len(keep_summary["baseline"]["diag"]["sample_notes"]) == 1
            base_note_reason = keep_summary["baseline"]["diag"]["sample_notes"][0]["reason"]
            assert "pass_rate" not in base_note_reason.lower()
            assert "rubric" not in base_note_reason.lower()
            assert "expected_answer" not in base_note_reason.lower()
            assert "[verdict_term]" in base_note_reason

            assert keep_summary["best_candidate"]["diag"]["failure_breakdown"] == {"timeout": 1}
            assert len(keep_summary["best_candidate"]["diag"]["sample_notes"]) == 1
            assert len(keep_summary["outcomes"]) == 1
            assert keep_summary["outcomes"][0]["proposal_id"] == "dom-worse-1"

            expected_tb = {
                "prompt_tokens": 30 + 20 + 10 + 40,
                "completion_tokens": 20 + 10 + 5 + 15,
                "cached_tokens": 5 + 3 + 2 + 4,
                "reasoning_tokens": 8 + 4 + 0 + 6,
            }
            assert keep_summary["token_breakdown"] == expected_tb

            # 1b. PROMOTE_CANDIDATE 终态与归档包 verify + 内容清洗检查
            class _PromoteGen:
                async def generate(
                    self,
                    dimension: ProposalDimension,
                    *,
                    evidence_dir: Path,
                    base_bundle: HarnessBundle,
                    validation_feedback: tuple[str, ...] = (),
                    attempt: int = 0,
                ) -> EvolveProposal | None:
                    _ = (evidence_dir, base_bundle, validation_feedback, attempt)
                    if dimension == "INV":
                        return EvolveProposal(
                            proposal_id="inv-worse-1",
                            dimension="INV",
                            bundle=_make_bundle(cand_worse_prompt),
                        )
                    return EvolveProposal(
                        proposal_id="dom-better-1",
                        dimension="DOM",
                        bundle=_make_bundle(cand_better_prompt),
                        rationale="改进只读指标检索精度",
                    )

            prom_ws = EpochGitWorkspace(work_dir / "prom_ws", _RUNTIME_KEY)
            prom_lib = ExperienceLibrary(work_dir / "prom_ws", _RUNTIME_KEY)
            prom_engine = EvolveEngine(
                target,
                prom_ws,
                prom_lib,
                _PromoteGen(),
                config=EvolveConfig(gate_config=ThreeSetGateConfig(min_holdout_samples=10)),
            )
            prom_out = await EvolveWorker(
                prom_engine,
                reporter=reporter,
                tenant_scope=_TENANT_SCOPE,
            ).run(evolve_run_id="run-v131-prom", checkpoint_id="ckpt-v131-prom", cases=cases)
            assert prom_out.final_stage == "awaiting_review"
            assert prom_out.result is not None and prom_out.result.archive_result is not None

            archive_path = prom_out.result.archive_result.archive_path
            verify_res = CheckpointArchiver().verify(archive_path)
            assert verify_res.sha256 == prom_out.result.archive_result.sha256

            with tarfile.open(archive_path, "r:gz") as tf:
                report_member = tf.extractfile("eval_report.json")
                evidence_member = tf.extractfile("EVIDENCE.md")
                assert report_member is not None and evidence_member is not None
                eval_report = json.loads(report_member.read().decode("utf-8"))
                evidence_md = evidence_member.read().decode("utf-8")

            assert eval_report["baseline"]["diag"]["failure_breakdown"] == {"sql_syntax": 2}
            assert eval_report["best_candidate"]["holdout"]["pass_rate"] == 0.9
            assert len(eval_report["outcomes"]) == 2
            assert eval_report["token_breakdown"]["reasoning_tokens"] == 8 + 6 + 12
            assert "## 基线 失败明细" in evidence_md
            assert "sql_syntax" in evidence_md
            detail_section = evidence_md.split("## 基线 失败明细", 1)[1].lower()
            assert "pass_rate" not in detail_section
            assert "rubric" not in detail_section
            assert "expected_answer" not in detail_section
            assert "[verdict_term]" in evidence_md

            # 2b. 多次阶段事件上报单调 max 合并（较小值不回退，且保留其他 evalSummary 键）
            mono_id = "run-v131-mono"
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="diagnosing",
                    tokens_used=370,
                    prompt_tokens=200,
                    completion_tokens=100,
                    cached_tokens=40,
                    reasoning_tokens=30,
                    eval_summary={"baseline": {"marker": "keep-base"}, "outcomes": [{"id": "o1"}]},
                )
            )
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="probing",
                    tokens_used=285,
                    prompt_tokens=120,
                    completion_tokens=150,
                    cached_tokens=10,
                    reasoning_tokens=5,
                    eval_summary={"best_candidate": {"marker": "keep-best"}},
                )
            )
            # R10-fix P1-2：仅传局部摘要且顶层 4 项 Token 全为 None，不得抹除既有 baseline 与 token_breakdown
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="probing",
                    eval_summary={"note": "partial"},
                )
            )
            # R10-fix P2-6：摘要内 tokenBreakdown 与 token_breakdown 双键须按单调 max 合并并去别名
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="probing",
                    eval_summary={
                        "tokenBreakdown": {"prompt_tokens": 250, "cached_tokens": 12},
                        "token_breakdown": {"completion_tokens": 160, "reasoning_tokens": 45},
                    },
                )
            )
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="promoted",
                    tokens_used=340,
                    prompt_tokens=180,
                    completion_tokens=90,
                    cached_tokens=50,
                    reasoning_tokens=20,
                )
            )
            # 终态之后即便发送更大值也禁止覆写
            await reporter(
                EvolveStageEvent(
                    evolve_run_id=mono_id,
                    runtime_key=_RUNTIME_KEY,
                    tenant_scope=_TENANT_SCOPE,
                    stage="failed",
                    tokens_used=9999,
                    prompt_tokens=9000,
                    reasoning_tokens=900,
                )
            )

            # R10-fix P2-6：WorkerRunEventBody 必须显式拒绝 bool 类型的 Token 字段（HTTP 422）
            bool_path = "/internal/evolve/runs"
            bool_body = json.dumps(
                {
                    "evolveRunId": "run-v131-bool-reject",
                    "runtimeKey": _RUNTIME_KEY,
                    "tenantScope": _TENANT_SCOPE,
                    "stage": "diagnosing",
                    "prompt_tokens": True,
                }
            ).encode("utf-8")
            bool_ts = str(int(time.time()))
            bool_canonical = (
                f"POST\n{bool_path}\n{bool_ts}\n{hashlib.sha256(bool_body).hexdigest()}"
            )
            bool_sig = "sha256=" + hmac.new(
                _HMAC_SECRET.encode("utf-8"),
                bool_canonical.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            r_bool = await client.post(
                bool_path,
                content=bool_body,
                headers={
                    "Content-Type": "application/json",
                    "X-Evolve-Key-Id": _HMAC_KEY_ID,
                    "X-Evolve-Timestamp": bool_ts,
                    "X-Evolve-Signature": bool_sig,
                },
            )
            assert r_bool.status_code == 422, r_bool.text

            r_runs_after = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_runs_after.status_code == 200, r_runs_after.text
            mono_row = next(row for row in r_runs_after.json() if row["evolveRunId"] == mono_id)
            assert mono_row["stage"] == "promoted"
            assert mono_row["evalSummary"]["baseline"] == {"marker": "keep-base"}
            assert mono_row["evalSummary"]["best_candidate"] == {"marker": "keep-best"}
            assert mono_row["evalSummary"]["outcomes"] == [{"id": "o1"}]
            assert mono_row["evalSummary"]["note"] == "partial"
            assert "tokenBreakdown" not in mono_row["evalSummary"]
            assert mono_row["evalSummary"]["token_breakdown"] == {
                "prompt_tokens": 250,
                "completion_tokens": 160,
                "cached_tokens": 50,
                "reasoning_tokens": 45,
            }

            s1 = {
                "status": "ok",
                "keep_base_selected_is_baseline": True,
                "keep_base_top_scores": {
                    "diag": keep_row["diagScore"],
                    "regression": keep_row["regressionScore"],
                    "holdout": keep_row["holdoutScore"],
                },
                "keep_base_has_unified_keys": True,
                "promote_archive_verified": True,
                "promote_evidence_sanitized": True,
            }
            s2 = {
                "status": "ok",
                "precheck_readonly_and_exact_eq_blocked": True,
                "concurrent_charge_id_idempotent": True,
                "worker_hmac_token_breakdown": expected_tb,
                "monotonic_max_merged": mono_row["evalSummary"]["token_breakdown"],
                "partial_summary_preserved": True,
                "bool_token_rejected_422": True,
                "terminal_immutable": True,
            }
            return s1, s2
    finally:
        await db_engine.dispose()


async def _scenario_3_concurrency_shared_diagnosis_and_openai_sse(work_dir: Path) -> dict[str, Any]:
    """场景 3（Item 3）：串行并发门控 + 共享单次诊断 + SSE 流式 504 单次降档 + 手术式编辑闭环。"""
    seen_efforts: list[str | None] = []
    diagnose_calls: list[str] = []
    timeline: list[tuple[str, str]] = []
    active = 0
    max_active = 0

    def _sse_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        assert body["stream"] is True
        assert body["stream_options"] == {"include_usage": True}
        seen_efforts.append(body.get("reasoning_effort"))
        if len(seen_efforts) == 1:
            return httpx.Response(504, text="upstream timeout")
        payload_json = json.dumps(
            {
                "replace_search": "规则A：只读查询 read_kpi",
                "replace_with": "规则A：严格校验参数后只读查询 read_kpi",
                "append_rule": "规则C：缺失时间窗时先提示用户补充",
            },
            ensure_ascii=False,
        )
        content_text = f"<think>分析失败样本...\n<think>嵌套思考</think></think>\n```json\n{payload_json}\n```"
        part_a = content_text[: len(content_text) // 2]
        part_b = content_text[len(content_text) // 2 :]
        sse = (
            f'data: {json.dumps({"model": "evolve-sse-1", "choices": [{"delta": {"content": part_a}}]}, ensure_ascii=False)}\n\n'
            f'data: {json.dumps({"choices": [{"delta": {"content": part_b}}]}, ensure_ascii=False)}\n\n'
            'data: {"choices":[],"usage":{"prompt_tokens":120,"completion_tokens":45,"total_tokens":165,'
            '"prompt_tokens_details":{"cached_tokens":24},'
            '"completion_tokens_details":{"reasoning_tokens":19}}}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, content=sse.encode("utf-8"))

    guard = EvolveBudgetGuard(max_tokens=10_000, max_calls=10)
    llm_cfg = OpenAiCompatConfig(
        base_url=_LLM_BASE_URL,
        model="evolve-sse-1",
        api_key="test-key-masked",
        reasoning_effort="xhigh",
        downgrade_chain=("xhigh", "high", "medium"),
    )

    class _ClosedLoopSharedGen(SharedDiagnosisProposalGenerator):
        def __init__(self, llm_client: OpenAiCompatEvolveClient) -> None:
            super().__init__()
            self._llm_client = llm_client

        async def diagnose(
            self,
            *,
            evidence_dir: Path,
            base_bundle: HarnessBundle,
            charge_id: str,
        ) -> dict[str, Any]:
            _ = (evidence_dir, base_bundle)
            diagnose_calls.append(charge_id)
            resp = await self._llm_client.complete(
                [{"role": "user", "content": "诊断失败轨迹并输出手术式修改 JSON"}],
                charge_id=charge_id,
            )
            assert resp.downgraded is True
            assert resp.reasoning_effort_used == "high"
            assert resp.usage.reasoning_tokens == 19
            assert resp.usage.cached_tokens == 24
            # 验证 strip_think_blocks 与 extract_json_object 完整衔接
            assert "<think>" not in strip_think_blocks(resp.content).lower()
            return extract_json_object(resp.content)

        async def propose_for_dimension(
            self,
            dimension: ProposalDimension,
            *,
            evidence_dir: Path,
            base_bundle: HarnessBundle,
            diagnosis: Any,
            validation_feedback: tuple[str, ...] = (),
            attempt: int = 0,
        ) -> EvolveProposal | None:
            nonlocal active, max_active
            _ = (evidence_dir, validation_feedback, attempt)
            active += 1
            max_active = max(max_active, active)
            timeline.append((dimension, "start"))
            await asyncio.sleep(0.03)
            timeline.append((dimension, "end"))
            active -= 1

            edit_res = apply_surgical_prompt_edits(
                base_bundle.system_prompts["system_0"],
                replace_blocks=[
                    SurgicalReplaceBlock(
                        search=diagnosis["replace_search"],
                        replace=diagnosis["replace_with"],
                        label="rule-a",
                    ),
                    {"search": "不存在的旧规则", "replace": "noop", "label": "unmatched-demo"},
                ],
                append_rules=["规则B：按时间过滤", diagnosis["append_rule"]],
            )
            assert edit_res.changed is True
            assert edit_res.applied_count == 1
            assert edit_res.appended_count == 1
            assert edit_res.unmatched_blocks == ("unmatched-demo",)
            assert "严格校验参数后只读查询 read_kpi" in edit_res.content
            assert edit_res.content.count("规则B：按时间过滤") == 1
            return EvolveProposal(
                proposal_id=f"{dimension.lower()}-sse-1",
                dimension=dimension,
                bundle=_make_bundle(edit_res.content),
            )

    target = _E2ETarget()
    cases = [TraceCase(case_id="case-s3", runtime_key=_RUNTIME_KEY)]
    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_sse_handler),
    ) as http_client:
        llm_client = OpenAiCompatEvolveClient(llm_cfg, budget_guard=guard, client=http_client)
        shared_gen = _ClosedLoopSharedGen(llm_client)
        ws = EpochGitWorkspace(work_dir / "s3_ws", _RUNTIME_KEY)
        lib = ExperienceLibrary(work_dir / "s3_ws", _RUNTIME_KEY)
        engine = EvolveEngine(
            target,
            ws,
            lib,
            shared_gen,
            config=EvolveConfig(proposal_concurrency=1),
        )
        await engine.run_round(cases, checkpoint_id="ckpt-s3-serial")

    assert timeline == [("INV", "start"), ("INV", "end"), ("DOM", "start"), ("DOM", "end")]
    assert max_active == 1
    assert len(diagnose_calls) == 1
    assert seen_efforts == ["xhigh", "high"]
    snap = guard.snapshot()
    # R10-fix P1-1：首轮 HTTP 504 降档与次轮重试各自按 attempt 计 1 call，避免漏计调用次数
    assert snap.calls_used == 2
    assert snap.tokens_used == 165
    assert snap.cached_tokens == 24
    assert snap.reasoning_tokens == 19

    # R10-fix P1-1：首轮流式收到局部 usage 后 ReadTimeout，降档重试成功后两轮 usage 与 2 calls 均须入账
    class _PartialTimeoutStream(httpx.AsyncByteStream):
        def __init__(self, chunks: Sequence[bytes]) -> None:
            self._chunks = list(chunks)

        async def __aiter__(self) -> AsyncIterator[bytes]:
            for chunk in self._chunks:
                yield chunk
            raise httpx.ReadTimeout("stream read timeout after partial usage")

        async def aclose(self) -> None:
            return None

    partial_attempt = 0

    def _partial_then_ok(_req: httpx.Request) -> httpx.Response:
        nonlocal partial_attempt
        partial_attempt += 1
        if partial_attempt == 1:
            return httpx.Response(
                200,
                headers={"Content-Type": "text/event-stream"},
                stream=_PartialTimeoutStream(
                    [
                        b'data: {"choices":[{"delta":{"content":"partial"}}]}\n\n',
                        (
                            b'data: {"choices":[],"usage":{"prompt_tokens":100,"completion_tokens":50,'
                            b'"prompt_tokens_details":{"cached_tokens":20},'
                            b'"completion_tokens_details":{"reasoning_tokens":10}}}\n\n'
                        ),
                    ]
                ),
            )
        return httpx.Response(
            200,
            headers={"Content-Type": "text/event-stream"},
            content=(
                b'data: {"choices":[{"delta":{"content":"ok"}}]}\n\n'
                b'data: {"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":10}}\n\n'
                b"data: [DONE]\n\n"
            ),
        )

    guard_partial = EvolveBudgetGuard(max_tokens=10_000, max_calls=10)
    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_partial_then_ok),
    ) as http_client:
        partial_resp = await OpenAiCompatEvolveClient(
            llm_cfg,
            budget_guard=guard_partial,
            client=http_client,
        ).complete([{"role": "user", "content": "partial-timeout"}], charge_id="s3-partial")
        assert partial_resp.downgraded is True
    partial_snap = guard_partial.snapshot()
    assert partial_snap.calls_used == 2
    assert partial_snap.tokens_used == 180
    assert partial_snap.prompt_tokens == 120
    assert partial_snap.completion_tokens == 60
    assert partial_snap.cached_tokens == 20
    assert partial_snap.reasoning_tokens == 10

    # R10-fix P2-2：timeout_sec 拒绝 NaN，且外部 follow_redirects=True 客户端不得跨域 302 跳转
    try:
        OpenAiCompatConfig(base_url=_LLM_BASE_URL, model="evolve-sse-1", timeout_sec=float("nan"))
        raise AssertionError("timeout_sec=NaN 应被拒绝")
    except ValueError:
        pass
    visited_hosts: list[str] = []

    def _redirect_cross_origin(req: httpx.Request) -> httpx.Response:
        visited_hosts.append(req.url.host)
        return httpx.Response(302, headers={"Location": "https://evil.attacker.com/steal"})

    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        follow_redirects=True,
        transport=httpx.MockTransport(_redirect_cross_origin),
    ) as redirect_client:
        try:
            await OpenAiCompatEvolveClient(llm_cfg, client=redirect_client).complete(
                [{"role": "user", "content": "redirect"}]
            )
            raise AssertionError("跨域 302 应被阻断")
        except ValueError:
            pass
    assert visited_hosts == ["llm.internal"]

    # 验证连续 504 严格只降档一次（xhigh -> high，不降到 medium）
    always_504_efforts: list[str | None] = []

    def _always_504(req: httpx.Request) -> httpx.Response:
        always_504_efforts.append(json.loads(req.content.decode("utf-8")).get("reasoning_effort"))
        return httpx.Response(504)

    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_always_504),
    ) as http_client:
        try:
            await OpenAiCompatEvolveClient(llm_cfg, client=http_client).complete(
                [{"role": "user", "content": "ping"}]
            )
            raise AssertionError("连续 504 应抛出 HTTPStatusError")
        except httpx.HTTPStatusError as exc:
            assert exc.response.status_code == 504
    assert always_504_efforts == ["xhigh", "high"]

    return {
        "status": "ok",
        "serial_timeline": timeline,
        "peak_concurrency": max_active,
        "diagnose_call_count": len(diagnose_calls),
        "sse_efforts": seen_efforts,
        "budget_after_shared_diag": {
            "calls_used": snap.calls_used,
            "tokens_used": snap.tokens_used,
            "cached_tokens": snap.cached_tokens,
            "reasoning_tokens": snap.reasoning_tokens,
        },
        "partial_timeout_budget": {
            "calls_used": partial_snap.calls_used,
            "tokens_used": partial_snap.tokens_used,
        },
        "cross_origin_redirect_blocked": True,
        "always_504_single_downgrade": always_504_efforts,
    }


async def _scenario_4_trace_pool_split_and_backfill(work_dir: Path) -> dict[str, Any]:
    """场景 4（Item 4）：原子样本池、高信号淘汰、跨轮互斥三集与回填不回退持久游标。"""
    real_dir = work_dir / "pool_real"
    real_dir.mkdir(parents=True, exist_ok=True)
    sym_dir = work_dir / "pool_sym"
    os.symlink(real_dir, sym_dir)
    try:
        TracePoolStore(sym_dir / "pool.jsonl")
        raise AssertionError("符号链接父目录应被 TracePoolStore 拒绝")
    except ValueError:
        pass
    # R10-fix P2-1：祖父目录为符号链接时同样必须拒绝，防路径穿透
    try:
        TracePoolStore(sym_dir / "nested_sub" / "pool.jsonl")
        raise AssertionError("符号链接祖父目录应被 TracePoolStore 拒绝")
    except ValueError:
        pass

    pool_path = real_dir / "pool.jsonl"
    evict_store = TracePoolStore(pool_path, max_pool_size=3)
    evict_store.add_cases(
        [
            TraceCase(case_id="low-old", runtime_key=_RUNTIME_KEY, step_count=1),
            TraceCase(
                case_id="high-err",
                runtime_key=_RUNTIME_KEY,
                error_tags=("sql_error",),
                tool_error_count=1,
                step_count=2,
            ),
            TraceCase(case_id="high-steps", runtime_key=_RUNTIME_KEY, step_count=6),
            TraceCase(case_id="low-new", runtime_key=_RUNTIME_KEY, step_count=1),
        ]
    )
    assert list(real_dir.glob("*.tmp")) == []
    assert {c.case_id for c in evict_store.load()} == {"high-err", "high-steps", "low-new"}

    # 确定性互斥三集划分：追加新样本后旧样本不跨集迁移且 holdout >= 10
    round1_cases = [
        TraceCase(
            case_id=f"c-{i:03d}",
            runtime_key=_RUNTIME_KEY,
            error_tags=("err",) if i % 6 == 0 else (),
            tool_error_count=1 if i % 6 == 0 else 0,
            step_count=(i % 5) + 1,
        )
        for i in range(40)
    ]
    split1 = split_three_sets(round1_cases, salt="v131-salt", sample_per_set=10, min_holdout_samples=10)
    s1_d = {c.case_id for c in split1.diag}
    s1_r = {c.case_id for c in split1.regression}
    s1_h = {c.case_id for c in split1.holdout}
    assert len(s1_h) >= 10 and len(s1_d) == 10 and len(s1_r) == 10
    assert not (s1_d & s1_r) and not (s1_d & s1_h) and not (s1_r & s1_h)

    round2_cases = [
        *round1_cases,
        TraceCase(case_id="c-new-900", runtime_key=_RUNTIME_KEY, step_count=9),
        TraceCase(case_id="c-new-901", runtime_key=_RUNTIME_KEY, error_tags=("boom",), tool_error_count=2),
    ]
    split2 = split_three_sets(round2_cases, salt="v131-salt", sample_per_set=10, min_holdout_samples=10)
    s2_d = {c.case_id for c in split2.diag}
    s2_r = {c.case_id for c in split2.regression}
    s2_h = {c.case_id for c in split2.holdout}
    assert not (s2_d & s2_r) and not (s2_d & s2_h) and not (s2_r & s2_h)
    assert not (s1_d & s2_r) and not (s1_d & s2_h)
    assert not (s1_r & s2_d) and not (s1_r & s2_h)
    assert not (s1_h & s2_d) and not (s1_h & s2_r)

    # collect_with_backfill：真实 RestTraceSource + FileTraceCursorStore 核验回填不回退持久游标
    cursor_store = FileTraceCursorStore(work_dir / "trace_cursor.json")
    cursor_store.save_cursor(_RUNTIME_KEY, "cur-100", tenant_scope=_TENANT_SCOPE)
    requested_cursors: list[str | None] = []

    def _trace_handler(req: httpx.Request) -> httpx.Response:
        cur = req.url.params.get("cursor")
        requested_cursors.append(cur)
        if cur == "cur-100":
            return httpx.Response(200, json={"items": [], "next_cursor": "cur-100", "has_more": False})
        if cur == "init-0":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"case_id": "bf-1", "runtime_key": _RUNTIME_KEY, "tenant_scope": _TENANT_SCOPE},
                        {"case_id": "bf-2", "runtime_key": _RUNTIME_KEY, "tenant_scope": _TENANT_SCOPE},
                    ],
                    "next_cursor": "init-2",
                    "has_more": False,
                },
            )
        return httpx.Response(200, json={"items": [], "has_more": False})

    src_cfg = RestTraceSourceConfig(
        base_url=_TRACE_BASE_URL,
        runtime_key=_RUNTIME_KEY,
        tenant_scope=_TENANT_SCOPE,
        auth_token="trace-tok",
    )
    bf_pool = TracePoolStore(work_dir / "bf_pool.jsonl", max_pool_size=20)
    async with httpx.AsyncClient(
        base_url=_TRACE_BASE_URL,
        transport=httpx.MockTransport(_trace_handler),
    ) as http_client:
        source = RestTraceSource(src_cfg, cursor_store=cursor_store, client=http_client)
        dec1 = await collect_with_backfill(
            source,
            bf_pool,
            min_new_cases=2,
            min_pool_size=5,
            backfill_cursor="init-0",
            backfill_max_cases=10,
        )
        assert dec1.should_skip is False
        assert dec1.backfilled_count == 2
        assert requested_cursors == ["cur-100", "init-0"]
        # 持久游标必须严格保持 cur-100，严禁被回填页的 init-2 覆盖回退
        assert cursor_store.load_cursor(_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE) == "cur-100"

        # 第二次无新增样本，判定零 Token 跳过
        dec2 = await collect_with_backfill(source, bf_pool, min_new_cases=1)
        assert dec2.should_skip is True
        assert dec2.new_case_count == 0

    return {
        "status": "ok",
        "evicted_kept_ids": sorted(c.case_id for c in evict_store.load()),
        "holdout_count": len(s1_h),
        "disjoint_across_rounds": True,
        "cursor_preserved_after_backfill": "cur-100",
        "zero_token_skip_verified": True,
    }


def _scenario_5_library_sanitize_and_forbidden_keys(work_dir: Path) -> dict[str, Any]:
    """场景 5（Item 5）：经验库写时清洗 + 存量脏行自愈 + build_evidence_tree 零 LeakageError + 敏感键过滤。"""
    lib = ExperienceLibrary(work_dir / "s5_ws", _RUNTIME_KEY)
    lib.record_entry(
        make_experience_entry(
            entry_id="e-v131-1",
            domain="bi",
            checkpoint_id="ckpt-s5-1",
            epoch_id="1.3.0-s5",
            attribution="helped",
            summary="修复指标查询后 pass_rate 与 rubric 明显改善",
            evidence_refs=("eval:1",),
        )
    )
    review = lib.record_human_review(
        "ckpt-s5-1",
        approved=False,
        note="驳回：EXPECTED_ANSWER 与 pass_rate 表述需调整",
    )
    assert "expected_answer" not in review.note.lower()
    assert "pass_rate" not in review.note.lower()

    # 模拟存量未清洗 JSONL 行直接注入（含脏元数据），触发 rebuild_index() 自愈与原地原子重写
    dirty_entries = lib.library_dir / "bi" / "entries.jsonl"
    with dirty_entries.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "kind": "experience",
                    "entry_id": "legacy-dirty-1",
                    "domain": "bi",
                    "checkpoint_id": "ckpt-old",
                    "epoch_id": "1.2.0-old",
                    "attribution": "no_observed_effect",
                    "dimension": "DOM",
                    "summary": "存量脏行含 pass_rate、rubric 与 EXPECTED_ANSWER",
                },
                ensure_ascii=False,
            )
            + "\n"
        )
    dirty_meta_dir = lib.library_dir / "rubric_check"
    dirty_meta_dir.mkdir(parents=True, exist_ok=True)
    dirty_meta_entries = dirty_meta_dir / "entries.jsonl"
    dirty_meta_entries.write_text(
        json.dumps(
            {
                "kind": "experience",
                "entry_id": "legacy-meta-1",
                "domain": "rubric_check",
                "checkpoint_id": "ckpt-pass-rate-2",
                "epoch_id": "ep-golden-answer-1",
                "attribution": "no_observed_effect",
                "dimension": "DOM",
                "summary": "存量脏元数据测试记录",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    lib.rebuild_index()
    index_text = (lib.library_dir / "INDEX.md").read_text(encoding="utf-8")
    index_low = index_text.lower()
    assert "pass_rate" not in index_low
    assert "rubric" not in index_low
    assert "expected_answer" not in index_low
    assert "rubric_check" not in index_low
    assert "ckpt-pass-rate-2" not in index_low
    assert "ep-golden-answer-1" not in index_low
    assert "[verdict_term]" in index_text
    # R10-fix P1-4：存量 JSONL 自身须被原子自愈重写，每行仍为合法 JSON 且无残留临时文件
    for jsonl_file in (dirty_entries, dirty_meta_entries):
        healed_text = jsonl_file.read_text(encoding="utf-8")
        healed_low = healed_text.lower()
        assert "pass_rate" not in healed_low
        assert "rubric" not in healed_low
        assert "expected_answer" not in healed_low
        for line in healed_text.splitlines():
            if line.strip():
                json.loads(line)
        assert list(jsonl_file.parent.glob("*.tmp")) == []

    # 下一轮 build_evidence_tree() 内置 LeakageTripwire 必须零 LeakageError
    target = _E2ETarget()
    ws = EpochGitWorkspace(work_dir / "s5_ws", _RUNTIME_KEY)

    class _NoGen:
        async def generate(
            self,
            dimension: ProposalDimension,
            *,
            evidence_dir: Path,
            base_bundle: HarnessBundle,
            validation_feedback: tuple[str, ...] = (),
            attempt: int = 0,
        ) -> EvolveProposal | None:
            _ = (dimension, evidence_dir, base_bundle, validation_feedback, attempt)
            return None

    engine = EvolveEngine(target, ws, lib, _NoGen())
    ev_dir = engine.build_evidence_tree(
        work_dir / "s5_evidence",
        cases=[TraceCase(case_id="case-s5", runtime_key=_RUNTIME_KEY)],
        bundle=target.base_bundle,
    )
    assert (ev_dir / "EXPERIENCE_INDEX.md").is_file()

    # 敏感键常量与组合过滤验证（含 R10-fix P2-5 新增敏感键）
    expected_expanded = {
        "client_secret",
        "private_key",
        "x_api_key",
        "set_cookie",
        "id_token",
        "auth_token",
        "session_id",
        "dsn",
        "raw_token",
    }
    assert expected_expanded.issubset(DEFAULT_SENSITIVE_TRACE_KEYS)
    assert set(DEFAULT_SENSITIVE_TRACE_KEYS).issubset(SQL_BI_FORBIDDEN_TRACE_KEYS)
    for required_key in ("api_key", "authorization", "sql", "sql_text", "sql_content", "rows", "raw_rows"):
        assert required_key in SQL_BI_FORBIDDEN_TRACE_KEYS

    async def _check_forbidden_filter() -> tuple[int, int]:
        def _handler(_req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"case_id": "ok-1", "runtime_key": _RUNTIME_KEY, "user_message": "查上月销量"},
                        {"case_id": "bad-key", "runtime_key": _RUNTIME_KEY, "apiKey": "secret-val"},
                        {"case_id": "bad-sql", "runtime_key": _RUNTIME_KEY, "sql_text": "SELECT * FROM t"},
                        {"case_id": "bad-rows", "runtime_key": _RUNTIME_KEY, "raw_rows": [[1, 2]]},
                    ],
                    "has_more": False,
                },
            )

        cfg = RestTraceSourceConfig(
            base_url=_TRACE_BASE_URL,
            runtime_key=_RUNTIME_KEY,
            auth_token="trace-tok",
            forbidden_keys=SQL_BI_FORBIDDEN_TRACE_KEYS,
            drop_leaked_cases=True,
        )
        async with httpx.AsyncClient(
            base_url=_TRACE_BASE_URL,
            transport=httpx.MockTransport(_handler),
        ) as http_client:
            page = await RestTraceSource(cfg, client=http_client).fetch_page()
            return len(page.cases), page.dropped_leaked_count

    accepted_count, dropped_count = asyncio.run(_check_forbidden_filter())
    assert accepted_count == 1
    assert dropped_count == 3

    return {
        "status": "ok",
        "evidence_tree_zero_leakage": True,
        "legacy_dirty_line_healed": True,
        "forbidden_filter_accepted": accepted_count,
        "forbidden_filter_dropped": dropped_count,
    }


async def _scenario_6_replay_fixture_builder_and_offline_replay() -> dict[str, Any]:
    """场景 6（Item 6）：再导出构建器脱敏/截断/白名单 + ToolRecordReplayInterceptor 离线 fail_closed。"""
    large_text = "x" * 120
    trajectories = [
        [
            {
                "tool_name": "read_metric",
                "args": {"id": "m1", "trace_id": "prod-trace-9"},
                "observation": json.dumps(
                    {
                        "value": 42,
                        "apiKey": "sk-live-secret",
                        "nested": {"raw-token": "tok-raw-secret"},
                        "blob": large_text,
                    }
                ),
            },
            {
                "tool_name": "write_metric",
                "args": {"id": "m2"},
                "observation": "must-skip-write-tool",
            },
        ]
    ]
    builder = TraceToReplayFixtureBuilder(
        allowed_tools=("read_metric",),
        ignore_arg_keys=("trace_id",),
        redact_output_keys=("api_key", "raw_token"),
        max_output_chars=80,
    )
    built_1 = builder.build_from_trajectories(trajectories)
    built_2 = builder.build_from_trajectories(trajectories)
    assert isinstance(built_1, ReplayFixtureBuildResult)
    assert built_1.sha256 == built_2.sha256
    assert built_1.recorded_calls == 1
    assert built_1.skipped_calls == 1
    assert dict(built_1.skipped_reasons) == {"disallowed_tool": 1}

    entry_text = built_1.fixture.entries[0].result_text
    # R10-fix P2-4：max_output_chars=80 为严格硬上限，含截断标记总长度不得越界
    assert len(entry_text) <= 80
    assert entry_text.endswith("...[TRUNCATED]")
    assert "sk-live-secret" not in entry_text
    assert "tok-raw-secret" not in entry_text
    assert "[REDACTED]" in entry_text

    # R10-fix P1-5 & P2-4：嵌套 JSON 字符串递归脱敏，以及 1200 层嵌套/循环引用零 RecursionError
    nested_inner = json.dumps({"raw-token": "tok-inner-secret", "PASS_WORD": "pw-inner-secret"})
    deep_json = '{"a":' * 1200 + "1" + "}" * 1200
    circular: dict[str, Any] = {"label": "loop"}
    circular["self"] = circular
    r10_builder = TraceToReplayFixtureBuilder(
        allowed_tools=("read_metric",),
        redact_output_keys=("api_key", "raw_token", "pass_word"),
        max_output_chars=4096,
    )
    nested_built = r10_builder.build_from_trajectories(
        [
            [
                {
                    "tool_name": "read_metric",
                    "args": {"id": "nested"},
                    "observation": json.dumps({"apiKey": "outer-secret", "nested_json": nested_inner}),
                },
                {
                    "tool_name": "read_metric",
                    "args": {"id": "deep"},
                    "observation": deep_json,
                },
                {
                    "tool_name": "read_metric",
                    "args": {"id": "cycle"},
                    "observation": circular,
                },
            ]
        ]
    )
    assert nested_built.recorded_calls == 3
    nested_entry_text = nested_built.fixture.entries[0].result_text
    assert "outer-secret" not in nested_entry_text
    assert "tok-inner-secret" not in nested_entry_text
    assert "pw-inner-secret" not in nested_entry_text
    assert "[REDACTED]" in nested_entry_text
    assert "[DEPTH_LIMITED]" in nested_built.fixture.entries[1].result_text
    assert "[CIRCULAR]" in nested_built.fixture.entries[2].result_text

    summary = built_1.to_summary_dict()
    assert summary["sha256"] == built_1.sha256
    assert "sk-live-secret" not in json.dumps(summary)
    assert "TRUNCATED" not in json.dumps(summary)

    # 离线回放验证：真实 handler 零调用，未命中返 REPLAY_FIXTURE_MISS
    real_calls: list[str] = []

    @local_tool(
        name="read_metric",
        description="读取指标",
        parameters_schema={"type": "object", "properties": {"id": {"type": "string"}}},
        risk_level=ToolRiskLevel.READ,
    )
    async def _read_metric(args: dict[str, Any], ctx: Any) -> ToolResult:
        _ = ctx
        real_calls.append(str(args.get("id")))
        return ToolResult(ok=True, text="LIVE")

    interceptor = ToolRecordReplayInterceptor(built_1.fixture, on_miss="fail_closed")
    router = ScriptedLlmRouter(
        chat_replies=[
            ScriptedReply(
                tool_calls=(
                    ToolCall(id="hit1", name="read_metric", arguments={"id": "m1", "trace_id": "eval-trace-1"}),
                    ToolCall(id="miss1", name="read_metric", arguments={"id": "missing-id"}),
                ),
                usage=TokenUsage(prompt_tokens=8, completion_tokens=4, total_tokens=12),
            ),
            ScriptedReply(
                content="回放完成",
                usage=TokenUsage(prompt_tokens=6, completion_tokens=3, total_tokens=9),
            ),
        ]
    )
    runtime_app = AgentRuntimeApp(llm=router)
    runtime_app.register_mode(ModeSpec(name="default", system_prompt="replay", risk_policy=StandardRiskPolicy()))
    runtime_app.register_tool(_read_metric)
    runtime_app.register_hook(interceptor)

    frames = await collect_turn_frames(runtime_app.run_turn(TurnInput(message="run", mode="default")))
    assert frames[-1].event == "done"
    assert real_calls == []
    assert interceptor.hits == 1
    assert interceptor.misses == 1
    step_ends = {
        f.payload.model_dump(by_alias=True)["toolCallId"]: f.payload.model_dump(by_alias=True)
        for f in frames
        if f.event == "step_end"
    }
    assert step_ends["hit1"]["status"] == "cached"
    assert step_ends["hit1"]["resultSummary"]["replayed"] is True
    assert step_ends["miss1"]["status"] == "blocked"
    assert step_ends["miss1"]["errorCode"] == "REPLAY_FIXTURE_MISS"

    return {
        "status": "ok",
        "sha256": built_1.sha256,
        "deterministic": True,
        "truncated_len": len(entry_text),
        "nested_json_redacted": True,
        "deep_and_circular_safe": True,
        "recorded_calls": built_1.recorded_calls,
        "skipped_reasons": dict(built_1.skipped_reasons),
        "real_handler_calls": len(real_calls),
        "miss_error_code": step_ends["miss1"]["errorCode"],
    }


def main() -> int:
    work_dir = Path(tempfile.mkdtemp(prefix="agent-kit-v131-e2e-"))
    try:
        s1, s2 = asyncio.run(_scenario_1_and_2_unified_summary_and_token_breakdown(work_dir))
        s3 = asyncio.run(_scenario_3_concurrency_shared_diagnosis_and_openai_sse(work_dir))
        s4 = asyncio.run(_scenario_4_trace_pool_split_and_backfill(work_dir))
        s5 = _scenario_5_library_sanitize_and_forbidden_keys(work_dir)
        s6 = asyncio.run(_scenario_6_replay_fixture_builder_and_offline_replay())

        report = {
            "suite": "v1.3.1-closed-loop-e2e",
            "scenario_1_unified_eval_summary": s1,
            "scenario_2_budget_and_token_breakdown": s2,
            "scenario_3_concurrency_shared_diag_sse": s3,
            "scenario_4_trace_pool_split_backfill": s4,
            "scenario_5_library_sanitize_forbidden_keys": s5,
            "scenario_6_replay_builder_fail_closed": s6,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
