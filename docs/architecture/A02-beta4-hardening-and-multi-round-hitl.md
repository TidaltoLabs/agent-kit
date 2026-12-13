---
title: A02 · v1.0.0-beta.4 全生态生产加固、安全阀适配与多轮 HITL 确认架构规格
type: design-spec
status: active
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
  - "[[SEAMS]]"
---

# A02 · `v1.0.0-beta.4` 全生态生产加固、安全阀适配与多轮 HITL 确认架构规格

> 本文回答：**在 `v1.0.0-beta.3` 真 LT 水平触发内核落地后，`v1.0.0-beta.4` 如何修复跨包实证缺陷（12 P0 + 7 P1）、补齐企业级宿主扩展接缝，并建立通用的「可自定义输入、防卡死」多轮 HITL 确认工作流（面向 Excel 导出与深度专项报告）。**
> 决策取舍依据见 [演进路线图](../../ROADMAP.md)（`D04`–`D06`）；本规格延续 [A01](A01-true-lt-state-machine.md) 的 `C01`–`C16` 约束并顺延定义 `C17`–`C26`。

---

## 一、新增设计约束（`C17`–`C26`）

| # | 约束 | 类型 | 来源 | 对架构的强制影响 |
| --- | --- | --- | --- | --- |
| **C17** | **HITL 强制自定义输入防卡死契约**：所有要求用户反馈的 `HitlRequestPayload`（`disambiguation` / `approval` / `multi_select` / `form`）必须支持开放式自定义输入出口（`allow_custom_input: bool = True`、`custom_input_placeholder`、`custom_input_label`）；`select`/`multi_select` 表单项支持 `allow_custom: bool = False`；`HitlResolution` 必须支持显式三态动作 `action: Literal["confirm", "revise", "cancel"]` 与一等 `custom_input: str | None`。 | 工程 | `D04` + 用户防卡死红线 | 严禁任何仅提供封闭预设选项而无法键入补充/修订意见的 HITL 交互；前端与插件层均须透传并消费自定义输入，避免无匹配选项时流程死锁。 |
| **C18** | **重量级异步任务多轮 HITL 期望态收敛**：Excel 导出与深度专项报告的确认流以 `HitlDraftStore`（一次性 CAS 消费防重放）+ `MultiRoundHitlConfirmHook`（同时作为 `TurnRouterHook` 与 `BeforeToolHook`）实现，**严禁向主循环新增静态工具 Schema**；`confirm` 动作在 `route` 阶段直接签批直通发车（0 次多余 LLM 推理），`revise` 回流主循环迭代草案并受 `max_revisions` 保护，`cancel` 销毁草案无副作用。 | 工程 | `D05` + KV 缓存红线 | 保持下游宿主静态工具集 0 字节漂移；敏感内部字段（如 SQL/票据 ID）仅存服务端草案，绝不回传或信任前端回写。 |
| **C19** | **深度报告阶段独立容错与签批大纲直通**：`DeepReportExecutor` 必须解耦 Stage A（大纲规划）与 Stage D（成稿撰写）容错开关（`plan_fallback_on_error: bool = True`、`draft_fallback_on_error: bool = False`），提供 `post_process_markdown` 扩展钩子与 `invalid_fence_policy`；当 `payload` 含已签批 `locked_outline` 时跳过 Stage A 直奔 Stage B 取证；`ReportCapability.install()` 必须透传全部构造配置。 | 工程 | `D06` + 实证缺陷 `KIT-09` | 彻底消除 Stage A 超时炸单或 Stage D 静默产出假报告的二难悖论，并兑现“用户确认什么大纲就生成什么报告”。 |
| **C20** | **审计与任务协议双向兼容及终态单调性**：`GuardSource` 必须具备 `BeforeValidator` 归一化（兼容历史账本与 `rule_fast_allow` → `rule`）；`TaskStatus` 纳入 `"expired"`，`merge_task_record`（Py + TS）将 `"interrupted"` 纳入终态且禁止异态终态覆写；`TurnFrameAccumulator` 禁止 `hitl_request` 抢跑改写 `phase` 导致被 `phase_changed(finalize)` 倒退；`SubagentStepPayload.status` 补齐 `"warn"`。 | 工程 | 实证缺陷 `KIT-01`/`KIT-08`/`KIT-12` | 杜绝跨版本历史审计崩溃、任务终态被迟到帧篡改及双端状态机漂移。 |
| **C21** | **模型能力合并、Qwen 官方语义锁定与 System 1 质检硬防线**：`LlmRouter.resolve_capability()` 必须先查 `_slot_overrides` 再合并 `ModelSpec` 显式字段；`OpenAiCompletionsAdapter` 将 `top_k` 移出 Qwen 专属分支、补捕 `httpx.StreamError` 与 `JSONDecodeError`、`coerce_llm_message` 兼容读取 `reasoning_content`；**严格维持 `qwen -> reasoning_content` + `reasoning_extract="auto"` 官方优化**；`SystemOneAdapter` 强制 `uncertain = raw_uncertain or (not healthy)`；`DecisionWireAdapter` 统一透传 `timeout_sec`；`run_judgment` 执行单层退避避免三层重试放大。 | 客观 / 工程 | 实证缺陷 `KIT-05`/`KIT-06` | 杜绝小窗/最大输出声明失效、质检绕过、流式异常裸抛与降级超时退化。 |
| **C22** | **`safe-sql` 多方言精确隔离**：整行复合值拦截（`SELECT u`）仅限支持整行引用的方言（`postgres`/`duckdb`），严禁在 `starrocks`/`mysql` 误杀同名列与表别名；PG 美元引号检查跳过单引号字符串字面量或限定 PG 方言；`default_catalog` 允许 `None` 避免非三段方言强塞 `"lakehouse"`；豁免 `EXISTS (SELECT *)`；收紧 `summarize_db_error` 避免误脱敏正常时间与表名。 | 客观 | 实证缺陷 `KIT-04` | 保障 `safe-sql` 无缝收编 StarRocks / MySQL / PostgreSQL 固定查询与 AST 静态沙箱，零误杀真实业务 SQL。 |
| **C23** | **LT 预算协调器 KV 缓存保护与终态可观测闭环**：`ContextBudgetReconciler` 必须提供显式开关控制步间 Tier 1 裁剪与 Tier 2 自动摘要（或与显式 `micro_compact_trigger_tokens` 对齐），Tier 1 裁剪触发 `on_micro_compacted`，Tier 2 异常置 `tier2_compaction_helped_last=False` 防死循环报错；`TurnSummary` 透传预期终态与跃迁轨供 `TurnFinalizeHook` 落库；`ExitGate`/`Synthesis` 补 `iter_with_sink`；`SubagentRunner.run` 兜底继承 `parent_ctx.extras["_is_cancelled"]` 并提供 `emit_phase_changed` 开关；`GuardRefuse` 保留前序 `enriched_signals`。 | 工程 | 实证缺陷 `KIT-02`/`KIT-03` | 守护生产高命中率 vLLM 前缀 KV 缓存不被 44.8K 误剪击穿，并打通终态审计与事件沉降闭环。 |
| **C24** | **运行时 Broker 锁原子回滚、CAS 终态与非阻塞收口**：`RedisRawStreamBroker` 必须在启动异常回滚锁、异常/补发路径先清锁再发终态帧、`finally` 加 `asyncio.shield`、Redis 模式 `subscribe_raw` 补 `RunNotFoundError`、内存分支加 `deadline` 与 `maxlen`；`AgentSessionService` 按 `subagent_id` 去重计数并将历史摘要移至 `yield done` 之后异步触发；`TaskLedgerStore` 补终态 CAS 守卫；`AuditStore` 补齐脱敏字段与并发冲突重试。 | 客观 / 工程 | 实证缺陷 `KIT-07`/`KIT-08` | 根治会话锁泄漏、终态 409 竞态、长流 OOM 与终态后追问延迟。 |
| **C25** | **前端无头真实断流自愈、双端归约对齐与企业适配钩子**：`AgentClient` 必须捕获读流底层网络异常包装为 `SseStreamInterruptedError` 触发自动续流、支持全局 `credentials` 并透传续流、提供 `unwrapResponse` / `endpoints` 钩子与 401 single-flight；`reduceTurnFrame` 在 `done`/`error` 收敛残余 `running` 步骤、对齐 Python 端 `telemetry.transitions` 归一化与终态校验、优化 `content_delta` 扫描并提供 `extra` 与 `getTurnPhaseCategory`；修复 `ConversationSessionController` 终态清理与解锁竞态及 `TaskBoardController` 轮询覆盖竞态。 | 客观 / 工程 | 实证缺陷 `KIT-11`/`KIT-12` | 确保弱网与 Cookie 鉴权宿主稳定续流，前后端 12 态归约 100% 同源，支撑企业级宿主渐进采用。 |
| **C26** | **安全闸抗绕过、插件并发与评测追踪闭环**：`AhoCorasickMatcher` 改用 `NFKD + casefold` 防 NFD 绕过并支持可选 ASCII 词边界；`SemanticSafetyRechecker` 去除 `\u0130` 漂移分支、支持重叠滑窗与 `timeout_seconds`；`TwoStageSafetyGuardHook` 增 `modes` 过滤与标准 `guard_source`/`guard_latency_ms` 遥测；`DailyTurnQuotaGuard` 修复 `first_over` 重放、`LoopAwareConcurrencyGate` 仅清已关闭 loop；`ExcelExportExecutor` 异步化并修复 `Decimal`/公式转义；`eval` 补 `main_only`、`frozenset`/`exclude_globs`/Prompt 子串检查与 `reply_sha256` 缓存疑点识别。 | 工程 | 实证缺陷 `KIT-10` + P1 | 确保 `[safety]`、`[gateway]`、`[excel]`、`[eval]` 全部达到多租户生产级可用标准。 |

