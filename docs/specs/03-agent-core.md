# 03 · 核心控制平面骨架规范（`agent-core` 与 `agent-runtime` 端口契约）

> 对应子仓：`TidaltoLabs/agent-core`（层级 `L1`） + `TidaltoLabs/agent-runtime`（层级 `L1`）
> 发布包：`tidaltolabs-agent-core`（`tidaltolabs.agent_core`）与 `tidaltolabs-agent-runtime`（`tidaltolabs.agent_runtime`）

## 一、核心设计思想：基于控制平面的「三点抽象」

`agent-core` 把一个生产级 Agent 拆解为彼此正交的三层骨架与三大标准抽象，使新项目只需「注册能力 + 挂载规则 + 注入端口」，像搭积木一样开箱跑通：

- **System 0（控制平面，`agent-core`）**：确定性规则、权限、上下文预算、KV 前缀保护与五段生命周期裁决。
- **System 1（快速决策平面，`agent-llm`）**：由 System 0 决策点按需调用的毫秒级 `DecisionClient`（`systemone` / `chat-structured-decision` / `noop`）与 `RerankClient`，100% Fail-Open，永远不取代主控制流。
- **System 2（慢思考执行平面，`agent-core` + `agent-runtime`）**：主 ReAct 循环 `AgentLoopEngine`、深度=1 分治 `SubagentRunner`、及后台异步执行点 `AsyncExecutionHandler`。

三大可编排抽象：
1. **扩展点（Extension Points）**：`Capability`、`ModeSpec`、`ToolSpec`、`ToolRiskPolicy`、`ToolAdapter`（Local / MCP / HTTP）。
2. **决策点（Decision Points）**：System 0 五大 Hook 责任链（`PreTurnGuardHook`、`TurnRouterHook`、`BeforeToolHook`、`AfterToolHook`、`PreExitGateHook`）。
3. **执行点（Execution Points）**：`AgentLoopEngine`、`SubagentRunner`、`AsyncExecutionHandler`、`ScheduledJobHandler` 及底层持久化/流式端口。

---

## 二、扩展点抽象（Extension Points）

### 2.1 运行时上下文 `AgentContext`

```python
@dataclass
class AgentContext:
    user_id: str | int
    username: str
    mode: str
    principal: Any                          # 宿主注入的身份与权限对象（如 Role/Scope/DataDomains）
    conversation_uid: str
    run_id: str
    llm: LlmRouter                          # 来自 agent-llm，提供 chat / decision / embedding / rerank
    working_memory: LoopWorkingMemory       # 本轮确定性工作记忆与熔断器
    metadata: dict[str, Any] = field(default_factory=dict)  # 宿主透传参数（如 task_intent / hitl_selection）
    extras: dict[str, Any] = field(default_factory=dict)    # 插件间共享状态（如本轮已建异步任务集合）
```

### 2.2 能力积木 `Capability` 与模式 `ModeSpec`

```python
class Capability(Protocol):
    """标准能力积木：一次 install 同时向控制平面注入工具、决策 Hook、执行器与后缀指引。"""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    def install(self, app: AgentRuntimeApp) -> None: ...


class AccessPolicy(Protocol):
    def check_mode_access(self, mode: str, principal: Any) -> None: ...
    def can_use_tool(self, spec: ToolSpec, ctx: AgentContext) -> bool: ...


@dataclass(frozen=True)
class ModeSpec:
    name: str                               # 任意模式名，如 "default" / "data" / "ops" / "research"
    system_prompt: str | Callable[[AgentContext], str]  # 静态前缀系统提示词（严禁写入易变数据！）
    access_policy: AccessPolicy | None = None
    risk_policy: ToolRiskPolicy | None = None
    model_slots: dict[str, str] = field(default_factory=lambda: {
        "main": "chat.main",
        "subagent": "chat.subagent",
        "compactor": "chat.compactor",
        "guard_decision": "decision.guard",
        "router_decision": "decision.router",
    })
    default_max_steps: int = 16
    context_window_budget: int = 128_000
    allow_subagent: bool = True
```

### 2.3 工具注册契约与四级风险策略

