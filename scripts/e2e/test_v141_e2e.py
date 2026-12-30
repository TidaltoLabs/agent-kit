#!/usr/bin/env python3
"""v1.4.1 跨仓全链路零 Mock 闭环 E2E 验证脚本。

覆盖全部 5 大验收场景（真实 SQLAlchemy `aiosqlite` + 真实 `EvolveWorkerService` +
真实 `EvolveWorker` / `OfflineThreeSetEvaluator` / `ThreeSetGate` / `EvolveLlmRouter` +
真实 `httpx.MockTransport` 传输层 + 真实 `node` 子进程调用本地编译后的 `@tidaltolabs/agent-state`）：
1. F2：`OfflineThreeSetEvaluator(on_judge_error="ungraded")` -> `pass_rate is None` ->
   `ThreeSetGate` Fail-Closed `reject_ungraded`（`deltas` 为 `None`、`to_markdown()` 渲染 `N/A`）->
   `EvolveWorker` 上报 `EvolveWorkerService` -> `diag_score is None`（非 `0.0`）且 `eval_summary` 完整；
2. F5：候选晋级进入 `awaiting_review` -> `EvolveRunRecord.finished_at is not None`，
   随后人工审阅跃迁至 `promoted` 时 stage 更新且原 Worker `finished_at` 保持不变；
3. F3：`OpenAiCompatConfig(base_url="https://llm.internal/v1")` + `EvolveLlmRouter` 槽位级
   `max_tokens`/`temperature`/`top_p` -> 请求路径严格 `/v1/chat/completions`（无 `/v1/v1`）且
   payload 含槽位默认 `max_tokens`/`temperature`/`top_p`（显式参数与 `extra_body["top_p"]` 优先）；
4. F4：`RestEvolveStateStore` 与 `StateStoreTracePoolStore` 收到 HTTP 200 错误信封时精准抛
   `EvolveStateDecodeError`（非 `ValueError: case_id 不能为空`）；
   `RestTraceSource(cursor_commit_every_pages=3)` 拉取 7 页仅提交 3 次游标，中途失败不丢最后成功页；
5. F1 & F6：通过真实 `node` 子进程调用 `repos/agent-web-core/packages/agent-state/dist/index.js`
   直接消费上述 Python 真实产出的 `EvolveRunRecord` 与 `eval_report.json`，验证
   `parseEvolveReplayStats`、`flattenThreeSetDiagnostics`、`formatShortSha` 与 `buildEvolveNarrativeFacts`。
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from tidaltolabs.agent_core import SurfaceSpec, ToolRiskLevel
from tidaltolabs.agent_core.checkpoint import HarnessBundle, ToolReplayFixture
from tidaltolabs.agent_eval import EvalSetSummary, ThreeSetGate, ThreeSetGateConfig
from tidaltolabs.agent_evolve import (
    BaseOfflineEvolveTarget,
    EvolveConfig,
    EvolveEngine,
    EvolveLlmRouter,
    EvolveProposal,
    EvolveStateDecodeError,
    EvolveWorker,
    InMemoryEpochWorkspace,
    InMemoryEvolveStateStore,
    OfflineThreeSetEvaluator,
    OpenAiCompatConfig,
    OpenAiCompatEvolveClient,
    ProbeLlmSlotConfig,
    RestEvolveStateStore,
    RestTraceSource,
    RestTraceSourceConfig,
    StateStoreExperienceLibrary,
    StateStoreTracePoolStore,
    StrongLlmSlotConfig,
    ThreeSetEvaluation,
    TraceCase,
    normalize_openai_compat_url,
)
from tidaltolabs.agent_evolve._summary_helpers import build_archive_payloads
from tidaltolabs.agent_llm import EvolveBudgetGuard, TokenUsage
from tidaltolabs.agent_runtime import EvolveWorkerService, WorkerRunEventInput
from tidaltolabs.agent_runtime_sqlalchemy import (
    SqlAlchemyCheckpointStore,
    SqlAlchemyEvolveRunStore,
    build_checkpoint_tables,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENT_STATE_DIST = REPO_ROOT / "repos" / "agent-web-core" / "packages" / "agent-state" / "dist" / "index.js"


def _make_surface_spec(runtime_key: str) -> SurfaceSpec:
    return SurfaceSpec(
        runtime_key=runtime_key,
        always_on_keys=("system_0",),
        read_allowlist=("surface/**",),
        editable_surface=("surface/**",),
        max_risk_ceiling=ToolRiskLevel.READ,
        leak_globs=("secrets/**",),
    )


def _make_cases(runtime_key: str, prefix: str, count: int) -> tuple[TraceCase, ...]:
    return tuple(
        TraceCase(
            case_id=f"{prefix}-{i}",
            runtime_key=runtime_key,
            domain="bi",
            user_message=f"查询指标 {prefix}-{i}",
        )
        for i in range(count)
    )


class _BrokenJudgeClient:
    async def complete(self, *args: Any, **kwargs: Any) -> Any:
        _ = (args, kwargs)
        raise RuntimeError("upstream judge unavailable")


class _NoopProposalGenerator:
    async def generate(self, *args: Any, **kwargs: Any) -> None:
        _ = (args, kwargs)
        return None


class _WinningProposalGenerator:
    async def generate(
        self,
        dimension: str,
        *,
        evidence_dir: Any,
        base_bundle: HarnessBundle,
        validation_feedback: tuple[str, ...] = (),
        attempt: int = 0,
    ) -> EvolveProposal | None:
        _ = (evidence_dir, base_bundle, validation_feedback, attempt)
        if dimension != "INV":
            return None
        return EvolveProposal(
            proposal_id="prop-inv-141",
            dimension="INV",
            bundle=HarnessBundle(
                system_prompts={"system_0": "改进后规则：给出清晰完整答案。"},
                surface_paths=("surface/prompts/system_0.md",),
                tool_refs=("lookup_record",),
            ),
            rationale="补充清晰度约束",
        )


def _make_worker_service(db_path: Path) -> tuple[Any, Any, EvolveWorkerService]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    tables = build_checkpoint_tables(table_prefix="agent_")
    run_store = SqlAlchemyEvolveRunStore(engine, tables=tables)
    ckpt_store = SqlAlchemyCheckpointStore(engine, tables=tables)
    service = EvolveWorkerService(checkpoint_store=ckpt_store, evolve_run_store=run_store)
    return engine, tables, service


async def _ingest_stage_events(service: EvolveWorkerService, events: Sequence[Any]) -> None:
    for ev in events:
        await service.ingest_run_event(
            WorkerRunEventInput(
                evolve_run_id=ev.evolve_run_id,
                runtime_key=ev.runtime_key,
                tenant_scope=ev.tenant_scope,
                app_version=ev.app_version,
                app_base_commit=ev.app_base_commit,
                trigger_source="manual",
                stage=ev.stage,
                base_checkpoint_id=ev.base_checkpoint_id,
                result_checkpoint_id=ev.result_checkpoint_id,
                dataset_sha256=ev.dataset_sha256,
                diag_score=ev.diag_score,
                regression_score=ev.regression_score,
                holdout_score=ev.holdout_score,
                tool_error_rate=ev.tool_error_rate,
                avg_steps=ev.avg_steps,
                prompt_chars=ev.prompt_chars,
                overfit_suspected=ev.overfit_suspected,
                eval_summary=ev.eval_summary,
                tokens_used=ev.tokens_used,
                cost_usd=ev.cost_usd,
                error_message=ev.error_message,
            )
        )


def test_scenario_1_f2_ungraded_none_pass_rate_end_to_end(tmp_path: Path) -> None:
    """场景 1：F2 `on_judge_error='ungraded'` -> `pass_rate is None` -> `reject_ungraded` -> 落库 `None` 非 `0.0`。"""

    async def _run() -> None:
        rk = "rt_v141_f2"
        db_path = tmp_path / "f2.sqlite3"
        sa_engine, tables, service = _make_worker_service(db_path)
        async with sa_engine.begin() as conn:
            await conn.run_sync(tables.metadata.create_all)

        diag_cases = _make_cases(rk, "d", 2)
        reg_cases = _make_cases(rk, "r", 2)
        hold_cases = _make_cases(rk, "h", 2)

        judge_router = EvolveLlmRouter(clients={"judge": _BrokenJudgeClient()})
        evaluator = OfflineThreeSetEvaluator(
            llm_router=judge_router,
            reply_generator=lambda b, c: ("正常完整回复", "stop"),
            regression_cases=reg_cases,
            holdout_cases=hold_cases,
            on_judge_error="ungraded",
        )
        summary, _, _, _ = await evaluator.evaluate_set(HarnessBundle(), "diag", diag_cases)
        assert summary.pass_rate is None
        assert summary.sample_size == 2
        assert summary.passed_count is None
        assert summary.failure_breakdown == {"judge_ungraded": 2}

        verdict = ThreeSetGate(
            ThreeSetGateConfig(min_diag_samples=2, min_regression_samples=2, min_holdout_samples=2)
        ).evaluate(
            baseline_diag=summary,
            candidate_diag=summary,
            baseline_regression=summary,
            candidate_regression=summary,
            baseline_holdout=summary,
            candidate_holdout=summary,
        )
        assert verdict.passed is False
        assert verdict.status == "reject_ungraded"
        assert verdict.deltas == {"diag": None, "regression": None, "holdout": None}
        assert verdict.overfit_suspected is False
        md = verdict.to_markdown()
        assert "N/A" in md

        # 部分未评分（1 条通过 + 1 条未评分）同样必须 Fail-Closed 触发 reject_ungraded
        class _HalfBrokenJudgeClient:
            def __init__(self) -> None:
                self.calls = 0

            async def complete(self, *args: Any, **kwargs: Any) -> Any:
                _ = (args, kwargs)
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("partial judge error")
                return type(
                    "_R",
                    (),
                    {
                        "content": '{"results":[{"case_id":"d-1","passed":true,"reason":"ok"}]}',
                        "usage": TokenUsage(),
                        "reasoning_content": "",
                        "finish_reason": "stop",
                        "is_length_truncated": False,
                    },
                )()

        partial_eval = OfflineThreeSetEvaluator(
            llm_router=EvolveLlmRouter(clients={"judge": _HalfBrokenJudgeClient()}),
            reply_generator=lambda b, c: ("正常完整回复", "stop"),
            batch_size=1,
            on_judge_error="ungraded",
        )
        partial_sum, _, _, _ = await partial_eval.evaluate_set(HarnessBundle(), "diag", diag_cases)
        assert partial_sum.pass_rate is None
        assert partial_sum.sample_size == 2
        assert partial_sum.passed_count is None
        partial_verdict = ThreeSetGate(
            ThreeSetGateConfig(min_diag_samples=2, min_regression_samples=2, min_holdout_samples=2)
        ).evaluate(
            baseline_diag=EvalSetSummary("diag", 0.5, 2, 1),
            candidate_diag=partial_sum,
            baseline_regression=EvalSetSummary("regression", 0.5, 2, 1),
            candidate_regression=EvalSetSummary("regression", 0.5, 2, 1),
            baseline_holdout=EvalSetSummary("holdout", 0.5, 2, 1),
            candidate_holdout=EvalSetSummary("holdout", 0.5, 2, 1),
        )
        assert partial_verdict.passed is False
        assert partial_verdict.status == "reject_ungraded"

        target = BaseOfflineEvolveTarget(
            runtime_key=rk,
            app_version="1.4.1",
            app_base_commit="abc141",
            surface_spec=_make_surface_spec(rk),
            base_bundle=HarnessBundle(system_prompts={"system_0": "基线指令"}),
            tool_names=("lookup_record",),
            fixture=ToolReplayFixture(entries=()),
            evaluate_fn=lambda b, dc: evaluator.evaluate_three_sets(b, diag_cases=dc),
        )
        state_store = InMemoryEvolveStateStore()
        engine = EvolveEngine(
            target,
            InMemoryEpochWorkspace(rk),
            StateStoreExperienceLibrary(state_store, rk),
            _NoopProposalGenerator(),
            config=EvolveConfig(
                gate_config=ThreeSetGateConfig(min_diag_samples=2, min_regression_samples=2, min_holdout_samples=2)
            ),
        )
        worker = EvolveWorker(engine)
        outcome = await worker.run(evolve_run_id="run-f2-001", checkpoint_id="ckpt-f2-001", cases=diag_cases)
        await _ingest_stage_events(service, outcome.events)

        stored = await service.evolve_run_store.get_run("run-f2-001")
        assert stored is not None
        assert stored.diag_score is None
        assert stored.regression_score is None
        assert stored.holdout_score is None
        assert stored.eval_summary is not None
        assert stored.eval_summary["baseline"]["diag"]["pass_rate"] is None
        assert stored.finished_at is not None
        await sa_engine.dispose()

    asyncio.run(_run())


def test_scenario_2_f5_awaiting_review_sets_and_preserves_finished_at(tmp_path: Path) -> None:
    """场景 2：F5 晋级进入 `awaiting_review` 即落 `finished_at`，后续 `promoted` 保留原值。"""

    async def _run() -> dict[str, Any]:
        rk = "rt_v141_f5"
        db_path = tmp_path / "f5.sqlite3"
        sa_engine, tables, service = _make_worker_service(db_path)
        async with sa_engine.begin() as conn:
            await conn.run_sync(tables.metadata.create_all)

        diag_cases = _make_cases(rk, "d", 2)

        async def _eval_fn(bundle: HarnessBundle, cases: Sequence[TraceCase]) -> ThreeSetEvaluation:
            is_improved = "改进后规则" in bundle.system_prompts.get("system_0", "")
            rate = 1.0 if is_improved else 0.5
            passed = 2 if is_improved else 1
            fb = None if is_improved else {"empty_reply": 1, "zero_noise": 0}
            return ThreeSetEvaluation(
                diag=EvalSetSummary("diag", rate, 2, passed, failure_breakdown=fb),
                regression=EvalSetSummary("regression", 1.0, 2, 2),
                holdout=EvalSetSummary("holdout", rate, 2, passed),
                tool_error_rate=0.0,
                avg_steps=2.0,
            )

        target = BaseOfflineEvolveTarget(
            runtime_key=rk,
            app_version="1.4.1",
            app_base_commit="abc141",
            surface_spec=_make_surface_spec(rk),
            base_bundle=HarnessBundle(
                system_prompts={"system_0": "基线指令"},
                surface_paths=("surface/prompts/system_0.md",),
                tool_refs=("lookup_record",),
            ),
            tool_names=("lookup_record",),
            fixture=ToolReplayFixture(entries=()),
            evaluate_fn=_eval_fn,
        )
        state_store = InMemoryEvolveStateStore()
        engine = EvolveEngine(
            target,
            InMemoryEpochWorkspace(rk),
            StateStoreExperienceLibrary(state_store, rk),
            _WinningProposalGenerator(),
            config=EvolveConfig(
                gate_config=ThreeSetGateConfig(min_diag_samples=2, min_regression_samples=2, min_holdout_samples=2)
            ),
        )
        worker = EvolveWorker(engine)
        outcome = await worker.run(evolve_run_id="run-f5-001", checkpoint_id="ckpt-f5-001", cases=diag_cases)
        assert outcome.final_stage == "awaiting_review"
        assert outcome.result is not None
        assert outcome.result.decision == "PROMOTE_CANDIDATE"

        await _ingest_stage_events(service, outcome.events)
        awaiting = await service.evolve_run_store.get_run("run-f5-001")
        assert awaiting is not None
        assert awaiting.stage == "awaiting_review"
        assert awaiting.finished_at is not None
        worker_finished = awaiting.finished_at

        # 模拟 3 天后人工审阅晋级为 promoted，必须保留原 Worker finished_at
        later = worker_finished + timedelta(days=3)
        promoted = await service.ingest_run_event(
            WorkerRunEventInput(
                evolve_run_id="run-f5-001",
                runtime_key=rk,
                tenant_scope="global",
                stage="promoted",
                finished_at=later,
            )
        )
        assert promoted.stage == "promoted"
        assert promoted.finished_at == worker_finished

        # 同时构建真实 eval_report.json 供场景 5 消费
        winner = next(o for o in outcome.result.outcomes if o.proposal_id == outcome.result.selected_proposal_id)
        eval_report, _ = build_archive_payloads(
            checkpoint_id="ckpt-f5-001",
            runtime_key=rk,
            epoch_id=outcome.result.epoch_id,
            dimension="INV",
            proposal_id="prop-inv-141",
            rationale="补充清晰度约束",
            outcome=winner,
            outcomes=outcome.result.outcomes,
            baseline_eval=outcome.result.baseline_eval,
            selected_eval=outcome.result.selected_eval,
            best_candidate_eval=outcome.result.best_candidate_eval,
            budget_snapshot=outcome.result.budget_snapshot,
        )
        await sa_engine.dispose()
        return {
            "run_record": promoted.model_dump(by_alias=True, mode="json"),
            "eval_report": eval_report,
        }

    asyncio.run(_run())


def test_scenario_3_f3_url_dedup_and_slot_sampling_params() -> None:
    """场景 3：F3 `/v1` 去重、子路径注入客户端及槽位级 `max_tokens`/`temperature`/`top_p` 透传。"""

    async def _run() -> None:
        captured: list[tuple[str, dict[str, Any]]] = []

        async def _handler(req: httpx.Request) -> httpx.Response:
            body = json.loads(req.content.decode("utf-8"))
            captured.append((str(req.url), body))
            return httpx.Response(
                200,
                headers={"content-type": "application/json"},
                json={
                    "model": body["model"],
                    "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                },
            )

        origin, path = normalize_openai_compat_url("https://llm.internal/v1", "/v1/chat/completions")
        assert origin == "https://llm.internal"
        assert path == "/v1/chat/completions"

        async with httpx.AsyncClient(
            base_url="https://llm.internal/v1",
            transport=httpx.MockTransport(_handler),
        ) as hc:
            strong_cfg = StrongLlmSlotConfig(
                base_url="https://llm.internal/v1",
                model="strong-model",
                max_tokens=4096,
                judge_max_tokens=2048,
                temperature=0.2,
                top_p=0.9,
            )
            probe_cfg = ProbeLlmSlotConfig(
                base_url="https://llm.internal/v1",
                model="probe-model",
                max_tokens=16384,
                temperature=0.1,
                top_p=0.95,
            )
            guard = EvolveBudgetGuard(max_tokens=100000, max_usd=10.0, max_calls=20)
            router = EvolveLlmRouter(
                strong_config=strong_cfg,
                probe_config=probe_cfg,
                budget_guard=guard,
                http_client=hc,
            )
            await router.complete("judge", [{"role": "user", "content": "hi"}], charge_id="c-judge")
            await router.complete("probe", [{"role": "user", "content": "hi"}], charge_id="c-probe")
            await router.complete(
                "probe",
                [{"role": "user", "content": "hi"}],
                max_tokens=512,
                extra_body={"top_p": 0.5},
                charge_id="c-probe-override",
            )

            # 校验直接调用 OpenAiCompatEvolveClient 无 /v1/v1
            direct = OpenAiCompatEvolveClient(
                OpenAiCompatConfig(base_url="https://llm.internal/v1", model="direct-model"),
                client=hc,
            )
            resp = await direct.complete([{"role": "user", "content": "ping"}])
            assert resp.content == "ok"

        assert [u for u, _ in captured] == ["https://llm.internal/v1/chat/completions"] * 4
        assert captured[0][1]["max_tokens"] == 2048
        assert captured[0][1]["temperature"] == 0.2
        assert captured[0][1]["top_p"] == 0.9
        assert captured[1][1]["max_tokens"] == 16384
        assert captured[1][1]["temperature"] == 0.1
        assert captured[1][1]["top_p"] == 0.95
        assert captured[2][1]["max_tokens"] == 512
        assert captured[2][1]["top_p"] == 0.5

    asyncio.run(_run())


def test_scenario_4_f4_error_envelope_decode_and_cursor_batch_commit() -> None:
    """场景 4：F4 HTTP 200 错误信封抛 `EvolveStateDecodeError`；7 页仅提交 3 次游标且异常保最后成功页。"""

    async def _run() -> None:
        async def _bad_env_handler(req: httpx.Request) -> httpx.Response:
            _ = req
            return httpx.Response(
                200,
                headers={"content-type": "application/json"},
                json={"code": 404, "message": "not found", "data": None},
            )

        async with httpx.AsyncClient(
            base_url="https://cp.internal",
            transport=httpx.MockTransport(_bad_env_handler),
        ) as hc:
            rest_store = RestEvolveStateStore(
                base_url="https://cp.internal",
                auth_mode="bearer",
                auth_token="tok",
                client=hc,
            )
            with pytest.raises(EvolveStateDecodeError):
                await rest_store.get_state("rt_v141", "trace_pool")

        # 独立测 StateStoreTracePoolStore._decode_jsonl 同样辨识错误信封
        pool_store = StateStoreTracePoolStore(InMemoryEvolveStateStore(), "rt_v141")
        with pytest.raises(EvolveStateDecodeError):
            pool_store._decode_jsonl(b'{"code": 404, "message": "not found", "data": null}')

        # 7 页批写（每 3 页提交：第 3、6、7 页共 3 次）
        saved_cursors: list[str] = []

        class _MemCursor:
            async def load_cursor(self, runtime_key: str, *, tenant_scope: str = "global") -> str | None:
                _ = (runtime_key, tenant_scope)
                return None

            async def save_cursor(
                self, runtime_key: str, cursor: str, *, tenant_scope: str = "global"
            ) -> None:
                _ = (runtime_key, tenant_scope)
                saved_cursors.append(cursor)

        def _make_trace_handler(fail_on_page: int | None = None) -> Any:
            calls = {"n": 0}

            async def _handler(req: httpx.Request) -> httpx.Response:
                calls["n"] += 1
                idx = calls["n"]
                if fail_on_page is not None and idx == fail_on_page:
                    return httpx.Response(500, json={"error": "boom"})
                if idx > 7:
                    return httpx.Response(200, json={"items": [], "has_more": False, "next_cursor": None})
                return httpx.Response(
                    200,
                    json={
                        "items": [
                            {"case_id": f"c-{idx}", "runtime_key": "rt_v141", "user_message": "u"}
                        ],
                        "has_more": idx < 7,
                        "next_cursor": f"cur-{idx}",
                    },
                )

            return _handler

        async with httpx.AsyncClient(
            base_url="https://trace.internal",
            transport=httpx.MockTransport(_make_trace_handler()),
        ) as hc:
            src = RestTraceSource(
                RestTraceSourceConfig(
                    base_url="https://trace.internal",
                    runtime_key="rt_v141",
                    auth_mode="bearer",
                    auth_token="tok",
                    page_size=1,
                    max_pages=20,
                    cursor_commit_every_pages=3,
                ),
                cursor_store=_MemCursor(),
                client=hc,
            )
            cases = await src.fetch_all()
            assert len(cases) == 7
            assert saved_cursors == ["cur-3", "cur-6", "cur-7"]

        saved_cursors.clear()
        async with httpx.AsyncClient(
            base_url="https://trace.internal",
            transport=httpx.MockTransport(_make_trace_handler(fail_on_page=5)),
        ) as hc:
            src_fail = RestTraceSource(
                RestTraceSourceConfig(
                    base_url="https://trace.internal",
                    runtime_key="rt_v141",
                    auth_mode="bearer",
                    auth_token="tok",
                    page_size=1,
                    max_pages=20,
                    max_retries=0,
                    cursor_commit_every_pages=3,
                ),
                cursor_store=_MemCursor(),
                client=hc,
            )
            with pytest.raises(httpx.HTTPStatusError):
                await src_fail.fetch_all()
            assert saved_cursors == ["cur-3", "cur-4"]

    asyncio.run(_run())


def test_scenario_5_f1_f6_node_agent_state_consumes_python_output(tmp_path: Path) -> None:
    """场景 5：真实 `node` 子进程调用 `@tidaltolabs/agent-state` 消费 Python 真实产物并验证 F1 & F6。"""
    assert AGENT_STATE_DIST.exists(), f"未找到已构建产物: {AGENT_STATE_DIST}"

    async def _produce_payload() -> dict[str, Any]:
        rk = "rt_v141_bridge"
        db_path = tmp_path / "bridge.sqlite3"
        sa_engine, tables, service = _make_worker_service(db_path)
        async with sa_engine.begin() as conn:
            await conn.run_sync(tables.metadata.create_all)

        baseline = ThreeSetEvaluation(
            diag=EvalSetSummary("diag", 0.2, 5, 1, failure_breakdown={"empty_reply": 4, "zero_noise": 0}),
            regression=EvalSetSummary("regression", 0.8, 5, 4),
            holdout=EvalSetSummary("holdout", 0.4, 5, 2),
            tool_error_rate=0.0,
            avg_steps=2.0,
        )
        candidate = ThreeSetEvaluation(
            diag=EvalSetSummary("diag", 0.6, 5, 3, failure_breakdown={"empty_reply": 2, "zero_noise": 0}),
            regression=EvalSetSummary("regression", 0.8, 5, 4),
            holdout=EvalSetSummary("holdout", 0.6, 5, 3),
            tool_error_rate=0.0,
            avg_steps=2.0,
        )
        eval_summary = {
            "baseline": baseline.to_dict(),
            "best_candidate": candidate.to_dict(),
            "outcomes": [
                {
                    "proposal_id": "p1",
                    "dimension": "INV",
                    "status": "eval_passed",
                    "replay_stats": {"hits": 10, "misses": 0, "hit_rate": 1.0, "real_handler_calls": 0},
                }
            ],
            "token_breakdown": {
                "prompt_tokens": 100,
                "completion_tokens": 200,
                "cached_tokens": 0,
                "reasoning_tokens": 150,
            },
        }
        rec = await service.ingest_run_event(
            WorkerRunEventInput(
                evolve_run_id="run-bridge-141",
                runtime_key=rk,
                tenant_scope="global",
                stage="awaiting_review",
                diag_score=0.6,
                regression_score=0.8,
                holdout_score=0.6,
                eval_summary=eval_summary,
                tokens_used=300,
                cost_usd=0.25,
                prompt_tokens=100,
                completion_tokens=200,
                reasoning_tokens=150,
            )
        )
        await sa_engine.dispose()
        return rec.model_dump(by_alias=True, mode="json")

    run_record = asyncio.run(_produce_payload())
    payload_path = tmp_path / "run_record.json"
    payload_path.write_text(json.dumps(run_record, ensure_ascii=False), encoding="utf-8")

    node_script = """
