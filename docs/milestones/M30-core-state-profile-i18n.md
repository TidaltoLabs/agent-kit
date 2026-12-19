---
title: M30 · agent-core 正交重构、去开关汤国际化与 P0 清零
type: milestone
status: pending
milestone: M30
version_range: 1.1.0rc1
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D33-core-substate-profile-and-i18n]]"
---

# M30 · `agent-core` 正交重构、去开关汤国际化与 P0 清零（`1.1.0rc1`）

> **依赖**：`M29`（消费新版 `agent-protocol` 与 `agent-llm` 本地 wheel）。**并行批次**：`1.1 · Wave 2A`（与 `M31b` `agent-web-core` 并行）。

---

## 一、目标

对 `agent-core` 实施深度结构纯化与安全/正确性加固：将 92 字段三袋状态收敛为正交子状态、用 `ExecutionProfile` 消除子代理 7-flag 开关汤、以 `PromptCatalog` 清除 12 文件硬编码中文并将 `egress_guards`/BI 兜底模板迁出 L1；同时 100% 清零 `R01` 检出的 `plain_text()` 误用、作用域熔断失效、高风险审批默认裸奔、`-0` 切片、配对破坏幂等、并发批早退丢结果、子代理漏账与本地工具无超时等全部 P0/P1 缺陷。

---

## 二、非目标

- ❌ **不改变 12 态 `TurnPhase` 与 `ALLOWED_TRANSITIONS` 核心语义**：保留已验证的状态机契约，仅精简其承载代码与状态结构；
- ❌ **不在 `agent-core` 引入 Web/DB/Redis 依赖**：严守零框架耦合红线；
- ❌ **不在此里程碑实现 `agent-plugins.egress` 迁移后的插件适配测试**：本里程碑完成 L1 抽离与契约定义，插件侧落位于 `M32` 完成。

---

## 三、前置调研

### 3.1 内部调研（四问与源码证据）

| 问题 | 具体证据 |
| --- | --- |
| **复用哪些已有模块** | `repos/agent-core/src/tidaltolabs/agent_core/{kernel,phases,context,compaction,tool_batch,tools,hooks,subagent,disclosure,output_guard,egress_guards,memory,app,__init__}.py`（共 19 模块，9,877 LOC） |
| **哪些接口需增删调整** | 1. **`TurnState` / `AgentContext` / `TurnRunContext`**：拆出 `TurnUsageState`、`CompactionState`、`ToolVisibilityState`、`RetryState`、`EmittedResourceTracker`；移除 `TurnState <-> AgentContext` 双向 `@property` 镜像写；<br>2. **`TurnSpec` / `ExecutionProfile`**：以可组合 `ExecutionProfile`（`MAIN_TURN_PROFILE` / `SUBAGENT_PROFILE`）替换 `TurnSpec` 7 个关闭开关及 `phases.py` 6 处 `if spec.is_subagent` 特判；<br>3. **国际化与去业务化**：新增 `PromptCatalog`（`DefaultEnPromptCatalog` / `DefaultZhPromptCatalog`）；将 `egress_guards.py` 与 `DEFAULT_BUSINESS_FALLBACK_PROFILE`/`DEFAULT_TECHNICAL_FALLBACK_PROFILE` 从 `agent-core` 移除（迁往 `M32` `agent-plugins`）；收窄 `__init__.py` 184 个扁平导出并拆分 `hooks.py`/`phases.py`/`kernel.py` 超千行文件；<br>4. **安全与正确性接口**：`ToolSpec` 新增 `scope_key: str = "default"` 与 `timeout_sec: float | None = None`；`ToolRegistry.dispatch` 对未批准 `require_approval` 强制 Fail-Closed；7 类 Hook Protocol 统一声明 `failure_policy: FailurePolicy`；`CompactionOutcome` 增加 `llm_failed: bool` 字段激活真实 Tier 2 故障熔断锁。 |
| **与既有设计的冲突点** | 1. 遵循 `D29`/`D33` 调整 `C34` 中的平铺上下文结构与 `C40` 后的扁平导出列表；<br>2. 修正 `C08` 子代理漏算父账本与超时未闭合卡片缺口、`C09`/`C71` 补齐默认 `AgentRuntimeApp` 审批安全底线。 |
| **受哪些已落定决策约束** | `C05`、`C08`、`C09`、`C23`、`C34`–`C37`、`C50`、`C69`–`C71`、`D29`、`D33`。 |

