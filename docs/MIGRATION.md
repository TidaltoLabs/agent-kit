# TidaltoLabs Agent Kit 接入选型、兼容性冻结与迁移指南

本指南面向 `agent-kit` `1.0` 系列宿主应用提供接入模式选型、连接池/系统提示词关键不变量、`1.x` 兼容垫片冻结策略以及端到端实战代码示例。

---

## 一、高频架构选型速查表

### 1. 运行时接入模式选型

| 接入形态 | 核心依赖包 | 核心入口与端口 | 典型宿主场景 |
| --- | --- | --- | --- |
| **纯核心控制平面**（无 runtime） | `tidaltolabs-agent-protocol`、`tidaltolabs-agent-llm`、`tidaltolabs-agent-core`、`tidaltolabs-agent-plugins` | `AgentRuntimeApp`、`ReconcileLoopKernel`、`TurnSpec`、`TurnState` | 自有全套状态机/事件管线，仅复用 LLM 多协议路由、ReAct 控制平面或 IM/Safety/Gateway 插件 |
| **无表微内核直驱**（零 ORM / 零 Web 框架） | 在上层基础上增加 `tidaltolabs-agent-runtime` | `TurnRunner` + 3 窄端口：`TurnContextLoader`、`ToolResultPairingPort`、`EmptyReplyFallbackPort` | 飞书/企微/钉钉 IM 事件网关、CLI 工具、Celery/Cron 后台任务，或存量消息表直接对接 C7 配对与空回复兜底 |
| **Web / SSE 完整同构套件** | `tidaltolabs-agent-runtime[sqlalchemy,fastapi,redis]` | `TurnLifecycleCoordinator`（+ `RunStreamBroker`）+ `agent-runtime-sqlalchemy`（模式 A/B/C 或 7 表）+ `agent-runtime-fastapi` | 需要 HTTP `afterSeq` 断点续流、会话防重入锁、独立 AsyncTask/HitlDraft 治理与标准 OpenAPI 路由的 Web 后端 |

### 2. `LlmRouter` 连接池与事件循环选型

| 宿主运行模型 | 推荐配置 | 原理解析与回收约束 |
| --- | --- | --- |
| **长驻多 Worker / 短生命周期 `asyncio.run()`**（如 Celery Worker、按任务现建 loop） | `LlmRouter(cfg, http_client_factory=factory)`（`loop_isolated_clients=False`） | 每次借用都在当前 loop 创建并在退出借用时同 loop 关闭（兼容 ACM 与普通 `httpx.AsyncClient` 工厂），彻底避免 keep-alive TCP transport 跨 loop 绑定引发 `ResourceWarning` |
| **自定义客户端工厂 + 常驻事件循环连接池复用**（`1.0.0+`） | `LlmRouter(cfg, http_client_factory=factory, loop_isolated_clients=True)` | 通过自定义工厂懒创建并按活跃 loop 池化复用，同时纳入并发 `reload()` 二次校验、已关闭 loop 淘汰与 `aclose_current_loop()` / `aclose()` 退栈回收 |
| **多线程 / 多长驻事件循环进程** | `LlmRouter(cfg, loop_isolated_clients=True)` + loop 退出前 `await router.aclose_current_loop()` | 每个活跃 loop 复用各自隔离连接池；若某个临时 loop 提前销毁，应在退出该 loop 前显式调用 `aclose_current_loop()` 释放该池 |
| **单一全局主循环**（如 Uvicorn 单 loop Web 服务） | `LlmRouter(cfg)` 或显式注入长生命周期 `http_client` | 进程关停时统一执行 `await router.aclose()` |

### 3. 系统提示词优先级与扩展顺序

在 `ReconcileLoopKernel` 与 `TurnRunner` 协同链路中，系统前缀（System Prompt）的最终生效优先级严格为：

