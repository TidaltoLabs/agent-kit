# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **Phase 2 完成（L0 双基座 + L1 控制平面与有状态运行时已全部落地并挂载）**，后续 L2（`agent-plugins`）与前端（`agent-web-core` / `agent-web-demo`）将按拓扑顺序在 Phase 3 逐一建立并挂载。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已挂载（v0.1.0 就绪） | `2f478c9375fc137d7152906d8b0f63305eb76fd4` | `0.1.0` | SSE v1 13 类事件帧、Canonical 消息块与 Task/HITL/Telemetry 双端同源契约 |
| `agent-llm` | L0 | Python | 已挂载（v0.1.0 就绪） | `568f2d5c481bf653eb23fc2ef8f9bccda93cbcb8` | `0.1.0` | 类 `pi-ai` Wire API × Provider × Model × Slot 统一对接层（Chat/SystemOne Decision/Embedding/Rerank） |
| `agent-core` | L1 | Python | 已挂载（v0.1.0 就绪） | `98470772a1b660f617ad8a62fbdce0274c0b82aa` | `0.1.0` | System 0/1/2 三层控制平面内核、Loop/Subagent 与工具适配器 |
| `agent-runtime` | L1 | Python | 已挂载（v0.1.0 就绪） | `3c110d389b5c2c8656ffcf7d48dcff20ce0ef447` | `0.1.0` | 跨 Worker SSE 断点续流、Store/Artifact/Schedule 端口抽象与停机治理 |
| `agent-web-core` | L1 | Node / TS | 待立项（Phase 3） | — | — | 框架无关 SSE 客户端、`TurnViewModel` 与 `TaskBoardController` |
| `agent-plugins` | L2 | Python | 待立项（Phase 3） | — | — | `[report]` / `[excel]` / `[pdf]` / `[scheduler]` / `[eval]` 能力插件集 |
| `agent-web-demo` | Demo | Node / Vue 3 | 待立项（Phase 3） | — | — | 不发包的 Vue 3 参考样板工程 |

## 二、公开与规划 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.1.0` | Phase 1 源码基线就绪（待发 PyPI Tag） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.1.0` | Phase 1 源码基线就绪（待发 PyPI Tag） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.1.0` | Phase 2 源码基线就绪（待发 PyPI Tag） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.1.0` | Phase 2 源码基线就绪（待发 PyPI Tag） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | — | 规划中（Phase 3） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.1.0` | Phase 1 源码基线就绪（待发 npm Tag） |
| `agent-web-core` | `@tidaltolabs/agent-client` | — | 规划中（Phase 3） |
| `agent-web-core` | `@tidaltolabs/agent-state` | — | 规划中（Phase 3） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

由 `node scripts/version-matrix.mjs` 扫描结果：L0（`agent-protocol` / `agent-llm`）与 L1（`agent-core` / `agent-runtime`）已全面通过跨仓依赖与版本兼容检查，未发 PyPI 前统一在 `[tool.uv.sources]` 锁定指向对应仓库 `main` 分支。
