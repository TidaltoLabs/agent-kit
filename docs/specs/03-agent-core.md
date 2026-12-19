# 03 · 核心控制平面骨架规范（`agent-core` 与 `agent-runtime` 端口契约）

> **历史归档说明**：本文档记录早期控制平面与运行时骨架设计（文中提及的 `AgentLoopEngine` 等过渡类名已于 `v1.0.0-beta.6` 统一收口为 `ReconcileLoopKernel`，且 `agent-runtime` 已拆分为无表微内核 + `agent-runtime-sqlalchemy` + `agent-runtime-fastapi`）。`v1.0.0` 最新权威规格请以 [架构规格索引](../architecture/README.md)（`A01`–`A08`）、[跨包接缝契约总表](../SEAMS.md) 与 [选型、冻结与迁移指南](../MIGRATION.md) 为准。

> 对应子仓：`TidaltoLabs/agent-core`（层级 `L1`） + `TidaltoLabs/agent-runtime`（层级 `L1`）
> 发布包：`tidaltolabs-agent-core`（`tidaltolabs.agent_core`）与 `tidaltolabs-agent-runtime`（`tidaltolabs.agent_runtime`）

## 一、核心设计思想：基于水平触发控制平面的「三点抽象」

`agent-core` 把一个生产级 Agent 拆解为彼此正交的三层骨架与三大标准抽象，使新项目只需「注册能力 + 挂载规则/协调器 + 注入端口」，像搭积木一样开箱跑通：

- **System 0（水平触发控制平面，`agent-core`）**：确定性规则、权限、上下文预算、KV 前缀保护、7 大 Hook 故障隔离（`failure_policy`）以及每步 `reconcile` 阶段的 `StateReconciler` 校准。
- **System 1（快速决策与判断平面，`agent-llm`）**：由 System 0/2 按需调用的毫秒级 `DecisionClient`（`systemone` / `chat-structured-decision` / `noop`）、`RerankClient` 以及单步 `JudgmentSpec`/`run_judgment`（100% 明确兜底或拒绝）。
- **System 2（同构慢思考与异步执行平面，`agent-core` + `agent-runtime`）**：由统一 **`ReconcileLoopKernel`** 驱动主代理（`AgentLoopEngine`）与同构子代理（`SubagentRunner` + `SubagentFrameProjector`），加上独立后台工作台 `AsyncExecutionHandler`。

三大可编排抽象：
1. **扩展点（Extension Points）**：`Capability`、`ModeSpec`、`ToolSpec`、`ToolRiskPolicy`、`AccessPolicy`、`ToolAdapter`（Local / MCP / HTTP）、`ToolGraph` / 渐进披露。
2. **决策与协调点（Decision & Reconcile Points）**：7 大 Hook 责任链（`PreTurnGuardHook`、`TurnRouterHook`、`BeforeToolHook`、`AfterToolHook`、`PreExitGateHook`、`TurnFinalizeHook`、`TurnErrorHook`）+ 步前 `StateReconciler`（内置 6 个，开放扩展）。
3. **执行与存储点（Execution & Runtime Ports）**：`ReconcileLoopKernel`、`AsyncExecutionHandler`、`ScheduleRunner` 及 `agent-runtime` 六大端口协议。

---

## 二、扩展点抽象（Extension Points）

### 2.1 运行时上下文 `AgentContext`

```python
@dataclass
class AgentContext:
    user_id: str | int
    username: str
    mode: str
    principal: Any                          # 宿主注入的身份与权限对象
    conversation_uid: str
    run_id: str
    llm: LlmRouter                          # 来自 agent-llm
    working_memory: LoopWorkingMemory = field(default_factory=LoopWorkingMemory)
    depth: int = 0
    hitl_resolution: HitlResolution | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    extras: dict[str, Any] = field(default_factory=dict)
    current_step_id: str = ""
    parent_step_id: str | None = None
    subagent_id: str | None = None
    phase: str = ""
    event_sink: EventSink | None = None

    async def emit_event(self, event_name: str, payload: dict[str, Any]) -> None: ...
    async def emit_custom_artifact(self, *, artifact_id: str, artifact_type: str, title: str = "", mode: Literal["replace", "merge", "append"] = "replace", data: dict[str, Any] | None = None, schema_version: str | None = None, metadata: dict[str, Any] | None = None) -> None: ...
```

### 2.2 能力积木 `Capability` 与模式 `ModeSpec`

```python
class Capability(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def version(self) -> str: ...
    def install(self, app: AgentRuntimeApp) -> None: ...

class AccessPolicy(Protocol):
    def check_mode_access(self, mode: str, principal: Any) -> None: ...
    def can_use_tool(self, spec: ToolSpec, ctx: AgentContext) -> bool: ...
```

