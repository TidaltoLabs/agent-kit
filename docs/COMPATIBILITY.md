# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全栈接缝审查与发版流水线就绪收口完成（L0 + L1 + L2 + Demo 共 7 个子仓全部绿灯）**，已通过 7 包 PEP 420 同装、`twine check` 与 3 包 npm tarball 隔离消费验证（尚未打 Tag 发版）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已挂载（v0.1.0 待发） | `96b996fd5d8a3c82420688dddd88297c362ec760` | `0.1.0` | SSE v1 13 类事件帧、Canonical 消息块、Task/HITL 契约、双端独立许可证与发布流水线 |
| `agent-llm` | L0 | Python | 已挂载（v0.1.0 待发） | `e526965a458059bac852a50dd405ab7c7c8b353f` | `0.1.0` | 类 `pi-ai` Wire API × Provider × Model × Slot、`LlmRouter.from_file`、Rerank fallback 与 `/v1` 防重 |
| `agent-core` | L1 | Python | 已挂载（v0.1.0 待发） | `504709d0406dc664b4d51143d63a8dcafdbbf0bf` | `0.1.0` | System 0/1/2 三层控制平面、HITL 回执透传与单轮批准、实时 `subagent_step` 流与发布流水线 |
| `agent-runtime` | L1 | Python | 已挂载（v0.1.0 待发） | `9f9043eed1a31ecc812ff20e1ed3957d36afa181` | `0.1.0` | 跨 Worker SSE 断点续流、FastAPI 7 端点适配器、跨轮自动摘要压缩、优雅停机与发布流水线 |
| `agent-web-core` | L1 | Node / TS | 已挂载（v0.1.0 待发） | `1a5d02e94188a6ff5202beec8040a92b048b078a` | `0.1.0` | `TurnController.buildHitlResolution`、`TaskBoardController.startAutoRefresh`、双包独立许可与发版校验 |
| `agent-plugins` | L2 | Python | 已挂载（v0.1.0 待发） | `999ab6fdfb3235265cb84fa45eebaecbfe121f4b` | `0.1.0` | `[report]`/`[excel]`/`[pdf]`/`[scheduler]`/`[eval]` 积木（懒加载可选依赖与全链路组装门禁） |
| `agent-web-demo` | Demo | Node / Vue 3 | 已挂载（Demo 就绪） | `4a45bc9cea69803d95380d928fba91e0056c31e6` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠、HITL 批准与智能任务看板交互样板 |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.1.0` | Phase 1 源码基线就绪（待发 PyPI Tag） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.1.0` | Phase 1 源码基线就绪（待发 PyPI Tag） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.1.0` | Phase 2 源码基线就绪（待发 PyPI Tag） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.1.0` | Phase 2 源码基线就绪（待发 PyPI Tag） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.1.0` | Phase 3 源码基线就绪（待发 PyPI Tag） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.1.0` | Phase 1 源码基线就绪（待发 npm Tag） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.1.0` | Phase 3 源码基线就绪（待发 npm Tag） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.1.0` | Phase 3 源码基线就绪（待发 npm Tag） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

由 `node scripts/version-matrix.mjs --strict` 扫描结果：全部 5 个 PyPI 包（`0.1.0`）与 3 个 npm 包（`0.1.0`）跨仓依赖全部对齐，与兄弟生态 `TidaltoLabs/markdown-kit`（`@tidaltolabs/markdown-stream`、`tidaltolabs-markdown-echarts`、`tidaltolabs-markdown-mermaid`）实现正交集成；未发公共 registry Tag 前，Python 侧在 `[tool.uv.sources]` 锁定指向对应仓库 `main` 分支，Node 侧在 `pnpm-workspace.yaml` 通过 `overrides` 指向 Git 仓库。
