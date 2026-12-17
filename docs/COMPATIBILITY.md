# 版本兼容矩阵

最后更新：2026-12-17

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-beta.9` 五表微内核三拆与 `agent-eval` 拆分）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-beta.9` / `M24`–`M27`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b9` / `1.0.0-beta.9` | 随 `v1.0.0-beta.9` 全生态严格锁步升版 |
| `agent-llm` | L0 | Python | `1.0.0b9` | 随 `v1.0.0-beta.9` 全生态严格锁步升版 |
| `safe-sql` | L0 | Python | `1.0.0b9` | 随 `v1.0.0-beta.9` 全生态严格锁步升版 |
| `agent-core` | L1 | Python | `1.0.0b9` | 依赖下界对齐 `>=1.0.0b9`，全仓锁步升版 |
| `agent-runtime` | L1 | Python | `1.0.0b9`（3 包） | 拆分为 **五表微内核** `tidaltolabs-agent-runtime`（零 SQLAlchemy/FastAPI 强依赖）、`tidaltolabs-agent-runtime-fastapi`、`tidaltolabs-agent-runtime-sqlalchemy`（`TableMappingSpec.put_optional`、内嵌审计兼容与懒加载垫片） |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.9`（2 包） | `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 对齐 `@tidaltolabs/agent-protocol@1.0.0-beta.9` |
| `agent-plugins` | L2 | Python | `1.0.0b9`（2 包） | 拆分独立评测包 `tidaltolabs-agent-eval`（零 `agent-runtime` 依赖）；`tidaltolabs-agent-plugins` 主包移除顶层 `agent-runtime` 强依赖、采用 PEP 562 懒加载导出并收紧 `markdown-kit>=0.7.0,<1.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.9`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-beta.9` 与 `markdown-kit@^0.7.0`，消费 `parseInlineTokens` 与 `exportTableSegment` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 目标预发布版本（PEP 440） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b9` | 已配 OIDC，随 `v1.0.0-beta.9` 推送发版 |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b9` | 已配 OIDC，随 `v1.0.0-beta.9` 推送发版 |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b9` | 已配 OIDC，随 `v1.0.0-beta.9` 推送发版 |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b9` | 已配 OIDC，随 `v1.0.0-beta.9` 推送发版 |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b9` | 五表微内核核心包（已配 OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0b9` | **新增独立发行包**（已配 OIDC 并随 `v1.0.0-beta.9` 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0b9` | **新增独立发行包**（已配 OIDC 并随 `v1.0.0-beta.9` 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b9` | 官方 8 大 extras 插件集（已配 OIDC） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0b9` | **新增独立发行包**（已配 OIDC 并随 `v1.0.0-beta.9` 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.7.0` | 协同生态 L0 图表校验与修复工具包 |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.7.0` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.7.0` | 协同生态 L0 MorphDoc 异步 HTTP SDK |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 目标 `beta` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.9` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.9` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.9` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-beta.9` 架构拆分与跨包对接变化摘要

1. **`agent-runtime` 三包拆分与五表微内核**：宿主若已有自有业务表与路由，可仅安装 `tidaltolabs-agent-runtime`（零 SQLAlchemy/FastAPI 强依赖），通过细粒度 Protocol 端口或 `tidaltolabs-agent-runtime-sqlalchemy` 的 `TableMappingSpec`（含 `put_optional` 保护 `nullable=False` 宿主列）与 `EmbeddedJsonAuditStore` 同构接入自有表；需开箱即用路由时再装 `[fastapi]`。
2. **`agent-plugins` 拆分 `tidaltolabs-agent-eval` 与懒加载**：仅使用评测能力（`EvalRunner`、`AsyncEvalRunner`、`KernelBoundaryGuard` 等）的宿主或 CI 任务可单独安装 `tidaltolabs-agent-eval`（零 `agent-runtime` 依赖）；`tidaltolabs-agent-plugins` 根包改为 PEP 562 懒加载，不再把 `agent-runtime` 拉入基础依赖。
3. **跨生态依赖升级至 `markdown-kit@0.7.0`**：`agent-plugins` 将 `[report]`/`[pdf]`/`[all]` 对 `tidaltolabs-markdown-{echarts,mermaid}` 与 `tidaltolabs-morphdoc` 的下界升为 `>=0.7.0,<1.0`；`agent-web-demo` 同步消费 `@tidaltolabs/markdown-{mermaid,stream}@^0.7.0` 与 `@tidaltolabs/table-export@^0.7.0`。
