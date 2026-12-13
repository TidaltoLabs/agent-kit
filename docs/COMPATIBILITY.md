# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前处于 **`v1.0.0-beta.1` 水平触发同构架构全生态预发布上线及文档/契约全面校准完成**（6 个核心发包仓已发布 `v1.0.0-beta.1`，PyPI 同步上线 PEP 440 `1.0.0b1`，npm 发布于 `beta` 频道并保留原有 `latest` 0.x 稳定线；`safe-sql` 保持 `v0.1.0`，`agent-web-demo` 保持 `v0.3.0`。本次仅补齐各仓 README / AGENTS / 规格与接缝文档，不重打发版 tag）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 对应发版标签 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 预发布（`v1.0.0-beta.1`） | `900f0ddd166e8b0109d4a92c81c226cdd4095f19` | `v1.0.0-beta.1` | 18 类 SSE v1、Canonical 消息、`TurnPhase`（11 态）/`TransitionRecord`/`TurnSnapshot`、双审计模型，并已更新文档及类型收窄示例 |
| `agent-llm` | L0 | Python | 预发布（`v1.0.0-beta.1`） | `e4ab91d01bca78019cd666cdd22a474979f1728d` | `v1.0.0-beta.1` | 声明式 `JudgmentSpec`/`run_judgment`、`RetryPolicy`/`is_truncated`、`ModelCapabilityRegistry`、窗口探针与热切槽位，并已更新接入文档 |
| `safe-sql` | L0 | Python | 已发版（`v0.1.0`） | `1649a82d11798838ca6c6977b8aba743fd98e80b` | `v0.1.0` | 受限 JSON Schema 校验、参数化模板（`#{name}`）字面量渲染、报错脱敏摘要、26 条黄金契约与可选 `sqlglot`（`[ast]`）静态沙箱，并补齐 `AGENTS.md` |
| `agent-core` | L1 | Python | 预发布（`v1.0.0-beta.1`） | `6f1afc767e05e21301371a0d7c233b4c75fcfd68` | `v1.0.0-beta.1` | `ReconcileLoopKernel` 水平触发内核、5 大步前 `StateReconciler`、主子代理同构 `SubagentFrameProjector`、7 大 Hook、`ToolGraph`/渐进披露、4 档位预算与 `TimeContextSuffixHook`，并已重构接入文档 |
| `agent-runtime` | L1 | Python | 预发布（`v1.0.0-beta.1`） | `3b69d9faba51f7e2f6ba47321139b2e8b8a45143` | `v1.0.0-beta.1` | 六大端口（含 `AuditStore`）、`raw_broker`、透传步级回调、`TurnSnapshot`（`phase`/`transitions`）落盘，并已更新接入文档 |
| `agent-web-core` | L1 | Node / TS | 预发布（`v1.0.0-beta.1`） | `711d40737bc78f4be0498c88fbd96a2f7714a4bb` | `v1.0.0-beta.1` | 双包 `@tidaltolabs/agent-{client,state}` 归约与水合 `TurnPhase`/`TransitionRecord`、13 端点客户端与 `getVisibleSteps()`，并已更新文档及元数据 |
| `agent-plugins` | L2 | Python | 预发布（`v1.0.0-beta.1`） | `fc2e6d40a363d8d2bc7a67b46132930a77b5f0ff` | `v1.0.0-beta.1` | 八大官方 extras（含 `[safety]`、`[gateway]`、`[eval]` 新能力及 `morphdoc` PDF 委托），并已同步文档与 docstring |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（`v0.3.0`） | `d587614264377c55a351f6871cf987046b401af1` | `v0.3.0 (private)` | 不发包的参考样板（锚定 `@tidaltolabs/agent-*@^0.4.0` 稳定基线，演示 7 大场景与 `v1.0.0-beta.1` 演进契约） |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 440） | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `beta` 频道版本 | `latest` 稳定版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.1` | `0.5.1` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.1` | `0.5.0` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.1` | `0.5.0` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐说明

- **Python 侧**：`tidaltolabs-agent-{protocol,llm,core,runtime,plugins}==1.0.0b1` 与 `tidaltolabs-safe-sql>=0.1.0` 已全部通过公共 PyPI OIDC 溯源发布并完成隔离环境共存冒烟与全链路状态机闭环验证；各层级依赖下界已严格对齐至 `>=1.0.0b1`（`uv` / `pip` 需显式允许 pre-release 或固定 `==1.0.0b1`）。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.1` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.1` 均发布至 npm `beta` dist-tag，`latest` 继续安全保留 0.x 稳定版本（`0.5.1` / `0.5.0`）；并与 `TidaltoLabs/markdown-kit` 正交兼容。待 `huanxi` 等下游业务系统联合联调稳定后，再统一推进 `1.0.0` 正式版切正。
