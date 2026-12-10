# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **Phase 3 全部完成（L0 + L1 + L2 + Demo 共 7 个子仓全部就绪并挂载）**，全生态已具备开箱「搭积木」组装能力与双语言契约门禁。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已挂载（v0.1.0 就绪） | `8505aef0e2f177b650803e5bf19ef1a40118b3a4` | `0.1.0` | SSE v1 13 类事件帧、Canonical 消息块、Task/HITL 契约及 `prepare` 构建钩子 |
| `agent-llm` | L0 | Python | 已挂载（v0.1.0 就绪） | `568f2d5c481bf653eb23fc2ef8f9bccda93cbcb8` | `0.1.0` | 类 `pi-ai` Wire API × Provider × Model × Slot 统一对接层（Chat/SystemOne Decision/Embedding/Rerank） |
| `agent-core` | L1 | Python | 已挂载（v0.1.0 就绪） | `98470772a1b660f617ad8a62fbdce0274c0b82aa` | `0.1.0` | System 0/1/2 三层控制平面内核、Loop/Subagent 与工具适配器 |
| `agent-runtime` | L1 | Python | 已挂载（v0.1.0 就绪） | `3c110d389b5c2c8656ffcf7d48dcff20ce0ef447` | `0.1.0` | 跨 Worker SSE 断点续流、Store/Artifact/Schedule 端口抽象与停机治理 |
| `agent-web-core` | L1 | Node / TS | 已挂载（v0.1.0 就绪） | `ac8ca2b90b47ec143f5e7a50001f12ec24dd89bd` | `0.1.0` | 框架无关 SSE 续流客户端、`TurnController` 与 `TaskBoardController` |
| `agent-plugins` | L2 | Python | 已挂载（v0.1.0 就绪） | `3110c6e4421c1cf90921099e690d3195c62203a3` | `0.1.0` | `[report]` / `[excel]` / `[pdf]` / `[scheduler]` / `[eval]` 能力积木集 |
| `agent-web-demo` | Demo | Node / Vue 3 | 已挂载（Demo 就绪） | `b30c866b2083761d696c401050e7a89996ad9c17` | `0.1.0 (private)` | 不发包的 Vue 3 断点续流、事件卡片折叠与 `markdown-stream` 交互样板工程 |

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
