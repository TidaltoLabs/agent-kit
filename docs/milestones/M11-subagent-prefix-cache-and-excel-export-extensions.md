---
title: M11 Subagent 前缀缓存复用与 Excel/HITL 通用扩展点内收
type: milestone
status: completed
target_version: 1.0.0b5
updated: 2026-12-14
---

# M11：Subagent 前缀缓存复用与 Excel / HITL 通用扩展点内收

> **目标版本**：`1.0.0b5`（已随 `v1.0.0-beta.5` 与 `M10 agent-llm` 按 `L0 → L1 → L2` 拓扑正式发布至 PyPI，PEP 740 Provenance HTTP 200）
> **涉及子仓**：`repos/agent-core`、`repos/agent-plugins`

---

## 1. 背景与动机

下游企业宿主实机遥测与生产排查暴露三类共性底座缺口：
1. **Subagent 前缀 KV 缓存归零**：子代理默认物理剔除委派工具、按子目标动态裁剪工具集并将动态指令覆盖进 `system[0]`，导致首步与主循环 `tools + system[0]` 前缀 0% 重合（单次 12 步子代理消耗 111K~199K tokens 且 `cached_tokens=0`）；
2. **导出候选 SQL 被探查 SQL 覆盖与快车道粒度错配**：宿主用外部可变闭包 Last-Write-Wins 捕获 SQL 票据，容易被收尾探查 `COUNT(*)` / `GROUP BY` 覆盖，导致“声称导出数万行明细，实际只有 3 行汇总”；路径 A 快车道也缺乏“粒度升级不短路”的通用策略护栏；
3. **HITL 草案缺少前置自纠偏与粒度预检扩展点**：`MultiRoundHitlConfirmHook` 拦截委派工具后直接落库弹卡，缺少在保存草案前通过 LT `ToolShortCircuitErr` 驱使模型自纠偏重查的 `draft_inspector` 扩展点。

## 2. 核心设计（零破坏性变更，全向后兼容）

### 2.1 `agent-core@1.0.0b5`
- `TurnSpec.initial_user_suffix_blocks: tuple[str, ...] = ()`：`RoutePhaseHandler` 将其并入首轮 `user` 尾部，确保 `run_turn_routers=False` 的子代理也能安全承载易变上下文而不污染 `system[0]`。
- `SubagentSpec` 扩展静态前缀复用三字段：
  - `static_system_prefix: str | None = None`：非空时固定写入 `system[0]`（可与主循环 100% 字节对齐），原 `spec.system_prompt` 自动下沉至 `user` 尾部；
  - `user_context_blocks: tuple[str, ...] = ()`：承载时间锚点/候选范围等易变上下文；
  - `preserve_tool_prefix: bool = False`：开启时保留全量静态排序 `tools` Schema，改由每子任务独立挂载的 `BeforeToolHook` 硬拦截深度 `>= 1` 的委派递归调用（`SUBAGENT_RECURSION_FORBIDDEN`）。
- `SubagentArtifactCollector` Protocol + `SubagentResult.artifacts: dict[str, Any]`：替代宿主外部可变闭包，并发隔离地捕获并汇总子代理工具产物。

### 2.2 `agent-plugins@1.0.0b5`
- **ET 扩展点（`excel/policies.py`）**：
  - `ExportCandidate`、`ExportSqlCapturePolicy` Protocol 与默认 `DefaultExportSqlCapturePolicy`（识别探查/聚合/明细粒度，禁止探查 SQL 覆盖高分明细候选）；
  - `ExportCandidateCaptureHook`（同时实现 `AfterToolHook` 与 `SubagentArtifactCollector`，可复用挂主循环与子代理）；
  - `ExportFastlaneGuard` Protocol 与默认 `GranularityAwareFastlaneGuard`（检测明细/下钻意图与聚合前序票据冲突，返回 `GRANULARITY_MISMATCH` 阻断短路）。
- **LT 期望态自纠偏扩展点（`hitl_confirm.py` + `excel/exporter.py`）**：
  - `MultiRoundHitlConfirmHook` 新增可选 `draft_inspector: DraftInspectorFn`（不通过时返回 `ToolShortCircuitErr("HITL_DRAFT_VALIDATION_FAILED", ...)` 驱动 LT 内核自纠偏，不落库不弹卡）与 `on_before_confirm: BeforeConfirmGuardFn`；
  - `ExcelHitlGranularityInspector` + `ExcelExportHitlSpec.show_granularity_notice`（自动在确认卡展示数据粒度与告警提示）。

## 3. 验收门禁（发版前暂停门禁）
- [x] `agent-core` 全量 `pytest`（53 passed）+ `ruff` + `mypy`（20 源文件）全绿（含前缀缓存复用、递归防穿透、ToolGraph/监听器/协调器继承与产物收集器单测）；
- [x] `agent-plugins` 全量 `pytest`（62 passed）+ `ruff` + `mypy`（31 源文件）全绿（含括号深度/CTE 粒度分析、导出捕获策略、快车道粒度守卫、HITL `draft_inspector` 自纠偏与 C17/C18 兜底单测）；
- [x] 独立代码审查（3 P0 + 6 P1 + 6 P2 全部修复）+ 二次复审确认 **0 P0 / 0 P1 / 0 遗留**；
- [x] 已协同 `M10` (`agent-llm`) 完成 `v1.0.0-beta.5`（`agent-llm@eacb96a` → `agent-core@ee7d393` → `agent-plugins@ddf93ff`）拓扑发布，6 包公网隔离 PEP 420 共存与 PEP 740 Provenance（HTTP 200）全通。
