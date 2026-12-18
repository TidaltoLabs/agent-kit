# 版本兼容矩阵

最后更新：2026-12-18

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-beta.12` 双宿主架构增强与 `markdown-kit@0.7.3` 收口）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-beta.12`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b12` / `1.0.0-beta.12` | 随 `v1.0.0-beta.12` 全生态严格锁步升版 |
| `agent-llm` | L0 | Python | `1.0.0b12` | `run_judgment()` 新增 `SupportsJudgmentRouter` Protocol 与防御性探测（`retry_policy` / `resolve_capability` / 签名探测 `disable_retry`） |
| `safe-sql` | L0 | Python | `1.0.0b12` | 随 `v1.0.0-beta.12` 全生态严格锁步升版 |
| `agent-core` | L1 | Python | `1.0.0b12` | `AgentRuntimeApp` 支持 `llm: Any \| None = None`（面向纯 per-turn `llm` 注入宿主）；`GuardAllow` 新增 `system_prefix_append` 结构化追加字段 |
| `agent-runtime` | L1 | Python | `1.0.0b12`（3 包） | `TurnRunner` 理顺 `system_prefix_override` 不遮蔽 Hook、防 `tool_results` 双写（`dedupe_paired_tool_results`）、`used_default_empty_reply`、`timeout_seconds` 及异步/同步 `on_context_created`；`EventToFrameMapper` 补齐 19 类标准帧；`verify_audit_store_contract` 兼容模式 B；`agent-runtime-sqlalchemy` 补齐批量工具审计写入、`status_resolver` 与 `created_at` 兜底回填 |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.12`（2 包） | `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 对齐 `@tidaltolabs/agent-protocol@1.0.0-beta.12` |
| `agent-plugins` | L2 | Python | `1.0.0b12`（2 包） | `InFlightRegistry.mark(..., at=)`、`MonotonicWatermarkStore`、`PdfRenderClient(http_limits, verify)` 与 `RemoteHttpSseEvalTransport` 增强；全下界对齐 `>=1.0.0b12` 与 `markdown-kit>=0.7.3,<1.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.12`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-beta.12` 与 `@tidaltolabs/markdown-*@^0.7.3`，`mockFetch.ts` 能力版本升级至 `1.0.0b12` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b12` | 已通过 OIDC 发布 `1.0.0b12` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b12` | 已通过 OIDC 发布 `1.0.0b12` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b12` | 已通过 OIDC 发布 `1.0.0b12` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b12` | 已通过 OIDC 发布 `1.0.0b12` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b12` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0b12` | 可选 FastAPI 路由子包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0b12` | SQLAlchemy 三模式适配器与 7 表包（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b12` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0b12` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.7.3` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（双轴系列数限制、饼图指纹归一化） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.7.3` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.7.3` | 协同生态 L0 MorphDoc SDK（开放 `http_limits` 与 `verify` TLS 配置） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.12` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.12` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.12` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-beta.12` 核心升级摘要

1. **`agent-core` / `agent-runtime` 宿主机契约打磨**：`AgentRuntimeApp(llm=None)` 支持纯 per-turn `llm` 注入宿主；`GuardAllow.system_prefix_append` 与 `PreparedTurn.system_prefix_override` 协同工作且不被 `TurnSpec` 静默遮蔽；`TurnRunner` 补齐 `dedupe_paired_tool_results`、`used_default_empty_reply`、`timeout_seconds` 及异步/同步 `on_context_created` 回调；`EventToFrameMapper` 补齐全部 19 类标准 SSE 帧工厂。
2. **存量 PG 适配与评测/契约验证完备**：`verify_audit_store_contract` 支持 `conversation_uid` / `run_id` / `check_audit_uid=False` 适配模式 B；`MappedSqlToolAuditStore` 新增单事务批量写入 `record_tool_audits_batch` 与无独立 `status` 列的 `status_resolver`；`EmbeddedJsonAuditStore` 支持 `created_at` 兜底回填；`RemoteHttpSseEvalTransport` 补齐 `verify`、`headers_provider` 与两段式 SSE 流传输。
3. **`agent-llm` / `agent-plugins` 与生态对齐**：`run_judgment()` 新增 `SupportsJudgmentRouter` Protocol 与防御性探测；`InFlightRegistry.mark(at=)` 增强时间确定性单测；`PdfRenderClient` 透传 `http_limits` / `verify`；全生态严格锁步对齐 `markdown-kit@0.7.3`。
