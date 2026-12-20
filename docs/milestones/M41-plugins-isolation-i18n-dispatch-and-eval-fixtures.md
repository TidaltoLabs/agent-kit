---
title: M41 · 插件零渗漏修复、双语/方言 Profile、异步防重与评测共享夹具
type: milestone
status: completed
milestone: M41
version_range: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[M40-runtime-timeout-storage-fastapi-and-web-hydrator]]"
---

# M41 · 插件零渗漏修复、双语/方言 Profile、异步防重与评测共享夹具

> **依赖**：`M38`–`M40`。**并行批次**：`v1.2 · Wave 3`。

## 一、交付目标
1. **`agent-eval`**：修复 `async_models.py:254` `revise` P0-1（`action == "confirm"`）；修复 `InProcessRuntimeEvalTransport` 漏挂 `RichTelemetryBuffer`（P1-3）；新增 `protocol_fixtures.py` 消费 `agent_protocol.fixtures` 全 19 帧与 `evidence.py`（`extract_evidence_tables`、`get_evidence_table_meta`、`find_evidence_table`）及 `evidence_tables_min` / `evidence_table_meta` 规则。
2. **`agent-plugins`**：重构 `report/__init__.py` 为 PEP 562 懒加载、`report/config.py` 去 `hitl_confirm` 顶层导入、`hitl_confirm.py` 懒导入 `_HitlDraft`（根治 P1-1 渗漏）；新增双语 `_i18n` 字典并支持 `SupportsPromptCatalogBinding`（`CardStreamConfig.circuit_breaker_error_text=None` + `locale`）；`ExcelExportConfig` 新增 `sql_profile`/`dialect` 贯通全部 6 处入口；新增 `agent_plugins.dispatch.SingleAsyncDispatchPerTurnHook`（`SingleReportPerTurnGateHook` 退化为薄包装，修复 P1-5）与 `agent_plugins.im.AsyncTaskDeliveryCardBridge`。

## 二、验收门禁
- 2 包全量测试/`ruff`/按子包 `mypy` 全绿；裸装 `agent-plugins` 隔离导入全部 7 个非 runtime 子包零加载 `tidaltolabs.agent_runtime`；打包 2 个 wheel 至 `/tmp/agent-kit-1.2rc1-dist/`；波次只读审查 `0 P0 / 0 P1` 后本地提交。