---

## 二、多轮 HITL 确认（含自定义输入出口）状态机与双层时序

### 2.1 状态流转（绑定真 LT `parked_hitl`）

```mermaid
stateDiagram-v2
    [*] --> Drafting : "模型调用导出/报告委派工具"
    Drafting --> ParkedHitl : "BeforeToolHook 存草案 -> ToolPauseHitl"

    state ParkedHitl {
        [*] --> WaitingUser
        WaitingUser --> PresetSelect : "选择预设项 / 编辑表单字段"
        WaitingUser --> CustomInput : "键入自定义输入 / 修改意见（永不卡死）"
    }

    ParkedHitl --> Confirmed : "action='confirm' (校验属主+CAS消费)"
    ParkedHitl --> Revising : "action='revise' (+ 表单/自定义意见, round < max)"
    ParkedHitl --> Cancelled : "action='cancel' (作废草案)"

    Revising --> Drafting : "回流主循环修订数据口径或大纲"
    Confirmed --> Dispatched : "TurnRouterHook 签批直通 (0次LLM推理)"
    Dispatched --> [*] : "async_task_created + done"
    Cancelled --> [*] : "轻量取消回执 + done"
```

### 2.2 跨包协议契约（`HitlRequestPayload` & `HitlResolution`）

- **`HitlRequestPayload`**（Py + TS 严格同源，`PersistedProtocolModel` 前向兼容）：
  - 既有字段保持不变：`requestId` / `kind` / `prompt` / `entityType` / `options` / `multiSelect` / `fields` / `initialValues` / `submitLabel` / `metadata`。
  - 新增标准字段（默认值向后 100% 兼容）：
    - `allowCustomInput: bool = True`（显式开启自定义输入出口，`C17`）
    - `customInputLabel: str | None = None`（自定义输入框标签，如 `"其他补充或修改意见"`）
    - `customInputPlaceholder: str | None = None`（占位提示文案）
