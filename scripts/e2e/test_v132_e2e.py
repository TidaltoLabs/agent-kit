#!/usr/bin/env python3
"""v1.3.2 跨仓全链路零 Mock 闭环 E2E 验证脚本。

覆盖全部 4 项 `v1.3.2` 修复与增强特性（真实 FastAPI ASGITransport + 真实 SQLAlchemy
aiosqlite + 真实 EvolveWorker / EvolveEngine / RestStageReporter(HMAC) / RestTraceSource /
OpenAiCompatEvolveClient + httpx.MockTransport 模拟外部上游 + 真实 AgentRuntimeApp
离线录播回放）：
1. P0-1：`strip_think_blocks(..., drop_unclosed=False)` 与 `extract_json_object` 四段解析
   （顶层合法 JSON 含未闭合 `<think>`、围栏 JSON 含未闭合 `<think>`、前置闭合 `<think>`
   含草稿 JSON + 后置合法 JSON 含 `<think>` 字面量、真实未闭合尾部 `<think>{"leak":1}`
   绝不误提、顶层与围栏 JSON 数组抛 `ValueError`）；
2. P1-1：`OpenAiCompatEvolveClient` 覆盖 SSE 推理耗尽（`content=""` + `reasoning_content`
   兼容 `str` 与 `list` 片段 + `finish_reason="length"` 与 `is_length_truncated=True`）、
   `finish_reason="stop"` 不被后续空 `choices` 覆写、`service_tier` 请求体透传与缺省不发送、
   非流式 `application/json` 容错与 `max_response_bytes` 超限拒绝；
3. P1-2：`TraceToReplayFixtureBuilder` + `ToolRecordReplayInterceptor`（含真实命中与含
   `pass_rate` 敏感词的未命中工具）+ `EvolveEngine` 自动回填 `replay_stats` + 宿主机注入
   含敏感键 `raw_args`/`raw_result` 的 `replay_stats` 验证白名单剔除与浅冻结保护 →
   真实 `RestStageReporter(hmac)` → 真实 FastAPI `create_evolve_worker_router` +
   `SqlAlchemyEvolveRunStore(aiosqlite)` → `create_evolve_admin_router` `GET /evolve/runs`
   回读验证；同时校验归档包 `eval_report.json`、`EVIDENCE.md` 与 `CheckpointArchiver.verify()`，
   以及缺省无 `replay_stats` 时 `summarize_proposal_outcome` 不含 `"replay_stats"` 键；
4. P1-3：`TraceToReplayFixtureBuilder` 穷举切分 `[REDACTED]` 哨兵位置保证永不半截且
   `len(out) <= max_output_chars`（含 `<= 14` 与 `> 14` 边界及 `[DEPTH_LIMITED]`/`[CIRCULAR]`）；
   验证 `NETWORK_PRIVACY_TRACE_KEYS` 并入 `RestTraceSource` 成功拦截 `x-forwarded-for`/
   `clientIp` 等键且未改动既有 `DEFAULT_SENSITIVE_TRACE_KEYS` / `SQL_BI_FORBIDDEN_TRACE_KEYS`。
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import math
import shutil
import tarfile
import tempfile
import time
from collections.abc import Mapping, Sequence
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
    NETWORK_PRIVACY_TRACE_KEYS,
    SQL_BI_FORBIDDEN_TRACE_KEYS,
    CheckpointArchiver,
    EpochGitWorkspace,
    EvolveConfig,
    EvolveEngine,
    EvolveProposal,
    EvolveWorker,
    ExperienceLibrary,
    OpenAiCompatConfig,
    OpenAiCompatEvolveClient,
    ProbeResult,
    ProposalDimension,
    ProposalOutcome,
    RestStageReporter,
    RestTraceSource,
    RestTraceSourceConfig,
    ThreeSetEvaluation,
    ToolContractSummary,
    TraceCase,
    TraceToReplayFixtureBuilder,
    extract_json_object,
    strip_think_blocks,
    summarize_proposal_outcome,
)
from tidaltolabs.agent_llm import TokenUsage, ToolCall
from tidaltolabs.agent_runtime_fastapi import create_evolve_admin_router, create_evolve_worker_router
from tidaltolabs.agent_runtime_sqlalchemy import (
    SqlAlchemyCheckpointStore,
    SqlAlchemyEvolveRunStore,
    build_checkpoint_tables,
)

# 仅限本机内存 ASGITransport 回环验证使用的非真实凭据常量
_ADMIN_TOKEN = "v132-e2e-admin-token"
_HMAC_KEY_ID = "v132-worker-key"
_HMAC_SECRET = "v132-e2e-hmac-secret"
_CP_BASE_URL = "https://control-plane.internal"
_LLM_BASE_URL = "https://llm.internal"
_TRACE_BASE_URL = "https://trace.internal"
_RUNTIME_KEY = "rt_v132_e2e"
_TENANT_SCOPE = "tenant_v132"
_REDACTED_MARKER = "[REDACTED]"
_TRUNCATED_SUFFIX = "...[TRUNCATED]"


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
        return {"user_id": "admin-v132", "username": "e2e-admin"}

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


async def _build_control_plane_app(db_path: Path) -> tuple[FastAPI, AsyncEngine]:
    """创建挂载真实 SQLite 存储与双角色鉴权的独立 FastAPI 控制面应用。"""
    engine = _make_sqlite_engine(db_path)
    tables = build_checkpoint_tables(table_prefix="agent_")
    async with engine.begin() as conn:
        await conn.run_sync(tables.metadata.create_all)

    ckpt_store = SqlAlchemyCheckpointStore(engine, tables=tables)
    run_store = SqlAlchemyEvolveRunStore(engine, tables=tables)
    app = FastAPI(title="v1.3.2 E2E Control Plane")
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


def _make_bundle(prompt: str) -> HarnessBundle:
    """构造最小演进评估 Bundle。"""
    return HarnessBundle(
        system_prompts={"system_0": prompt},
        surface_paths=("surface/prompt.md",),
        tool_refs=("read_metric",),
    )


def _assert_raises_value_error(fn: Any, desc: str) -> None:
    """断言目标调用抛出 `ValueError`。"""
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"预期抛出 ValueError：{desc}")


def _scenario_p0_1_think_and_json_extraction() -> dict[str, Any]:
    """场景 P0-1：`<think>` 剥离开关与四段 `extract_json_object` 防误删/防泄漏验证。"""
    # 1. strip_think_blocks drop_unclosed=False vs 默认 True
    mixed_text = "<think>前置闭合草稿</think>\n保留正文\n<think>尾部未闭合片段"
    assert strip_think_blocks(mixed_text, drop_unclosed=False) == "保留正文\n<think>尾部未闭合片段"
    assert strip_think_blocks(mixed_text) == "保留正文"
    assert strip_think_blocks("<think>a<think>b</think>c</think>正文") == "正文"

    # 2. 顶层合法 JSON 字符串字面量含未闭合 <think>
    top_level_unclosed = '{"rule": "严禁输出 <think> 标签", "ok": true}'
    assert extract_json_object(top_level_unclosed) == {"rule": "严禁输出 <think> 标签", "ok": True}

    # 3. 围栏 JSON 含未闭合 <think>
    fenced_unclosed = '模型说明\n```json\n{"rule": "禁止 <think> 未闭合块", "id": 2}\n```'
    assert extract_json_object(fenced_unclosed) == {"rule": "禁止 <think> 未闭合块", "id": 2}

    # 4. 前置闭合 <think> 含草稿 JSON + 后置合法 JSON 含 <think> 字面量
    draft_then_real_plain = (
        '<think>草稿推理\n```json\n{"draft": true}\n```\n</think>\n'
        '{"rule": "严禁 <think> 泄漏", "final": 1}'
    )
    assert extract_json_object(draft_then_real_plain) == {"rule": "严禁 <think> 泄漏", "final": 1}

    draft_then_real_fenced = (
        '<think>先写草稿 {"draft": "bad"}</think>\n'
        '最终输出如下：\n```json\n{"rule": "保留 <think> 字面量", "final": 2}\n```'
    )
    assert extract_json_object(draft_then_real_fenced) == {"rule": "保留 <think> 字面量", "final": 2}

    # 5. 真实未闭合尾部 <think>{"leak":1} 绝不误提
    _assert_raises_value_error(
        lambda: extract_json_object('<think>{"leak":1}'),
        "纯未闭合 <think> 内 JSON 不得泄漏",
    )
    _assert_raises_value_error(
        lambda: extract_json_object('前导说明文字\n<think>思考中 {"leak":1}'),
        "前导文本加未闭合 <think> 内 JSON 不得泄漏",
    )
    # 合法 JSON 后接真实未闭合尾部 <think>{"leak":2} 仅提取前者
    assert extract_json_object('{"safe": true}\n<think>{"leak": 2}') == {"safe": True}

    # 6. 顶层与围栏 JSON 数组均必须抛 ValueError
    _assert_raises_value_error(
        lambda: extract_json_object("[1, 2, 3]"),
        "顶层 JSON 数组应拒收",
    )
    _assert_raises_value_error(
        lambda: extract_json_object('```json\n[{"k": "v"}]\n```'),
        "围栏内 JSON 数组应拒收",
    )

    return {
        "status": "ok",
        "drop_unclosed_false_verified": True,
        "top_level_literal_think_preserved": True,
        "fenced_literal_think_preserved": True,
        "closed_draft_blocked_final_extracted": True,
        "unclosed_tail_leak_blocked": True,
        "json_array_rejected": True,
    }


async def _scenario_p1_1_openai_compat_client() -> dict[str, Any]:
    """场景 P1-1：`OpenAiCompatEvolveClient` SSE 推理聚合、截断标识、`service_tier` 与 JSON 容错。"""
    captured_payloads: list[dict[str, Any]] = []

    # 1. SSE 推理耗尽：content="" + reasoning_content（str 与 list 片段混合）+ finish_reason="length"
    def _sse_reasoning_exhausted(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        captured_payloads.append(body)
        sse = (
            f'data: {json.dumps({"model": "r1-evolve", "choices": [{"delta": {"content": "", "reasoning_content": "第一段思考；"}}]}, ensure_ascii=False)}\n\n'
            f'data: {json.dumps({"choices": [{"delta": {"reasoning_content": ["第二段", {"type": "text", "text": "思考完"}]}}]}, ensure_ascii=False)}\n\n'
            'data: {"choices":[{"delta":{"content":""},"finish_reason":"length"}]}\n\n'
            'data: {"choices":[],"usage":{"prompt_tokens":80,"completion_tokens":200,"total_tokens":280,'
            '"completion_tokens_details":{"reasoning_tokens":200}}}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, content=sse.encode("utf-8"))

    # 配置带前后空白的 service_tier，验证 strip 后透传
    cfg_with_tier = OpenAiCompatConfig(
        base_url=_LLM_BASE_URL,
        model="r1-evolve",
        api_key="test-key-masked",
        service_tier="  priority  ",
    )
    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_sse_reasoning_exhausted),
    ) as client:
        resp_len = await OpenAiCompatEvolveClient(cfg_with_tier, client=client).complete(
            [{"role": "user", "content": "触发推理耗尽"}]
        )
    assert captured_payloads[-1]["service_tier"] == "priority"
    assert resp_len.content == ""
    assert resp_len.reasoning_content == "第一段思考；第二段思考完"
    assert resp_len.finish_reason == "length"
    assert resp_len.is_length_truncated is True
    assert resp_len.usage.reasoning_tokens == 200

    # 2. finish_reason="stop" 不被后续空 choices / finish_reason=None 覆写，且缺省不发 service_tier
    def _sse_stop_then_empty(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        captured_payloads.append(body)
        sse = (
            'data: {"model":"r1-evolve","choices":[{"delta":{"content":"ok"}}]}\n\n'
            'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
            'data: {"choices":[{"delta":{},"finish_reason":null}]}\n\n'
            'data: {"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, content=sse.encode("utf-8"))

    cfg_default = OpenAiCompatConfig(
        base_url=_LLM_BASE_URL,
        model="r1-evolve",
        api_key="test-key-masked",
    )
    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_sse_stop_then_empty),
    ) as client:
        resp_stop = await OpenAiCompatEvolveClient(cfg_default, client=client).complete(
            [{"role": "user", "content": "正常结束"}]
        )
    assert "service_tier" not in captured_payloads[-1]
    assert resp_stop.content == "ok"
    assert resp_stop.finish_reason == "stop"
    assert resp_stop.is_length_truncated is False

    # 3. 空白 service_tier 校验失败
    _assert_raises_value_error(
        lambda: OpenAiCompatConfig(base_url=_LLM_BASE_URL, model="r1-evolve", service_tier="   "),
        "空白 service_tier 应被拒绝",
    )

    # 4. 非流式 application/json 容错（含 charset 参数）
    def _non_stream_json(_req: httpx.Request) -> httpx.Response:
        payload = {
            "model": "r1-nonstream",
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {
                        "content": [{"type": "text", "text": '{"ok": true}'}],
                        "reasoning_content": "非流式推理文本",
                    },
                }
            ],
            "usage": {
                "prompt_tokens": 22,
                "completion_tokens": 11,
                "total_tokens": 33,
                "completion_tokens_details": {"reasoning_tokens": 7},
            },
        }
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json; charset=utf-8"},
            content=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )

    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_non_stream_json),
    ) as client:
        resp_json = await OpenAiCompatEvolveClient(cfg_default, client=client).complete(
            [{"role": "user", "content": "非流式 JSON 容错"}]
        )
    assert resp_json.model == "r1-nonstream"
    assert resp_json.content == '{"ok": true}'
    assert resp_json.reasoning_content == "非流式推理文本"
    assert resp_json.finish_reason == "stop"
    assert resp_json.is_length_truncated is False
    assert resp_json.usage.total_tokens == 33
    assert resp_json.usage.reasoning_tokens == 7

    # 5. 非流式 application/json 超过 max_response_bytes 必须拒绝
    cfg_small_limit = OpenAiCompatConfig(
        base_url=_LLM_BASE_URL,
        model="r1-evolve",
        api_key="test-key-masked",
        max_response_bytes=64,
    )

    def _oversized_json(_req: httpx.Request) -> httpx.Response:
        big = json.dumps({"choices": [{"message": {"content": "A" * 200}}]})
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            content=big.encode("utf-8"),
        )

    async with httpx.AsyncClient(
        base_url=_LLM_BASE_URL,
        transport=httpx.MockTransport(_oversized_json),
    ) as client:
        try:
            await OpenAiCompatEvolveClient(cfg_small_limit, client=client).complete(
                [{"role": "user", "content": "超限 JSON"}]
            )
            raise AssertionError("超过 max_response_bytes 的 JSON 响应应抛 ValueError")
        except ValueError as exc:
            assert "max_response_bytes" in str(exc)

    return {
        "status": "ok",
        "sse_reasoning_exhausted_length_truncated": True,
        "sse_stop_preserved_over_empty_choices": True,
        "service_tier_forwarded_and_omitted": True,
        "non_stream_json_parsed": True,
        "max_response_bytes_rejected": True,
    }


async def _scenario_p1_2_replay_stats_full_chain(work_dir: Path) -> dict[str, Any]:
    """场景 P1-2：录播统计自动回填 + 白名单清洗 → HMAC 控制面落库回读 → 归档核验。"""
    # 1. 使用 TraceToReplayFixtureBuilder 生成含 2 条 read_metric(id=m1) 的确定性离线录播夹具
    # 注：ToolReplayFixture 内部维护 FIFO _consumed 集合，EvolveEngine 当前让 INV/DOM 共享同一实例，
    # 故提供两条轨迹确保两个维度各自独立命中 1 次并验证未命中 pass_rate_probe 统计回填。
    builder = TraceToReplayFixtureBuilder(
        allowed_tools=("read_metric",),
        ignore_arg_keys=("trace_id",),
        redact_output_keys=("api_key",),
        max_output_chars=128,
    )
    single_entry = {
        "tool_name": "read_metric",
        "args": {"id": "m1", "trace_id": "prod-trace-1"},
        "observation": json.dumps({"metric": 99, "apiKey": "sk-must-redact"}),
    }
    built = builder.build_from_trajectories([[single_entry], [single_entry]])
    assert built.recorded_calls == 2
    assert len(built.fixture.entries) == 2

    # 2. 缺省无 replay_stats 时 summarize_proposal_outcome 绝不含 "replay_stats" 键
    no_stats_outcome = ProposalOutcome(
        proposal_id="no-replay-1",
        dimension="INV",
        status="rejected_gate",
        probe=ProbeResult(proposal_id="no-replay-1", passed_cases=1, total_cases=1),
    )
    assert "replay_stats" not in summarize_proposal_outcome(no_stats_outcome)

    only_secret_outcome = ProposalOutcome(
        proposal_id="only-secret-1",
        dimension="INV",
        status="rejected_gate",
        probe=ProbeResult(
            proposal_id="only-secret-1",
            passed_cases=1,
            total_cases=1,
            replay_stats={"raw_args": {"secret": 1}, "raw_result": "MUST_DROP"},
        ),
    )
    assert "replay_stats" not in summarize_proposal_outcome(only_secret_outcome)

    # 3. 构造双提案真实演进：INV 走引擎自动回填 stats_dict()；DOM 走宿主机注入含敏感键 replay_stats
    inv_prompt = "INV 提案：离线回放自动统计 read_metric"
    dom_prompt = "DOM 提案：宿主机注入白名单清洗 read_metric"
    real_handler_calls: list[str] = []

    class _ReplayE2ETarget:
        """真实挂载 `AgentRuntimeApp` 与 `ToolRecordReplayInterceptor` 的演进宿主。"""

        def __init__(self) -> None:
            self.runtime_key = _RUNTIME_KEY
            self.app_version = "1.3.2"
            self.app_base_commit = "v132e2ebase001"
            self.tool_registry = ToolRegistry()

            async def _read_metric_spec(args: dict[str, Any], ctx: AgentContext) -> ToolResult:
                _ = (args, ctx)
                real_handler_calls.append("spec-read_metric")
                return ToolResult(ok=True, text="LIVE")

            self.tool_registry.register(
                ToolSpec(
                    name="read_metric",
                    description="读取只读业务指标",
                    parameters_schema={"type": "object", "properties": {"id": {"type": "string"}}},
                    handler=_read_metric_spec,
                    risk_level=ToolRiskLevel.READ,
                )
            )
            self.mode_spec = ModeSpec(name="default", system_prompt="基线：read_metric")
            self.surface_spec = SurfaceSpec(
                runtime_key=self.runtime_key,
                always_on_keys=("system_0",),
                read_allowlist=("surface/**",),
                editable_surface=("surface/**",),
                max_risk_ceiling=ToolRiskLevel.READ,
                leak_globs=("secrets/**",),
            )
            self.base_bundle = _make_bundle("基线：read_metric")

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
            replay_interceptor: ToolRecordReplayInterceptor | None = None,
        ) -> ProbeResult:
            _ = (bundle, cases, shadow_interceptor)
            assert replay_interceptor is not None, "EvolveEngine 必须向 run_probe 透传 replay_interceptor"

            @local_tool(
                name="read_metric",
                description="读取指标",
                parameters_schema={"type": "object", "properties": {"id": {"type": "string"}}},
                risk_level=ToolRiskLevel.READ,
            )
            async def _read_metric_live(args: dict[str, Any], ctx: Any) -> ToolResult:
                _ = ctx
                real_handler_calls.append(f"read_metric:{args.get('id')}")
                return ToolResult(ok=True, text="LIVE_READ")

            @local_tool(
                name="pass_rate_probe",
                description="含判别词的工具名用于验证清洗",
                parameters_schema={"type": "object"},
                risk_level=ToolRiskLevel.READ,
            )
            async def _pass_rate_live(args: dict[str, Any], ctx: Any) -> ToolResult:
                _ = (args, ctx)
                real_handler_calls.append("pass_rate_probe")
                return ToolResult(ok=True, text="LIVE_PASS_RATE")

            router = ScriptedLlmRouter(
                chat_replies=[
                    ScriptedReply(
                        tool_calls=(
                            ToolCall(
                                id="hit-1",
                                name="read_metric",
                                arguments={"id": "m1", "trace_id": "eval-trace-9"},
                            ),
                            ToolCall(
                                id="miss-1",
                                name="pass_rate_probe",
                                arguments={"q": "leak-me"},
                            ),
                        ),
                        usage=TokenUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15),
                    ),
                    ScriptedReply(
                        content="offline probe done",
                        usage=TokenUsage(prompt_tokens=5, completion_tokens=3, total_tokens=8),
                    ),
                ]
            )
            runtime_app = AgentRuntimeApp(llm=router)
            runtime_app.register_mode(ModeSpec(name="default", system_prompt="probe", risk_policy=StandardRiskPolicy()))
            runtime_app.register_tool(_read_metric_live)
            runtime_app.register_tool(_pass_rate_live)
            runtime_app.register_hook(replay_interceptor)

            frames = await collect_turn_frames(runtime_app.run_turn(TurnInput(message="probe", mode="default")))
            assert frames[-1].event == "done"

            if proposal_id == "inv-auto-1":
                # 故意不传 replay_stats，交由 EvolveEngine 自动调用 attach_replay_stats_if_missing 回填
                return ProbeResult(
                    proposal_id=proposal_id,
                    passed_cases=1,
                    total_cases=1,
                    usage=TokenUsage(prompt_tokens=15, completion_tokens=8, total_tokens=23),
                )

            # 宿主机注入含敏感键 raw_args/raw_result、bool 冒充 int 及 nan 的 replay_stats，验证白名单与浅冻结
            host_raw: dict[str, Any] = {
                **replay_interceptor.stats_dict(),
                "fixture_entries": len(built.fixture.entries),
                "real_handler_calls": len(real_handler_calls),
                "hit_rate": 0.5,
                "offline_only": True,
                "on_miss": "fail_closed",
                "fixture_sha256": built.sha256,
                "raw_args": {"token": "SUPER_SECRET_ARG"},
                "raw_result": "SUPER_SECRET_RESULT",
                "recorded_calls": True,
                "skipped_calls": -3,
            }
            probe = ProbeResult(
                proposal_id=proposal_id,
                passed_cases=1,
                total_cases=1,
                usage=TokenUsage(prompt_tokens=15, completion_tokens=8, total_tokens=23),
                replay_stats=host_raw,
            )
            # 验证 ProbeResult.replay_stats 浅冻结：修改原 dict 或直接赋值均不生效/抛 TypeError
            host_raw["hits"] = 999
            assert probe.replay_stats is not None
            assert probe.replay_stats["hits"] == 1
            try:
                probe.replay_stats["hits"] = 888  # type: ignore[index]
                raise AssertionError("ProbeResult.replay_stats 应为只读映射")
            except TypeError:
                pass
            return probe

        async def evaluate_three_sets(
            self,
            bundle: HarnessBundle,
            *,
            diag_cases: Sequence[TraceCase],
        ) -> ThreeSetEvaluation:
            _ = diag_cases
            prompt = bundle.system_prompts.get("system_0", "")
            if prompt == dom_prompt:
                return ThreeSetEvaluation(
                    diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=4, passed_count=4),
                    regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=10, passed_count=10),
                    holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
                    usage=TokenUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30),
                )
            if prompt == inv_prompt:
                return ThreeSetEvaluation(
                    diag=EvalSetSummary(name="diag", pass_rate=0.75, sample_size=4, passed_count=3),
                    regression=EvalSetSummary(name="regression", pass_rate=0.9, sample_size=10, passed_count=9),
                    holdout=EvalSetSummary(name="holdout", pass_rate=0.7, sample_size=10, passed_count=7),
                    usage=TokenUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30),
                )
            return ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=0.5, sample_size=4, passed_count=2),
                regression=EvalSetSummary(name="regression", pass_rate=0.8, sample_size=10, passed_count=8),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.7, sample_size=10, passed_count=7),
                usage=TokenUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30),
            )

    class _TwoPropGen:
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
                    proposal_id="inv-auto-1",
                    dimension="INV",
                    bundle=_make_bundle(inv_prompt),
                    rationale="自动回填录播统计验证",
                )
            return EvolveProposal(
                proposal_id="dom-host-1",
                dimension="DOM",
                bundle=_make_bundle(dom_prompt),
                rationale="宿主注入录播统计白名单验证",
            )

    db_path = work_dir / "v132_control_plane.sqlite3"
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
            target = _ReplayE2ETarget()
            ws = EpochGitWorkspace(work_dir / "p12_ws", _RUNTIME_KEY)
            lib = ExperienceLibrary(work_dir / "p12_ws", _RUNTIME_KEY)
            engine = EvolveEngine(
                target,
                ws,
                lib,
                _TwoPropGen(),
                config=EvolveConfig(
                    gate_config=ThreeSetGateConfig(min_holdout_samples=10),
                    replay_fixture=built.fixture,
                    replay_on_miss="fail_closed",
                    replay_ignore_keys=("trace_id",),
                ),
            )
            run_out = await EvolveWorker(
                engine,
                reporter=reporter,
                tenant_scope=_TENANT_SCOPE,
            ).run(
                evolve_run_id="run-v132-replay",
                checkpoint_id="ckpt-v132-replay",
                cases=[TraceCase(case_id="case-r1", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)],
            )

            assert real_handler_calls == [], f"离线录播期间真实 handler 不得被调用：{real_handler_calls}"
            assert run_out.final_stage == "awaiting_review"
            assert run_out.result is not None and run_out.result.archive_result is not None

            # 4. 管理端 GET /evolve/runs 回读验证 replay_stats 完整落库且无敏感键
            r_runs = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_runs.status_code == 200, r_runs.text
            row = next(item for item in r_runs.json() if item["evolveRunId"] == "run-v132-replay")
            eval_summary = row["evalSummary"]
            raw_summary_dump = json.dumps(eval_summary, ensure_ascii=False)
            assert "raw_args" not in raw_summary_dump
            assert "raw_result" not in raw_summary_dump
            assert "SUPER_SECRET_ARG" not in raw_summary_dump
            assert "SUPER_SECRET_RESULT" not in raw_summary_dump
            assert "sk-must-redact" not in raw_summary_dump

            outcomes_by_id = {o["proposal_id"]: o for o in eval_summary["outcomes"]}
            inv_stats = outcomes_by_id["inv-auto-1"]["replay_stats"]
            assert inv_stats["hits"] == 1
            assert inv_stats["misses"] == 1
            assert inv_stats["fixture_entries"] == 2
            assert inv_stats["missed_tools"] == ["[verdict_term]_probe"]
            assert "pass_rate" not in json.dumps(inv_stats).lower()

            dom_stats = outcomes_by_id["dom-host-1"]["replay_stats"]
            assert dom_stats["hits"] == 1
            assert dom_stats["misses"] == 1
            assert dom_stats["fixture_entries"] == 2
            assert dom_stats["real_handler_calls"] == 0
            assert dom_stats["hit_rate"] == 0.5 and math.isfinite(dom_stats["hit_rate"])
            assert dom_stats["offline_only"] is True
            assert dom_stats["on_miss"] == "fail_closed"
            assert dom_stats["fixture_sha256"] == built.sha256
            assert dom_stats["missed_tools"] == ["[verdict_term]_probe"]
            assert "recorded_calls" not in dom_stats  # bool 冒充 int 必须被剔除
            assert "skipped_calls" not in dom_stats  # 负整数必须被剔除
            assert "raw_args" not in dom_stats
            assert "raw_result" not in dom_stats

            # 5. 解压归档包校验 eval_report.json、EVIDENCE.md 与 CheckpointArchiver.verify()
            archive_path = run_out.result.archive_result.archive_path
            verify_res = CheckpointArchiver().verify(archive_path)
            assert verify_res.sha256 == run_out.result.archive_result.sha256

            with tarfile.open(archive_path, "r:gz") as tf:
                report_member = tf.extractfile("eval_report.json")
                evidence_member = tf.extractfile("EVIDENCE.md")
                assert report_member is not None and evidence_member is not None
                eval_report = json.loads(report_member.read().decode("utf-8"))
                evidence_md = evidence_member.read().decode("utf-8")

            report_dump = json.dumps(eval_report, ensure_ascii=False)
            assert eval_report["replay_stats"] == dom_stats
            assert "raw_args" not in report_dump
            assert "raw_result" not in report_dump
            assert "SUPER_SECRET" not in report_dump
            assert "## 离线录播回放统计" in evidence_md
            assert "inv-auto-1" in evidence_md
            assert "dom-host-1" in evidence_md
            assert "[verdict_term]_probe" in evidence_md
            assert "pass_rate" not in evidence_md.lower()
            assert "SUPER_SECRET" not in evidence_md

            return {
                "status": "ok",
                "real_handler_calls": len(real_handler_calls),
                "inv_auto_replay_stats": inv_stats,
                "dom_host_replay_stats": dom_stats,
                "missing_replay_stats_omitted": True,
                "archive_verified": True,
                "evidence_section_present": True,
                "sensitive_keys_dropped": True,
            }
    finally:
        await db_engine.dispose()


def _assert_no_partial_marker(text: str, marker: str, max_output_chars: int) -> None:
    """断言截断文本满足长度硬上限且绝不残留 `marker` 的半截前缀。"""
    assert len(text) <= max_output_chars, f"长度越界：{len(text)} > {max_output_chars} ({text!r})"
    body = text[: -len(_TRUNCATED_SUFFIX)] if text.endswith(_TRUNCATED_SUFFIX) else text
    for prefix_len in range(1, len(marker)):
        prefix = marker[:prefix_len]
        assert not body.endswith(prefix), f"发现半截哨兵 {prefix!r}：max={max_output_chars}, text={text!r}"
    # 对不含额外 '[' 的探针，左方括号数量应严格等于完整哨兵出现次数
    if marker.startswith("[") and "[" not in marker[1:]:
        assert body.count("[") == body.count(marker), f"哨兵残缺：{text!r}"


def _scenario_p1_3_truncation_rollback_and_network_privacy_keys() -> dict[str, Any]:
    """场景 P1-3：穷举截断 `[REDACTED]` 哨兵位置 + `NETWORK_PRIVACY_TRACE_KEYS` 拦截校验。"""
    # 1. 穷举 max_output_chars 覆盖 [REDACTED] 的每一个字符偏移（含 <= 14 与 > 14 两类边界）
    # 使用短键名 "a" 使 [REDACTED] 位于索引 6..16，确保裸截断(<=14)与带后缀截断(>14)均遍历内部偏移
    base_payload = {"a": "secret-val", "pad": "Z" * 30}
    full_builder = TraceToReplayFixtureBuilder(
        allowed_tools=("read_metric",),
        redact_output_keys=("a",),
        max_output_chars=512,
    )
    full_text = full_builder.build_from_trajectories(
        [[{"tool_name": "read_metric", "args": {"k": 1}, "observation": json.dumps(base_payload)}]]
    ).fixture.entries[0].result_text
    assert _REDACTED_MARKER in full_text
    marker_start = full_text.index(_REDACTED_MARKER)
    marker_end = marker_start + len(_REDACTED_MARKER)

    tested_limits: list[int] = []
    # 覆盖裸截断（max_output_chars <= 14）与带 ...[TRUNCATED] 截断（cut 落在 [REDACTED] 内部）
    raw_window = range(1, len(full_text) + 1)
    for limit in raw_window:
        b = TraceToReplayFixtureBuilder(
            allowed_tools=("read_metric",),
            redact_output_keys=("a",),
            max_output_chars=limit,
        )
        out = b.build_from_trajectories(
            [[{"tool_name": "read_metric", "args": {"k": 1}, "observation": json.dumps(base_payload)}]]
        ).fixture.entries[0].result_text
        _assert_no_partial_marker(out, _REDACTED_MARKER, limit)
        if limit <= len(_TRUNCATED_SUFFIX) and marker_start < limit < marker_end:
            tested_limits.append(limit)
        elif limit > len(_TRUNCATED_SUFFIX) and marker_start < (limit - len(_TRUNCATED_SUFFIX)) < marker_end:
            tested_limits.append(limit)

    assert len(tested_limits) >= 2 * (len(_REDACTED_MARKER) - 1) - 1, f"未完整覆盖哨兵偏移：{tested_limits}"

    # 2. 补充验证 [DEPTH_LIMITED] 与 [CIRCULAR] 哨兵在边界长度下不被截成半截
    deep_json = '{"d":' * 60 + "1" + "}" * 60
    deep_full = full_builder.build_from_trajectories(
        [[{"tool_name": "read_metric", "args": {"k": 2}, "observation": deep_json}]]
    ).fixture.entries[0].result_text
    assert "[DEPTH_LIMITED]" in deep_full
    deep_start = deep_full.index("[DEPTH_LIMITED]")
    for offset in range(1, len("[DEPTH_LIMITED]")):
        limit = deep_start + offset + len(_TRUNCATED_SUFFIX)
        out = TraceToReplayFixtureBuilder(
            allowed_tools=("read_metric",),
            redact_output_keys=("api_key",),
            max_output_chars=limit,
        ).build_from_trajectories(
            [[{"tool_name": "read_metric", "args": {"k": 2}, "observation": deep_json}]]
        ).fixture.entries[0].result_text
        _assert_no_partial_marker(out, "[DEPTH_LIMITED]", limit)

    circular: dict[str, Any] = {"tag": "cyc"}
    circular["self"] = circular
    cyc_full = full_builder.build_from_trajectories(
        [[{"tool_name": "read_metric", "args": {"k": 3}, "observation": circular}]]
    ).fixture.entries[0].result_text
    assert "[CIRCULAR]" in cyc_full
    cyc_start = cyc_full.index("[CIRCULAR]")
    for offset in range(1, len("[CIRCULAR]")):
        limit = cyc_start + offset + len(_TRUNCATED_SUFFIX)
        out = TraceToReplayFixtureBuilder(
            allowed_tools=("read_metric",),
            redact_output_keys=("api_key",),
            max_output_chars=limit,
        ).build_from_trajectories(
            [[{"tool_name": "read_metric", "args": {"k": 3}, "observation": circular}]]
        ).fixture.entries[0].result_text
        _assert_no_partial_marker(out, "[CIRCULAR]", limit)

    # 3. NETWORK_PRIVACY_TRACE_KEYS 导出、不改既有常量，并接入 RestTraceSource 拦截
    expected_net_keys = ("ip", "client_ip", "remote_addr", "x_forwarded_for", "user_agent")
    assert NETWORK_PRIVACY_TRACE_KEYS == expected_net_keys
    for key in expected_net_keys:
        assert key not in DEFAULT_SENSITIVE_TRACE_KEYS
        assert key not in SQL_BI_FORBIDDEN_TRACE_KEYS

    async def _run_trace_filter() -> tuple[int, int]:
        def _handler(_req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"case_id": "ok-1", "runtime_key": _RUNTIME_KEY, "user_message": "正常查询"},
                        {"case_id": "bad-xff", "runtime_key": _RUNTIME_KEY, "x-forwarded-for": "203.0.113.10"},
                        {"case_id": "bad-cip", "runtime_key": _RUNTIME_KEY, "clientIp": "198.51.100.7"},
                        {"case_id": "bad-raddr", "runtime_key": _RUNTIME_KEY, "remote_addr": "192.0.2.1"},
                        {"case_id": "bad-ua", "runtime_key": _RUNTIME_KEY, "userAgent": "curl/8.0"},
                    ],
                    "has_more": False,
                },
            )

        cfg = RestTraceSourceConfig(
            base_url=_TRACE_BASE_URL,
            runtime_key=_RUNTIME_KEY,
            auth_token="trace-tok",
            forbidden_keys=(*SQL_BI_FORBIDDEN_TRACE_KEYS, *NETWORK_PRIVACY_TRACE_KEYS),
            drop_leaked_cases=True,
        )
        async with httpx.AsyncClient(
            base_url=_TRACE_BASE_URL,
            transport=httpx.MockTransport(_handler),
        ) as http_client:
            page = await RestTraceSource(cfg, client=http_client).fetch_page()
            return len(page.cases), page.dropped_leaked_count

    accepted, dropped = asyncio.run(_run_trace_filter())
    assert accepted == 1
    assert dropped == 4

    return {
        "status": "ok",
        "redacted_exhaustive_limits_tested": len(tested_limits),
        "depth_and_circular_rollback_verified": True,
        "network_privacy_keys": list(NETWORK_PRIVACY_TRACE_KEYS),
        "existing_constants_unchanged": True,
        "trace_filter_accepted": accepted,
        "trace_filter_dropped": dropped,
    }


def main() -> int:
    work_dir = Path(tempfile.mkdtemp(prefix="agent-kit-v132-e2e-"))
    try:
        p0_1 = _scenario_p0_1_think_and_json_extraction()
        p1_1 = asyncio.run(_scenario_p1_1_openai_compat_client())
        p1_2 = asyncio.run(_scenario_p1_2_replay_stats_full_chain(work_dir))
        p1_3 = _scenario_p1_3_truncation_rollback_and_network_privacy_keys()

        report = {
            "suite": "v1.3.2-closed-loop-e2e",
            "p0_1_think_json_extraction": p0_1,
            "p1_1_openai_compat_client": p1_1,
            "p1_2_replay_stats_full_chain": p1_2,
            "p1_3_truncation_and_network_privacy": p1_3,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
