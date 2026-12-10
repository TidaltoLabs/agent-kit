# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全生态 `v0.1.0` 正式发布收口完成（5 个 PyPI 包 + 3 个 npm 包全线 OIDC 溯源上线，全部下游已切公共注册表源）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.1.0`） | `43c58e909db7f7352c2119f4e0f6c7dcc63718ef` | `v0.1.0` | SSE v1 13 类事件帧、Canonical 消息块、Task/HITL 契约（PyPI + npm OIDC 双发） |
| `agent-llm` | L0 | Python | 已发版（`v0.1.0`） | `e526965a458059bac852a50dd405ab7c7c8b353f` | `v0.1.0` | 类 `pi-ai` Wire API × Provider × Model × Slot、`LlmRouter.from_file`、Rerank fallback 与 `/v1` 防重 |
| `agent-core` | L1 | Python | 已发版（`v0.1.0`） | `5a31919555d8b401735a77963172c38f3525bdab` | `v0.1.0` | System 0/1/2 三层控制平面、HITL 回执透传与单轮批准、实时 `subagent_step`（正式 PyPI 源） |
| `agent-runtime` | L1 | Python | 已发版（`v0.1.0`） | `84af87443f5d8fac920044272a576cfaa092e651` | `v0.1.0` | 跨 Worker SSE 断点续流、FastAPI 7 端点适配器、跨轮自动摘要压缩与停机治理（正式 PyPI 源） |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.1.0`） | `984171f9bfe786fe2df1aacfcad0fc540e7b1c0b` | `v0.1.0` | `TurnController.buildHitlResolution`、`TaskBoardController.startAutoRefresh`（正式 npm OIDC 双发） |
| `agent-plugins` | L2 | Python | 已发版（`v0.1.0`） | `138bbaa8b46d9198638fa5e258fb681eb7a6e9f0` | `v0.1.0` | `[report]`/`[excel]`/`[pdf]`/`[scheduler]`/`[eval]` 积木（正式 PyPI 源） |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（正式源对齐） | `dcaa477bec9a2b3afe6543b3f97b4b289b35cf4f` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠、HITL 批准与智能任务看板交互样板（正式 npm 源） |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.1.0` | `v0.1.0` 已发布 npm（OIDC + SLSA Provenance） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

由 `node scripts/version-matrix.mjs --strict` 扫描结果：全部 5 个 PyPI 包（`0.1.0`）与 3 个 npm 包（`0.1.0`）跨仓依赖全部对齐，与兄弟生态 `TidaltoLabs/markdown-kit`（`@tidaltolabs/markdown-stream`、`tidaltolabs-markdown-echarts`、`tidaltolabs-markdown-mermaid`）实现正交集成；Python（PyPI）与 Node（npm）双侧均已全面移除临时 Git 源覆盖，锁定公共注册表正式版并通过全自动 OIDC Trusted Publishing 验证。
