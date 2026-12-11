# TidaltoLabs Agent Kit

**TidaltoLabs** Agent 控制平面、多协议模型路由（System 0 / 1 / 2）与运行时生态协同总仓。本仓库采用与 [TidaltoLabs/markdown-kit](https://github.com/TidaltoLabs/markdown-kit) 相同的「总仓聚合 + 独立子仓发包」治理范式，沉淀生产级 Server-Driven Agent 底层骨架，供各类 AI 应用像搭积木一样快速装配外部工具、MCP、专项报告、定时任务与 RAG 能力。

## 核心架构定位

- **System 0（控制平面，`agent-core`）**：确定性规则、策略与生命周期控制——提供**扩展点**（`Capability` / `ModeSpec` / `ToolRegistry` / `ToolAdapter` / 四级风险策略）、**决策点**（五大标准 Hook 责任链）与**执行点**（KV 前缀保鲜、WorkingMemory 熔断、3 层上下文压缩）。
- **System 1（标准决策层，`agent-llm`）**：把结构化概率决策模型（标准 System One `/v1/systemone` 协议，兼容 Jev、Decision 系列及任意第三方 System One 端点）与通用 `chat`、`embedding`、`rerank` 一并纳入统一的「Wire API × Provider × ModelSpec + Slot」三层对接架构，支持多供应商快速接入、热切换、槽位降级与 100% Fail-Open。
- **System 2（慢思考与长任务执行层，`agent-core` + `agent-runtime` + `agent-plugins`）**：ReAct 主循环、深度=1 Subagent 并行分治、跨 Worker SSE 断点续流（Redis Stream / 内存降级）、异步交付与定时任务调度、四阶段无业务状态深度专项报告与流式导出。
- **前端极简解耦（`agent-web-core` + `agent-web-demo`）**：只发框架无关的无头 SSE 续流客户端与事件归约状态机；不封装通用 UI 组件包，交互样板统一沉淀在 `agent-web-demo`（Vue 3 参考工程）。

## 子仓库清单

| 仓库 | 层级 | 运行时 | 挂载路径 | 职责与发布包 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `repos/agent-protocol` | SSE v1 事件帧、Canonical 消息块、Task/HITL/Telemetry 同源契约（PyPI `tidaltolabs-agent-protocol` + npm `@tidaltolabs/agent-protocol`） |
| `agent-llm` | L0 | Python | `repos/agent-llm` | 类 `pi-ai` 多协议 LLM 对接层，统一纳管 `chat` / `decision` / `embedding` / `rerank` 四类模型与热配置槽位（PyPI `tidaltolabs-agent-llm`） |
| `safe-sql` | L0 | Python | `repos/safe-sql` | 多方言只读 SQL AST 守卫、自愈提示与标识符安全引用零业务状态库（PyPI `tidaltolabs-safe-sql`） |
| `agent-core` | L1 | Python | `repos/agent-core` | System 0/1/2 三层控制平面内核、只读并发批处理、Thinking 降级、3 层压缩、SubagentRunner 与有状态 MCP 适配器（PyPI `tidaltolabs-agent-core`） |
| `agent-runtime` | L1 | Python | `repos/agent-runtime` | 跨 Worker 后台执行与 SSE 断点续流 Broker（Redis XREAD / 心跳 / 内存降级）、流式大文件 Store/Artifact、可选 SQLAlchemy 7 表独立套表与 Alembic 零冲突守卫（含轮次/工具双审计表）、Cron 时区调度（PyPI `tidaltolabs-agent-runtime`） |
| `agent-web-core` | L1 | Node / TS | `repos/agent-web-core` | 框架无关 SSE 续流客户端、18 类 `TurnViewModel` 事件归约机（含 `custom_artifact` 与 `TurnSnapshot` 水合）、`ConversationSessionController`（原生兼容 React 18/19 `useSyncExternalStore` 与 Vue 3）及分页筛选 `TaskBoardController`（npm `@tidaltolabs/agent-client` / `@tidaltolabs/agent-state`） |
| `agent-plugins` | L2 | Python | `repos/agent-plugins` | 可插拔官方能力包：`[report]` 四阶段专项报告、`[excel]` 双 Sheet 画像导出、`[pdf]` `morphdoc` 委托客户端、`[scheduler]`、`[eval]`（PyPI `tidaltolabs-agent-plugins`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `repos/agent-web-demo` | 不发包的参考样板工程：SSE 实时吐字、断流续流、事件卡片展开收起、`custom_artifact`、动态表单 HITL、双审计台账与 React/Vue 接入示例 |

## 依赖拓扑

```mermaid
flowchart TB
    subgraph L0["L0 · 协议与模型基座"]
        Proto["agent-protocol (Py + TS)"]
        Llm["agent-llm (Chat / Decision / Embedding / Rerank)"]
    end

    subgraph L1["L1 · 控制平面、运行时与无头前端"]
        Core["agent-core (System 0 / Loop / Subagent)"]
        Runtime["agent-runtime (SSE Broker / Stores / Schedule)"]
        WebCore["agent-web-core (Client + State SDK)"]
    end

    subgraph L2["L2 · 官方能力插件与参考样板"]
        Plugins["agent-plugins (report / excel / pdf / scheduler / eval)"]
        Demo["agent-web-demo (Vue 3 样板工程，不发包)"]
    end

    subgraph Sibling["协同生态 · TidaltoLabs/markdown-kit"]
        MdKit["@tidaltolabs/markdown-* & tidaltolabs-markdown-*"]
    end

    Proto --> Core
    Proto --> Runtime
    Proto --> WebCore
    Llm --> Core
    Core --> Runtime
    Core --> Plugins
    Runtime --> Plugins
    WebCore --> Demo
    MdKit -. "报告图表/流式渲染/分页PDF" .-> Plugins
    MdKit -. "前端 Markdown/ECharts/阅读器" .-> Demo
```

## 快速上手

要求 Node.js 22 或更高版本（推荐使用 `.nvmrc` 指定的 `26.13.1`）与 `pnpm`；校验 Python 子仓时需安装 `uv`（Python `>=3.10`）。

### 日常协同命令

| 命令 | 说明 |
| --- | --- |
| `pnpm run status` | 查看全部 8 个子仓的初始化状态、分支、标签、提交指针及与 `origin/main` 差异 |
| `pnpm run sync` | 将已登记子仓恢复对齐到总仓锁定的基准提交 |
| `pnpm run sync:remote` | 在工作区干净的前提下，批量从远端 `main` 拉取子仓最新提交 |
| `pnpm run check` | 按 `L0 -> L1 -> L2 -> Demo` 拓扑顺序运行各已初始化子仓的完整门禁 |
| `pnpm run check:fast` | 快速模式：Node 仅跑 `typecheck` 与 `test`，Python 仅跑 `mypy` 与 `pytest` |
| `pnpm run contract` | 执行 `protocol-v1` 跨语言黄金契约校验（夹具校验 + Python/TS 双端解析一致性） |
| `pnpm run matrix` | 扫描生态内公开 PyPI / npm 包版本并检查跨仓依赖漂移 |
| `pnpm run matrix:strict` | 与 `matrix` 相同，存在跨仓版本漂移时返回非零退出码 |

## 文档索引

- [协作规约](AGENTS.md)：跨仓工作流、PEP 420 命名空间约束与拓扑发布顺序
- [生态架构总览](docs/ARCHITECTURE.md)：三层控制平面设计、与 `markdown-kit` 边界及推进路线
- [版本兼容矩阵](docs/COMPATIBILITY.md)：子仓基线、规划发布包清单与跨仓依赖对齐状态
- [协同发版手册](docs/RELEASING.md)：PyPI OIDC / npm 凭据前置清单与 6 波次拓扑发版 SOP
- 权威设计规格：
  - [01 · 跨语言通信与事件协议 (`agent-protocol`)](docs/specs/01-agent-protocol.md)
  - [02 · 多协议模型与统一决策路由层 (`agent-llm`)](docs/specs/02-agent-llm.md)
  - [03 · 核心控制平面骨架 (`agent-core` 与 `agent-runtime` 端口契约)](docs/specs/03-agent-core.md)

## 下游宿主消费原则

下游产品仓库（业务后台、Agent 服务或 Server-Driven 桌面后端）不挂载 `repos/*` 子模块，正式构建统一通过 `pyproject.toml` / `requirements.txt` 与 `package.json` + `pnpm-lock.yaml` 消费已发布的 `tidaltolabs-*` 与 `@tidaltolabs/*` 包。