### 2.3 工具注册契约与四级风险策略

```python
class ToolRiskLevel(str, Enum):  # Python 3.10+ 兼容
    READ = "read"
    SAFE_WRITE = "safe_write"
    APPROVAL_REQUIRED = "approval_required"
    FORBIDDEN = "forbidden"

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters_schema: dict[str, Any]
    handler: ToolHandler
    modes: frozenset[str] = field(default_factory=frozenset)
    risk_level: ToolRiskLevel = ToolRiskLevel.READ
    pack: str = "core"
    stage: str = ""
    cacheable: bool = False
    allowed_roles: frozenset[str] | None = None
    title: str = ""
    display_title: str = ""               # 面向终端用户的短目的标题
    hidden_in_ui: bool = False            # 内部探测步隐藏标记（经 is_hidden_in_ui 透传）
    is_meta: bool = False                 # 元工具标记（search_tools / expand_tool_access）
    concurrency_safe: bool | None = None
    concurrency_group: str | None = None
    domain: str = ""
    result_scale: Literal["single", "paged", "bounded", "none"] = "none"
    produces_entities: tuple[str, ...] = ()
    not_a_producer: bool = False
    effect: ToolDisclosureEffect | None = None
```

### 2.4 工具适配器 `ToolAdapter`（Local / MCP / HTTP）

- **`LocalToolAdapter(adapter_id, tools)`**：配合 `@local_tool` 自动生成参数 Schema 并绑定全量元数据。
- **`McpToolAdapter(*, name: str, url: str, ...)`**：Streamable HTTP / stdio MCP 客户端，通过 `tools/list` 自动发现远端工具并代理 `tools/call`（支持握手重置与会话恢复）。
- **`HttpApiToolAdapter`**：将 REST Endpoint / OpenAPI 声明式注册为 `ToolSpec`。

---

## 三、决策点抽象（System 0 七大 Hook 与 `failure_policy` 隔离）

全部 Hook 通过 `DecisionPipeline` 按 `order` 有序执行，且均声明 `failure_policy: Literal["fail_open", "fail_closed"]`（默认 `fail_open`）：

1. **`PreTurnGuardHook.evaluate(turn: TurnInput, mode: ModeSpec, ctx: AgentContext) -> GuardVerdict`**
   - `GuardAllow(enriched_signals=...)` | `GuardRefuse(error_code=..., message=...)` | `GuardSuggestMode(target_mode=..., message=...)`
2. **`TurnRouterHook.route(turn: TurnInput, mode: ModeSpec, ctx: AgentContext) -> RouteVerdict`**
   - `RouteContinue(user_directives=..., candidate_hints=...)` | `RouteDispatchAsync(...)` | `RouteDirectAnswer(...)` | `RouteHitlPause(...)`
3. **`BeforeToolHook.before_tool(call: ToolCallRequest, spec: ToolSpec | None, mode: ModeSpec, ctx: AgentContext) -> BeforeToolVerdict`**
   - `ToolProceed(override_args=...)` | `ToolShortCircuitOk(...)` | `ToolShortCircuitErr(...)` | `ToolPauseHitl(...)`
4. **`AfterToolHook.after_tool(call: ToolCallRequest, result: ToolResult, spec: ToolSpec | None, mode: ModeSpec, ctx: AgentContext) -> AfterToolOutcome`**
   - `AfterToolOutcome` 支持 `observation_text`、`extra_events: list[dict[str, Any]]`、`abort_loop`、`guidance_note`、`step_retries`、`step_status_override`、`result_summary`、`masked`、`max_observation_chars`、`pause_hitl`、`pause_finish_reason` 与 `refresh_tools`（按需触发工具集合增量解锁刷新）。
5. **`PreExitGateHook.check_exit(draft_text: str, mode: ModeSpec, ctx: AgentContext) -> ExitVerdict`**
   - `ExitAccept(final_text=...)` | `ExitForceContinue(nudge_message=...)`
6. **`TurnFinalizeHook.finalize_turn(summary: TurnSummary, turn: TurnInput, mode: ModeSpec, ctx: AgentContext) -> TurnFinalizeOutcome | None`**
   - 回合终态增强、补充卡片事件、覆盖终态输出或向 `done` 补写扩展遥测。
7. **`TurnErrorHook.on_turn_error(exc: Exception, turn: TurnInput, mode: ModeSpec, ctx: AgentContext) -> TurnErrorOutcome | None`**
   - 将未捕获运行时异常映射为标准 `error` SSE 帧并写失败审计。