1. **`TurnSpec.system_prompt_override`**：最高优先级（硬锁定覆盖，供显式调用方强制接管）。
2. **`ctx.metadata["system_prefix_override"]`**：次高优先级（`PreparedTurn.system_prefix_override` 会注入该键，而不锁死 `TurnSpec.system_prompt_override`，从而允许 `PreTurnGuardHook` 在轮前增量改写）。
3. **`ModeSpec.system_prompt`**（含 `resolve_system_prompt(ctx)`）：默认模式基础提示词。
4. **`GuardAllow.system_prefix_append`**：在确定前 3 项基准前缀后，由核统一执行结构化后置拼接（无需在业务 Hook 里手动改写 `ctx.metadata` 魔法键）。

---

## 二、兼容垫片（Shims）`1.x` 冻结策略

为保障既有宿主平滑升级，以下四处模块重构后的兼容转发垫片在整个 **`1.x` 主版本周期内保持零报错静默兼容**（不在 `1.x` 输出破坏性移除或阻断告警），最早计划于 **`2.0.0`** 移除。新接入代码推荐直接使用规范导入路径：

| 兼容垫片路径（`1.x` 稳定保留） | 规范新导入路径 | 所属扩展依赖 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `tidaltolabs-agent-runtime-sqlalchemy` |
| `tidaltolabs.agent_runtime.fastapi` | `tidaltolabs.agent_runtime_fastapi` | `tidaltolabs-agent-runtime-fastapi` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | `tidaltolabs-agent-eval`（`[eval]`） |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `RedisHitlDraftStore` 等） | `tidaltolabs.agent_runtime.hitl_store` | `tidaltolabs-agent-runtime` |

---

## 三、生产实战代码示例

### 示例 1：存量 PostgreSQL 自有表三模式接入 + `record_tool_audits_batch`

面向存量 `t_ai_conversation` / `t_ai_message`（双行 `user`/`assistant` 同 `run_id` + `evidence` JSONB 内嵌审计）/ `t_ai_tool_audit`（整型外键 `conversation_id` 与无独立 `status` 列，`ok` 为布尔/整型）的一体化组装：

```python
from tidaltolabs.agent_runtime_sqlalchemy import (
    CompositeAuditStore,
    EmbeddedJsonAuditStore,
    MappedSqlConversationStore,
    MappedSqlToolAuditStore,
    ParentJoinSpec,
    TableMappingSpec,
)

# 1) 父会话表关联规约：将业务 string conversation_uid 与父表 BigInt 主键桥接，读写自动 JOIN + 租户隔离
conv_join = ParentJoinSpec(
    parent_table=t_ai_conversation,
    fk_column="conversation_id",
    parent_pk_column="id",
    conversation_uid_column="conversation_uid",
    user_id_column="user_id",
    owner_codec=int,
)

# 2) 会话映射（模式 A）
conv_store = MappedSqlConversationStore(
    session_factory,
    TableMappingSpec(
        table=t_ai_conversation,
        columns={
            "conversation_uid": "conversation_uid",
            "user_id": "user_id",
            "mode": "mode",
            "title": "title",
            "rolling_summary": "rolling_summary",
            "created_at": "created_at",
            "updated_at": "updated_at",
        },
        owner_codec=int,
    ),
)

# 3) 轮次审计（模式 B：仅锁定 assistant 行写入，防止覆盖同 run_id 的 user 行；256KB JSONB 裁剪）
def _cap_json(payload: dict) -> dict:
    return payload  # 在此执行体积检查或裁剪

turn_audit_store = EmbeddedJsonAuditStore(
    session_factory,
    table=t_ai_message,
    json_column="evidence",
    nested_key="turn_audit",
    run_id_column="run_id",
    conversation_uid_column=None,
    user_id_column=None,
    created_at_column="created_at",
    primary_key_column="id",
    base_where=[t_ai_message.c.role == "assistant"],
    by_alias=False,
    before_write_json=_cap_json,
    parent_join=conv_join,
    owner_codec=int,
)

# 4) 工具审计（模式 A：仅存 ok + error_code，支持无 status 列精准推导与单事务批量入库）
tool_audit_store = MappedSqlToolAuditStore(
    session_factory,
    TableMappingSpec(
        table=t_ai_tool_audit,
        columns={
            "run_id": "run_id",
            "step_id": "step_id",
            "tool_name": "tool_name",
            "ok": "ok",
            "latency_ms": "latency_ms",
            "error_code": "error_code",
            "error_message": "error_message",
            "created_at": "created_at",
        },
        id_codec=int,
        owner_codec=int,
        parent_join=conv_join,
    ),
    status_resolver=lambda row: (
        "ok" if bool(row.get("ok")) else ("blocked" if "FORBIDDEN" in str(row.get("error_code") or "") else "error")
    ),
)

# 5) 组合为统一 AuditStore 门面，并支持单事务批量写工具审计
audit_store = CompositeAuditStore(turn_store=turn_audit_store, tool_store=tool_audit_store)
# await audit_store.record_tool_audits_batch(records)
```

