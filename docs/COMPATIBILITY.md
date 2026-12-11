# 版本兼容矩阵

最后更新：2026-12-11

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全生态跨项目积木底座 v0.4 / v0.5 全面升级完成（`agent-protocol` / `agent-web-core` / `agent-runtime` / `agent-plugins` 升 `v0.4.0`，`agent-core` 升 `v0.5.0`，`agent-web-demo` 升 `v0.3.0`，`agent-llm` 保持 `v0.2.0`，`safe-sql` 保持 `v0.1.0`；18 类 SSE v1 标准事件与独立 SQLAlchemy 7 表持久化套表、Alembic 零冲突守卫及双审计表全面就绪）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.4.0`） | `9f6283c53961892330348028986d49103817e27f` | `v0.4.0` | 第 18 类开放事件 `custom_artifact`、结构化动态表单 `HitlFormField`、`TurnSnapshot` / `TurnFrameAccumulator`、轮次/工具双审计记录 `TurnAuditRecord` / `ToolAuditRecord` |
| `agent-llm` | L0 | Python | 已发版（`v0.2.0`） | `bfffd456565758f859b87f2cfd29e5935c3bdb2f` | `v0.2.0` | 类 `pi-ai` 多协议 LLM 对接层，统一纳管 `chat` / `decision` / `embedding` / `rerank` 与槽位降级 |
| `safe-sql` | L0 | Python | 已发版（`v0.1.0`） | `2f246e9eefa52b683a7c03053f0c1490f0abf035` | `v0.1.0` | 多方言只读 SQL AST 守卫、自愈提示与标识符安全引用零业务状态库 |
| `agent-core` | L1 | Python | 已发版（`v0.5.0`） | `2279f807b077f21079ee75caf247c51d9954641e` | `v0.5.0` | 工具并发分组限流、通用 `AfterToolOutcome`、Subagent 上下文透传、`AgentContext.emit_custom_artifact` 与 `ToolRegistry.add_audit_listener` |
| `agent-runtime` | L1 | Python | 已发版（`v0.4.0`） | `7b1fcbd18369e63e77bf3fc0d53e1b769be8cb72` | `v0.4.0` | `AuditStore` / `InMemoryAuditStore`、可选 `sqlalchemy` 7 张标准化套表（独立版本账本 + `make_alembic_include_object` 零冲突守卫）、`turnSnapshot` 落库与全套 FastAPI 端点 |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.4.0`） | `cfede836747a03a34c6cc988770275be7149a238` | `v0.4.0` | `streamTurnDirect`、会话 CRUD、`/audits/*` 客户端、不可变引用缓存控制器（原生兼容 React 18/19 `useSyncExternalStore`）、`ConversationSessionController` |
| `agent-plugins` | L2 | Python | 已发版（`v0.4.0`） | `25f4bbe71ec9867e2838545ee3a3012b38307938` | `v0.4.0` | 依赖全面升级对齐 `protocol>=0.4.0`、`core>=0.5.0`、`runtime>=0.4.0` 并通过快照与双审计集成测试 |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（`v0.3.0`） | `23b7d8e8f861f74e1af1d22feb6afd38f5989f9c` | `v0.3.0 (private)` | 不发包的跨框架搭积木参考工程：演示 `custom_artifact`、动态表单 HITL、`TurnSnapshot` 历史水合、双审计看板与 React `useSyncExternalStore` 示例 |

## 二、公开与规划 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.4.0` | `v0.4.0` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.5.0` | `v0.5.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.4.0` | `v0.4.0` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.4.0` | `v0.4.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.4.0` | `v0.4.0` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.4.0` | `v0.4.0` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.4.0` | `v0.4.0` 已发布 npm（OIDC） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐说明

- Python 侧 `agent-protocol@0.4.0`、`agent-core@0.5.0`、`agent-runtime@0.4.0`、`agent-plugins@0.4.0`、`agent-llm@0.2.0`、`safe-sql@0.1.0` 已全部通过公共 PyPI OIDC 溯源发布并完成单测与无强依赖冒烟校验。
- Node 侧 `@tidaltolabs/agent-{protocol,client,state}@0.4.0` 已全部通过 npm OIDC 发布对齐，并与兄弟生态 `TidaltoLabs/markdown-kit`（含 `@tidaltolabs/markdown-stream@0.2.0` 等全系列 npm OIDC 包）及 `morphdoc-server@0.5.0` 保持正交集成。
