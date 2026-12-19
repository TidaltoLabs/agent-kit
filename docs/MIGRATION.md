# TidaltoLabs Agent Kit 接入选型与 `v1.0 -> v1.1` 迁移指南

本指南面向 `agent-kit` **`v1.1.0`** 系列宿主应用提供接入模式选型、连接池/系统提示词关键不变量、**`v1.0.0 -> v1.1.0` 完整破坏性变更迁移清单**以及端到端实战代码示例。

> **重要策略变化（`D29`）**：原 `v1.0` 期间保留的 4 处过渡兼容垫片已按 `v1.1.0` 受控架构纯化政策**彻底移除**，不再保留至 `2.0.0`。从 `1.0.0` 升级至 `1.1.0-rc.1` / `1.1.0` 的既有宿主请按下方第二节逐项对齐。

---

## 一、高频架构选型速查表

### 1. 运行时接入模式选型

| 接入形态 | 核心依赖包 | 核心入口与端口 | 典型宿主场景 |
| --- | --- | --- | --- |
| **纯核心控制平面**（无 runtime） | `tidaltolabs-agent-protocol`、`tidaltolabs-agent-llm`、`tidaltolabs-agent-core`、`tidaltolabs-agent-plugins` | `AgentRuntimeApp`、`ReconcileLoopKernel`、`TurnSpec`、`TurnState` | 自有全套状态机/事件管线，仅复用 LLM 多协议路由、ReAct 控制平面或 IM/Safety/Gateway/PDF 插件 |
| **无表微内核直驱**（零 ORM / 零 Web 框架） | 在上层基础上增加 `tidaltolabs-agent-runtime` | `TurnRunner` + 3 窄端口：`TurnContextLoader`、`ToolResultPairingPort`、`EmptyReplyFallbackPort` | 飞书/企微/钉钉 IM 事件网关、CLI 工具、Celery/Cron 后台任务，或存量消息表直接对接 C7 配对与空回复兜底 |
| **Web / SSE 完整同构套件** | `tidaltolabs-agent-runtime[sqlalchemy,fastapi,redis]` | `TurnLifecycleCoordinator`（+ `RunStreamBroker`）+ `agent-runtime-sqlalchemy`（模式 A/B/C 或 7 表）+ `agent-runtime-fastapi` | 需要 HTTP `afterSeq` 断点续流、会话防重入锁、独立 AsyncTask/HitlDraft 治理与标准 OpenAPI 路由的 Web 后端 |

### 2. `LlmRouter` 连接池与事件循环选型

| 宿主运行模型 | 推荐配置 | 原理解析与回收约束 |
| --- | --- | --- |
| **长驻多 Worker / 短生命周期 `asyncio.run()`** | `LlmRouter(cfg, http_client_factory=factory)`（`loop_isolated_clients=False`） | 每次借用都在当前 loop 创建并在退出借用时同 loop 关闭，避免 TCP transport 跨 loop 绑定引发 `ResourceWarning` |
| **自定义客户端工厂 + 常驻事件循环连接池复用** | `LlmRouter(cfg, http_client_factory=factory, loop_isolated_clients=True)` | 通过自定义工厂懒创建并按活跃 loop 池化复用，同时纳入并发 `reload()` 二次校验与原子 `_inflight_counts` 计数 |
| **多线程 / 多长驻事件循环进程** | `LlmRouter(cfg, loop_isolated_clients=True)` + loop 退出前 `await router.aclose_current_loop()` | 每个活跃 loop 复用各自隔离连接池 |
| **单一全局主循环** | `LlmRouter(cfg)` 或显式注入长生命周期 `http_client` | 进程关停时统一执行 `await router.aclose()` |

### 3. 系统提示词优先级与扩展顺序

1. **`TurnSpec.system_prompt_override`**：最高优先级（硬锁定覆盖）。
2. **`ctx.system_prefix_override`（受信任字段）**：次高优先级（自方案 B `M35a`/`M36a` 起，`metadata["system_prefix_override"]` 与 `guard_system_prefix_append` 已被视为保留键并在 HTTP 入口拒收 422 / 内核剥离，须经 `on_context_created` 直接写入受信任字段 `ctx.system_prefix_override`）。
3. **`ModeSpec.system_prompt`**（含 `resolve_system_prompt(ctx)`）：默认模式基础提示词。
4. **`GuardAllow.system_prefix_append`**：在确定前 3 项基准前缀后，由内核统一执行结构化后置拼接（跨轮复用同一 `AgentContext` 时 `ingress_route` 会在 `run_pre_turn_guards=True` 下自动清理上一轮残留）。

