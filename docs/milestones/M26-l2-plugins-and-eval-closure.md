---
title: M26 · L2 插件安全/网关/IM/报告重构与 markdown-kit v0.7.0 对齐
type: milestone
status: completed
milestone: M26
version_range: v1.0.0-beta.9
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
---

# M26 · L2 插件安全/网关/IM/报告重构与 `markdown-kit v0.7.0` 对齐（`1.0.0b9`）

## 一、目标
完成 `agent-plugins`（含 `safety`/`im`/`gateway`/`pdf`/`report`）针对 `huanxi-menagement` 与 `big-data-project` 的全部公开 API 反哺、去重和 `morphdoc-py>=0.7.0` 下沉对接，确保 `agent-eval` 独立包全绿通过。

## 二、交付清单
- [x] `safety`：`TwoStageSafetyGuardHook` 覆盖 `hitl_resolution` 全文本，公开 `extract_window_batches()`
- [x] `im`：`ThrottledCardStreamSink` 公开只读状态属性与 `show_step_summary`/`show_preview_text`/`ignore_content_delta` 开关
- [x] `gateway`：`MonotonicWatermarkStore[K, V]` 泛型化与公开 API、`InFlightRegistry` 公开查询/配置、`DailyTurnQuotaGuard` 支持 `preserve_first_over_on_replay`
- [x] `pdf` & `report`：精简 `pdf/client.py` 委托 `morphdoc-py>=0.7.0`，提供可选 `create_report_fastapi_router()`；合并 `report`/`im` 重复围栏状态机（含 `mmd`）
- [x] `packages/agent-eval` 全部单测与 >=85% 覆盖率全绿
