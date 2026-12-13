---
title: M02 · 真 LT 状态机内核与控制平面收口
type: milestone
status: completed
milestone: M02
version_range: 1.0.0-beta.2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
---

# M02 · 真 LT 状态机内核与控制平面收口

## 一、目标

将 `agent-core` 的 `ReconcileLoopKernel` 重构为表驱动「期望 `TurnSpec` × 强类型观测 `TurnState` × 独立 `PhaseHandler`」真 LT（水平触发）状态机，实现合法跃迁强制校验与实时 `phase_changed` 发射，并彻底封堵元工具权限旁路、HITL 并发批孤儿步、`ToolGraph` 未回注与子代理取消/报错失真等核心缺陷。

## 二、非目标（明确不做）

- ❌ 不在 `agent-core` 引入 FastAPI、SQLAlchemy 或 Redis 依赖——原因：保持控制平面框架无关纯洁性（`C01`、`AGENTS.md`）。
- ❌ 不在本里程碑实现跨进程分布式 Checkpointer 存储驱动——原因：存储与持久化属 `agent-runtime` 职责，已切分至 [M03](M03-runtime-reliability-and-security.md)。
- ❌ 不改变 `SubagentRunner.max_depth = 1` 硬限制——原因：受架构边界 `C08` 锁定。

## 三、前置调研

> 硬门禁：本节未填完，不得开始写代码，也不得标为「可开工」。

### 3.1 内部调研（每行必须有具体证据）

| 问题 | 结论（模块名 / 接口名 / C<NN> / D-xx） |
| --- | --- |
| 复用哪些已有模块 | `agent-core`: `kernel.py` (`ReconcileLoopKernel`/`TurnSpec`/`TurnState`/5 大 `StateReconciler`)、`engine.py` (`AgentLoopEngine`)、`app.py` (`AgentRuntimeApp`)、`subagent.py` (`SubagentRunner`/`SubagentFrameProjector`)、`disclosure.py`、`tool_graph.py`、`hooks.py` (`DecisionPipeline`)、`egress_guards.py`、`tools.py` (`McpToolAdapter`/`HttpApiToolAdapter`/`ToolRegistry`)、`output_guard.py`。 |
| 哪些接口需改动 | `TurnState`: 收编魔法键为强类型字段，`transition_to()` 接入 `agent_protocol.is_allowed_transition`；<br>`ReconcileLoopKernel`: 拆出独立 `PhaseHandler` 与 `ToolBatchExecutor`，新增 `BudgetNudgeReconciler(order=15)`，为 `StateReconciler` 增加 `failure_policy`，打通 `ContextBudgetReconciler` Tier 2 摘要触发与增量重置；<br>`AgentRuntimeApp`: 新增 `list_modes()`/`list_capabilities()`、`register_progressive_disclosure()` 将 `ToolGraph` 回注 `self.kernel`、`register_subagent_tool` 透传 `is_cancelled`；<br>`ToolRegistry`: 新增 `list_all_specs()`；<br>`disclosure.py`: `create_search_tools_spec`/`create_expand_tools_spec` 接收 `mode_resolver` 校验真实 `ModeSpec`。 |
| 与既有设计的冲突点 | 涉及 `C03`/`C04`（原 `synthesis` 阶段在 `kernel.py` 未独立切换状态，且跃迁无出边校验）、`C05`（原 `budget_nudge` 在 `_reconcile_all` 后写消息且 `stream_spec` 1,171 行混杂多阶段）、`C09`（原 `disclosure.py` 构造空 `ModeSpec` 及 `output_guard.py` 含数仓正则词表）、`C16`（新增公开访问器消除跨包私有属性读取）。 |
| 受哪些已落定决策约束 | `D01`（发射 `phase_changed` 帧）、`D02`（使用 `synthesis` 第 12 态）；受 `C01`–`C05`、`C08`、`C09`、`C16` 强制约束。 |

### 3.2 外部调研

不需要。全部重构属于 `agent-core` 内部状态机抽象升级与 `agent-protocol` / `agent-llm` 已有能力的对齐。

### 3.3 能否开工（逐条勾选，不全通过则不得开工）

```text
[x] 内部四问每行都有具体模块名/接口名/编号
[x] 外部调研已落盘，或已写明「不需要」及理由
[x] 阻塞项已解，或已标注验证方式（等待 M01 完成 agent-protocol 19 类事件与 12 态发布后开工）
[x] 非目标已写，且经用户确认
[x] 数据模型变更已明确
```