---

## 二、`v1.0.0 -> v1.1.0` 破坏性变更与升级迁移手册（`D29`–`D36`）

### 2.1 四处已移除兼容垫片替换表

| 已移除旧路径（`v1.1.0` 起报 `ImportError`） | 规范新导入路径 | 所属包 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `tidaltolabs-agent-runtime-sqlalchemy` |
| `tidaltolabs.agent_runtime.fastapi` | `tidaltolabs.agent_runtime_fastapi` | `tidaltolabs-agent-runtime-fastapi` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | `tidaltolabs-agent-eval` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `HitlDraftStore` / `InMemoryHitlDraftStore` / `RedisHitlDraftStore`） | `tidaltolabs.agent_runtime.hitl_store` | `tidaltolabs-agent-runtime` |

### 2.2 按层级迁移清单（`L0 -> L1 -> L2 -> Demo`）

#### L0 · `agent-protocol`
- **BI 私有字段收敛至 `metadata`**：`EvidenceTablePayload` / `EvidenceTableView` 移除顶层 `scopeCode`、`scopeName`、`exportTicket`；`TurnSnapshot` / `dehydrateTurnState` 移除顶层 `sqlTrace`。统一改读写 `metadata["scopeCode"]` / `metadata["scopeName"]` / `metadata["exportTicket"]` / `metadata["sqlTrace"]`。
- **严格校验**：`NaN`/`Infinity`、无效公历日期（如 `2026-02-30`）、Unix 时间戳与 `options[].metadata: null` 双端对称拒收；`CanonicalMessage` 恢复 `PersistedProtocolModel(extra="ignore")`。

#### L0 · `agent-llm`
- **数据目录外置**：内置 presets 与 capabilities 外置至 `data/presets.json` 与 `data/capabilities.json`，带日期后缀模型名自动剥离匹配真实上下文窗口。
- **`SystemOneAdapter` 插件化**：默认不再硬绑定私有 `/v1/systemone` 协议；使用方须显式调用 `register_systemone_adapter()` 注册。
- **错误与连接池语义**：`insufficient_quota` 等永久内联错误映射为 `retryable=False`；`ROUTER_CLOSED` 在四类客户端（`chat`/`embedding`/`decision`/`rerank`）均立即短路终止降级链。

#### L0 · `safe-sql`
- **去 BI 化与纯 SQL 原语化**：移除 `SpaceTable` 与中文 BI Top-N 意图正则；表白名单统一使用纯 SQL **`AllowedTableSpec`**（导出意图判定已迁至 `tidaltolabs.agent_plugins.excel.intent`）。
- **注入与绕过拦截加强**：`render_literal` 拒绝反斜杠与注释/分号字符；`check_query_static` 封堵表别名碰撞整行引用、DuckDB `COLUMNS(...)` 及高危文件/XML/睡眠函数。

#### L1 · `agent-core`
- **状态模型收敛与 `ExecutionProfile`**：`TurnState` 由 42 字段收敛为 25 字段（总三袋 92 → 71 字段）；子代理 7-flag 布尔开关统一替换为不可变 **`ExecutionProfile`**（`MAIN_TURN_PROFILE` / `SUBAGENT_PROFILE`）。
- **导出面收窄**：顶层 `__all__` 由 184 符号收敛至 **74 个核心符号**，辅助类型请从对应子模块导入。
- **国际化与领域迁出**：新增 **`PromptCatalog`** 收口内核提示词；物理移除 `egress_guards.py` 与 BI/运维默认中文兜底画像，统一迁至 **`tidaltolabs.agent_plugins.egress`**。
- **工具安全**：`plain_text()` 语义误用已全面替换为 `extract_message_text()`；`RiskApprovalBeforeToolHook` 默认 `failure_policy="fail_closed"`；`ToolRegistry.dispatch` 对 `require_approval` 强制原子消费审批令牌。

