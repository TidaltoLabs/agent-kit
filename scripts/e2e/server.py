"""真跨仓 E2E 服务端：挂载真实 FastAPI 路由适配器与内存/本地文件系统实现，仅用确定性 StubChatClient 替代公网 LLM。"""

from __future__ import annotations

import asyncio
import hashlib
import os
import signal
import socket
import sys
import tempfile
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI
from tidaltolabs.agent_core import (
    AgentContext,
    AgentRuntimeApp,
    LoopConfig,
    ModeSpec,
    RiskApprovalBeforeToolHook,
    ToolCallRequest,
    ToolResult,
    ToolRiskLevel,
    ToolSpec,
    WorkingMemoryToolHook,
)
from tidaltolabs.agent_core.hooks import RouteDirectAnswer, RouteHitlPause
from tidaltolabs.agent_llm.types import (
    ChatResponse,
    ChatStreamChunk,
    LlmMessage,
    TokenUsage,
    ToolCall,
)
from tidaltolabs.agent_plugins.hitl_config import (
    HitlCallbacks,
    HitlConfirmConfig,
    HitlPolicyConfig,
)
from tidaltolabs.agent_plugins.hitl_confirm import MultiRoundHitlConfirmHook
from tidaltolabs.agent_protocol import (
    AsyncTaskRecord,
    CanonicalMessage,
    HitlFormField,
    HitlOption,
    HitlRequestPayload,
    TextBlock,
)
from tidaltolabs.agent_runtime import (
    InMemoryAuditStore,
    InMemoryConversationStore,
    InMemoryRunBroker,
    InMemoryTaskLedgerStore,
    LocalFsArtifactStore,
    RedisBrokerConfig,
    RedisBrokerConnection,
    TurnLifecycleCoordinator,
    TurnPorts,
    TurnRunner,
    TurnRunnerConfig,
    to_protocol_chart,
)
from tidaltolabs.agent_runtime.hitl_store import HitlDraft, InMemoryHitlDraftStore
from tidaltolabs.agent_runtime_fastapi import RequestUser, create_fastapi_router

# 测试固定用户身份，确保所有读写与产物归属校验真实生效
E2E_USER_ID = "e2e-user"
E2E_USERNAME = "e2e_tester"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _extract_last_user_text(messages: list[LlmMessage]) -> str:
    """提取对话历史中最新一条 user 消息文本（忽略空串或系统/合成提示）。"""
    for msg in reversed(messages):
        if msg.role == "user":
            text = msg.plain_text().strip()
            if text:
                return text
    return ""


def _collect_tool_results(messages: list[LlmMessage]) -> list[tuple[str, str]]:
    """收集对话历史中的 (tool_name, text) 工具结果列表。"""
    results: list[tuple[str, str]] = []
    for msg in messages:
        if msg.role != "tool":
            continue
        for blk in msg.blocks:
            if getattr(blk, "type", None) == "tool_result":
                tname = str(getattr(blk, "name", "") or msg.metadata.get("tool_name", ""))
                content = str(getattr(blk, "content", "") or getattr(blk, "text", "") or "")
                results.append((tname, content))
        if not msg.blocks and msg.plain_text():
            results.append((str(msg.metadata.get("tool_name", "")), msg.plain_text()))
    return results


@dataclass
class _StubModelInfo:
    """模拟模型元信息（满足控制平面 telemetry 与审计字段读取）。"""

    id: str = "e2e-stub/deterministic-1"
    model_name: str = "deterministic-1"
    provider: str = "e2e-stub"
    api: str = "openai-chat"