---

## 四、执行点抽象与 `agent-runtime` 六大端口契约

### 4.1 水平触发控制内核与同构 `SubagentRunner`
- `ReconcileLoopKernel` 统筹主代理与 `SubagentRunner`，在 `done.telemetry` 输出终态 `phase` 与全量 `transitions` 列表（详细 6 个内置 `StateReconciler` 见第六节）。
- `SubagentRunner` 与主 Loop 共享同一内核与 `ToolGraph` / 预算 / 门禁体系，`SubagentFrameProjector` 将嵌套 `TurnPhase` 与 `step_*`/`content_*`/`chart`/`custom_artifact` 事件投影进父流。

### 4.2 `AsyncExecutionHandler` 与 `agent-runtime` 六大标准端口

| 端口协议 | 核心职责 | 内置参考实现 |
| --- | --- | --- |
| `RunStreamBroker` | 托管后台执行、单调 `seq` 写入、`afterSeq` 回放+实时订阅、显式取消与优雅停机 | `RedisStreamBroker` / `InMemoryRunBroker`（另有 `RedisRawStreamBroker` 协议无关原生经纪人） |
| `ConversationStore` | 会话 CRUD、分组、游标分页消息读取、保存滚动摘要与单事务回写异步卡片 | `InMemoryConversationStore` / `SqlAlchemyStoreSuite` |
| `TaskLedgerStore` | 异步任务状态机、阶段进度与防并发单轮唯一约束 | `InMemoryTaskLedgerStore` / `SqlAlchemyStoreSuite` |
| `ArtifactStore` | 二进制/Markdown/Excel/PDF 产物归档、隔离键校验、流式读写与 TTL 清理 | `LocalFsArtifactStore` / `InMemoryArtifactStore` |
| `ScheduleStore` | 定时任务配置持久化、分布式互斥锁防重入（`acquire_due_lock`）与运行器调度 | `ScheduleRunner` + `InMemoryScheduleStore` / `SqlAlchemyStoreSuite` |
| `AuditStore` | 回合级 `TurnAuditRecord` 与工具级 `ToolAuditRecord` 脱敏持久化 | `InMemoryAuditStore` / `SqlAlchemyStoreSuite` |

```python
class AsyncExecutionHandler(Protocol):
    @property
    def task_kind(self) -> str: ...
    async def run(
        self,
        task_uid: str,
        payload: dict[str, Any],
        ctx: AgentContext,
        progress: Callable[[str, int, str], Awaitable[None]],
    ) -> ArtifactResult: ...
```

---

## 五、端到端「搭积木」装配示例

```python
from fastapi import FastAPI
from tidaltolabs.agent_llm import LlmRouter
from tidaltolabs.agent_core import (
    AgentRuntimeApp,
    McpToolAdapter,
    ModeSpec,
    ReadOnlyPolicy,
    RiskApprovalBeforeToolHook,
    StandardRiskPolicy,
    TimeContextSuffixHook,
)
from tidaltolabs.agent_runtime import (
    AgentSessionService,
    InMemoryArtifactStore,
    InMemoryAuditStore,
    InMemoryConversationStore,
    InMemoryScheduleStore,
    InMemoryTaskLedgerStore,
    RedisStreamBroker,
)
from tidaltolabs.agent_runtime.fastapi import RequestUser, create_fastapi_router
from tidaltolabs.agent_plugins import (
    PdfCapability,
    PdfRenderClient,
    ReportCapability,
    SchedulerCapability,
)

llm = LlmRouter.from_file("config/llm.yaml")
app = AgentRuntimeApp(llm=llm)

app.register_mode(ModeSpec(name="assistant", system_prompt="你是企业智能运营助手...", risk_policy=StandardRiskPolicy()))
app.register_mode(ModeSpec(name="strict_ro", system_prompt="你是严格只读审计分析助手...", risk_policy=ReadOnlyPolicy()))
app.register_hook(RiskApprovalBeforeToolHook())
app.register_hook(TimeContextSuffixHook())
app.mount_adapter(McpToolAdapter(name="crm", url="https://crm.internal/mcp"))
# 异步启动时执行：await app.sync_adapters()

pdf_client = PdfRenderClient("http://morphdoc-server:3000")
app.register_capability(ReportCapability(pdf_client=pdf_client))
app.register_capability(PdfCapability(pdf_client=pdf_client))
app.register_capability(SchedulerCapability(schedule_store=InMemoryScheduleStore()))

service = AgentSessionService(
    app=app,
    broker=RedisStreamBroker(redis_url="redis://localhost:6379/0"),
    conversations=InMemoryConversationStore(),
    task_ledger=InMemoryTaskLedgerStore(),
    artifacts=InMemoryArtifactStore(),
    audits=InMemoryAuditStore(),
)
web = FastAPI()
web.include_router(
    create_fastapi_router(
        service,
        user_resolver=lambda req: RequestUser(user_id=req.headers.get("x-user-id", "anonymous")),
    ),
    prefix="/api/agent",
)
```