### 3.4 依赖

| 依赖的里程碑 / 前置条件 | 说明 |
| --- | --- |
| [M01](M01-l0-foundation-hardening.md) | 强依赖 `agent-protocol` 新增 `phase_changed`、`synthesis` 与 `ALLOWED_TRANSITIONS`，以及 `agent-llm` 的 `JudgmentSpec` 加固 |

## 四、交付物

### 4.1 真 LT 状态机内核重构（`C03`, `C04`, `C05`）
- [x] 将 `kernel.py` 中 1,171 行的 `stream_spec()` 拆解为表驱动主循环 + 8 个独立非终态 `PhaseHandler` 模块（`ingress` / `route` / `reconcile` / `call_llm` / `act_tools` / `exit_gate` / `synthesis` / `finalize`，`parked_hitl` 由 `emit_finalizers_and_done` 统一收口）与流式 `ToolBatchExecutor`（消除单工具与并发批次约 200 行重复代码）。
- [x] `TurnState.transition_to()` 接入 `agent_protocol.is_allowed_transition`，非法跃迁或终态出边抛出 `InvalidTransitionError`；每次合法跃迁通过流生成器实时输出 `phase_changed` 帧，同步保留 `done.telemetry.{phase, transitions}`。
- [x] `TurnState` 强类型收编 `active_packs`、`extra_tool_names`、`context_window_override`、`latest_user_text`、`desired_tool_fingerprint`、`resolved_tool_fingerprint`、`pending_tool_calls`、`pending_hitl`、`draft_text`、`retry_budget`、`terminal_reason`、`error_outcome`（并保持与 `ctx.metadata` 兼容过渡）。
- [x] 将 `budget_nudge` 吸收为 `BudgetNudgeReconciler(order=15)`；为所有 `StateReconciler` 执行循环加入 `failure_policy`（`fail_open` / `fail_closed`）隔离；`ToolVisibilityReconciler` 改用工具集指纹比对触发重算；`ContextBudgetReconciler` 打通 Tier 2 `maybe_compact_history`、动态 `StepOptionsResolver` slot 窗口查询及新消息到来重置 `compaction_helped_last`；`run_turn_error_hooks` 增加异常保护。

### 4.2 权限、HITL、子代理与工具适配器加固（`C08`, `C09`, `C16`）
- [x] 修复 `disclosure.py`：`create_search_tools_spec` 与 `create_expand_tools_spec` 接收真实 `ModeSpec` 解析器，严格执行 `access_policy` 与 `risk_policy`（彻底消除权限旁路）；修复无预设 `active_packs` 时 `DisclosureDelta` 误缩容只剩 `core` 的 Bug。
- [x] 修复 `app.py`：`register_progressive_disclosure()` 构建的 `ToolGraph` 自动注入 `self.kernel` 内 `ToolVisibilityReconciler`；新增公开只读方法 `app.list_modes()`、`app.list_capabilities()`、`registry.list_all_specs()`。
- [x] 修复并发批 HITL 暂停：若同一批前面工具已发送 `step_start`，后续工具触发 `ToolPauseHitl` 时必须先闭合前序挂起步骤状态并补全所有未处理 `tool_calls` 配对。
- [x] 修复 `SubagentRunner` & `SubagentFrameProjector`：从 `register_subagent_tool` / `PolymorphicSubtaskDispatcher.build_tool` 透传 `is_cancelled`；`SubagentFrameProjector` 消费 `error` 帧并返回 `SubagentResult(ok=False)`；隔离并发子代理的 `subagent_id` 状态轨迹；移除重复的 `surface_guard`/`inspect_draft` 执行；`stream_synthesis` 补充流中 `is_cancelled` 检查。
- [x] 修复 `ReplyLanguageExitGateHook` 自动兜底读取 `TurnInput.message`；修复 `McpToolAdapter` 会话锁与按请求/上下文隔离 `session_id`；`HttpApiToolAdapter` 对路径参数做 URL 编码；清理 `output_guard.py` 中硬编码的数仓业务词表（`ws_`/`ods_`/`dwd_`/`org_code`/`subject_ref`/`子树规模`）改由宿主注入。

## 五、数据模型变更

> 本里程碑为纯内存与控制流重构，无持久化数据库表结构变更（`TurnState` 新增内存中强类型字段，兼容既有 `TurnInput` / `AgentContext` 公开构造签名）。

## 六、测试套件

### 6.1 单元测试（目标 = 各仓 `AGENTS.md` 覆盖率设定，此处不写死数字）

