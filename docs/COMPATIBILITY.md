# 版本兼容矩阵

最后更新：2026-12-11

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全生态 `v0.1.0` 上线及 `M12-2`/`M12-3` Python 核心底座 `v0.2.0` 全面对齐完成（`agent-llm` / `agent-core` / `agent-runtime` / `agent-plugins` 均已升级 `v0.2.0` 并通过 PyPI OIDC 溯源上线，`--strict` 跨仓矩阵全部一致）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.1.0`） | `43c58e909db7f7352c2119f4e0f6c7dcc63718ef` | `v0.1.0` | SSE v1 13 类事件帧、Canonical 消息块、Task/HITL 契约（PyPI + npm OIDC 双发） |
| `agent-llm` | L0 | Python | 已发版（`v0.2.0`） | `bfffd456565758f859b87f2cfd29e5935c3bdb2f` | `v0.2.0` | 补充 `SystemOneAdapter` 顶层 `diagnostics`/model 请求体、`LlmRouter.ping()`、`prompt_cache_hit_tokens` 统计（正式 PyPI OIDC） |
| `agent-core` | L1 | Python | 已发版（`v0.2.0`） | `7e771934306154d725e83703f93bdaf3934c0786` | `v0.2.0` | 补充 `TextSanitizer` 敏感键/Webhook/PEM/JWT、`ContextGovernance`/`micro_compact_messages` dict 兼容、`LoopWorkingMemory.key_normalizer/reset_scope`（正式 PyPI OIDC） |
| `agent-runtime` | L1 | Python | 已发版（`v0.2.0`） | `8c8907d897ac9fe6148bbe9e3c65202e68e641a9` | `v0.2.0` | 新增 `RedisRawStreamBroker`（协议无关 `XREAD BLOCK`/Lua 原子锁/心跳）、`BackgroundTaskPool` 与 `build_scoped_object_key`/`validate_object_key`，对齐 `agent-core>=0.2.0` |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.1.0`） | `984171f9bfe786fe2df1aacfcad0fc540e7b1c0b` | `v0.1.0` | `TurnController.buildHitlResolution`、`TaskBoardController.startAutoRefresh`（正式 npm OIDC 双发） |
| `agent-plugins` | L2 | Python | 已发版（`v0.2.0`） | `26d78dca787d3903a5be99bf391b2cf8fa744d04` | `v0.2.0` | 补充 `PdfRenderClient` 对齐 `morphdoc-server@0.5.0`、零 `openpyxl` Excel 辅助函数（正式 PyPI OIDC） |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（正式源对齐） | `dcaa477bec9a2b3afe6543b3f97b4b289b35cf4f` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠、HITL 批准与智能任务看板交互样板（正式 npm 源） |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

- Python 侧 `agent-llm`、`agent-core`、`agent-runtime`、`agent-plugins` 已统一升级至 `0.2.0` 并发布至公共 PyPI（OIDC 溯源验证）；其中 `agent-plugins@0.2.0` 声明 `tidaltolabs-agent-runtime>=0.1.0` 与 `0.2.0` 向前兼容，5 包 `[all,fastapi,redis]` 公共 PyPI 同装冒烟验证通过。
- Node 侧 `@tidaltolabs/agent-*` 与 `agent-protocol@0.1.0` 全线对齐，并与兄弟生态 `TidaltoLabs/markdown-kit`（`@tidaltolabs/markdown-stream`、`tidaltolabs-markdown-echarts`、`tidaltolabs-markdown-mermaid`）及 `morphdoc-server@0.5.0` 保持正交集成。
