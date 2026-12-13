# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **全栈生态协同升级发版完成（`agent-protocol` 升 `v0.5.1`、`agent-core` 升 `v0.8.0`、`agent-runtime` 升 `v0.5.0`、`agent-web-core` 升 `v0.5.0`、`agent-plugins` 升 `v0.7.0`；`agent-llm` 保持 `v0.3.0`，`safe-sql` 保持 `v0.1.0`，`agent-web-demo` 保持 `v0.3.0`）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.5.1`） | `a3136facf315bf959c9bc09588d61970e6a9b80c` | `v0.5.1` | 补齐 `SubagentStepPayload` 五个明细扩展字段（`toolName`/`latencyMs`/`ok`/`errorCode`/`argsSummary`）及快照 `SnapshotStepRecord.hidden`/`is_meta` 双端对称累加透传 |
| `agent-llm` | L0 | Python | 已发版（`v0.3.0`） | `5d02626350dedd4fb2d60a09cc6f8c26b026c5c4` | `v0.3.0` | 对标 `pi-ai` 通用对接底座：新增 `ModelCapabilityRegistry` 声明式能力表、家族思考参数投影与 `strip_thinking_keys`、`audio`/`file` 多模态块、`prepare_handoff_messages` 跨模型无损切换及 `LlmRouter` 运行时选型/切槽 API |
| `safe-sql` | L0 | Python | 已发版（`v0.1.0`） | `2f246e9eefa52b683a7c03053f0c1490f0abf035` | `v0.1.0` | 多方言只读 SQL AST 守卫、自愈提示与标识符安全引用零业务状态库 |
| `agent-core` | L1 | Python | 已发版（`v0.8.0`） | `1d21d4c6145bb4f85ece93ad9ff01628bc5aebad` | `v0.8.0` | 开放 `AgentLoopEngine` 全生命周期扩展抽象（`StepOptionsResolver`、`StepPresentationResolver`、`TurnFinalizeHook`、`TurnErrorHook`、`BudgetNudgeBuilder`、`on_micro_compacted`、`run_started_extra_builder`、`stream_synthesis`）、`SubagentRunner` 同步扩展与边界防线及双端参数归一化/引导备注去重拼接修复 |
| `agent-runtime` | L1 | Python | 已发版（`v0.5.0`） | `03ac74918b68f50c6da89c05d01e934d41196303` | `v0.5.0` | `AgentSessionService.start_turn()` 支持透传外部 `is_cancelled`（自动组合 `broker.is_cancelled`）、`before_step` 与 `on_step_persisted`，对齐 `protocol>=0.5.1`、`core>=0.8.0` |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.5.0`） | `98e17fec5dad775f4fff3602ddb3f441c2e777ca` | `v0.5.0` | `StepCardView`、`SubagentStepView`、`reduceTurnFrame` 与 `hydrateTurnState` 全链路透传 `hidden`/`isMeta` 与子代理步骤明细字段，新增 `getVisibleSteps()` 辅助选择器 |
| `agent-plugins` | L2 | Python | 已发版（`v0.7.0`） | `9f1fa8b682241282dfb63349f85d73d8501ef560` | `v0.7.0` | `[eval]` 打通 `EvalCaseResult`/`EvalSuiteReport` ↔ `EvalRuleEngine`/`LlmReplyJudge`/`build_eval_baseline` 零原文脱敏桥接与硬失败并集保留；`[report]` 开放提示词/参数/取消回调与门禁参数化，对齐 `protocol>=0.5.1`、`core>=0.8.0`、`runtime>=0.5.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（`v0.3.0`） | `23b7d8e8f861f74e1af1d22feb6afd38f58989f9c` | `v0.3.0 (private)` | 不发包的跨框架搭积木参考工程：演示 `custom_artifact`、动态表单 HITL、`TurnSnapshot` 历史水合、双审计看板与 React `useSyncExternalStore` 示例 |

## 二、公开与规划 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.5.1` | `v0.5.1` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.3.0` | `v0.3.0` 已发布 PyPI（OIDC） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.8.0` | `v0.8.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.5.0` | `v0.5.0` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.7.0` | `v0.7.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.5.1` | `v0.5.1` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.5.0` | `v0.5.0` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.5.0` | `v0.5.0` 已发布 npm（OIDC） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐说明

- Python 侧 `agent-protocol@0.5.1`、`agent-llm@0.3.0`、`agent-core@0.8.0`、`agent-runtime@0.5.0`、`agent-plugins@0.7.0`、`safe-sql@0.1.0` 已全部通过公共 PyPI OIDC 溯源发布并完成跨仓锁定验证与单测；各层级依赖下界已严格对齐至 `protocol>=0.5.1`、`core>=0.8.0`、`runtime>=0.5.0`、`llm>=0.3.0`。
- Node 侧 `@tidaltolabs/agent-protocol@0.5.1` 与 `@tidaltolabs/agent-{client,state}@0.5.0` 已通过 npm OIDC（带 Provenance）发布，并与 `TidaltoLabs/markdown-kit`（含 `@tidaltolabs/markdown-stream@0.2.0` 等全系列 npm OIDC 包）及 `morphdoc-server@0.5.0` 保持正交兼容。
