# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **`v1.0.0-beta.1` 水平触发同构架构全生态预发布上线完成**（6 个核心发包仓 `agent-protocol`、`agent-llm`、`agent-core`、`agent-runtime`、`agent-web-core`、`agent-plugins` 统一发版 `v1.0.0-beta.1`，PyPI 同步上线 PEP 420 `1.0.0b1`，npm 发布于 `beta` 频道并保留原有 `latest` 0.x 稳定线；`safe-sql` 保持 `v0.1.0`，`agent-web-demo` 保持 `v0.3.0`）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 预发布（`v1.0.0-beta.1`） | `5153ca78f521d4f26908d8abad35e2e5acf27e8d` | `v1.0.0-beta.1` | 新增 `TurnPhase`（11 态）、`TransitionRecord` 状态机契约，补齐 `TurnSnapshot.phase`/`transitions` 及 TS/Python 双端校验与夹具 |
| `agent-llm` | L0 | Python | 预发布（`v1.0.0-beta.1`） | `15e91cf535684f2a9f6b90c6d263b6422a6d2173` | `v1.0.0-beta.1` | 新增声明式单步判断契约 `JudgmentSpec` / `run_judgment`、传输瞬时退避重试 `retry` 及 `is_truncated`（含 `tool_calls` 截断判据）截断翻倍原语 |
| `safe-sql` | L0 | Python | 已发版（`v0.1.0`） | `2f246e9eefa52b683a7c03053f0c1490f0abf035` | `v0.1.0` | 多方言只读 SQL AST 守卫、自愈提示与标识符安全引用零业务状态库 |
| `agent-core` | L1 | Python | 预发布（`v1.0.0-beta.1`） | `10e37d63aefa665e05673614d56782412d4a2f7` | `v1.0.0-beta.1` | 重构为 `ReconcileLoopKernel` 水平触发状态协调内核（`TurnSpec`/`TurnState`/`StateReconciler`）；`SubagentFrameProjector` 实现主子代理同构；补齐 4 档预算、`BudgetAccount`、`compaction_helped`、`ToolGraph`/`Disclosure`/`TimeContextSuffixHook` 与 `failure_policy` 隔离 |
| `agent-runtime` | L1 | Python | 预发布（`v1.0.0-beta.1`） | `0f129b596a636b3e440f30aab40dc701158ff049` | `v1.0.0-beta.1` | `AgentSessionService` 将 `done.telemetry` 内的 `phase` 与 `transitions` 自动落盘至持久化 `TurnSnapshot`，对齐 `protocol>=1.0.0b1`、`core>=1.0.0b1` |
| `agent-web-core` | L1 | Node / TS | 预发布（`v1.0.0-beta.1`） | `86e7da76799224918cb602684341bcc67abfd0d6` | `v1.0.0-beta.1` | 双包 `@tidaltolabs/agent-{client,state}` 同步扩展 `TurnPhase` / `TransitionRecord` 归约与历史快照水合 |
| `agent-plugins` | L2 | Python | 预发布（`v1.0.0-beta.1`） | `f59a20eaef4e07a25a6486a62afcf0a25bef353e` | `v1.0.0-beta.1` | 新增 `[safety]` 两阶段安全闸（Unicode NFKC/零宽剥离 + Aho-Corasick + `run_judgment` fail-closed 复核）、增强 `[gateway]` `SlashCommandRouterHook` 与容器 cgroup 感知 `BoundedTtlCache`、增强 `[eval]` `DecisionTraceCollector` 与 `KernelBoundaryGuard` |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（`v0.3.0`） | `23b7d8e8f861f74e1af1d22feb6afd38f58989f9c` | `v0.3.0 (private)` | 不发包的跨框架搭积木参考工程，当前锁定 0.4/0.5 稳定参考基线 |

## 二、公开与规划 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b1` | `v1.0.0-beta.1` 已发布 PyPI（Pre-release，OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | beta 频道版本 | latest 稳定版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.1` | `0.5.1` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.1` | `0.5.0` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.1` | `0.5.0` | `v1.0.0-beta.1` 已发布 npm `--tag beta`（OIDC） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐说明

- **Python 侧**：`tidaltolabs-agent-{protocol,llm,core,runtime,plugins}==1.0.0b1` 与 `tidaltolabs-safe-sql>=0.1.0` 已全部通过公共 PyPI OIDC 溯源发布并完成隔离环境共存冒烟与全链路状态机闭环验证；各层级依赖下界已严格对齐至 `>=1.0.0b1`（`uv` / `pip` 需显式允许 pre-release 或固定 `==1.0.0b1`）。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.1` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.1` 均发布至 npm `beta` dist-tag，`latest` 继续安全保留 0.x 稳定版本（`0.5.1` / `0.5.0`）；并与 `TidaltoLabs/markdown-kit` 正交兼容。待 `huanxi` 等下游业务系统联合联调稳定后，再统一推进 `1.0.0` 正式版切正。