### 3.2 外部调研判定

- **不需要新增外部调研**。原因：`pi-agent-core` 的状态极简范式与 `agent-core` 全部 P0/P1 缺陷均已在 `R01` 完成源码级对标与核验。

---

## 四、交付物

- [ ] **状态收敛与模块瘦身（`C69`）**：
  - [ ] 重构 `TurnState` / `AgentContext` / `TurnRunContext` 为正交子状态组合 + 通用 `EmittedResourceTracker`（清除 `phases.py:84-91` 对 `ChartArtifactPayload` 等具体业务事件硬嗅探）；
  - [ ] 引入 `ExecutionProfile` 消除 `TurnSpec` 7-flag 与 `phases.py` 6 处 `is_subagent` 特判；
  - [ ] 拆分 `hooks.py`（1,165）、`phases.py`（1,130）、`kernel.py`（1,089）等破千行文件为内聚子模块，将 `__init__.py` 公开符号从 184 个收敛至清晰核心面。
- [ ] **语言中性与领域纯化（`C70`）**：
  - [ ] 引入 `PromptCatalog` 协议与 En/Zh 默认实现，消除 12 个文件内的硬编码中文提示词；
  - [ ] 将 `egress_guards.py` 与 `output_guard.py` 内的 BI/运维中文兜底模板从 `agent-core` 剥离（迁往 `M32` `agent-plugins`）。
- [ ] **全部 P0/P1 健壮性与安全缺陷清零（`C70`, `C71`）**：
  - [ ] **P0-1**：统一消息可读文本提取（覆盖 `text`、`tool_call`、`tool_result.content`），彻底修复 Tier 2 滚动摘要丢光工具结果与 Subagent 观测兜底空白；
  - [ ] **P0-2**：`ToolSpec.scope_key` 贯通 `tool_batch.py` `before_tool` 链路，并统一 `memory.py` `.strip()`，彻底修复作用域级熔断；
  - [ ] **P0-3**：`ToolRegistry.dispatch` 对未持有效审批回执的 `require_approval` 强制 Fail-Closed；`RiskApprovalBeforeToolHook` 默认 `failure_policy="fail_closed"`，强校 `action == "confirm"` + 工具名 + 规范化参数哈希；
  - [ ] **Hook 强契约与顺序**：7 类 Hook Protocol 统一声明 `failure_policy`、统一 `fail_closed` 语义、修正默认 `order`（`SchemaValidate(10) < WorkingMemory(20) < RiskApproval(30)`，`AfterTool` `WorkingMemory(10) < ToolResultBudget(20)`）、补齐 `BeforeTool`/`AfterTool` `event_sink` 挂载与 `emit_audit_event` 异常隔离；
  - [ ] **压缩与配对 P1**：修复 `micro_compact_messages(keep_recent_tool_rounds=0)` `-0` 索引 bug、`ProtocolPairingReconciler` 原地复用未变消息保幂等与 `metadata`、通过 `CompactionOutcome.llm_failed` 激活真实 Tier 2 故障熔断锁、小窗口同步钳位 `maybe_micro_compact` 阈值、修复 Tier 2 切片劈开工具配对、`enforce_overflow_guard` 真正保证不超硬上限（裁剪 `thinking` 与最老历史）、`requeue` 达上限输出明确告警日志；
  - [ ] **并发批、取消与子代理 P1**：修复并发批中段 `AfterToolHook` 早退保留已执行兄弟结果且不谎写假错误占位；为本地工具增加 `timeout_sec` 硬超时与批内取消探测；修复 `SubagentRunner` 将 `usage`/`llm_calls` 回加父账本、超时闭合 `subagent_step` 并保留已消耗统计、`preserve_tool_prefix=True` 真继承主系统前缀且不锁死渐进披露、深拷贝隔离 dict、补转发 `async_task_created`；修复 `search_tools` `producers` 逻辑写反、`ReconcilePhaseHandler` `cached_step_llm` 首步失真、`McpToolAdapter` SSE 多行/ID 匹配、`OutputSurfaceGuard` 正则替换转义、`IntentGuardHook` 快通防绕过注入检查、`AgentRuntimeApp` 动态刷新 `ToolGraph`。