```python
class ToolRiskLevel(StrEnum):
    READ = "read"                         # 只读查询，直接放行
    SAFE_WRITE = "safe_write"             # 低风险可逆写入（如保存草稿、打标）
    APPROVAL_REQUIRED = "approval_required"  # 高风险写操作（如建定时任务、外部变更），需经 HITL 确认
    FORBIDDEN = "forbidden"               # 物理禁止注册/调用


class ToolRiskPolicy(Protocol):
    def validate_registration(self, spec: ToolSpec) -> None: ...
    def check_execution(self, spec: ToolSpec, args: dict[str, Any], ctx: AgentContext) -> RiskVerdict: ...
    # RiskVerdict: "allow" | "require_approval" | "deny"


class ReadOnlyPolicy:
    """内置严格只读策略（兼容类似数据中台安全基线）：只放行 READ 并拦截写动词前缀工具名。"""
    ...


@dataclass(frozen=True)
class ToolSpec:
    name: str
    modes: frozenset[str]                 # 允许可见的 mode 集合；为空表示全模式可见
    description: str
    parameters_schema: dict[str, Any]
    handler: Callable[[dict[str, Any], AgentContext], Awaitable[ToolResult]]
    risk_level: ToolRiskLevel = ToolRiskLevel.READ
    pack: str = "core"                    # 用于 System 1 ToolPack 瘦身分组
    stage: str = ""                       # 可选阶段标签（如 resolve_entity / discover / execute / deliver）
    cacheable: bool = False               # 同参幂等只读工具可在本轮工作记忆中命中复用
    allowed_roles: frozenset[str] | None = None
```

### 2.4 工具适配器 `ToolAdapter`（无缝挂载本地函数、MCP Server、外部 HTTP API）

```python
class ToolAdapter(Protocol):
    @property
    def adapter_id(self) -> str: ...
    async def discover_tools(self, ctx: AgentContext | None = None) -> list[ToolSpec]: ...
    async def aclose(self) -> None: ...
```

`agent-core` 内置三类适配器：
1. **`LocalToolAdapter`**：基于异步 Python 函数与类型注解自动生成 JSON Schema 的装饰器工具。
2. **`McpToolAdapter`**：封装通用 Streamable HTTP / stdio MCP 客户端，通过 `tools/list` 自动发现远端工具、映射为 `ToolSpec` 并代理执行 `tools/call`（支持透传用户凭证头或静态服务令牌）。
3. **`HttpApiToolAdapter`**：将 REST Endpoint / OpenAPI Operation 声明式注册为 `ToolSpec`，内置超时、请求头模板与响应裁剪。

---

## 三、决策点抽象（System 0 五大 Hook 责任链）

主循环内部绝不写业务 `if/else`；一切控制流裁决均通过有序 `DecisionPipeline` 完成。每个 Hook 均接收 `AgentContext`（可按需调用 `ctx.llm.decision(...)` 或 `ctx.llm.rerank(...)`）。

```mermaid
flowchart LR
    U["用户请求 TurnInput"] --> H1["1. PreTurnGuardHook<br/>准入 / 注入 / 跨模式 / System 1 Signals"]
    H1 -->|ALLOW| H2["2. TurnRouterHook<br/>快车道 / 直连异步任务 / 主循环指引"]
    H2 -->|MAIN_LOOP| Loop["System 2 AgentLoopEngine"]
    Loop -->|tool_call| H3["3. BeforeToolHook<br/>读缓存 / 视角护栏 / 重试拦截 / HITL审批"]
    H3 -->|PROCEED| Exec["ToolRegistry.dispatch"]
    Exec --> H4["4. AfterToolHook<br/>工作记忆 / CircuitBreaker / 证据抽取"]
    H4 --> Loop
    Loop -->|model stop| H5["5. PreExitGateHook<br/>出图保底 / 单轮任务去重 / 输出脱敏"]
    H5 -->|ACCEPT| Done["持久化 & SSE done"]
```

### 3.1 五大 Hook 协议与强类型裁决联合体

