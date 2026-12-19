---
title: D33 · agent-core 正交子状态收敛、ExecutionProfile 去开关汤与 PromptCatalog 国际化
type: decision
status: accepted
decision_id: D33
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D33 · `agent-core` 正交子状态收敛、`ExecutionProfile` 去开关汤与 `PromptCatalog` 国际化

## 一、背景

`R01` 审计指出 `agent-core` 虽然保持了零 Web/DB 导入的物理纯净度，但存在三大结构性抽象失控：
1. **92 字段三袋混装**：`TurnState`(42) + `AgentContext`(32) + `TurnRunContext`(18) 字段职责重叠、双向 `@property` 镜像写，外加顶层 `__init__.py` 扁平倾倒 184 个符号；
2. **子代理 7-flag 开关汤**：`SubagentRunner` 通过在 `TurnSpec` 硬关 7 个布尔开关并在 `phases.py` 散布 6 处 `if spec.is_subagent` 特判分支来复用主循环，导致子代理漏算父账本且超时不闭合卡片；
3. **12 文件硬编码简体中文与 BI/运维模板**：`output_guard.py` 写死“近 7 天/物理表名/`[[chart:...]]`”，整个 `egress_guards.py` 为中文语种/时态改写，违背通用 L1 内核定位。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 保留大平铺状态袋与 7-flag，仅修复 P0 Bug** | 短期改动小 | 内核认知税与中文/BI 耦合长期锁死，无法向 `pi-agent-core` 级清晰度演进 |
| **B. 正交子状态分组 + `ExecutionProfile` 消除开关汤 + `PromptCatalog` 国际化并将中文/BI 守卫迁出 L1 至 `agent-plugins`** | 状态归属清晰可追踪、主从同构真正由组合而非布尔分支驱动、L1 内核实现语言与领域彻底中性 | 涉及 `TurnSpec`/`TurnState`/`AgentContext` 与 `egress_guards` 的 Breaking 调整，需同步升级 `agent-runtime`/`agent-plugins` 与迁移文档 |

## 三、决定

采用**选项 B**：
1. 将 `TurnState` 重构为正交子状态组合（`usage: TurnUsageState`、`compaction: CompactionState`、`tools: ToolVisibilityState`、`retries: RetryState`），移除 `TurnState <-> AgentContext` 隐式双写与 `TurnRunContext` 重复计数器，并把 `emitted_chart_ids`/`emitted_artifact_ids`/`emitted_task_uids` 收敛为通用 `EmittedResourceTracker`；
2. 抽象可组合的 **`ExecutionProfile`**（内置 `MAIN_TURN_PROFILE` / `SUBAGENT_PROFILE`）取代 `TurnSpec` 7 个开关与 `phases.py` 中的 `is_subagent` 特判；
3. 引入 **`PromptCatalog`**（内置 `DefaultEnPromptCatalog` / `DefaultZhPromptCatalog`）统一收纳内核全部控制提示词；将 `egress_guards` 与 BI/运维兜底模板（`DEFAULT_BUSINESS_FALLBACK_PROFILE` / `DEFAULT_TECHNICAL_FALLBACK_PROFILE`）迁出 `agent-core` 至 `agent-plugins`；
4. 7 类 Hook Protocol 统一显式声明 `failure_policy`，收窄 `agent-core/__init__.py` 公开符号面并拆分超千行单文件。

## 四、理由

1. 对标 `pi-agent-core`，内核健壮性的第一前提是**状态所有权一目了然、分支表面积可控**；
2. 把中文/BI 守卫迁出 L1 后，通用 Coding/Workflow/多语言宿主才能真正把 `agent-core` 当作无污染底座使用；
3. 借 `D29` `v1.1.0` 窗口一次性清理，避免长期背负 `TurnState` 双份属性代理。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| `TurnState` 顶层 42 字段平铺直访问与 `agent_core.egress_guards` 直导 | 下游直接操作内核内部状态的自定义 Hook/Reconciler 需改走子状态路径，使用中文出口改写的宿主需从 `agent-plugins` 导入 |
| `TurnSpec` 7 个细粒度布尔开关参数 | 改由构造或派生 `ExecutionProfile` 配置，升级需调整自定义子代理调用处 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 未来出现强需求要求 2 层以上递归子代理树编排 | 扩展 `ExecutionProfile` 与 `SubagentRunner` 支持受控 `max_depth > 1` 与分层预算账本 |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C69`、`C70`、`C71` |
| `docs/milestones/M30-core-state-profile-i18n.md` | 细化重构交付物、P0/P1 清零与测试验收门禁 |
| `docs/SEAMS.md`、`docs/MIGRATION.md` | 刷新接缝 3/4 与 `1.0 -> 1.1` 内核迁移指南 |