### 示例 2：模式 B 自有表契约验收 + 无表微内核窄端口校验

```python
from tidaltolabs.agent_runtime.testing import (
    verify_audit_store_contract,
    verify_empty_reply_fallback_contract,
    verify_tool_result_pairing_contract,
    verify_turn_context_loader_contract,
)

# 在存量父会话与 assistant 消息行已预置（模式 B）的测试库中复用官方审计契约验证：
await verify_audit_store_contract(
    audit_store,
    user_id=42,
    conversation_uid=seeded_conv_uid,
    run_id=seeded_run_id,
    check_audit_uid=False,  # 存量工具审计表无 string audit_uid 列时按 (run_id, tool_name) 校验
)

# 验证无表微内核 C7 配对、空正文兜底过滤与上下文装载端口：
await verify_tool_result_pairing_contract(history_port, pairing_port, conversation_uid=seeded_conv_uid)
await verify_empty_reply_fallback_contract(fallback_port, history=history_port, conversation_uid=seeded_conv_uid)
prepared = await verify_turn_context_loader_contract(context_loader, turn_load_request)
```

### 示例 3：`EventToFrameMapper` 全 19 类帧发射与强类型订阅

```python
from tidaltolabs.agent_runtime import EventToFrameMapper, InMemoryRunBroker

mapper = EventToFrameMapper(run_id="run_demo_001")
frames = [
    mapper.run_started(conversation_uid="conv_1", mode="data"),
    mapper.phase_changed(from_phase="reconcile", to_phase="call_llm", step=1),
    mapper.step_start(step_id="s1", tool_name="query_sql", title="查询指标"),
    mapper.step_end(step_id="s1", status="ok", latency_ms=42),
    mapper.table({"columns": ["指标", "数值"], "rows": [["GMV", 100]], "spaceCode": "org_1"}, table_id="t1"),
    mapper.content_delta("已完成分析。"),
    mapper.done(finish_reason="stop"),
]

# Web 网关订阅：直接读取强类型 SseEventFrame 流，无需再经文本解析反序列化
broker = InMemoryRunBroker()
async for frame in broker.subscribe_frames("run_demo_001", after_seq=0):
    ...
```

### 示例 4：`RemoteHttpSseEvalTransport` 两段式 SSE 评测 + 自签 TLS / 动态鉴权

```python
from tidaltolabs.agent_eval import RemoteHttpSseEvalTransport

transport = RemoteHttpSseEvalTransport(
    base_url="https://internal-agent.example.local",
    start_run_path="/api/v1/chat/runs",
    stream_run_path="/api/v1/chat/runs/{run_id}/stream",
    run_id_extractor=lambda body: str(body["data"]["runId"]),
    headers_provider=lambda: {"Authorization": f"Bearer {fetch_fresh_jwt()}"},
    verify=False,  # 内网测试集群自签证书；生产环境建议传入 CA 证书路径或保持 True
)
```