```python
# 1. PreTurnGuardHook：回合前置安全与范围守门
GuardVerdict = Union[
    GuardAllow(enriched_signals=dict),        # 放行并注入上下文信号（如 System 1 多维判定）
    GuardRefuse(error_code=str, message=str), # 直接礼貌拒答并结束回合
    GuardSuggestMode(target_mode=str, message=str), # 提示跨模式切换
]

class PreTurnGuardHook(Protocol):
    order: int
    async def evaluate(self, turn: TurnInput, ctx: AgentContext) -> GuardVerdict: ...


# 2. TurnRouterHook：执行路径路由与轮前增强
RouteVerdict = Union[
    RouteContinue(user_directives=list[str], candidate_hints=dict), # 继续走主 Loop，Append-Only 注入 user 后缀
    RouteDispatchAsync(task_kind=str, payload=dict, immediate_reply=str), # 绕过主 Loop 直接提交异步任务（如确定性导出/报告）
    RouteDirectAnswer(content=str, artifacts=list), # 零推理直接回答（如能力盘点/快捷指令）
    RouteHitlPause(request=HitlRequestPayload),    # 轮前直接发起交互确认
]

class TurnRouterHook(Protocol):
    order: int
    async def route(self, turn: TurnInput, ctx: AgentContext) -> RouteVerdict: ...


# 3. BeforeToolHook：每次工具执行前拦截
BeforeToolVerdict = Union[
    ToolProceed(override_args=dict | None),
    ToolShortCircuitOk(observation=str, summary=dict),    # 读缓存命中复用
    ToolShortCircuitErr(error_code=str, hint=str),       # 视角护栏 / 重复失败拦截 / 局部熔断阻断
    ToolPauseHitl(request=HitlRequestPayload),           # 高风险操作人工审批暂停
]

class BeforeToolHook(Protocol):
    order: int
    async def before_tool(self, call: ToolCallRequest, ctx: AgentContext) -> BeforeToolVerdict: ...


# 4. AfterToolHook：工具执行后处理、熔断与证据提取
@dataclass
class AfterToolOutcome:
    observation_text: str                      # 喂回模型的精简/脱敏文本
    extra_events: list[AgentEvent] = field(default_factory=list)  # 提取的 chart / evidence_table 等事件
    abort_loop: bool = False                   # 若触发全局熔断则立即跳出工具循环触发收口
    abort_reason: str | None = None
    guidance_note: str | None = None           # 注入下一轮的纠偏指引

class AfterToolHook(Protocol):
    order: int
    async def after_tool(self, call: ToolCallRequest, result: ToolResult, ctx: AgentContext) -> AfterToolOutcome: ...


# 5. PreExitGateHook：模型准备退出前质量门控与安全收口
ExitVerdict = Union[
    ExitAccept(final_text=str),                # 验收通过（可附带输出脱敏变换）
    ExitForceContinue(nudge_message=str),      # 打回主 Loop 补充（如未完成必需图表/格式），受最大返工次数限制
]

class PreExitGateHook(Protocol):
    order: int
    async def check_exit(self, draft_text: str, ctx: AgentContext) -> ExitVerdict: ...
```

---

## 四、执行点抽象与上下文治理（System 2 + `agent-runtime`）

### 4.1 KV 前缀不变性与三层上下文压缩（`ContextGovernance`）

这是保证长程多轮对话高缓存命中率与低成本的核心纪律，直接内建在 `agent-core` 内核：
1. **不可变前缀（Immutable Prefix）**：`messages[0]`（静态 `system` Prompt）与静态 `tools` Schema 在整轮内字节级锁定，绝不原地覆写历史消息。
2. **Append-Only 后缀**：时间锚点、路由指引、预算提醒、钉住工作记忆（`LoopWorkingMemory.render_pinned_notes()`）与 HITL 选择回执全部附着在当轮末条 `user` 消息后缀。
3. **三层压缩阶梯**：
   - **Layer 1a 单次输出截断**：超限工具结果结构化截断；
   - **Layer 1b 高水位微压缩**：仅当估算 Token 超过高水位（如 `80K` / `128K` 窗口）时，才批量把早期轮次的 `role=tool` 消息替换为紧凑存根；
   - **Layer 2 跨轮滚动摘要**：历史消息超阈值时调用 `chat.compactor` 槽位（失败时回退零依赖确定性摘要）；
   - **Layer 3 溢出熔断**：发送前防超窗兜底压窄。

### 4.2 `SubagentRunner`（深度硬锁=1 分治执行点）

- 深度锁定 `max_depth=1`，子注册表自动剔除自身委派工具防止递归爆炸。
- 执行前可选调用 `ctx.llm.decision("decision.router")` 对 `ToolSpec.pack` 做相关性裁剪（Recall 优先，任意异常 100% Fail-Open 回退全量可用工具）。
- 隔离上下文独立跑完短 Loop，实时向父流透传 `subagent_step` 事件，仅把提炼后的结构化结论喂回父上下文。

### 4.3 `AsyncExecutionHandler` 与 `agent-runtime` 端口契约

为了支持专项报告、全量导出、定时任务等耗时操作**不阻塞主对话聊天锁**，并能在多 Worker 部署下无缝刷新续流，`agent-runtime` 定义五项标准端口（`Protocol`），由宿主提供存储实现（默认附带内存 / Redis / SQLAlchemy 参考适配器）：

