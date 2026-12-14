---
title: M17 · L2 分布式 HITL 原子控制平面与 Excel 工业级全链路
type: milestone
status: active
milestone: M17
version_range: 1.0.0b7
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A05-excel-report-hitl-pipeline-and-streaming]]"
---

# M17 · L2 分布式 HITL 原子控制平面与 Excel 工业级全链路（`1.0.0b7`）

## 一、目标

围绕 [A05](../architecture/A05-excel-report-hitl-pipeline-and-streaming.md) 约束 `C41`、`C44`、`C45`，在 `agent-plugins` 中落地生产级 `RedisHitlDraftStore`（Cluster hash tag + 5-`ARGV` Lua 原子消费 + 默认 Fail-Closed）、支持 `draft_enricher` 与 0-LLM `on_revise` 的 `MultiRoundHitlConfirmHook` 增强，以及 Excel 原生多 Sheet 分片、零外部依赖自适应 SQL 分块引擎、防探针污染策略、真实行数预估 HITL 与零内存临时文件落盘。

## 二、非目标

- ❌ 严禁在 `agent-plugins` 硬编码 `org_code`、`wm_org_` 或任何具体业务合规词表/空间名称；
- ❌ 暂不引入 `sqlglot` 作为 `agent-plugins[excel]` 必选依赖；
- ❌ Report/PDF 与多轮 Eval 套件由 `M18` 承接。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent_plugins/hitl_confirm.py`（`HitlDraft`、`HitlDraftStore`、`InMemoryHitlDraftStore`、`MultiRoundHitlConfirmHook`）；`agent_plugins/excel/exporter.py`（`StreamingDualSheetWorkbookWriter`、`RichCoverageProfiler`、`ExcelHitlGranularityInspector`、`ExcelExportHitlSpec`、`ExcelExportExecutor`）；`agent_plugins/excel/policies.py`（`DefaultExportSqlCapturePolicy`、`GranularityAwareFastlaneGuard`）；依赖 `M16` 提供的 `ArtifactResult(file_path=...)` 与 `AsyncJobManager` |
| 哪些接口需增删调整 | 1. `hitl_confirm.py`：新增 `RedisHitlDraftStore`、`HitlResolutionVerification`、`sanitize_hitl_request_payload()`；`MultiRoundHitlConfirmHook` 新增 `draft_enricher`、`on_revise`、`expose_tool_name_in_metadata`、`verify_resolution()`。<br>2. `excel/exporter.py`：新增 `SummaryTableSection`、公开 `sanitize_sheet_name()`；`StreamingDualSheetWorkbookWriter` 增 `sheet_max_rows`/`row_transformer`/`extra_summary_sections`/`close(..., caliber_note_suffix, extra_summary_sections)` 与 `camelCase` 分片键；`ExcelExportHitlSpec` 增 `build_export_count_sql()`、上限参数与结构化预估元信息；`ExcelHitlGranularityInspector` 增 `preaggregated_classifier`；`ExcelExportExecutor` 增 `spool_to_disk=True`/`temp_dir`。<br>3. 新增 `excel/chunker.py`：`PreparedExportSql`、`prepare_export_sql()`、保守 `PlainSelect` 判定、`DateRangeChunkStrategy`、参数化 `KeyPrefixBucketChunkStrategy(column=...)`、分块流式执行器（`CHUNK_SCHEMA_DRIFT`、`chunk_wrote_any` 防重行重试、`CredentialProvider`、`PreserveDynamicColumnFn`）。<br>4. `excel/policies.py`：`GranularityAwareFastlaneGuard` 增 `preaggregated_classifier` 与 `allowed_spaces`/`allowed_spaces_resolver`；`DefaultExportSqlCapturePolicy` 增防打包/防窄探针/防标量开关。 |
| 冲突点与强约束 | 遵守 `D16`（`RedisHitlDraftStore` 默认 `fail_open=False`）、`D17`（`ExcelExportExecutor` 默认 `spool_to_disk=True` 需同步更新直调单测与迁移说明）、`D18`（两项高敏捕获开关默认 `False` 保 `b6` 兼容）；`StreamingDualSheetWorkbookWriter.profiler` 在 `profile` 模式下为 `None`，分片元数据须取 `self._total_rows`。 |
| 受哪些决策约束 | `C41`、`C44`、`C45`、`D16`–`D18`。 |

## 四、交付物

- [ ] `agent_plugins/hitl_confirm.py`：分布式 `RedisHitlDraftStore` + 0-LLM `on_revise` + `draft_enricher` + 双形态 C17/C18 清洗与校验；
- [ ] `agent_plugins/excel/exporter.py`：原生多 Sheet 懒切换、三方表名防撞、`row_transformer` 热路径、`ExcelExportHitlSpec` 真实行数预估与 `ExcelExportExecutor` 零内存落盘；
- [ ] `agent_plugins/excel/chunker.py`：零依赖 `prepare_export_sql()`、`PlainSelect` 分块策略与防重行流式执行器；
- [ ] `agent_plugins/excel/policies.py`：防探针污染策略、`preaggregated_classifier` 与跨空间拦截。

## 五、数据模型变更

- `RichCoverageProfiler` / `StreamingDualSheetWorkbookWriter.close()` 摘要新增 `sheetCount`、`sheetNames`、`sheetMaxRows`、`sheetPartitions`；
- `HitlDraft.metadata` / `HitlRequestPayload.metadata` 扩展可选标准键 `realTotalEstimated`、`sampleRows`、`estimatedRows`、`estimatedSheetCount`、`exceedsHardMaxRows`；
- Redis 键规范 `{key_prefix}{{{draft_id}}}`，支持 JSON 序列化与 TTL 自动清理。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 | 5-`ARGV` Lua 语义区分 `mode=None`/`""`；表名 `\x00-\x1f\x7f` 与摘要防撞；写满 `sheet_max_rows` 不建空 Sheet；`PlainSelect` 15 关键字与 `\'` 转义边界；`DateRangeChunkStrategy` 严拒 DATETIME 带时分秒 | `agent-plugins/tests/` |
| 集成测试 | `MultiRoundHitlConfirmHook` `draft_enricher` + 0-LLM `on_revise` 多轮签批；`ExcelExportExecutor` + `AsyncJobManager` 临时文件流式交付与删除；分块探测 -> 贪心打包 -> 写盘多 Sheet 闭环 | `agent-plugins/tests/` |
| E2E & 故障注入 | Redis 连接失败（`fail_open=False` vs `True`）、并发抢占消费、`CHUNK_SCHEMA_DRIFT`、`probe_truncated` 回退、`chunk_wrote_any=True` 禁止重试防重行、`CredentialProvider` 跨块刷新 | `agent-plugins/tests/` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] 挂载 M16 本地 wheels 后 ruff / mypy / pytest 全绿并满足 AGENTS.md 覆盖率标准
[x] 直调 ExcelExportExecutor 的既有测试全部按 D17 迁移通过
[x] 波尾独立只读审查 -> 修复 -> 复审达成 0 P0 / 0 P1
```

## 八、风险与未决

- 业务方从 `1.0.0b5` 升级至 `1.0.0b7` 时，除默认 `spool_to_disk=True` 外，还将遇到 `b6` 引入的 `RichCoverageProfiler` 全量 `camelCase` 键名与强类型 `ctx.latest_user_text` 差异，已于 [COMPATIBILITY.md](../COMPATIBILITY.md) 第六节集中说明。

## 九、验收记录

- **Wave 2 独立审查（`b4c17398`）**：修复 3 P1 + 6 P2 后复审确认 **0 P0 / 0 P1 PASS**。
- **公开发布验证（`agent-plugins`, `f036a60a8b7a45d35697ee9a0450c5643f8f0cb7`, tag `v1.0.0-beta.7`）**：对齐公网 PyPI 上游依赖并完成 `uv lock` + `uv sync`，全量 76 passed（覆盖率 90.34%）已发布 PyPI 并获 PEP 740 Provenance HTTP 200。