class StubChatClient:
    """确定性本地 ChatClient，仅替代公网付费模型调用。"""

    def __init__(self) -> None:
        self.model = _StubModelInfo()

    async def stream(
        self,
        messages: list[LlmMessage],
        *,
        tools: Any = (),
        options: Any = None,
    ) -> AsyncIterator[ChatStreamChunk]:
        _ = tools, options
        user_text = _extract_last_user_text(messages)
        tool_results = _collect_tool_results(messages)

        # 1. 触发真实 WorkingMemoryToolHook 熔断：跨 2 个 scope 各连续失败 2 次
        if "trigger-circuit-breaker" in user_text:
            fail_count = sum(1 for name, _ in tool_results if name == "failing_probe" or "E2E_PROBE_FAIL" in _)
            # 每个 scope 连续失败 2 次即被 tripped；第 2 个 scope 也 tripped 后触发全局 abort_loop
            scope_idx = (fail_count // 2) + 1
            attempt_idx = fail_count + 1
            call = ToolCall(
                id=f"call_cb_{attempt_idx}",
                name="failing_probe",
                arguments={"scope": f"s{scope_idx}", "attempt": attempt_idx},
            )
            yield ChatStreamChunk(
                kind="done",
                tool_calls=(call,),
                finish_reason="tool_calls",
                usage=TokenUsage(prompt_tokens=8, completion_tokens=4, total_tokens=12),
            )
            return

        # 2. 触发多轮 HITL 草案卡片（kind="form"）
        if "trigger-hitl-draft" in user_text:
            call = ToolCall(
                id="call_hitl_draft_1",
                name="draft_report_export",
                arguments={
                    "title": "月度经营分析",
                    "note": "默认按月汇总",
                    "sql": "SELECT * FROM secret_sales",
                    "datasource_id": 42,
                },
            )
            yield ChatStreamChunk(
                kind="done",
                tool_calls=(call,),
                finish_reason="tool_calls",
                usage=TokenUsage(prompt_tokens=12, completion_tokens=8, total_tokens=20),
            )
            return

        # 3a. 触发高风险工具审批并走 cancel 分支（必须置于 trigger-risk-approval 之前避免子串误命中）
        if "trigger-risk-approval-cancel" in user_text:
            # 排除 ensure_tool_call_pairing 自动补齐的配对占位，识别真实 HITL_REJECTED 拦截结果
            rejected = [
                txt
                for _, txt in tool_results
                if "[system notice]" not in txt.lower()
                and "[系统补充]" not in txt
                and (
                    any(tok in txt.lower() for tok in ("hitl_rejected", "cancelled", "rejected"))
                    or "拒绝" in txt
                    or "取消" in txt
                )
            ]
            if not rejected:
                call = ToolCall(
                    id="call_risk_cancel_1",
                    name="dangerous_write_op",
                    arguments={"target": "prod_cache", "reason": "e2e_cancel"},
                )
                yield ChatStreamChunk(
                    kind="done",
                    tool_calls=(call,),
                    finish_reason="tool_calls",
                    usage=TokenUsage(prompt_tokens=10, completion_tokens=6, total_tokens=16),
                )
                return
            reply = "高风险操作已被用户取消（HITL_REJECTED），未执行写入。"
            yield ChatStreamChunk(kind="content_delta", delta=reply)
            yield ChatStreamChunk(
                kind="done",
                finish_reason="stop",
                usage=TokenUsage(prompt_tokens=12, completion_tokens=8, total_tokens=20),
            )
            return

        # 3b. 触发高风险工具审批（kind="approval"）
        if "trigger-risk-approval" in user_text:
            executed = [txt for _, txt in tool_results if "DANGEROUS_OP_EXECUTED:" in txt]
            if not executed:
                call = ToolCall(
                    id="call_risk_1",
                    name="dangerous_write_op",
                    arguments={"target": "prod_cache", "reason": "e2e_test"},
                )
                yield ChatStreamChunk(
                    kind="done",
                    tool_calls=(call,),
                    finish_reason="tool_calls",
                    usage=TokenUsage(prompt_tokens=10, completion_tokens=6, total_tokens=16),
                )
                return
            reply = f"高风险操作已执行：{executed[-1]}"
            yield ChatStreamChunk(kind="content_delta", delta=reply)
            yield ChatStreamChunk(
                kind="done",
                finish_reason="stop",
                usage=TokenUsage(prompt_tokens=15, completion_tokens=10, total_tokens=25),
            )
            return

        # 3c. 触发 Mermaid 图表输出（验证 to_protocol_chart 真跨仓透传）
        if "trigger-mermaid-chart" in user_text:
            emitted = [txt for _, txt in tool_results if "MERMAID_CHART_EMITTED" in txt]
            if not emitted:
                call = ToolCall(
                    id="call_mermaid_1",
                    name="emit_mermaid_chart",
                    arguments={},
                )
                yield ChatStreamChunk(
                    kind="done",
                    tool_calls=(call,),
                    finish_reason="tool_calls",
                    usage=TokenUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15),
                )
                return
            yield ChatStreamChunk(kind="content_delta", delta="已生成 Mermaid 流程图。")
            yield ChatStreamChunk(
                kind="done",
                finish_reason="stop",
                usage=TokenUsage(prompt_tokens=12, completion_tokens=6, total_tokens=18),
            )
            return

        # 3d. 慢速分片流（用于真 Redis Streams Last-Event-ID 断线续流验证）
        if "trigger-slow-stream" in user_text:
            chunks = ["分片1|", "分片2|", "分片3|", "分片4"]
            for idx, piece in enumerate(chunks):
                if idx > 0:
                    await asyncio.sleep(0.15)
                yield ChatStreamChunk(kind="content_delta", delta=piece)
            await asyncio.sleep(0.15)
            yield ChatStreamChunk(
                kind="done",
                finish_reason="stop",
                usage=TokenUsage(
                    prompt_tokens=10,
                    completion_tokens=16,
                    total_tokens=26,
                    reasoning_tokens=11,
                ),
            )
            return

        # 4. 普通对话：验证 reasoningTokens=42 全链路透传与正文流式归约
        part1 = "你好，这是来自真实 FastAPI "
        part2 = "后端的确定性回复。"
        yield ChatStreamChunk(kind="content_delta", delta=part1)
        yield ChatStreamChunk(kind="content_delta", delta=part2)
        yield ChatStreamChunk(
            kind="done",
            finish_reason="stop",
            usage=TokenUsage(
                prompt_tokens=10,
                completion_tokens=12,
                total_tokens=64,
                reasoning_tokens=42,
            ),
        )

    async def complete(
        self,
        messages: list[LlmMessage],
        *,
        tools: Any = (),
        options: Any = None,
    ) -> ChatResponse:
        _ = messages, tools, options
        # 供 circuit_breaker / max_steps 合成收口阶段调用
        return ChatResponse(
            content="工具连续失败已触发熔断，当前轮次终止。",
            finish_reason="stop",
            model=self.model.id,
            api=self.model.api,
            usage=TokenUsage(prompt_tokens=8, completion_tokens=10, total_tokens=18),
        )


