# 生态架构说明

本文档描述 `agent-kit` 所聚合的 8 个子仓库（覆盖 Python 服务端生态与 TypeScript 前端无头 SDK 及参考样板）的分层架构、System 0 / 1 / 2 三层控制平面协同边界、与 `TidaltoLabs/markdown-kit` 的协作原则以及下游宿主的消费模式。

## 一、设计总原则

1. **Server-Driven 核心定位**：Agent 核心推理、工具调度、上下文压缩、权限隔离、后台长任务与断点续流全部运行在 Python 服务端；无论是 Web 管理后台、独立对话应用还是未来桌面端，均通过服务端驱动（Server-Driven）接入，不在前端重复实现编排逻辑。
2. **控制平面反转（IoC）**：`agent-core` 仅固化通用的控制平面与执行引擎，一切业务领域词表、数据源查询、权限矩阵、提示词模板均通过**扩展点、决策点、执行点**三大抽象注入，框架内部零业务硬编码。
3. **前端逻辑与视图彻底解耦**：`agent-web-core` 只提供无头（Headless）SSE 客户端与事件归约状态机；界面展示由各产品自由定制，`agent-web-demo` 仅提供 Vue 3 参考样板仓（不发包）。
4. **与 `markdown-kit` 正交复用**：富文本流式渲染、ECharts YAML 围栏校验、Mermaid 引号保护、主题系统、浏览器分页与 PDF 打印能力直接消费 `TidaltoLabs/markdown-kit` 公开包，不在 `agent-kit` 内重复建设。

## 二、子仓分层拓扑（`L0 -> L1 -> L2 -> Demo`）

| 层级 | 仓库名 | 运行时 | 公开包 | 核心职责与依赖边界 |
| --- | --- | --- | --- | --- |
| **L0** | `agent-protocol` | Python + TS | `tidaltolabs-agent-protocol`<br/>`@tidaltolabs/agent-protocol` | 跨语言同源契约：Canonical 消息块、SSE v1 事件帧、Task/HITL/Telemetry Schema 与黄金夹具 |
| **L0** | `agent-llm` | Python | `tidaltolabs-agent-llm` | 类 `pi-ai` 通用模型对接层：以「Wire API × Provider × ModelSpec + Slot」三层统一纳管 `chat` / `decision` / `embedding` / `rerank` |
| **L0** | `safe-sql` | Python | `tidaltolabs-safe-sql` | 多方言只读 SQL AST 守卫、只读约束改写、自愈报错提示与安全标识符引用基础库 |
| **L1** | `agent-core` | Python | `tidaltolabs-agent-core` | 三层控制平面骨架：System 0 规则/扩展/五大 Hook 决策点、KV 前缀保鲜、3 层上下文压缩、System 2 Loop / Subagent、MCP/HTTP 工具适配 |
| **L1** | `agent-runtime` | Python | `tidaltolabs-agent-runtime` | 跨 Worker SSE 断点续流（Redis Stream + 内存降级）、Conversation/TaskLedger/Artifact/Schedule Port 协议与停机治理 |
| **L1** | `agent-web-core` | TypeScript | `@tidaltolabs/agent-client`<br/>`@tidaltolabs/agent-state` | 零 UI 框架依赖：SSE 断线重连与 `afterSeq` 续流客户端、`TurnViewModel` 状态归约机、`TaskBoardController` |
| **L2** | `agent-plugins` | Python | `tidaltolabs-agent-plugins` | 可插拔官方能力插件（多 extras）：`[report]` 四阶段专项报告、`[excel]` 流式导出、`[pdf]` PDF 客户端、`[scheduler]` 定时任务、`[eval]` 黄金评测 |
| **Demo** | `agent-web-demo` | Vue 3 | 不发包（私有样板） | 最小可运行参考工程：SSE 吐字、F5 断流续流、思考/工具/Subagent 卡片折叠、HITL 点选、任务空间与 `markdown-kit` 联动 |