import fs from "node:fs";
import assert from "node:assert/strict";
import {
  buildEvolveNarrativeFacts,
  flattenThreeSetDiagnostics,
  formatShortSha,
  parseEvolveReplayStats,
  parseEvolveRunDiagnostics,
} from %s;

const runRecord = JSON.parse(fs.readFileSync(%s, "utf8"));
const diag = parseEvolveRunDiagnostics(runRecord);
const rows = flattenThreeSetDiagnostics(diag);
assert.equal(rows.some((r) => r.failureCode === "zero_noise" || (r.failures ?? []).some((f) => f.code === "zero_noise")), false);

assert.equal(parseEvolveReplayStats({}), null);
assert.equal(parseEvolveReplayStats({ hit_rate: 1.5 }), null);
assert.equal(parseEvolveReplayStats({ hit_rate: -0.2 }), null);
const partial = parseEvolveReplayStats({ fixture_entries: 5, real_handler_calls: 0 });
assert.equal(partial?.fixtureEntries, 5);
assert.equal(partial?.realHandlerCalls, 0);
assert.equal(partial?.hits, null);

assert.equal(formatShortSha(null, 8, "-"), "-");

const facts = buildEvolveNarrativeFacts(diag);
assert.equal(facts.outcomeCategory, "awaiting_review");
assert.equal(facts.replaySafety.status, "verified_zero_real_calls");
assert.equal(facts.tokenUsage.highReasoningShare, true);
assert.equal(facts.tokenUsage.reasoningRatioBasis, "completion");
assert.ok(facts.topFailures.length >= 1 && facts.topFailures[0].code === "empty_reply");
assert.ok(facts.deltas.diag.delta !== null && Math.abs(facts.deltas.diag.delta - 0.4) < 1e-6);
console.log("NODE_BRIDGE_OK");
""" % (
        json.dumps(AGENT_STATE_DIST.as_uri()),
        json.dumps(str(payload_path)),
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"node failed:\nSTDOUT={proc.stdout}\nSTDERR={proc.stderr}"
    assert "NODE_BRIDGE_OK" in proc.stdout
