---
title: M07 · L1 LT 内核、运行时可靠性与无头前端全面加固
type: milestone
status: planned
milestone: M07
version_range: 1.0.0-beta.4 / 1.0.0b4
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
---

# M07 · L1 LT 内核、运行时可靠性与无头前端全面加固

## 一、目标

围绕 [A02](../architecture/A02-beta4-hardening-and-multi-round-hitl.md) 约束 `C17`、`C23`、`C24`、`C25`，完成 L1 三仓（`agent-core`、`agent-runtime`、`agent-web-core`）的真 LT 内核 KV 缓存与终态观测修复、生产级 Broker 原子锁与 CAS 终态治理，以及无头前端真实断流自愈、双端归约对齐与企业宿主扩展钩子补齐。

## 二、非目标（明确不做）

- ❌ 不改变 `agent-core` 零 Web 框架 / 零数据库依赖边界。
- ❌ 不在 `agent-web-core` 封装 Vue/React UI 组件（UI 演示统一放 `agent-web-demo`）。
- ❌ 不强推 `agent-runtime` Schema v3（保持 Schema v2 零 DDL 破坏性变更）。

## 三、依赖与开工纪律

- **前置依赖**：[M06](M06-l0-beta4-hardening.md) 全部验收门禁通过。
- **开工前强制步骤**：逐仓独立研读目标文件再细化实现边界；完工后执行独立代码审查 + 修复 + 二次复审。

## 四、交付物

### 4.1 `agent-core`（`1.0.0b4`）
- [ ] **`ContextBudgetReconciler` KV 缓存守护（`C23`）**：`CompactionConfig` 增加 `enable_tier1_pruning` / `enable_tier2_summary` 显式开关（同时确保显式配置 `micro_compact_trigger_tokens` 时不会在低水位被默认 0.35 意外抢跑裁剪）；Tier 1 裁剪触发 `on_micro_compacted`；Tier 2 异常自动置 `tier2_compaction_helped_last = False` 防每步重复报错。
- [ ] **LT 终态可观测与事件沉降修复（`C23`）**：`TurnSummary` 透传目标终态 `phase` 与 `transitions` 供 `TurnFinalizeHook` 准确落库；`ExitGatePhaseHandler` / `SynthesisPhaseHandler` 调 `run_pre_exit_gates` 统一改走 `run.iter_with_sink`。
- [ ] **护栏与子代理加固（`C20`, `C23`）**：修复 `RuleAndDecisionGuardHook` 产出 `"rule"`（消除 `GuardSource` 校验崩溃）；`GuardRefuse` / `GuardSuggestMode` 支持携带 `enriched_signals` 并保留前序信号；`SubagentRunner.run` 自动兜底继承 `parent_ctx.extras["_is_cancelled"]` 并新增 `emit_phase_changed: bool = True` 开关。
- [ ] **多轮 HITL 协议协同（`C17`）**：`HitlResolution` 增补 `action: Literal["confirm", "revise", "cancel"] = "confirm"` 与 `custom_input: str | None = None`；`RoutePhaseHandler` 依据 `action` 与 `custom_input` 生成清晰引导上下文。

### 4.2 `agent-runtime`（`1.0.0b4`）
- [ ] **`RedisRawStreamBroker` 生产级加固（`C24`）**：`register_run` 失败/取消时回滚会话活跃锁；异常与补发 `done` 路径先清活跃锁再发终态帧消除 409 竞态；`finally` 加 `asyncio.shield` 并保证 `self._tasks.pop`；Redis 模式 `subscribe_raw` 前置查 `get_run_meta` 补抛 `RunNotFoundError` 与 `xrange` 异常处理；内存分支补 `deadline` 与 `stream_maxlen` 裁剪。
- [ ] **`AgentSessionService` 审计与性能修复（`C24`）**：`tool_call_count` 排除 `is_meta`，`subagent_count` 按 `subagent_id` 去重，`guard_source` 做安全归一化；将 `maybe_compact_history` 移至 `yield done` 之后异步触发；`add_audit_listener` 幂等去重；对齐 `TurnFrameAccumulator` 编序语义。
- [ ] **`TaskLedgerStore` & `AuditStore` 可靠性收口（`C24`）**：`complete_task` / `fail_task` / `update_task_progress` 强制终态 CAS 单调保护（不覆写已终态）；`sanitize_turn_audit` 补全 `tripped_scopes`/`fast_lane_route`/`guard_verdict`/`error_code` 脱敏并开放 `post_sanitizer`；`SqlAlchemyAuditStore` 补 `IntegrityError` 并发重试；`get_recent_messages` 在 metadata 暴露 `seq`。

### 4.3 `agent-web-core`（`@tidaltolabs/agent-client` + `@tidaltolabs/agent-state`，`1.0.0-beta.4`）
- [ ] **`agent-client` 断流自愈与企业扩展（`C25`）**：`consumeSseResponse` 捕获读流底层网络异常包装为 `SseStreamInterruptedError` 触发自动续流；新增全局 `credentials` 并在 `_streamRunInternal` 续流中透传；新增 `unwrapResponse` / `endpoints` 钩子；401 刷新增加释放响应体、`signal.aborted` 校验与并发 single-flight 去重；修复 `parseRawSseFrame` 二次剥离空格问题。
- [ ] **`agent-state` 双端对齐与性能/竞态修复（`C25`）**：`reduceTurnFrame` 在 `done`/`error` 收敛残余 `running` 步骤、仅实时轨为空时补齐并归一化 `telemetry.transitions` 且强制终态落定、补 `route`/`reconcile` 兜底推进与重复 `step_start` 清理旧字段、保留 `StepStartPayload` 父子字段与 `HitlRequestPayload` 自定义输入字段；新增 `TurnViewState.extra`、`getTurnPhaseCategory(phase)`、`dehydrateTurnState` / `TurnController.loadState`；优化 `content_delta` 正则扫描避免 $O(N^2)$。
- [ ] **控制器竞态修复（`C25`）**：修复 `ConversationSessionController` 流结束后 `activeRunId` 复活与 `done` 至 `getConversationDetail` 解锁竞态；修复 `TaskBoardController.refresh` 吞噬在途 SSE 新建任务与 `liveOverrides` 永不驱逐。

## 五、验收门禁与双轮审查记录

- [ ] `G-M07-01`：`agent-core`、`agent-runtime`、`agent-web-core` 全量单元/集成/故障注入测试通过（含断流 `TypeError` 自动续流、409 竞态、80K KV 缓存零误剪、HITL `action`+`custom_input`）。
- [ ] `G-M07-02`：独立代码审查 → 缺陷修复 → 二次复审确认 **0 阻塞 / 0 遗留**。