| 端口协议 | 核心职责 | 内置参考实现 |
| --- | --- | --- |
| `RunStreamBroker` | 托管后台 `asyncio.Task`、按单调 `seq` 写入事件流、支持 `afterSeq` 历史回放+实时订阅、显式取消与优雅停机 | `RedisStreamBroker` + `InMemoryRunBroker`（自动降级） |
| `ConversationStore` | 会话 CRUD、分组、游标分页消息读取、保存滚动摘要与单事务回写异步交付卡片 | `InMemoryConversationStore`（+ 可选 SQLAlchemy 基类） |
| `TaskLedgerStore` | 异步任务状态机（`queued -> running -> succeeded/failed/cancelled/interrupted`）、阶段进度与防并发单轮唯一约束 | `InMemoryTaskLedgerStore`（+ 可选 SQLAlchemy 基类） |
| `ArtifactStore` | 二进制/Markdown/Excel/PDF 产物归档、私有隔离前缀、TTL 过期清理与流式代理读取 | `LocalFsArtifactStore` / `S3ArtifactStore` |
| `ScheduleStore` | 定时任务配置持久化、分布式互斥锁防重入（`acquire_due_lock`）、执行记录回写 | `AsyncioScheduleLoop` + `ScheduleStore` Port |

```python
class AsyncExecutionHandler(Protocol):
    """异步后台任务执行点（Report / Export / 后台批处理统一实现此接口）。"""

    @property
    def task_kind(self) -> str: ...  # 如 "deep_report" / "data_export" / "scheduled_digest"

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

以下示例展示新项目如何仅用几十行装配代码，同时接通 **外部 MCP、深度专项报告、带人工审批的定时任务** 与 **严格只读兼容模式**：

```python
from fastapi import FastAPI, Request
from tidaltolabs.agent_llm import LlmRouter
from tidaltolabs.agent_core import (
    AgentRuntimeApp,
    ModeSpec,
    McpToolAdapter,
    ReadOnlyPolicy,
    RiskApprovalBeforeToolHook,
    StandardRiskPolicy,
)
from tidaltolabs.agent_runtime import (
    AgentSessionService,
    InMemoryArtifactStore,
    InMemoryConversationStore,
    InMemoryScheduleStore,
    InMemoryTaskLedgerStore,
    RedisStreamBroker,
)
from tidaltolabs.agent_runtime.fastapi import RequestUser, create_fastapi_router
from tidaltolabs.agent_plugins.pdf import PdfCapability, PdfRenderClient
from tidaltolabs.agent_plugins.report import ReportCapability
from tidaltolabs.agent_plugins.scheduler import SchedulerCapability

# 1. 初始化统一模型路由（Chat / Decision / Embedding / Rerank）
llm = LlmRouter.from_file("config/llm.yaml")

# 2. 创建控制平面核心应用
app = AgentRuntimeApp(llm=llm)

# 3. 注册业务模式、风险 Hook 与外部 MCP 工具
app.register_mode(ModeSpec(
    name="assistant",
    system_prompt="你是企业智能运营助手...",
    risk_policy=StandardRiskPolicy(),     # 允许 READ / SAFE_WRITE，且 APPROVAL_REQUIRED 触发 HITL 确认卡
))
app.register_mode(ModeSpec(
    name="strict_ro",
    system_prompt="你是严格只读审计分析助手...",
    risk_policy=ReadOnlyPolicy(),         # 物理锁定只读，任何写操作禁止注册与调用
))
app.register_hook(RiskApprovalBeforeToolHook())
app.mount_adapter(McpToolAdapter(adapter_id="crm", url="https://crm.internal/mcp"))
# 异步启动时执行：await app.sync_adapters()

# 4. 像搭积木一样装配官方能力插件与自定义 System 0 规则
pdf_client = PdfRenderClient("http://report-pdf-service:3000")
schedule_store = InMemoryScheduleStore()
app.register_capability(ReportCapability(pdf_client=pdf_client))
app.register_capability(PdfCapability(pdf_client=pdf_client))
app.register_capability(SchedulerCapability(schedule_store=schedule_store))  # 创建任务自动走 HITL 审批
app.register_hook(MyCustomComplianceGuardHook(order=10))                      # 挂载自定义 System 0 护栏规则