---

## 六、架构校准（`v1.0.0-beta.1` ~ `v1.0.0-beta.2`）：真 LT 状态机内核与主子代理同构

在 `v1.0.0-beta.1` 至 `v1.0.0-beta.2` 演进中，`agent-core` 完成向 **表驱动 12 态真 Level-Triggered 状态协调内核（Level-Triggered Reconcile Kernel）** 的重塑：

### 1. `ReconcileLoopKernel`（`kernel.py` / `phases.py` / `tool_batch.py`）与 6 大内置 `StateReconciler`
- **状态模型与严格跃迁**：`TurnSpec`（不可变期望规格）与 `TurnState`（当前观测单一事实源）推动 **12 态** 强类型生命周期 `TurnPhase`（`ingress` → `route` → `reconcile` → `call_llm` → `act_tools` → `exit_gate` → `synthesis` → `parked_hitl` → `finalize` → `done` / `failed` / `cancelled`），由 8 个非终态 `PhaseHandler` 显式表驱动调度（`parked_hitl` 由 `emit_finalizers_and_done` 终结收口），每次跃迁通过 `is_allowed_transition` / `validate_transition` 白名单校验并实时发射第 19 类 SSE 事件 `phase_changed`。
- **统一 `ToolBatchExecutor`（`tool_batch.py`）**：收口并行信号量限流、幂等去重、`BeforeToolHook`/`AfterToolHook`、HITL 审批阻断（跳转 `parked_hitl`）及取消/超时隔离，并通过 `AsyncIterator[SseEventFrame]` 实时流式吐出步骤与子代理过程帧。
- **步前 `reconcile` 阶段按 `order` 运行 6 个内置 `StateReconciler`**（宿主另可通过 `app.register_reconciler(...)`、`app.list_modes()` / `list_capabilities()` 与 `app.add_transition_listener(...)` 扩展与只读观测）：
  1. `ExternalMessageReconciler(order=10)`：排空并注入 `before_step` 到达的外部插话消息；
  2. `BudgetNudgeReconciler(order=15)`：根据预算剩余阈值注入定量提示（`budget_nudge`）引导模型及时收口或缩减工具调用；
  3. `ToolVisibilityReconciler(order=20)`：通过工具集合指纹比对触发重算可见工具并刷新 KV 锁定 OpenAI Schema（含 `ToolGraph` 依赖提示注解与 `extra_metadata` 双向同步）；
  4. `ContextBudgetReconciler(order=30)`：调用 `ModelCapabilityRegistry` 实时解析 `context_window`，结合 `BudgetAccount`（计入 `tools_tokens` 静态偏移）与 `compaction_helped` 执行 4 档位裁剪、防空转检查及硬限无工具降级；
  5. `ProtocolPairingReconciler(order=40)`：强制头部唯一 `system` 与 `tool_call ↔ tool_result` 严格配对修复；
  6. `ThinkingPolicyReconciler(order=50)`：结合轮次与上下文水位动态推导 `effective_enable_thinking`。

### 2. 主代理与 Subagent 内核同构（`subagent.py` + `SubagentFrameProjector`）
- 移除平行 `SubagentRunner` 循环；主循环与子代理统一构造 `TurnSpec` 并由 `ReconcileLoopKernel` 执行。
- `SubagentFrameProjector` 将子代理生命周期事件实时映射为父流 `subagent_step`、图表与自定义交付物帧。

### 3. 通用内置能力闭环
- **渐进式工具披露闭环（`tool_graph.py` + `disclosure.py`）**：`ToolGraph`、`build_tool_graph`、`ToolResultBudgetHook`、`ProgressiveDisclosureHook`、`create_search_tools_spec`、`create_expand_tools_spec` 与一行装配方法 `app.register_progressive_disclosure(...)`。
- **KV 友好时间后缀与文本围栏**：`TimeContextSuffixHook`（`hooks.py`）与 `TextSanitizer` / `fenced_block`（`sanitizer.py`）；出口守卫提供 `ReplyLanguageExitGateHook`、`UnfinishedTenseExitGateHook`（`egress_guards.py`）与 `OutputRetryPolicy` / `StructuredFallbackBuilder`（`output_guard.py`）。