class StubLlmRouter:
    """极简路由器，将所有槽位统一路由至确定性 StubChatClient。"""

    def __init__(self, client: StubChatClient) -> None:
        self._client = client

    def chat(self, _slot: str) -> StubChatClient:
        return self._client

    def list_slots(self, *, kind: str = "chat") -> list[str]:
        _ = kind
        return ["chat.main"]

    def resolve_context_window(self, _slot: str, *, is_slot: bool = True, default: int = 128000) -> int:
        _ = is_slot
        return default


def _find_forbidden_keys_recursive(obj: Any, forbidden_lower: set[str], prefix: str = "") -> list[str]:
    """递归检查载荷中是否残留大小写无关的受保护脏键。"""
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            full_key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(k, str) and k.lower() in forbidden_lower:
                hits.append(full_key)
            hits.extend(_find_forbidden_keys_recursive(v, forbidden_lower, full_key))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_find_forbidden_keys_recursive(item, forbidden_lower, f"{prefix}[{idx}]"))
    return hits


class _StatelessHistoryStore:
    """无表模式最小 TurnHistoryPort 实现（仅支持属主隔离消息读写，刻意不实现 ConversationAdminPort）。"""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._messages: dict[str, list[CanonicalMessage]] = {}
        self._owners: dict[str, str] = {}

    async def get_recent_messages(
        self,
        conversation_uid: str,
        *,
        limit: int = 40,
        before_seq: int | None = None,
        user_id: str | int | None = None,
    ) -> list[CanonicalMessage]:
        _ = before_seq
        async with self._lock:
            owner = self._owners.get(conversation_uid)
            if user_id is not None and owner is not None and owner != str(user_id):
                raise PermissionError("无权读取其他用户的无表模式会话。")
            buf = self._messages.get(conversation_uid, [])
            return [m.model_copy(deep=True) for m in buf[-max(0, int(limit)):]]

    async def append_messages(
        self,
        conversation_uid: str,
        messages: list[CanonicalMessage],
        *,
        user_id: str | int | None = None,
    ) -> int:
        async with self._lock:
            if user_id is not None:
                owner = self._owners.get(conversation_uid)
                if owner is not None and owner != str(user_id):
                    raise PermissionError("无权写入其他用户的无表模式会话。")
                self._owners.setdefault(conversation_uid, str(user_id))
            buf = self._messages.setdefault(conversation_uid, [])
            buf.extend(m.model_copy(deep=True) for m in messages)
            return len(buf)


