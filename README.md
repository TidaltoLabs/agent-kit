# TidaltoLabs Agent Kit

**TidaltoLabs** Agent 水平触发控制平面、多协议模型路由（System 0 / 1 / 2）与运行时生态协同总仓。本仓库采用与 [TidaltoLabs/markdown-kit](https://github.com/TidaltoLabs/markdown-kit) 相同的「总仓聚合 + 独立子仓发包」治理范式，沉淀生产级 Server-Driven Agent 底层骨架，供各类 AI 应用像搭积木一样快速装配外部工具、MCP、专项报告、安全闸、Excel 大表导出、定时任务与评测能力。

## 核心架构定位（`v1.0.0` 正式版 GA 基线）

- **System 0（水平触发控制平面，`agent-core`）**：确定性规则、权限、80K KV 前缀保鲜、4 档上下文预算、瞬态尾部提示隔离（`ephemeral_tail_messages`）与 7 类 Hook 故障隔离（`failure_policy`）——由唯一核心 **`ReconcileLoopKernel`**（8 个非终态表驱动 `PhaseHandler`）驱动不可变期望 `TurnSpec` 与 `TurnState`，步前按序运行支持重收敛（`requeue`）的声明式 `StateReconciler`，并推动 12 态强类型 `TurnPhase` 生命周期演进。
- **System 1（四层能力装配与决策路由层，`agent-llm`）**：将 OpenAI Chat / OpenAI Responses / Anthropic Messages / Google GenAI 四大主流协议、16 个内置 `ProviderPreset`、63 条 `ModelCapability` 与 12 种思维链控制统一收口于 `LlmRouter`，配合通用 System One `/v1/systemone`、`JudgmentSpec`/`run_judgment`、`prepare_handoff_messages` 切模保护与窗口探测。
- **System 2（主/从同构与插件化能力层，`agent-core` + `agent-runtime` + `agent-plugins`）**：`ReconcileLoopKernel` 与 `SubagentRunner`（支持 `preserve_tool_prefix` KV 复用与 `SubagentFrameProjector`）主从同构；`agent-runtime` 提供惰性重连 `RedisStreamBroker`、`RedisDispatchPayloadStore`、真文件直传 `LocalFsArtifactStore`、独立 `MetaData` SQLAlchemy 7 表（Schema v1）与 16 个 FastAPI 路由；`agent-plugins` 提供 8 大可插拔 extras 及通用多轮 `hitl_confirm`。
- **前端极简解耦（`agent-web-core` + `agent-web-demo`）**：只发框架无关的无头 SSE 续流客户端与状态归约 SDK（含 `hitl-form` 防死锁与 `audit-steps` 并发归组）；交互样板统一沉淀在 `agent-web-demo`。

## 子仓库清单与详尽手册导航

| 仓库 | 层级 | 运行时 | 挂载路径 | 职责、发布包与详尽手册 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + TS | `repos/agent-protocol` | SSE v1 19 类事件帧（含 `phase_changed`）、Canonical 消息块、`TurnPhase`（12 态）/`ALLOWED_TRANSITIONS`、`TurnFrameAccumulator`、双审计模型与占位符工具（PyPI `tidaltolabs-agent-protocol` + npm `@tidaltolabs/agent-protocol`）<br>手册：[README](repos/agent-protocol/README.md) · [Python](repos/agent-protocol/python/README.md) · [TS](repos/agent-protocol/ts/README.md) · [使用指南](repos/agent-protocol/docs/guide.md) · [API 参考](repos/agent-protocol/docs/api-reference.md) · [对接契约](repos/agent-protocol/docs/integration.md) |
| `agent-llm` | L0 | Python | `repos/agent-llm` | 统一多协议对话、`ProviderPreset` + `ModelCapability` + `RequestTransform` 四层装配、`SystemOneAdapter`、`run_judgment`、`prepare_handoff_messages` 与窗口探针（PyPI `tidaltolabs-agent-llm`）<br>手册：[README](repos/agent-llm/README.md) · [使用指南](repos/agent-llm/docs/guide.md) · [API 参考](repos/agent-llm/docs/api-reference.md) · [对接契约](repos/agent-llm/docs/integration.md) |
| `safe-sql` | L0 | Python | `repos/safe-sql` | 参数化 SQL Schema 校验、字面量安全渲染、`check_query_static`（显式注入 `default_catalog`）、隐式物理列注入与数据库错误脱敏（PyPI `tidaltolabs-safe-sql`）<br>手册：[README](repos/safe-sql/README.md) · [API 参考](repos/safe-sql/docs/api-reference.md) · [业务集成](repos/safe-sql/docs/integration.md) |
| `agent-core` | L1 | Python | `repos/agent-core` | `ReconcileLoopKernel`（12 态）、可重收敛 `StateReconciler`、7 大 Hook、`LoopWorkingMemory` 熔断器、4 档预算压实、`ephemeral_tail_messages`、`DispatchPayloadStore` 与主从同构 `SubagentRunner`（PyPI `tidaltolabs-agent-core`）<br>手册：[README](repos/agent-core/README.md) · [使用指南](repos/agent-core/docs/guide.md) · [API 参考](repos/agent-core/docs/api-reference.md) · [对接契约](repos/agent-core/docs/integration.md) |
| `agent-runtime` | L1 | Python | `repos/agent-runtime` | 四维正交架构：`TurnRunner` 无表微内核、`TurnLifecycleCoordinator` + 惰性重连 `RedisStreamBroker`、真文件直传 `LocalFsArtifactStore`、独立 `agent-runtime-sqlalchemy`（模式 A/B/C 与 7 表）及 `agent-runtime-fastapi` 路由子包（PyPI `tidaltolabs-agent-runtime` 等 3 包）<br>手册：[README](repos/agent-runtime/README.md) · [使用指南](repos/agent-runtime/docs/guide.md) · [API 参考](repos/agent-runtime/docs/api-reference.md) · [对接契约](repos/agent-runtime/docs/integration.md) |
| `agent-web-core` | L1 | Node / TS | `repos/agent-web-core` | 无头客户端（SSE 断点续流 + 401 续期）与状态归约 SDK（`TurnController`、`ConversationSessionController`、`TaskBoardController`、`hitl-form`、`audit-steps`）（npm `@tidaltolabs/agent-{client,state}`）<br>手册：[README](repos/agent-web-core/README.md) · [client](repos/agent-web-core/packages/agent-client/README.md) · [state](repos/agent-web-core/packages/agent-state/README.md) · [使用指南](repos/agent-web-core/docs/guide.md) · [API 参考](repos/agent-web-core/docs/api-reference.md) · [对接契约](repos/agent-web-core/docs/integration.md) |
| `agent-plugins` | L2 | Python | `repos/agent-plugins` | 八大 extras（`report`/`excel`/`pdf`/`scheduler`/`eval`/`im`/`gateway`/`safety`）+ 通用 `hitl_confirm` + 独立评测包 `tidaltolabs-agent-eval`（PyPI `tidaltolabs-agent-plugins` & `tidaltolabs-agent-eval`）<br>手册：[README](repos/agent-plugins/README.md) · [HITL](repos/agent-plugins/docs/modules/hitl-confirm.md) · [Excel](repos/agent-plugins/docs/modules/excel.md) · [Report & PDF](repos/agent-plugins/docs/modules/report-and-pdf.md) · [Safety/GW/IM](repos/agent-plugins/docs/modules/safety-gateway-im.md) · [Scheduler/Eval](repos/agent-plugins/docs/modules/scheduler-and-eval.md) · [对接契约](repos/agent-plugins/docs/integration.md) |
| `agent-web-demo` | Demo | Node / Vue 3 | `repos/agent-web-demo` | 不发包参考样板工程（对齐 `agent-kit@1.0.0` 与 `markdown-kit@0.8.1`）：内置 Mock/Remote 切换、7 大全功能交互场景、行内 Token 渲染、流式表格直出与审计观测面板<br>手册：[README](repos/agent-web-demo/README.md) · [架构与 7 场景拆解](repos/agent-web-demo/docs/architecture-and-scenarios.md) |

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
    MdKit -. "前端 Markdown / ECharts / Mermaid / 表格导出" .-> Demo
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

- [更新日志](CHANGELOG.md)：从 `v1.0.0-beta.1` 到 `v1.0.0` 正式版 GA 的总仓演进摘要
- [协作规约](AGENTS.md)：跨仓工作流、PEP 420 命名空间约束、锁步发版纪律与拓扑发布顺序
- [演进路线图](ROADMAP.md)：`beta` / `rc` / `1.0.0` GA 演进记录、决策与里程碑总表
- [生态架构总览](docs/ARCHITECTURE.md)：水平触发控制平面设计、与 `markdown-kit` 边界及推进路线
- [架构规格索引](docs/architecture/README.md)：含 `A01`–`A09` 架构规格与 `C01`–`C76` 全局约束
- [架构决策索引](docs/decisions/README.md)：`D29`–`D36` 等核心取舍与 Breaking Cleanup ADR 留痕
- [工程审查基线](docs/reviews/R01-v1-ga-external-architecture-audit.md)：`R01` `v1.0.0` GA 外来视角深度审计基线（73/100）及 `v1.1` 对照基准
- [工程里程碑索引](docs/milestones/README.md)：分阶段施工、四层测试与验收门禁（`M01`–`M33`）
- [跨包接缝契约总表](docs/SEAMS.md)：8 个子仓及 `markdown-kit` 之间的接口边界、数据流与不变量
- [版本兼容矩阵](docs/COMPATIBILITY.md)：子仓基线、公开 PyPI/npm 清单与跨仓依赖对齐
- [选型、冻结与迁移指南](docs/MIGRATION.md)：接入模式/`LlmRouter`/系统提示词速查表、`1.x` 兼容垫片策略与存量库实战示例
- [协同发版手册](docs/RELEASING.md)：PyPI OIDC / npm 凭据清单、拓扑发版与 Pre-release 映射 SOP

## 下游宿主消费原则（当前发布线见 [版本兼容矩阵](docs/COMPATIBILITY.md)）

- 下游产品仓库（业务后台、Agent 服务或 Server-Driven 桌面后端）**严禁挂载或直引 `repos/*` 子模块源码**，统一通过 `pyproject.toml` / `uv.lock` 与 `package.json` + `pnpm-lock.yaml` 消费已发布的 `tidaltolabs-*` 与 `@tidaltolabs/*` 包。
- 全生态 9 个 PyPI 包均通过 OIDC + PEP 740 Provenance 发布正式版 **`1.0.0`**，3 个 npm 包已切换 `latest` 至 **`1.0.0`**；推荐版本约束（Python 附带 `<2.0` 主版本上界）与接入示例见 [版本兼容矩阵](docs/COMPATIBILITY.md) 与 [选型、冻结与迁移指南](docs/MIGRATION.md)：
  - **Python（PyPI）**：`uv add "tidaltolabs-agent-core>=1.0.0,<2.0"`（无需 `--prerelease`；按需补充 `tidaltolabs-agent-runtime` / `tidaltolabs-agent-plugins` 等）；
  - **Node（npm）**：`pnpm add @tidaltolabs/agent-protocol@^1.0.0 @tidaltolabs/agent-client@^1.0.0 @tidaltolabs/agent-state@^1.0.0`。
