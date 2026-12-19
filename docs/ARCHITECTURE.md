# 生态架构说明

本文档描述 `agent-kit` 所聚合的 8 个子仓库（覆盖 Python 服务端生态与 TypeScript 前端无头 SDK 及参考样板）的分层架构、水平触发控制平面协同边界、与 `TidaltoLabs/markdown-kit` 的协作原则以及下游宿主的消费模式。完整跨包接口不变量见 [跨包接缝契约总表](SEAMS.md)。

## 一、设计总原则

1. **Server-Driven 核心定位**：Agent 核心推理、工具调度、上下文压缩、权限隔离、后台长任务与断点续流全部运行在 Python 服务端；无论是 Web 管理后台、独立对话应用还是未来桌面端，均通过服务端驱动（Server-Driven）接入，不在前端重复实现编排逻辑。
2. **水平触发同构控制平面（IoC + Level-Triggered Kernel）**：`agent-core` 经 `ReconcileLoopKernel` 将每轮运行建模为不可变 `TurnSpec` 与可观测 `TurnState` 之间的连续状态收敛（`TurnPhase` 12 态）；主代理与 `Subagent` 共享同一执行内核，一切领域词表、权限、路由、工具与插件全部正交注入，零业务硬编码。
3. **前端逻辑与视图彻底解耦**：`agent-web-core` 只提供无头（Headless）SSE 客户端与 `TurnViewState` 事件归约状态机；界面展示由各产品自由定制，`agent-web-demo` 仅提供 Vue 3 参考样板仓（不发包）。
4. **与 `markdown-kit` 正交复用**：富文本流式渲染、ECharts YAML 围栏校验、Mermaid 引号保护、主题系统与 `morphdoc` 分页 PDF 打印直接消费 `TidaltoLabs/markdown-kit` 公开包，不在 `agent-kit` 内重复建设。

## 二、子仓分层拓扑（`L0 -> L1 -> L2 -> Demo`）

| 层级 | 仓库名 | 运行时 | 公开包 | 核心职责与依赖边界 |
| --- | --- | --- | --- | --- |
| **L0** | `agent-protocol` | Python + TS | `tidaltolabs-agent-protocol`<br/>`@tidaltolabs/agent-protocol` | 跨语言同源契约：Canonical 消息块、SSE v1 19 类事件帧（含 `phase_changed`）、`TurnPhase`（12 态）/`ALLOWED_TRANSITIONS`/`TransitionRecord`/`TurnSnapshot`、双审计模型与黄金夹具 |
| **L0** | `agent-llm` | Python | `tidaltolabs-agent-llm` | 类 `pi-ai` 通用模型对接层：`Wire API × Provider × ModelSpec + Slot`、声明式 `ModelCapabilityRegistry`、单步判断契约 `JudgmentSpec`/`run_judgment`、传输退避与截断重试、`probe_context_window` |
| **L0** | `safe-sql` | Python | `tidaltolabs-safe-sql` | 零强依赖参数化 SQL 固定查询安全库：受限 JSON Schema 校验、`#{name}` 字面量渲染、报错脱敏摘要、26 条黄金契约与可选 `sqlglot`（`[ast]`）静态沙箱 |
| **L1** | `agent-core` | Python | `tidaltolabs-agent-core` | 水平触发同构控制平面：`ReconcileLoopKernel`（8 个非终态 `PhaseHandler` + `ToolBatchExecutor`）、6 大步前 `StateReconciler`、主子代理同构 `SubagentFrameProjector`、7 大 Hook（`failure_policy` 隔离）、`ToolGraph`/渐进披露、4 档位预算与 `TimeContextSuffixHook` |
| **L1** | `agent-runtime` | Python | `tidaltolabs-agent-runtime`<br/>`tidaltolabs-agent-runtime-fastapi`<br/>`tidaltolabs-agent-runtime-sqlalchemy` | 无表微内核三拆：核心包（Coordinator/微端口/Redis SSE/HITL/调度，零 ORM/Web 依赖）、FastAPI 16 路由适配包、SQLAlchemy 宿主异构表映射与标准 7 表包 |
| **L1** | `agent-web-core` | TypeScript | `@tidaltolabs/agent-client`<br/>`@tidaltolabs/agent-state` | 零 UI 框架依赖：SSE 断线重连客户端、`TurnViewState` 19 类归约机（含实时 `phase_changed` 轨迹、`getVisibleSteps()`、`hydrateTurnState()`）、`ConversationSessionController`、`TaskBoardController` |
| **L2** | `agent-plugins` | Python | `tidaltolabs-agent-plugins`<br/>`tidaltolabs-agent-eval` | 官方可插拔 extras（`report`/`excel`/`pdf`/`scheduler`/`eval`/`im`/`gateway`/`safety`，PEP 562 懒导出剥离顶层 runtime 强依赖）与零 runtime 依赖独立评测包 `tidaltolabs-agent-eval` |
| **Demo** | `agent-web-demo` | Vue 3 | 不发包（私有样板） | 参考样板工程（已对齐 `1.0.0` 与 `markdown-kit@0.8.1`）：SSE 吐字、断流/冷启动续流、7 大交互场景、行内 Token 渲染与流式表格直出 |

