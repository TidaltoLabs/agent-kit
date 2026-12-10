# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **Python 侧全 5 包正式发版完成（PyPI `0.1.0` 全线可拉取，Node/npm 待统一配置凭据后推 Tag 发版）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已挂载（PyPI 已发，npm 待发） | `6010c7326b18af591dd8d4de5b6559e5c3ec316a` | `0.1.0 (PyPI 已发，待 npm 补打 v0.1.0)` | SSE v1 13 类事件帧、Canonical 消息块、Task/HITL 契约与纯 OIDC 发布流 |
| `agent-llm` | L0 | Python | 已发版（`v0.1.0`） | `e526965a458059bac852a50dd405ab7c7c8b353f` | `v0.1.0` | 类 `pi-ai` Wire API × Provider × Model × Slot、`LlmRouter.from_file`、Rerank fallback 与 `/v1` 防重 |
| `agent-core` | L1 | Python | 已发版（`v0.1.0`） | `5a31919555d8b401735a77963172c38f3525bdab` | `v0.1.0` | System 0/1/2 三层控制平面、HITL 回执透传与单轮批准、实时 `subagent_step`（已切正式 PyPI 源） |
| `agent-runtime` | L1 | Python | 已发版（`v0.1.0`） | `84af87443f5d8fac920044272a576cfaa092e651` | `v0.1.0` | 跨 Worker SSE 断点续流、FastAPI 7 端点适配器、跨轮自动摘要压缩与停机治理（已切正式 PyPI 源） |
| `agent-web-core` | L1 | Node / TS | 已挂载（v0.1.0 待发） | `5a498c6924ef61b9a3ee3c380be5e48c390bfed9` | `0.1.0` | `TurnController.buildHitlResolution`、`TaskBoardController.startAutoRefresh`、双包独立许可与纯 OIDC 发版 |
| `agent-plugins` | L2 | Python | 已发版（`v0.1.0`） | `138bbaa8b46d9198638fa5e258fb681eb7a6e9f0` | `v0.1.0` | `[report]`/`[excel]`/`[pdf]`/`[scheduler]`/`[eval]` 积木（已切正式 PyPI 源） |
| `agent-web-demo` | Demo | Node / Vue 3 | 已挂载（Demo 就绪） | `4a45bc9cea69803d95380d928fba91e0056c31e6` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠、HITL 批准与智能任务看板交互样板 |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.1.0` | `v0.1.0` 已发布 PyPI |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.1.0` | `v0.1.0` 已发布 PyPI |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.1.0` | `v0.1.0` 已发布 PyPI |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.1.0` | `v0.1.0` 已发布 PyPI |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.1.0` | `v0.1.0` 已发布 PyPI |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.1.0` | Phase 1 源码基线就绪（待 npm 凭据配置后发 `v0.1.0`） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.1.0` | Phase 3 源码基线就绪（待 npm 凭据配置后发 `v0.1.0`） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.1.0` | Phase 3 源码基线就绪（待 npm 凭据配置后发 `v0.1.0`） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

由 `node scripts/version-matrix.mjs --strict` 扫描结果：全部 5 个 PyPI 包（`0.1.0`）与 3 个 npm 包（`0.1.0`）跨仓依赖全部对齐，与兄弟生态 `TidaltoLabs/markdown-kit`（`@tidaltolabs/markdown-stream`、`tidaltolabs-markdown-echarts`、`tidaltolabs-markdown-mermaid`）实现正交集成；Python 侧已全部移除临时 `[tool.uv.sources]` 改回正式 PyPI 源，Node 侧暂于 `pnpm-workspace.yaml` 通过 `overrides` 指向 Git 仓库，待后续统一配好 npm 发布后切换公共源。