#### L1 · `agent-runtime`（3 包）
- **两层收口**：物理移除 `service.py`（**`AgentSessionService`**），统一使用 **`TurnRunner`**（直驱无 Broker/无 DB）+ **`TurnLifecycleCoordinator`**（组合 `RunStreamBroker`）；`create_fastapi_router(...)` 直接接收 `TurnLifecycleCoordinator` 与显式窄端口。
- **显式端口契约**：`TurnHistoryPort`（`get_recent_messages`/`append_messages`）显式新增 `*, user_id: str | int | None = None` 属主校验；无表模式启动期强制校验；统一 `DEFAULT_PERSIST_EMPTY_DELIVERABLE_ASSISTANT = False`。
- **SQLAlchemy / FastAPI 默认安全**：`MappedSqlTaskLedgerStore` 扁平产物未映射 `artifact_uid` 列默认 Fail-Closed（抛 `ValueError`）；`HitlResolutionBody` 拒绝矛盾载荷（HTTP 422）；`BoundSessionProvider` 默认启用 `begin_nested()` SAVEPOINT。

#### L1 · `agent-web-core`（2 包）
- **`@tidaltolabs/agent-state`**：`EvidenceTableView` 移除 `scopeCode`/`scopeName`/`exportTicket`（改读 `metadata`）；`TurnViewState` 移除 `sqlTrace`；`finishReason: "circuit_breaker"` 归约为 `status: "error", phase: "failed"`；`getHitlRevisionMeta` 默认 `maxRevisions` 由 `2` 调整为 `3`，且 `0` 正确判定 `revisionsExhausted: true`。
- **`@tidaltolabs/agent-client`**：新增受 401 单飞刷新保护的 `request`/`requestJson`/`requestBlob`；`onFrame` 业务异常不再触发 `streamRun` 无限重连。

#### L2 · `agent-plugins`（2 包）与 Demo
- **顶层导出与 extras 收敛**：`tidaltolabs.agent_plugins.__init__` 由 228 符号收敛至 **19 个核心符号**（支持 PEP 562 惰性加载）；删除 `im = []`、`gateway = []`、`safety = []` 三个空 extras；新增 9 个 `entry_points(group="tidaltolabs.agent_plugins")` 与 `discover_plugins()`；`agent-eval` 移除未用 `openpyxl` extra。
- **Config 对象取代 34/29 参构造**：
  ```python
  from tidaltolabs.agent_plugins.excel import (
      ExcelExportCapability, ExcelExportConfig, ExcelWriteConfig,
  )
  from tidaltolabs.agent_plugins.report import (
      ReportCapability, ReportPipelineConfig, ReportExecutionConfig, ReportPostProcessConfig,
  )
  ```
- **策略反转根治与独立脱敏**：`TwoStageSafetyGuardHook` 与 `DailyTurnQuotaGuard` 严格遵从 `failure_policy`；`pdf/client.py` 复用零 `agent-runtime` 依赖的 `_sanitize.py`；调度默认 `conversation_strategy="per_run"`；Demo `ReportReaderDrawer.vue` 必填 `client: AgentClient`（移除裸 `fetch`）。

---

## 三、生产实战代码示例（`v1.1.0` 规范）

### 存量 PostgreSQL 自有表三模式接入 + `record_tool_audits_batch`

```python
from tidaltolabs.agent_runtime_sqlalchemy import (
    CompositeAuditStore,
    EmbeddedJsonAuditStore,
    MappedSqlConversationStore,
    MappedSqlToolAuditStore,
    ParentJoinSpec,
    TableMappingSpec,
)

conv_join = ParentJoinSpec(
    parent_table=t_ai_conversation,
    fk_column="conversation_id",
    parent_pk_column="id",
    conversation_uid_column="conversation_uid",
    user_id_column="user_id",
    owner_codec=int,
)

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
    parent_join=conv_join,
    owner_codec=int,
)

tool_audit_store = MappedSqlToolAuditStore(
    session_factory,
    TableMappingSpec(
        table=t_ai_tool_audit,
        columns={"conversation_id": "conversation_id", "run_id": "run_id", "ok": "ok", "error_code": "error_code"},
        parent_join=conv_join,
        owner_codec=int,
    ),
)
audit_store = CompositeAuditStore(turn_store=turn_audit_store, tool_store=tool_audit_store)
```
