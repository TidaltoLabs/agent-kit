# 版本兼容矩阵

最后更新：2026-12-10

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **Phase 0（总仓建制与三层规格定稿）**，各子仓将按 `L0 -> L1 -> L2 -> Demo` 拓扑顺序在 Phase 1～3 逐一创建并挂载为 `repos/*` 子模块。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 待立项（Phase 1） | — | — | SSE v1、Canonical 消息块、Task/HITL/Telemetry 跨语言契约 |
| `agent-llm` | L0 | Python | 待立项（Phase 1） | — | — | 类 `pi-ai` Wire API × Provider × Model × Slot 统一对接层（Chat/Decision/Embedding/Rerank） |
| `agent-core` | L1 | Python | 待立项（Phase 2） | — | — | System 0/1/2 三层控制平面内核、Loop/Subagent 与工具适配器 |
| `agent-runtime` | L1 | Python | 待立项（Phase 2） | — | — | 跨 Worker SSE 断点续流、Store/Artifact/Schedule 端口抽象与停机治理 |
| `agent-web-core` | L1 | Node / TS | 待立项（Phase 3） | — | — | 框架无关 SSE 客户端、`TurnViewModel` 与 `TaskBoardController` |
| `agent-plugins` | L2 | Python | 待立项（Phase 3） | — | — | `[report]` / `[excel]` / `[pdf]` / `[scheduler]` / `[eval]` 能力插件集 |
| `agent-web-demo` | Demo | Node / Vue 3 | 待立项（Phase 3） | — | — | 不发包的 Vue 3 参考样板工程 |

## 二、规划公开 PyPI 包清单（共 5 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | — | 规划中（Phase 1） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | — | 规划中（Phase 1） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | — | 规划中（Phase 2） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | — | 规划中（Phase 2） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | — | 规划中（Phase 3） |

## 三、规划公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | — | 规划中（Phase 1） |
| `agent-web-core` | `@tidaltolabs/agent-client` | — | 规划中（Phase 3） |
| `agent-web-core` | `@tidaltolabs/agent-state` | — | 规划中（Phase 3） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为 Vue 3 交互样板工程提供参考源码，不向 npm 发包。

## 四、跨仓依赖对齐说明

待 Phase 1 子仓挂载后，运行 `pnpm run matrix` 将自动扫描 `repos/*` 内所有 `pyproject.toml` 与 `package.json` 并核对 `tidaltolabs-*` 与 `@tidaltolabs/*` 版本对齐状态。
