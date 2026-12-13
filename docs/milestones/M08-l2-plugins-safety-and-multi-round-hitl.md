---
title: M08 · L2 官方插件加固、安全阀适配与 Excel/Report 多轮 HITL 确认底座
type: milestone
status: planned
milestone: M08
version_range: 1.0.0-beta.4 / 1.0.0b4
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
---

# M08 · L2 官方插件加固、安全阀适配与 Excel/Report 多轮 HITL 确认底座

## 一、目标

围绕 [A02](../architecture/A02-beta4-hardening-and-multi-round-hitl.md) 约束 `C17`、`C18`、`C19`、`C26`，在 `agent-plugins` 中落地：
1. **通用多轮 HITL 确认骨架 + Excel/Report 双插件专项确认积木**（均强制标配自定义输入出口防卡死，`confirm` 签批直通、`revise` 多轮迭代、`cancel` 销毁）；
2. **`[report]` 与 `[excel]` 深度加固**（Stage A/D 独立容错、`locked_outline` 跳过 Stage A、`post_process_markdown`、异步 Excel 写入与精度修复）；
3. **`[safety]` 抗绕过修复与企业级模式适配**（`NFKD + casefold`、词边界、滑窗重叠、`timeout_seconds`、`modes` 隔离与标准遥测）；
4. **`[gateway]` 与 `[eval]` 实证缺陷闭环**（`first_over` 重放、信号量清理、`main_only` 追踪、`KernelBoundaryGuard` 强化、`reply_sha256` 缓存疑点识别）。

## 二、非目标（明确不做）

- ❌ 不在 `agent-plugins` 中硬编码任何具体宿主（如数仓/健康中台）的业务表名、Redis Key 规则或特定红队词表；Redis 草案存储由下游宿主实现 `HitlDraftStore` 协议注入。
- ❌ 不在 `ExcelExportCapability` / `ReportCapability` 默认开启 `require_confirmation=True`（默认保持 `False` 向后兼容既有调用方，显式开启即启用多轮 HITL 确认流）。

## 三、依赖与开工纪律

- **前置依赖**：[M06](M06-l0-beta4-hardening.md) 与 [M07](M07-l1-lt-and-web-hardening.md) 全部验收门禁通过。
- **开工前强制步骤**：逐模块独立研读 `agent-plugins` 当前实现细化设计；完工后执行独立代码审查 + 修复 + 二次复审。

## 四、交付物（`agent-plugins` `1.0.0b4`）

### 4.1 通用多轮 HITL 确认底座 + Excel / Report 专项积木（`C17`, `C18`, `C19`）
- [ ] 新增 `hitl_confirm.py`：
  - `HitlDraft`、`HitlDraftStore` 协议及 `InMemoryHitlDraftStore`（TTL + `user_id`/`conversation_uid` 属主校验 + 一次性 CAS 消费防重放）；
  - `MultiRoundHitlConfirmHook`（同时实现 `TurnRouterHook` + `BeforeToolHook`）：支持 `confirm_policy: Literal["always", "when_ambiguous", "never"]`、`max_revisions` 防死循环上限、强制启用 `allow_custom_input=True`；处理 `confirm`（0 次 LLM 推理直通发车）、`revise`（带表单修订或 `custom_input` 回流主循环）、`cancel`（作废草案友好收尾）。
- [ ] `excel` 专项确认：`ExcelExportHitlSpec`、`build_excel_confirm_request()`（导出标题、可选列 `multi_select(allow_custom=False)`、只读范围与预估行数说明 + 强制自定义输入/修改意见入口），并在 `ExcelExportCapability` 支持 `require_confirmation` 与 `draft_store` 注入。
- [ ] `report` 专项确认：`ReportPlanHitlSpec`、`build_report_confirm_request()`（报告标题、分析对象与周期、可编辑章节大纲 `textarea`、主题 `select` + 强制自定义输入/调整意见入口）；`DeepReportExecutor.run()` 支持 `payload["locked_outline"]` 跳过 Stage A 直奔 Stage B；`ReportCapability` 支持 `require_confirmation` 与 `draft_store` 注入。

### 4.2 `[report]` 与 `[excel]` 生产加固（`C19`, `C26`）
- [ ] `DeepReportExecutor` 拆分 `plan_fallback_on_error: bool = True` / `draft_fallback_on_error: bool = False`（兼容旧参数 `allow_fallback_on_error`），新增 `fallback_outline_builder`、`stage_timeouts`、`post_process_markdown` 与 `invalid_fence_policy: Literal["comment", "drop"]`；改用 CommonMark 围栏状态机修复四反引号边界；`ReportCapability.install()` 透传全部配置或允许直接注入 `executor`。
- [ ] `ExcelExportExecutor` 改为 `asyncio.to_thread` 异步写入并支持 `AsyncIterable` 与 `is_cancelled`；`normalize_excel_cell` 显式处理 `Decimal`；`_write_summary_sheet` 补公式注入转义；`RichCoverageProfiler._id_like` 检查 `raw_headers`。

### 4.3 `[safety]` 抗绕过与企业级适配（`C26`）
- [ ] `AhoCorasickMatcher` 改为 `unicodedata.normalize("NFKD", raw_ch).casefold()` 根治 NFD/NFC 与 `ß` 绕过，新增可选 `ascii_word_boundary: bool = False`。
- [ ] `SemanticSafetyRechecker` 删除裸 `text.lower()` 分支消除 `\u0130` 坐标漂移；长区间切分引入重叠滑窗；新增 `timeout_seconds: float = 8.0` 并包 `asyncio.wait_for`（超时稳定 `fail_closed`）。
- [ ] `TwoStageSafetyGuardHook` 新增 `modes: Collection[str] | None = None` 过滤，以及标准 `guard_source` / `guard_latency_ms` 遥测上报（含拒答信号留存）。

### 4.4 `[gateway]` 与 `[eval]` 实证修补（`C26`）
- [ ] `DailyTurnQuotaGuard.charge()` 修复 `is_new and count == limit + 1` 消除幂等重放误报 `first_over=True`；`LoopAwareConcurrencyGate._get_semaphore()` 改为仅清理 `lp.is_closed()`；`TurnClaimHeartbeat.release_all()` 取消运行中心跳任务防双释放。
- [ ] `DecisionTraceCollector.get_events()` 新增 `main_only: bool = False`；`KernelBoundaryGuard` 扩展识别 `frozenset`/`set`/`tuple`/`MappingProxyType` 旁表、支持 `exclude_globs` 与可选 `check_substring_in_prompts`；`suite_report_to_baseline` 与 `compare.py` 补 `reply_sha256` 恢复零原文缓存疑点检测；`GoldenEvalRunner`/`RemoteSseEvalRunner` 工具统计排除 `is_meta`/`hidden`；`DecisionTelemetryProbe` 排除 `bool`。

## 五、验收门禁与双轮审查记录

- [ ] `G-M08-01`：`agent-plugins` 全 extras（`report`/`excel`/`pdf`/`safety`/`gateway`/`eval`/`scheduler`/`im` + `hitl_confirm`）pytest + mypy + ruff 全绿，覆盖 NFD 绕过、`\u0130` 坐标、多轮 HITL 修订+自定义输入+签批直通+取消、Stage A/D 分离容错全部用例。
- [ ] `G-M08-02`：独立代码审查 → 缺陷修复 → 二次复审确认 **0 阻塞 / 0 遗留**。
