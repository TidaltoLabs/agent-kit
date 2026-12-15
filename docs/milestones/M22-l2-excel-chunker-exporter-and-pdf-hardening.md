---
title: M22 · L2 Excel 原位分块引擎、多 Sheet 扩展点与 PDF 公共契约加固
type: milestone
status: completed
milestone: M22
version_range: 1.0.0b8
updated: 2026-12-15
related:
  - "[[ROADMAP]]"
  - "[[A06-runtime-broker-chunker-isomorphism-and-lockstep]]"
---

# M22 · L2 Excel 原位分块引擎、多 Sheet 扩展点与 PDF 公共契约加固（`1.0.0b8`）

## 一、目标

依据 [A06](../architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md) `C51`、`C52`、`C53`，全面重塑 `agent-plugins` 的大数据量 Excel 与 PDF 导出接缝：`excel/chunker.py` 淘汰派生表包装改用顶层 `PlainSelect` 原位改写 + 真实 `GROUP BY` 分布贪心打包 + `IN (...)`/无哨兵碰撞与 `ChunkExecutionStats`（同时修复截断信号丢失、首块空行丢表头与漏检取消 3 处隐藏 Bug）；`excel/exporter.py` 补齐自动分片摘要、Callable 延迟构建、修复 `_write_profile_sheet` 漏写 `caliberNote` 并开放 `ExcelExportExecutor` 全套扩展钩子；`excel/policies.py` 闭合 `b7` 非阻塞 `P2-2` 打包 JSON 穿透；`pdf/client.py` 消除 `inspect.signature` 反射并公开 `build_render_payload()`。

## 二、非目标

- ❌ 严禁在 `excel/chunker.py` 或 `excel/exporter.py` 中硬编码业务列名（如 `org_code`）、业务表前缀、方言专属组织规则或回退 `snake_case` 摘要字段；
- ❌ 不引入 `sqlglot` 作为 `excel` extras 强依赖，分块解析器保持零外部依赖纯状态机实现。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-plugins/src/tidaltolabs/agent_plugins/excel/{chunker,exporter,policies,__init__}.py`；`agent-plugins/src/tidaltolabs/agent_plugins/pdf/client.py`（结合 `morphdoc>=0.1.1` `RenderRequest.to_payload`）；只读参照 `big-data-project` `ai_export_chunker.py` 的安全 SQL 边界守卫 |
| 哪些接口需增删调整 | 1. `chunker.py`：`DateRangeChunkStrategy(date_column: str \| None = None)`、`KeyPrefixBucketChunkStrategy(column, ..., merge_empty_with_null=True, escape_backslash=False)`、新增 `ChainedChunkStrategy` 与 `ChunkExecutionStats`；`stream_chunked_export_rows` 增 `on_stats` / `on_chunk_complete` 并多探 1 行传真截断状态；<br>2. `exporter.py`：`StreamingDualSheetWorkbookWriter` 增 `auto_render_sheet_partitions=True`、支持 `Callable` 延迟构摘要并修 `_write_profile_sheet`；`ExcelExportExecutor`/`ExcelExportCapability` 开放 `summary_style`/`header_resolver`/`masked_headers`/`row_transformer`/`space_name`/`scope_name_sanitizer`/`limit_meta`/`escape_formulas`/`filename_builder`/增量进度与完整 `sum_payload`；<br>3. `policies.py`：`metadata["packedSingleColumn"] = True` 封堵 `P2-2`；<br>4. `pdf/client.py`：删 `inspect.signature` 与 `import inspect`，增 `build_render_payload()`。 |
| 冲突点与强约束 | 1. 对原有仅传 `stream_chunked_export_rows` 返回值 `(first_cols, row_iter)` 的调用方保持二元组签名完全兼容，同时让 `ExcelExportExecutor` 能通过内部/回调拿到真实 `truncated` 状态；<br>2. 探测严格纯 `YYYY-MM-DD`，含时间/时分秒或超界日期一律无损退回单流；<br>3. 严禁跑裸 `uv run`，测试必须用 `.venv/bin/pytest` 以免卸载本地 `M20/M21` wheels。 |
| 受哪些决策约束 | `C51`、`C52`、`C53`、`C54`、`D22`。 |

## 四、交付物

- [x] `repos/agent-plugins`（`1.0.0b8`）：`excel/chunker.py`、`excel/exporter.py`、`excel/policies.py`、`excel/__init__.py`、`pdf/client.py`、`CHANGELOG.md`、完整新增测试 `test_m22_chunker_exporter_pdf_b8.py` 与 wheel。

## 五、数据模型变更

- 新增 `ChunkExecutionStats` dataclass 与导出；`StreamingDualSheetWorkbookWriter` `summary` 键维持全 `camelCase` 契约并自动追加多 Sheet 摘要页表格；`ExportCandidate.metadata` 在命中单列打包拒收时记录 `packedSingleColumn: True`。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 分块安全与 Bug 回归 | 中文 `AS` 别名 + 多表 `JOIN u.dt`、日期自动识别 + `BETWEEN`/`>=`/`<=`/折叠 `1=1`、含 `datetime` 退回单流、无 `"__NULL__"` 哨兵碰撞、`IN (...)` 与空串合并、+1 行真实截断信号、首块 0 行保表头、首块前取消、`ChainedChunkStrategy` | `agent-plugins/tests/test_m22_chunker_exporter_pdf_b8.py` |
| 导出器与 Policy 回归 | `auto_render_sheet_partitions`、Callable 延迟节、`_write_profile_sheet` 含 `caliberNote`、`ExcelExportExecutor` `summary_style="rich"` + 全部钩子与进度回调、`policies.py` P2-2 `len=1, row>=2` 打包 JSON 拒收 | `agent-plugins/tests/test_m22_chunker_exporter_pdf_b8.py` |
| PDF 契约单测 | `PdfRenderClient.build_render_payload()` 主题优先级 + `margins`/`exportConfig` 深合并，断言源码无 `inspect.signature` | `agent-plugins/tests/test_m22_chunker_exporter_pdf_b8.py` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-plugins (.venv/bin/ruff + mypy + pytest>=85%) 装入本地 M20/M21 wheels 全绿
[x] 构建 agent-plugins 1.0.0b8 wheel 成功
[x] Wave 3 独立审查 -> 修复 -> 复审达成 0 遗留，本地提交完成
```

## 八、风险与未决

- 无结构性风险；须确认与既有 `test_m17_excel_and_redis_hitl.py` / `test_excel.py` 全部回归用例无缝兼容。

## 九、验收记录

- `2026-12-15`：`agent-plugins`（`1.0.0b8`）通过 Wave 3 独立审查（`3cfde1e1`）-> P1（`bucket="month"` 原位替换边界钳位）与全部 P2（多块触及 `limit_cap` 续探、`Mapping`/`Sequence` 单列识别与冗余清理）修复 -> 复审 PASS（0 本地遗留）；`.venv/bin/ruff`、`mypy`、`pytest`（`81 passed`，覆盖率 `90.16%`）与 `git diff --check` 全绿并完成本地提交。
