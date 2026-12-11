# 版本兼容矩阵

最后更新：2026-12-11

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全生态 Python & TypeScript 底座 `M12-4` 协议统一版全面上线完成（`agent-protocol` / `agent-web-core` 升 `v0.2.0`，`agent-core` 升 `v0.3.0`，`agent-runtime` 升 `v0.2.1`，`agent-llm` / `agent-plugins` 保持 `v0.2.0`，PyPI + npm OIDC 溯源全部就绪）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.2.0`） | `c66b3da83b78482c5f297c73bf8712c8b825d51a` | `v0.2.0` | SSE v1 17 类标准事件帧（新增 `content_reset`、`context_compacted`、`step_retry`、`evidence_meta`）与向后兼容扩展字段（PyPI + npm OIDC 双发） |
| `agent-llm` | L0 | Python | 已发版（`v0.2.0`） | `bfffd456565758f859b87f2cfd29e5935c3bdb2f` | `v0.2.0` | 补充 `SystemOneAdapter` 顶层 `diagnostics`/model 请求体、`LlmRouter.ping()`、`prompt_cache_hit_tokens` 统计（正式 PyPI OIDC） |
| `agent-core` | L1 | Python | 已发版（`v0.3.0`） | `06bdc18d22c1c4a7e963924367c62c845d3c48a1` | `v0.3.0` | `ReadOnlyPolicy` 中缀拦截、`ToolRegistry.suggest_tool_names`/`list_tools_by_stage`、三段 `IntentGuardHook`、`SubagentRunner` 与 `AgentLoopEngine` 协作取消及 `content_reset`（正式 PyPI OIDC） |
| `agent-runtime` | L1 | Python | 已发版（`v0.2.1`） | `9a97276ce53a71eacd03b90ced94304fdbf54747` | `v0.2.1` | 修复 `RedisRawStreamBroker` 兼容 `run_started`/`conversationUid` 新建会话活跃锁注册、`finishReason=="cancelled"` 与 `error` 终态退出，继续兼容历史 `run_start`/`conversation_id`（正式 PyPI OIDC） |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.2.0`） | `54dab5603f9e435398b819036ebd5174211f448b` | `v0.2.0` | `AgentClient.streamDirect`（401 刷新重放 + HTTP 200 JSON 信封拦截）、`drainSseBuffer`、17 事件归约、`createFrameBatcher` 与 `TaskBoardController` 错误熔断（正式 npm OIDC 双发） |
| `agent-plugins` | L2 | Python | 已发版（`v0.2.0`） | `26d78dca787d3903a5be99bf391b2cf8fa744d04` | `v0.2.0` | 补充 `PdfRenderClient` 对齐 `morphdoc-server@0.5.0`、零 `openpyxl` Excel 辅助函数（正式 PyPI OIDC） |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（正式源对齐） | `dcaa477bec9a2b3afe6543b3f97b4b289b35cf4f` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠、HITL 批准与智能任务看板交互样板（正式 npm 源） |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.3.0` | `v0.3.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.2.1` | `v0.2.1` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.2.0` | `v0.2.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.2.0` | `v0.2.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.2.0` | `v0.2.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.2.0` | `v0.2.0` 已发布 npm（OIDC + SLSA Provenance） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

- Python 侧 `agent-protocol@0.2.0`、`agent-core@0.3.0`、`agent-runtime@0.2.1`、`agent-llm/plugins==0.2.0` 已全部通过公共 PyPI OIDC 溯源发布并完成同装冒烟验证。
- Node 侧 `@tidaltolabs/agent-protocol/client/state@0.2.0` 已全部通过 npm OIDC + SLSA Provenance 发布对齐，并与兄弟生态 `TidaltoLabs/markdown-kit`（`@tidaltolabs/markdown-stream`、`tidaltolabs-markdown-echarts`、`tidaltolabs-markdown-mermaid`）及 `morphdoc-server@0.5.0` 保持正交集成。