- **`HitlFormField`**（Py + TS 同源）：
  - 新增 `allowCustom: bool = False`（允许在 `select` / `multi_select` 预设选项之外自由追加自定义条目）。
- **`HitlResolution`**（`agent-core` & `agent-protocol`）：
  - 既有字段：`request_id`、`selected_option_id`（可为空串，如纯表单/纯自定义输入场景）、`approved: bool = True`、`payload: dict[str, Any]`。
  - 新增字段：`action: Literal["confirm", "revise", "cancel"] = "confirm"`、`custom_input: str | None = None`。
  - 当 `action == "cancel"` 时，`approved` 等价视为 `False`；当 `action == "revise"` 时，无论用户是修改了表单字段还是填写了 `custom_input`，内核均将其注入主循环上下文引导模型产出新一轮草案。

---

## 三、施工波次与强制审查纪律

本规格通过 [M06](../milestones/M06-l0-beta4-hardening.md) → [M07](../milestones/M07-l1-lt-and-web-hardening.md) → [M08](../milestones/M08-l2-plugins-safety-and-multi-round-hitl.md) → [M09](../milestones/M09-demo-full-review-and-beta4-release.md) 四个拓扑波次推进：

1. **每波次四步闭环**：① 独立研读涉及文件再细化方案 → ② 编码与单测/契约测试 → ③ 独立只读审查 + 修复 + 二次复审（0 阻塞 / 0 遗留）→ ④ 波次门禁验收。
2. **终局整仓审查**：在 `M09` 完成 `agent-web-demo` 对齐与全仓门禁后、执行 `v1.0.0-beta.4` 拓扑发版前，执行一次**跨全部 8 仓的整体交叉审查 + 修复 + 复审（0 阻塞 / 0 遗留）**。
