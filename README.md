# TidaltoLabs Agent Kit

**TidaltoLabs** Agent 水平触发控制平面、多协议模型路由（System 0 / 1 / 2）与运行时生态协同总仓。本仓库采用与 [TidaltoLabs/markdown-kit](https://github.com/TidaltoLabs/markdown-kit) 相同的「总仓聚合 + 独立子仓发包」治理范式，沉淀生产级 Server-Driven Agent 底层骨架，供各类 AI 应用像搭积木一样快速装配外部工具、MCP、专项报告、安全闸、定时任务与 RAG 能力。

## 核心架构定位（`v1.0.0-beta.2`）

- **System 0（水平触发控制平面，`agent-core`）**：确定性规则、权限、上下文预算、KV 前缀保鲜与 7 类 Hook 故障隔离（`failure_policy`）——由 **`ReconcileLoopKernel`**（8 个非终态表驱动 `PhaseHandler`）驱动不可变期望 `TurnSpec` 与可观测状态 `TurnState`，步前按序运行 6 个内置 `StateReconciler`，并推动 12 态强类型 `TurnPhase` 生命周期演进。
- **System 1（标准决策与单步判断层，`agent-llm`）**：把结构化概率决策模型（标准 System One `/v1/systemone` 协议，兼容 Jev、Decision 系列及任意第三方实现）与通用 `chat`、`embedding`、`rerank` 一并纳入统一的「Wire API × Provider × ModelSpec + Slot」三层对接架构；内置 `ModelCapabilityRegistry` 家族能力表、`JudgmentSpec`/`run_judgment` 单步结构化判断契约与 `RetryPolicy`/截断翻倍原语。
- **System 2（同构主/子代理与长任务执行层，`agent-core` + `agent-runtime` + `agent-plugins`）**：`AgentLoopEngine` 与 `SubagentRunner`（经 `SubagentFrameProjector`）共享同一 `ReconcileLoopKernel`；`agent-runtime` 提供六大标准端口、跨 Worker SSE 断点续流、SQLAlchemy 7 表独立迁移与状态机快照落盘；`agent-plugins` 提供 8 大按需插拔业务与治理 extras。
- **前端极简解耦（`agent-web-core` + `agent-web-demo`）**：只发框架无关的无头 SSE 续流客户端与 `TurnViewState` 状态归约状态机；不封装通用 UI 组件包，交互样板统一沉淀在 `agent-web-demo`（Vue 3 参考工程）。

## 子仓库清单

| 仓库 | 层级 | 运行时 | 挂载路径 | 职责与发布包 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `repos/agent-protocol` | SSE v1 19 类事件帧（含 `phase_changed`）、Canonical 消息块、`TurnPhase`（12 态）/`ALLOWED_TRANSITIONS`/`TransitionRecord`/`TurnSnapshot`、双审计模型与黄金夹具（PyPI `tidaltolabs-agent-protocol` + npm `@tidaltolabs/agent-protocol`） |
| `agent-llm` | L0 | Python | `repos/agent-llm` | 类 `pi-ai` 多协议 LLM 对接底座，`ModelCapabilityRegistry`、`JudgmentSpec`/`run_judgment`、`RetryPolicy`、双口令窗口探针与热配置槽位（PyPI `tidaltolabs-agent-llm`） |
| `safe-sql` | L0 | Python | `repos/safe-sql` | 零强依赖参数化 SQL 固定查询 Schema 校验、字面量安全渲染、报错脱敏摘要、黄金契约与可选 `sqlglot`（`[ast]`）静态沙箱（PyPI `tidaltolabs-safe-sql`） |
| `agent-core` | L1 | Python | `repos/agent-core` | `ReconcileLoopKernel` 水平触发同构内核（8 个非终态 `PhaseHandler` + `ToolBatchExecutor`）、6 大步前 `StateReconciler`、主子代理同构、7 大 Hook（`failure_policy` 隔离）、`ToolGraph`/渐进披露闭环、4 档位预算与 `TimeContextSuffixHook`（PyPI `tidaltolabs-agent-core`） |
| `agent-runtime` | L1 | Python | `repos/agent-runtime` | 六大运行时端口（含 `AuditStore`）、跨 Worker SSE 断点续流（`RedisStreamBroker` / `RedisRawStreamBroker` / 内存降级）、流式大文件 Store、可选 SQLAlchemy 7 表迁移（Schema v2）、`TurnSnapshot`（`phase`/`transitions`）落盘与 Cron 调度（PyPI `tidaltolabs-agent-runtime`） |
| `agent-web-core` | L1 | Node / TS | `repos/agent-web-core` | 框架无关 SSE 续流客户端、19 类 `TurnViewState` 事件归约机（含实时 `phase_changed` 轨迹、`getVisibleSteps()`、`hydrateTurnState()`）、`ConversationSessionController` 及 `TaskBoardController`（npm `@tidaltolabs/agent-client` / `@tidaltolabs/agent-state`） |
| `agent-plugins` | L2 | Python | `repos/agent-plugins` | 八大官方可插拔 extras：`[report]`、`[excel]`、`[pdf]`（`morphdoc`）、`[scheduler]`、`[eval]`（规则/评审/追踪/`KernelBoundaryGuard`）、`[im]`、`[gateway]`（配额协调器/命令路由/cgroup 缓存）、`[safety]`（两阶段滑窗安全闸）（PyPI `tidaltolabs-agent-plugins`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `repos/agent-web-demo` | 不发包的参考样板工程（已对齐 `1.0.0-beta.2`）：SSE 吐字、断流/冷启动续流、事件卡片、动态表单 HITL、`custom_artifact`、LT 12 态跃迁观测面板、双审计台账与 React/Vue 接入示例 |

## 依赖拓扑

```mermaid
flowchart TB
    subgraph L0["L0 · 协议、模型与 SQL 安全基座"]
        Proto["agent-protocol (Py + TS)"]
        Llm["agent-llm (Chat / Decision / Embedding / Rerank / Judgment)"]
        SafeSql["safe-sql (固定查询模板与 AST 静态沙箱)"]
    end

    subgraph L1["L1 · 水平触发内核、运行时与无头前端"]
        Core["agent-core (ReconcileLoopKernel / Hooks / Subagent)"]
        Runtime["agent-runtime (SSE Broker / Stores / Audit / Schedule)"]
        WebCore["agent-web-core (Client + State SDK)"]
    end

    subgraph L2["L2 · 八大官方插件与参考样板"]
        Plugins["agent-plugins (report / excel / pdf / scheduler / eval / im / gateway / safety)"]
        Demo["agent-web-demo (Vue 3 样板工程，不发包)"]
    end

    subgraph Sibling["协同生态 · TidaltoLabs/markdown-kit"]
        MdKit["@tidaltolabs/markdown-* & tidaltolabs-markdown-* & morphdoc"]
    end

    Proto --> Core
    Proto --> Runtime
    Proto --> WebCore
    Proto -.-> Plugins
    Llm --> Core
    Llm --> Plugins
    Core --> Runtime
    Core --> Plugins
    Runtime --> Plugins
    SafeSql -. "零强依赖固定查询与静态沙箱" .-> Plugins
    WebCore --> Demo
    MdKit -. "echarts / mermaid / morphdoc PDF" .-> Plugins
    MdKit -. "前端 Markdown / ECharts / 表格导出" .-> Demo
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
- [演进路线图](ROADMAP.md)：`v1.0.0-beta.3` 到 `v1.0.0` GA 路线图、决策记录（`D01`–`D03`）与并行波次
- [生态架构总览](docs/ARCHITECTURE.md)：水平触发控制平面设计、与 `markdown-kit` 边界及推进路线
- [架构规格索引](docs/architecture/README.md)：含 [A01 真 LT 状态机架构规格](docs/architecture/A01-true-lt-state-machine.md)（`C01`–`C16` 约束、Schema v2 DDL 与 12 态状态机）
- [工程里程碑索引 (M01–M05)](docs/milestones/README.md)：全仓统一 `v1.0.0-beta.2` 分阶段施工、四层测试与验收门禁
- [跨包接缝契约总表](docs/SEAMS.md)：8 个子仓及 `markdown-kit` 之间的接口边界、数据流与不变量
- [版本兼容矩阵](docs/COMPATIBILITY.md)：子仓基线、公开 PyPI/npm 清单（`beta` 与 `latest` 双频道）与跨仓依赖对齐
- [协同发版手册](docs/RELEASING.md)：PyPI OIDC / npm 凭据清单、拓扑发版、Pre-release 映射与切正转版 SOP
- 权威设计规格：
  - [01 · 跨语言通信与事件协议 (`agent-protocol`)](docs/specs/01-agent-protocol.md)
  - [02 · 多协议模型与统一决策路由层 (`agent-llm`)](docs/specs/02-agent-llm.md)
  - [03 · 核心控制平面骨架 (`agent-core` 与 `agent-runtime` 端口契约)](docs/specs/03-agent-core.md)

## 下游宿主消费原则（含 `v1.0.0-beta.3` 预发布消费）

- 下游产品仓库（业务后台、Agent 服务或 Server-Driven 桌面后端）**严禁挂载或直引 `repos/*` 子模块源码**，统一通过 `pyproject.toml` / `uv.lock` 与 `package.json` + `pnpm-lock.yaml` 消费已发布的 `tidaltolabs-*` 与 `@tidaltolabs/*` 包。
- 当前水平触发同构重构版已完成全仓统一 **`v1.0.0-beta.3`** 拓扑发布（全部 6 个 PyPI 包均已通过 OIDC + PEP 740 Provenance 发布上线，npm 3 包发布于 `beta` 频道，稳定 `latest` 安全保留 `0.5.x` / `safe-sql 0.1.0`）：
  - **Python（PyPI）**：使用 `--pre`、`uv add --prerelease=allow` 或精确固定 `"tidaltolabs-*==1.0.0b3"`（全系 6 个包含 `tidaltolabs-safe-sql` 均已统一为 `1.0.0b3`）；
  - **Node（npm）**：使用 `@beta` 或精确固定 `@1.0.0-beta.3`（如 `pnpm add @tidaltolabs/agent-protocol@beta @tidaltolabs/agent-client@beta @tidaltolabs/agent-state@beta`）。