```mermaid
flowchart TB
    subgraph S0["System 0 · 控制平面与水平触发协调 (agent-core)"]
        Ext["扩展点: Capability / ModeSpec / ToolRegistry / AccessPolicy / ToolGraph"]
        Hooks["七大 Hook (failure_policy): PreTurnGuard -> TurnRouter -> BeforeTool -> AfterTool -> PreExitGate -> TurnFinalize -> TurnError"]
        Reconcilers["六步前 StateReconciler: ExternalMessage -> BudgetNudge -> ToolVisibility -> ContextBudget -> ProtocolPairing -> ThinkingPolicy"]
    end

    subgraph S1["System 1 · 模型路由与判断原语 (agent-llm)"]
        Dec["DecisionClient + Chat/Embedding/Rerank + ModelCapabilityRegistry"]
        Judg["JudgmentSpec / run_judgment + RetryPolicy"]
    end

    subgraph S2["System 2 · 同构执行内核与运行时 (agent-core + agent-runtime + agent-plugins)"]
        Kernel["ReconcileLoopKernel (主 Loop & SubagentFrameProjector 同构)"]
        Async["Plugins 8 大能力: report / excel / pdf / scheduler / eval / im / gateway / safety"]
        Broker["TurnRunner + TurnLifecycleCoordinator + RunStreamBroker + 显式窄端口 / TurnSnapshot"]
    end

    subgraph Web["前端无头与生态层"]
        WebCore["agent-web-core (AgentClient + TurnViewState)"]
        Demo["agent-web-demo (Vue 3 样板)"]
        MdKit["TidaltoLabs/markdown-kit (echarts / mermaid / morphdoc / stream)"]
    end

    Hooks -. "判断/分流/复核" .-> Judg
    Hooks -. "毫秒级路由" .-> Dec
    Reconcilers -. "窗口查询" .-> Dec
    S0 --> Kernel
    Kernel --> Broker
    Async --> Kernel
    Async --> Broker
    Broker --> WebCore
    WebCore --> Demo
    MdKit -. "PyPI 校验 & morphdoc PDF" .-> Async
    MdKit -. "前端图文渲染" .-> Demo
```

## 三、跨生态协作边界

| 能力域 | 归属仓库 | 说明 |
| --- | --- | --- |
| ECharts 围栏校验、AI 图表工具、流式渲染、主题、`morphdoc` 分页与 PDF 打印 | `TidaltoLabs/markdown-kit` | `agent-plugins[report,pdf]` 与 `agent-web-demo` 直接通过包管理消费 |
| 多模型路由、`JudgmentSpec`、水平触发同构编排、SSE 续流、安全闸、固定查询验证 | `TidaltoLabs/agent-kit` | 提供协议、控制平面内核、运行时端口、`safe-sql` 与 8 大通用插件 |
| 具体业务数据源、私有组织权限、业务领域词典、定制产品 UI | 下游业务宿主仓 | 作为插件、Hook 与 `ModeSpec` 注入 `agent-core` |

## 四、演进路线与当前阶段

1. **Phase 0–3 & `v1.0.0-beta.1`（已发布基线）**：完成 8 仓首轮发版与水平触发重构首次预发布上线（`1.0.0b1` / `beta` dist-tag）。
2. **`v1.0.0-beta.2` → `v1.0.0-beta.3`（全仓统一版本号 · 已发布基线）**：基于 `beta.1` 全量源码审计完成 `A01` 真 LT 表驱动内核（8 个非终态 `PhaseHandler` + 12 态 `TurnPhase` + 第 19 类 `phase_changed`）、跨仓安全/并发/接缝加固、`safe-sql` 并入统一 `1.0.0b2`/`1.0.0b3` 预发布线与 `agent-web-demo` 对齐，并在 `v1.0.0-beta.3` 全生态统一启用 PyPI OIDC PEP 740 Provenance 与 wheel 烟雾 `--refresh` 校验后拓扑发布上线。
3. **`v1.0.0-beta.4` → `v1.0.0-rc.3`（全生态拆包、四维正交微内核与 API 冻结 · 已发布基线）**：完成 `A02`–`A08` 全系列演进——多模型四层装配、RC API 大清扫、Excel/Report/HITL 工业级全链路、`agent-runtime` 无表微内核与单仓多包拆分（3 包 + 独立 `agent-eval`）、直驱 `TurnRunner` 与三窄端口、三模式存量自有表适配、跨仓依赖 `<2.0` 上界与 `"sideEffects": false`。
4. **`v1.0.0` · 正式版 GA（上一稳定基线）**：经 `huanxi-menagement`、`big-data-project`、`MorphDoc` 三方宿主验收签字 Go，全 8 仓 / 12 公开包（9 PyPI + 3 npm `latest`）完成纯稳定版三矩阵隔离实测并正式切正发布。
5. **`v1.1.0-rc.1` · 架构纯化与真实故障淬火（当前候选中）**：基于外部审计 `R01`（73/100）与 `A09`（`D29`–`D36` / `M29`–`M33`），清零全部 14 项 P0 缺陷、移除 4 处垫片与 `AgentSessionService`、落地协议单一 Schema 源、外置模型目录、`ExecutionProfile`/`PromptCatalog`、插件分层与 `entry_points`/Config 对象、真 Redis 7 / PG 16 容器门禁（`pnpm run check:infra`），`R02` 复审提升至 **88/100**（详见 [R02](reviews/R02-v1-1-post-refactor-reaudit.md)）。

## 五、详细规格与契约索引

- [跨包接缝契约总表（Seam Contracts）](SEAMS.md)
- [01 · 跨语言通信与事件协议 (`agent-protocol`)](specs/01-agent-protocol.md)
- [02 · 多协议模型与统一决策路由层 (`agent-llm`)](specs/02-agent-llm.md)
- [03 · 核心控制平面骨架 (`agent-core` 与 `agent-runtime` 端口契约)](specs/03-agent-core.md)