- [ ] **测试重构与门禁**：建立 `tests/conftest.py` 消除 10+ 份重复 mock 夹具；将 504 行巨无霸测试拆解为按职责聚焦的独立用例；严禁 monkey-patch 绕过真实业务路径。

---

## 五、数据模型变更

- `TurnState` 重构为组合子状态对象（`usage`/`compaction`/`tools`/`retries`）；`TurnSpec` 以 `ExecutionProfile` 取代 7 个子代理布尔开关；`ToolSpec` 新增 `scope_key` 与 `timeout_sec`；`CompactionOutcome` 新增 `llm_failed: bool`。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元** | 统一文本提取覆盖 `tool_result`、`-0` 切片、`ProtocolPairingReconciler` 幂等与 `metadata` 保留、`PromptCatalog` En/Zh 切换、Hook 默认顺序与 `failure_policy` 统一语义、`search_tools` `producers` | `repos/agent-core/tests/` |
| **集成** | 默认 `AgentRuntimeApp` 注册 `APPROVAL_REQUIRED` 工具零 Hook 下 Fail-Closed 拦截 + 参数篡改/`action="revise"` 拦截；非默认 `scope_key` 局部熔断跨步拦截；Tier 2 摘要真实包含早期工具数据且 LLM 真实失败触发熔断锁 | `repos/agent-core/tests/` |
| **E2E** | 主循环 + 并发只读工具批 + 子代理全流程验证：父 `done.usage` 精确含子代理消耗、子代理超时闭合 `subagent_step`、并发批中段 HITL 不丢已执行兄弟工具结果 | `repos/agent-core/tests/` |
| **故障注入** | 本地工具死循环触发 `timeout_sec` 中断、审计监听器抛错不崩批次、`Task.cancel()` 与协作 `is_cancelled()` 清理验证、Tier 2 摘要 LLM 超时降级与 `enforce_overflow_guard` 极端长 `thinking` 压测 | `repos/agent-core/tests/` |

---

## 七、验收门禁

```
—— 文档阶段（当前状态）——
[x] 九段结构完整
[x] 内部调研四问带具体模块路径/接口名/编号证据
[x] 外部调研已判定不需要并给出理由
[x] 交付物每条可客观验证
[x] 数据模型变更已明确
[x] 覆盖率门禁：N/A（尚未进入本里程碑编码阶段）

—— 编码阶段（开工后逐项打勾）——
[ ] 覆盖率达标（阈值以 AGENTS.md 为唯一权威），且全 src/ 无 >800 LOC 巨无霸文件
[ ] 测试四层齐备：单元 / 集成 / E2E / 故障注入；零 monkey-patch 死代码自证测试
[ ] R01 清单 P0-1、P0-2、P0-3 及全部 agent-core P1/P2 均有真实断言覆盖并通过
[ ] 静态扫描确认 agent-core 源码零硬编码中文业务提示词（PromptCatalog 默认中文实现文件除外）
[ ] 生成本地 wheel 供 M31/M32 隔离验测；CHANGELOG 完整记录 ### 破坏性变更
[ ] 无新增未记录技术债，ROADMAP 状态已同步并经用户确认验收
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| `TurnState` 与 `TurnSpec` 重构将直接影响 `agent-runtime` 和 `agent-plugins` 消费方 | 严格按拓扑在 `M30` 先打本地 wheel，再依次进入 `M31` (`agent-runtime`) 与 `M32` (`agent-plugins`) 联动适配，并在 `MIGRATION.md` 同步给出 1.0→1.1 映射表 |
| `egress_guards` 移出 `agent-core` 期间，旧测试需拆分迁移 | 在 `M30` 将对应单元测试打包清单移交 `M32`，确保迁入 `agent-plugins.egress` 后 100% 保留覆盖率 |

---

## 九、验收记录

> 留待 `M30` 编码验收时由执行者如实填写。