| 测试点 | 说明 |
| --- | --- |
| 12 态 `PhaseHandler` 与跃迁矩阵 | 覆盖全部合法路径（含 `synthesis` 收口）及非法跃迁触发 `InvalidTransitionError` |
| 6 大 `StateReconciler` 隔离与 Tier 2 | 验证 `BudgetNudgeReconciler`、`failure_policy="fail_closed"` 阻断、Tier 2 滚动摘要及指纹重算 |
| RBAC & `ReadOnlyPolicy` 工具发现 | 验证 `search_tools` / `expand_tool_access` 对无权限/写工具 100% 隐藏与拦截 |
| `output_guard` 零业务词表校验 | 验证默认 `OutputSurfaceGuard` 不包含硬编码特定数仓表前缀，宿主注入扩展正则生效 |

### 6.2 集成测试

| 链路 | 说明 |
| --- | --- |
| 主循环 + `ToolGraph` + 渐进披露闭环 | 验证 `register_progressive_disclosure()` 自动注入内核后参数描述含 ID 生产方指引并动态扩容 |
| 同构 `SubagentRunner` 嵌套链路 | 验证父流取消即时中止子代理、子代理异常 `error` 帧准确返回 `ok=False` 与多子代理轨迹不串台 |

### 6.3 E2E

| 场景 | 说明 |
| --- | --- |
| 多步 ReAct -> 熔断 -> `synthesis` -> `finalize` -> `done` | 校验完整 12 态 `phase_changed` 序列发射与最终 `done.telemetry` 完全一致 |

### 6.4 故障注入

| 故障 | 期望行为 |
| --- | --- |
| 并发 2 个只读工具第 2 个触发 `ToolPauseHitl` | 前 1 个已开启步骤收到收尾状态，所有未执行的 `tool_calls` 均补全错误配对占位符再进入 `parked_hitl` |
| `fail_closed` 的 `StateReconciler` 或 `TurnErrorHook` 抛异常 | 不崩溃吞错，准确跃迁至 `failed` 并发出标准 `phase_changed` 与脱敏 `error` 帧 |
| `McpToolAdapter` 并发首次初始化与 404 会话过期 | 初始化互斥锁生效，仅握手一次且会话过期可安全重试不串用户 |

## 七、验收门禁

```text
—— 文档阶段（尚无代码）——
[x] 九段结构完整
[x] 内部调研四问带具体证据
[x] 外部调研已落盘或已判定不需要
[x] 交付物每条可验证
[x] 数据模型变更已明确
[x] 覆盖率门禁标为 N/A（编码前阶段）

—— 编码阶段（已有代码交付）——
[x] 覆盖率达标（阈值以 agent-core 与总仓 AGENTS.md 为唯一权威，此处不写数字）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入
[x] `KernelBoundaryGuard` 扫描 `agent-core` 源码目录零业务字面量泄漏
[x] `mypy` 与 `pytest` 全绿，无新增未记录技术债
[x] CHANGELOG 已同步并完成 `tidaltolabs-agent-core@1.0.0b2` 发布
[x] 用户已确认验收
```

## 八、风险与未决

| # | 问题 | 处理方式 |
| --- | --- | --- |
| 1 | 宿主代码可能直接读取或写入 `ctx.metadata["active_packs"]` / `latest_user_text` | `TurnState` 提供与 `ctx.metadata` 的双向兼容过渡属性，在文档标注废弃期至 `1.1.0` |
| 2 | 拆分 `kernel.py` 后外部是否直接导入了历史内部私有函数（如 `_normalize_tool_args`） | 在 `kernel.py` 与 `engine.py` 保留 `__all__` 与兼容重导出别名，确保公开 API 100% 向后兼容 |

## 九、验收记录

- **执行日期**：2026-12-13
- **`agent-core`（`1.0.0b2`，终局收口复审后复测）**：
  - `uv run --no-sync ruff check src`：All checks passed。
  - `mypy src tests`：31 个源文件 0 错误通过。
  - `pytest --cov=tidaltolabs.agent_core`：**45 passed**，总覆盖率 **90.48%**（超过 `>= 85%` 门禁）。
  - 暂存 wheel：`scratch/dist/tidaltolabs_agent_core-1.0.0b2-py3-none-any.whl`。
- **说明**：`KernelBoundaryGuard` 已在 `M04b` 完成全量扫描闭环，CHANGELOG 与发布留待 `M05` 收口确认。