```mermaid
flowchart TB
    subgraph S0["System 0 · 控制平面 (agent-core)"]
        Ext["扩展点: Capability / ModeSpec / ToolRegistry / RiskPolicy"]
        Hooks["决策点: PreTurnGuard -> TurnRouter -> BeforeTool -> AfterTool -> PreExitGate"]
        Mem["上下文治理: KV 前缀保鲜 (Append-Only) + WorkingMemory + 3层压缩"]
    end

    subgraph S1["System 1 · 标准决策层 (agent-llm)"]
        Dec["DecisionClient: systemone 协议 / chat-structured-decision 降级 / noop"]
        Ret["EmbeddingClient + RerankClient (语义记忆与召回精排)"]
    end

    subgraph S2["System 2 · 执行层 (agent-core + agent-runtime + agent-plugins)"]
        Loop["AgentLoopEngine (ReAct 主循环 + 预算收敛 + 无工具收口)"]
        Sub["SubagentRunner (深度硬锁=1 + 工具包瘦身)"]
        Async["AsyncExecutionHandler (Report / Export / Scheduler)"]
        Broker["RunStreamBroker (Redis Stream / Mem 断线续流)"]
    end

    subgraph Web["前端消费层"]
        WebCore["agent-web-core (无头 SDK)"]
        Demo["agent-web-demo (Vue 3 样板)"]
        MdKit["TidaltoLabs/markdown-kit (渲染 / 图表 / 分页 / PDF)"]
    end

    Hooks -. "毫秒级 Fail-Open 调用" .-> Dec
    Hooks -. "候选精排/召回" .-> Ret
    S0 --> Loop
    S0 --> Sub
    S0 --> Async
    Loop --> Broker
    Sub --> Broker
    Async --> Broker
    Broker --> WebCore
    WebCore --> Demo
    MdKit -. "PyPI 校验 / npm 渲染与 PDF" .-> Async
    MdKit -. "前端图文渲染" .-> Demo
```

## 三、跨生态协作边界

| 能力域 | 归属仓库 | 说明 |
| --- | --- | --- |
| ECharts 围栏校验、AI 图表工具、流式渲染、主题、Paged.js 分页、Playwright PDF | `TidaltoLabs/markdown-kit` | `agent-plugins[report,pdf]` 与 `agent-web-demo` 直接通过包管理消费 |
| 多模型路由、Prompt/Prefix 缓存控制、System 0/1/2 编排、SSE 续流、MCP/API 接入 | `TidaltoLabs/agent-kit` | 提供协议、控制平面骨架、运行时端口与通用插件 |
| 具体业务数据源（SQL Guard/ABAC）、私有组织权限、业务语义词典、产品化 UI | 下游业务宿主仓 | 作为插件、Hook 与 `ModeSpec` 注入 `agent-core` |

## 四、分阶段实施路线

1. **Phase 0 · 总仓建制与核心规格定稿（当前）**：建立 `TidaltoLabs/agent-kit`，完成协同脚本、`protocol-v1` 夹具及 `01-agent-protocol` / `02-agent-llm` / `03-agent-core` 三份权威规格。
2. **Phase 1 · L0 双基座落地**：实现并发布 `agent-protocol`（Py + TS + 双端契约校验）与 `agent-llm`（四类模型统一三层对接层 + 双模配置）。
3. **Phase 2 · L1 控制平面与运行时落地**：实现 `agent-core` 与 `agent-runtime`，并以极简宿主 Demo 验证外部 MCP、自定义 System 0 规则、跨 Worker 续流与 HITL。
4. **Phase 3 · L2 官方插件与前端无头 SDK / 样板仓**：提炼 `agent-plugins`、`agent-web-core` 与 `agent-web-demo`，形成完整「搭积木」开箱生态，并择机反哺既有业务宿主。

## 五、详细规格索引

- [01 · 跨语言通信与事件协议 (`agent-protocol`)](specs/01-agent-protocol.md)
- [02 · 多协议模型与统一决策路由层 (`agent-llm`)](specs/02-agent-llm.md)
- [03 · 核心控制平面骨架 (`agent-core` 与 `agent-runtime` 端口契约)](specs/03-agent-core.md)