# 5. 装配有状态会话服务门面并一键暴露与 @tidaltolabs/agent-client 对齐的 REST/SSE 路由
service = AgentSessionService(
    app=app,
    broker=RedisStreamBroker(redis_url="redis://localhost:6379/0"),
    conversations=InMemoryConversationStore(),
    task_ledger=InMemoryTaskLedgerStore(),
    artifacts=InMemoryArtifactStore(),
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

### 各插件在 System 0/1/2 中的挂载解剖
- **`ReportCapability.install(app)`**：
  1. 向 `ToolRegistry` 注册 `delegate_deep_report`（`risk_level=READ`）；
  2. 向 `TurnRouterHook` 注册 `ReportFastRouteHook`（匹配「生成专项报告」等触发词直接 `RouteDispatchAsync("deep_report")`）；
  3. 向 `AfterToolHook` / `PreExitGateHook` 注册 `SingleReportPerTurnGateHook`（记录单轮委派并拦截空口承诺）；
  4. 向 `AsyncExecutionHandler` 注册 `DeepReportExecutor` 4 阶段无业务状态报告流水线（规划 → 取证 → 成稿 → 围栏净化与可选 PDF 导出）。
- **`SchedulerCapability.install(app)`**：
  1. 向 `ToolRegistry` 注册 `schedule_list_jobs`（`READ`）与 `schedule_create_job` / `schedule_toggle_job`（`APPROVAL_REQUIRED`）；
  2. `StandardRiskPolicy` 配合 `RiskApprovalBeforeToolHook` 在 `BeforeToolHook` 自动为 `APPROVAL_REQUIRED` 弹出 `hitl_request(kind="approval")` 确认卡，用户提交 `HitlResolution` 批准后才落库 `ScheduleStore`；
  3. 定时到期时，`ScheduleRunner` 通过 `build_headless_schedule_trigger` 以 `headless=True` 模式触发 `app.run_turn(...)` 执行无头巡检。

---

## 架构校准（v1.0.0-beta.1）：水平触发状态协调内核与主子代理同构

在 `v1.0.0-beta.1` 里程碑中，`agent-core` 完成从“固定顺序循环”向 **Kubernetes 水平触发状态协调内核（Level-Triggered Reconcile Kernel）** 的重构，使主代理、`Subagent` 与多模式调度共享唯一状态机内核，并进一步收敛零业务依赖的通用宿主防线：

### 1. 水平触发状态协调内核（`kernel.py`）
- **不可变期望规格 `TurnSpec` + 可变当前观测状态 `TurnState`**：将轮次运行抽象为连续收敛周期，彻底消解深嵌套 `if/else` 控制流；
- **11 态强类型生命周期 `TurnPhase`**（`ingress` → `route` → `reconcile` → `call_llm` → `act_tools` → `exit_gate` → `parked_hitl` → `finalize` → `done` / `failed` / `cancelled`）与标准 `TransitionRecord` 跃迁日志；
- **5 大内置 `StateReconciler` + 开放扩展点**：内置前置注入/预算控制、推理决策、工具批量执行、出口门禁与终态收口协调器；业务宿主或能力插件可通过 `app.register_reconciler(...)` 与 `app.add_transition_listener(...)` 无侵入扩展状态推进与追踪观测，`done.telemetry` 自动携带 `phase` 与完整 `transitions` 列表透传至 `agent-runtime` 快照及 `@tidaltolabs/agent-state` 前端归约器。

### 2. 主代理与 Subagent 内核同构（`subagent.py` + `SubagentFrameProjector`）
- 删除早期版本 `SubagentRunner` 中平行维护的第二套 ReAct 循环；
- `SubagentRunner` 改为构造面向子目标的 `TurnSpec` 并交由同一 `ReconcileLoopKernel` 驱动执行，通过 `SubagentFrameProjector` 将嵌套 `TurnPhase` / `step_*` 帧映射为父会话作用域的 `subagent_step` 流事件；`AgentLoopEngine` 与 `SubagentRunner` 共享工具图、预算、出口门禁、错误隔离与状态追踪全部能力。

### 3. 通用扩展积木收敛
- **4 档位上下文预算体系（`compaction.py`）**：`BudgetAccount` 将静态 `tools_schema` token 计入分母，配合 `decide_budget_tier` 实现 4 档分级收敛及 `compaction_helped(before, after, min_gain)` 防空转判据；
- **渐进工具披露完整闭环（`tool_graph.py` + `disclosure.py` + `app.register_progressive_disclosure()`）**：内置 `ToolGraph`、`ProgressiveDisclosureHook`、`ToolResultBudgetHook` 以及 `search_tools` / `expand_tool_access` 元工具工厂；
- **KV 友好日历后缀与错误隔离（`hooks.py`）**：提供追加至消息流尾部的 `TimeContextSuffixHook`（保护前缀 KV Cache 命中并消除相对星期幻觉），所有决策点 Hook 统一按 `failure_policy`（`fail_open` / `fail_closed`）执行隔离。