async def _build_backend_runtime(
    artifact_dir: Path,
) -> tuple[FastAPI, list[Any]]:
    """装配真实 AgentRuntimeApp 与 FastAPI 路由器；支持 memory（默认）与 infra（真 Redis/PG）双模式。"""
    backend_mode = os.environ.get("E2E_BACKEND_MODE", "memory").strip().lower() or "memory"
    if backend_mode not in {"memory", "infra"}:
        raise ValueError(f"不支持的 E2E_BACKEND_MODE: {backend_mode!r}（仅允许 memory 或 infra）")

    cleanups: list[Any] = []
    if backend_mode == "infra":
        # 仅在 infra 模式下延迟导入 redis/sqlalchemy，保持默认 memory 模式零额外依赖开销
        import redis.asyncio as aioredis
        from sqlalchemy.ext.asyncio import create_async_engine
        from tidaltolabs.agent_runtime.broker.redis_broker import RedisStreamBroker
        from tidaltolabs.agent_runtime.hitl_store import RedisHitlDraftStore
        from tidaltolabs.agent_runtime_sqlalchemy import SqlAlchemyStoreSuite

        run_ns = uuid.uuid4().hex[:8]
        redis_url = os.environ.get("E2E_REDIS_URL", "redis://127.0.0.1:16379/0").strip()
        db_url = os.environ.get(
            "E2E_DATABASE_URL",
            "postgresql+asyncpg://agent_test:agent_test@127.0.0.1:25432/agent_test",
        ).strip()
        key_prefix = f"e2e:{run_ns}:"
        table_prefix = f"e2e_{run_ns}_"

        redis_client = aioredis.from_url(redis_url, decode_responses=False)
        engine = create_async_engine(db_url)
        suite = SqlAlchemyStoreSuite.from_engine(engine, table_prefix=table_prefix)
        broker: Any = None
        tableless_broker: Any = None

        async def _cleanup_infra() -> None:
            try:
                if broker is not None:
                    await broker.shutdown()
            finally:
                try:
                    if tableless_broker is not None:
                        await tableless_broker.shutdown()
                finally:
                    try:
                        # 清理本轮隔离前缀下的 Redis 键
                        cursor = 0
                        pattern = f"{key_prefix}*"
                        while True:
                            cursor, keys = await redis_client.scan(cursor=cursor, match=pattern, count=200)
                            if keys:
                                await redis_client.delete(*keys)
                            if cursor == 0:
                                break
                    finally:
                        try:
                            # 删除本轮隔离前缀下的 PostgreSQL 测试表
                            async with engine.begin() as conn:
                                for tbl in reversed(suite.tables.all_tables):

                                    def _drop_tbl(sync_conn: Any, _t: Any = tbl) -> None:
                                        _t.drop(sync_conn, checkfirst=True)

                                    await conn.run_sync(_drop_tbl)
                        finally:
                            await redis_client.aclose()
                            await engine.dispose()

        # 创建底层连接后立即注册清理，防止建表或装配异常时泄漏表与连接
        cleanups.append(_cleanup_infra)
        try:
            await suite.upgrade_schema()

            conv_store: Any = suite.conversations
            summary_port: Any = suite.conversations
            ledger_store: Any = suite.task_ledger
            audit_store: Any = suite.audits
            artifact_store = LocalFsArtifactStore(artifact_dir)
            draft_store: Any = RedisHitlDraftStore(
                redis_client=redis_client,
                key_prefix=f"{key_prefix}hitl:",
                fail_open=False,
            )
            broker = RedisStreamBroker(
                RedisBrokerConnection(redis_client=redis_client),
                config=RedisBrokerConfig(key_prefix=f"{key_prefix}run:"),
            )
            tableless_broker = RedisStreamBroker(
                RedisBrokerConnection(redis_client=redis_client),
                config=RedisBrokerConfig(key_prefix=f"{key_prefix}tl:"),
            )
        except Exception:
            await _cleanup_infra()
            cleanups.pop()
            raise
    else:
        conv_store = InMemoryConversationStore()
        summary_port = conv_store
        ledger_store = InMemoryTaskLedgerStore()
        audit_store = InMemoryAuditStore()
        artifact_store = LocalFsArtifactStore(artifact_dir)
        draft_store = InMemoryHitlDraftStore()
        broker = InMemoryRunBroker()
        tableless_broker = InMemoryRunBroker()

    stub_router = StubLlmRouter(StubChatClient())
    runtime_app = AgentRuntimeApp(
        llm=stub_router,
        loop_config=LoopConfig(enable_thinking=False),
    )

    runtime_app.register_mode(
        ModeSpec(
            name="default",
            description="E2E 默认测试模式",
            system_prompt="你是一个用于跨仓端到端验证的确定性助手。",
            default_max_steps=8,
        )
    )

    # 注册真实记忆与熔断守卫 Hook + 高风险工具审批 Hook
    runtime_app.register_hook(WorkingMemoryToolHook())
    runtime_app.register_hook(RiskApprovalBeforeToolHook())

    def _build_draft_request(draft: HitlDraft, _ctx: AgentContext) -> HitlRequestPayload:
        return HitlRequestPayload(
            request_id=draft.draft_id,
            kind="form",
            prompt=f"请确认或修订导出方案（第 {draft.round_num} 轮）",
            fields=[
                HitlFormField(name="title", label="报表标题", field_type="text", required=True),
                HitlFormField(name="note", label="修订备注", field_type="text", required=False),
            ],
            initial_values=dict(draft.public_args),
            options=[
                HitlOption(id="confirm", label="确认执行"),
                HitlOption(id="revise", label="提交修订"),
                HitlOption(id="cancel", label="取消"),
            ],
            metadata={
                "roundNum": draft.round_num,
                "maxRevisions": draft.max_revisions,
                "revisionsExhausted": draft.round_num >= draft.max_revisions,
                "draftId": draft.draft_id,
            },
        )

    async def _on_revise(
        current: HitlDraft,
        sanitized_values: dict[str, Any],
        custom_text: str,
        _ctx: AgentContext,
    ) -> RouteHitlPause:
        # 双重断言服务端已完成深度递归脏键剥离（含大小写变体与嵌套字段）
        dirty_hits = _find_forbidden_keys_recursive(
            sanitized_values,
            {"sql", "argumentshash", "arguments_hash", "ticket_id", "ticketid", "datasource_id", "datasourceid"},
        )
        if dirty_hits:
            raise ValueError(f"sanitized_values 意外残留受保护键: {dirty_hits}")
        next_round = current.round_num + 1
        merged_public = dict(current.public_args)
        merged_public.update(sanitized_values)
        if custom_text:
            merged_public["note"] = custom_text
        new_draft_id = f"draft_r{next_round}_{uuid.uuid4().hex[:8]}"
        new_draft = HitlDraft(
            draft_id=new_draft_id,
            task_kind=current.task_kind,
            tool_name=current.tool_name,
            user_id=current.user_id,
            conversation_uid=current.conversation_uid,
            mode=current.mode,
            round_num=next_round,
            max_revisions=current.max_revisions,
            title=str(merged_public.get("title") or current.title),
            public_args=merged_public,
            # 受保护内部字段必须完整保留，不得被前端回写覆盖
            protected_payload=dict(current.protected_payload),
            metadata=dict(current.metadata),
        )
        saved = await draft_store.save(new_draft, ttl_seconds=600)
        return RouteHitlPause(request=_build_draft_request(saved, _ctx))

    def _on_before_confirm(
        draft: HitlDraft,
        dispatch_payload: dict[str, Any],
        _ctx: AgentContext,
    ) -> RouteDirectAnswer:
        # 校验受保护 SQL 未被前序 revise 脏键覆盖篡改
        sql_intact = dispatch_payload.get("sql") == "SELECT * FROM secret_sales"
        note = str(dispatch_payload.get("note") or "")
        return RouteDirectAnswer(
            content=(
                f"HITL_DRAFT_CONFIRMED:round={draft.round_num}:"
                f"note={note}:sql_intact={str(sql_intact).lower()}"
            )
        )

    runtime_app.register_hook(
        MultiRoundHitlConfirmHook(
            HitlConfirmConfig(
                tool_names=("draft_report_export",),
                task_kind="e2e_report_export",
                draft_store=draft_store,
                request_builder=_build_draft_request,
                policy=HitlPolicyConfig(
                    protected_arg_keys={"sql", "datasource_id"},
                    max_revisions=3,
                    ttl_seconds=600,
                ),
                callbacks=HitlCallbacks(
                    on_revise=_on_revise,
                    on_before_confirm=_on_before_confirm,
                ),
            )
        )
    )

    # 注册 3 个真实工具
    async def _failing_probe_handler(args: dict[str, Any], _ctx: AgentContext) -> ToolResult:
        attempt = args.get("attempt", 0)
        return ToolResult(
            ok=False,
            error_code="E2E_PROBE_FAIL",
            error_message=f"E2E_PROBE_FAIL at attempt={attempt}",
            scope_key=str(args.get("scope") or "default"),
        )

    async def _draft_export_handler(args: dict[str, Any], _ctx: AgentContext) -> ToolResult:
        # 正常情况下会被 MultiRoundHitlConfirmHook 拦截挂起，不会直接执行
        return ToolResult(ok=True, text=f"unexpected_direct_exec:{args}")

    async def _dangerous_write_handler(args: dict[str, Any], _ctx: AgentContext) -> ToolResult:
        target = str(args.get("target") or "unknown")
        return ToolResult(ok=True, text=f"DANGEROUS_OP_EXECUTED:{target}")

    async def _emit_mermaid_chart_handler(_args: dict[str, Any], _ctx: AgentContext) -> ToolResult:
        chart_payload = to_protocol_chart(
            {
                "chartId": "ch_mermaid_e2e",
                "chartType": "mermaid",
                "title": "E2E Mermaid 流程图",
                "option": {"code": "graph TD;A-->B"},
                "echartsTheme": "tidalto-dark",
                "height": "360px",
                "aspectRatio": 1.6,
            }
        )
        return ToolResult(
            ok=True,
            text="MERMAID_CHART_EMITTED",
            extra_events=[{"event": "chart", "data": chart_payload}],
        )

    runtime_app.register_tool(
        ToolSpec(
            name="failing_probe",
            description="确定性失败探测工具（用于触发真实熔断）",
            parameters_schema={
                "type": "object",
                "properties": {
                    "scope": {"type": "string"},
                    "attempt": {"type": "integer"},
                },
            },
            handler=_failing_probe_handler,
            risk_level=ToolRiskLevel.READ,
            scope_key_resolver=lambda args, _ctx: str(args.get("scope") or "default"),
        )
    )
    runtime_app.register_tool(
        ToolSpec(
            name="draft_report_export",
            description="需要多轮 HITL 草案确认与修订的导出工具",
            parameters_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "note": {"type": "string"},
                    "sql": {"type": "string"},
                    "datasource_id": {"type": "integer"},
                },
            },
            handler=_draft_export_handler,
            risk_level=ToolRiskLevel.READ,
        )
    )
    runtime_app.register_tool(
        ToolSpec(
            name="dangerous_write_op",
            description="高风险写操作（必须经过人工审批放行）",
            parameters_schema={
                "type": "object",
                "properties": {
                    "target": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["target"],
            },
            handler=_dangerous_write_handler,
            risk_level=ToolRiskLevel.APPROVAL_REQUIRED,
        )
    )
    runtime_app.register_tool(
        ToolSpec(
            name="emit_mermaid_chart",
            description="通过 to_protocol_chart 输出标准 Mermaid 图表事件",
            parameters_schema={"type": "object", "properties": {}},
            handler=_emit_mermaid_chart_handler,
            risk_level=ToolRiskLevel.READ,
        )
    )

    runner = TurnRunner(
        app=runtime_app,
        ports=TurnPorts(
            history=conv_store,
            summary_port=summary_port,
            audits=audit_store,
        ),
        config=TurnRunnerConfig(auto_compact_history=False),
    )
    coordinator = TurnLifecycleCoordinator(
        broker=broker,
        runner=runner,
    )

    app = FastAPI(title="agent-kit-e2e-server")
    app.include_router(
        create_fastapi_router(
            coordinator,
            user_resolver=lambda _req: RequestUser(user_id=E2E_USER_ID, username=E2E_USERNAME),
            conversations=conv_store,
            task_ledger=ledger_store,
            artifacts=artifact_store,
            audits=audit_store,
        )
    )

    # 挂载无表模式子路由（不传入 ConversationAdminPort，使 features.conversations === false）
    stateless_history = _StatelessHistoryStore()
    tableless_runner = TurnRunner(
        app=runtime_app,
        ports=TurnPorts(history=stateless_history),
        config=TurnRunnerConfig(auto_compact_history=False),
    )
    tableless_coordinator = TurnLifecycleCoordinator(
        broker=tableless_broker,
        runner=tableless_runner,
    )
    app.include_router(
        create_fastapi_router(
            tableless_coordinator,
            prefix="/tableless",
            user_resolver=lambda _req: RequestUser(user_id=E2E_USER_ID, username=E2E_USERNAME),
        )
    )

    @app.post("/__e2e__/seed-long-conversation")
    async def seed_long_conversation() -> dict[str, Any]:
        """初始化 130 条真实历史消息及 1 份真实 LocalFsArtifactStore 落盘产物与异步任务记录。"""
        conv_uid = f"conv_e2e_long_{uuid.uuid4().hex[:8]}"
        await conv_store.create_conversation(
            conv_uid,
            user_id=E2E_USER_ID,
            mode="default",
            title="长会话游标分页测试",
        )
        messages = [
            CanonicalMessage(
                id=f"{conv_uid}_msg_{i:03d}",
                role="user" if i % 2 == 1 else "assistant",
                blocks=[TextBlock(text=f"历史消息 #{i}")],
                metadata={"seq": i},
            )
            for i in range(1, 131)
        ]
        await conv_store.append_messages(conv_uid, messages, user_id=E2E_USER_ID)

        payload_bytes = (
            b"agent-kit E2E artifact binary payload\n"
            + ("真实落盘产物校验内容 0123456789abcdef\n" * 8).encode("utf-8")
        )
        expected_sha256 = hashlib.sha256(payload_bytes).hexdigest()
        artifact_uid = f"art_e2e_{uuid.uuid4().hex[:8]}"
        task_uid = f"task_e2e_{uuid.uuid4().hex[:8]}"
        ref = await artifact_store.save(
            artifact_uid,
            "e2e-report.txt",
            "text/plain; charset=utf-8",
            payload_bytes,
            scope="e2e",
            owner_id=E2E_USER_ID,
        )
        now = _utc_now()
        await ledger_store.create_task(
            AsyncTaskRecord(
                task_uid=task_uid,
                task_type="e2e_report_export",
                title="E2E 落盘产物测试任务",
                status="succeeded",
                stage="completed",
                progress_pct=100,
                conversation_uid=conv_uid,
                owner_id=E2E_USER_ID,
                artifact=ref,
                created_at=now,
                updated_at=now,
            )
        )
        return {
            "conversationUid": conv_uid,
            "taskUid": task_uid,
            "artifactUid": artifact_uid,
            "expectedSha256": expected_sha256,
            "expectedBytesLen": len(payload_bytes),
        }

    @app.get("/__e2e__/info")
    async def e2e_info() -> dict[str, Any]:
        """返回当前 E2E 服务端运行模式，供测试脚本核验未误降级为内存模式。"""
        return {"backendMode": backend_mode}

    return app, cleanups


async def _run_server() -> None:
    """绑定 127.0.0.1:0 空闲端口并在真正开始监听后向 stdout 刷新 READY <port>。"""
    env_dir = os.environ.get("E2E_ARTIFACT_DIR")
    temp_ctx: tempfile.TemporaryDirectory[str] | None = None
    if env_dir:
        artifact_dir = Path(env_dir)
        artifact_dir.mkdir(parents=True, exist_ok=True)
    else:
        temp_ctx = tempfile.TemporaryDirectory(prefix="agent-kit-e2e-art-")
        artifact_dir = Path(temp_ctx.name)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.setblocking(False)
    port = int(sock.getsockname()[1])

    app, cleanups = await _build_backend_runtime(artifact_dir)
    config = uvicorn.Config(
        app=app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    loop = asyncio.get_running_loop()

    def _handle_stop() -> None:
        server.should_exit = True

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, _handle_stop)
        except NotImplementedError:
            pass

    async def _announce_when_started() -> None:
        while not server.started:
            await asyncio.sleep(0.01)
        sys.stdout.write(f"READY {port}\n")
        sys.stdout.flush()

    announce_task = asyncio.create_task(_announce_when_started())
    try:
        await server.serve(sockets=[sock])
    finally:
        announce_task.cancel()
        try:
            await announce_task
        except asyncio.CancelledError:
            pass
        for cleanup in reversed(cleanups):
            try:
                await cleanup()
            except Exception as exc:  # pragma: no cover - 收尾清理仅告警不掩盖退出
                sys.stderr.write(f"[e2e-cleanup-warn] {exc}\n")
        sock.close()
        if temp_ctx is not None:
            temp_ctx.cleanup()


def main() -> None:
    """脚本主入口。"""
    asyncio.run(_run_server())


if __name__ == "__main__":
    main()
