# 版本兼容矩阵

最后更新：2026-12-17

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-beta.11` `TurnRunner` / `LlmRouter` / `agent-runtime-sqlalchemy` 双宿主实测闭环增强与 `markdown-kit@0.7.2` 收口）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-beta.11`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b11` / `1.0.0-beta.11` | 随 `v1.0.0-beta.11` 全生态严格锁步升版 |
| `agent-llm` | L0 | Python | `1.0.0b11` | `LlmRouter` 新增 `aclose_current_loop()` 支持短生命周期事件循环同 loop 安全回收连接池，并明确文档区分 `http_client_factory` 与 `loop_isolated_clients` |
| `safe-sql` | L0 | Python | `1.0.0b11` | 随 `v1.0.0-beta.11` 全生态严格锁步升版 |
| `agent-core` | L1 | Python | `1.0.0b11` | `AgentRuntimeApp.create_context`/`run_turn` 支持 per-turn `llm`、动态预算透传至 `TurnSpec` 与 `on_context_created`；正式消费 `ctx.metadata["system_prefix_override"]`；`ReplyLanguageExitGateHook` 增加 `on_enforced` / `LanguageEnforcedCallback` / `fallback_on_exception`；`SchemaValidateAndRepairHook` 支持返回 `BeforeToolVerdict` |
| `agent-runtime` | L1 | Python | `1.0.0b11`（3 包） | `TurnRunner` 与 `PreparedTurn` 补齐动态预算、`fallback_since`、`llm`、`on_context_created`、`TurnRunOutcome.metadata`、`is_refused` 拒答防覆写与空正文/双写落库开关；`agent-runtime-sqlalchemy` 修复 `EmbeddedJsonAuditStore` `_parent_user_id` 回填与写回范围收口、`TableMappingSpec.encode_id` 与 `mark_interrupted_running_tasks` `stage="interrupted"` |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.11`（2 包） | `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 对齐 `@tidaltolabs/agent-protocol@1.0.0-beta.11` |
| `agent-plugins` | L2 | Python | `1.0.0b11`（2 包） | 全下界对齐 `>=1.0.0b11` 与 `markdown-kit>=0.7.2,<1.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.11`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-beta.11` 与 `markdown-kit@^0.7.2`，`mockFetch.ts` 能力版本升级至 `1.0.0b11` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b11` | 已通过 OIDC 发布 `1.0.0b11` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b11` | 已通过 OIDC 发布 `1.0.0b11` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b11` | 已通过 OIDC 发布 `1.0.0b11` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b11` | 已通过 OIDC 发布 `1.0.0b11` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b11` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0b11` | 可选 FastAPI 路由子包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0b11` | SQLAlchemy 三模式适配器与 7 表包（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b11` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0b11` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.7.2` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（X 轴四档优先级与扩展词表） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.7.2` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.7.2` | 协同生态 L0 MorphDoc SDK |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.11` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.11` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.11` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-beta.11` 核心升级摘要

1. **无表微内核 `TurnRunner` 宿主接入与终态护栏完善**：支持 `PreparedTurn` 透传 `context_window` / `micro_compact_trigger_tokens` / `overflow_hard_limit_tokens`、`fallback_since`、`system_prefix_override` 及 per-turn `llm` / `on_context_created`、`TurnRunOutcome.metadata` 回传；修复 `is_refused` 误触发 `default_empty_reply`，新增 `persist_empty_deliverable_assistant` 与 `persist_final_assistant` 开关保障 C7 配对纯洁性。
2. **SQLAlchemy 存量表适配器 3 项 P0 修复**：`EmbeddedJsonAuditStore` 补齐 `ParentJoinSpec._parent_user_id` 回填（含 `user_id=0` 边界与空白 `conversation_uid` fail-closed 护栏），`MappedSqlToolAuditStore` 接入 `TableMappingSpec.encode_id()`（兼容 `BigInt` 外键列），`MappedSqlTaskLedgerStore.mark_interrupted_running_tasks` 补写 `stage="interrupted"`。
3. **`LlmRouter` 与内核 Hook 扩展点收敛**：`LlmRouter.aclose_current_loop()` 修复短生命周期 `asyncio.run()` keep-alive 连接泄漏；`ReplyLanguageExitGateHook` 与 `SchemaValidateAndRepairHook` 补齐 `on_enforced`/`fallback_on_exception` 及 `BeforeToolVerdict` 扩展返回值；全生态对齐 `markdown-kit@0.7.2`。
