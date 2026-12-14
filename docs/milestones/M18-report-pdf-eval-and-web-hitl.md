---
title: M18 · Report/PDF 严格 CommonMark 闭环、环回剥离与多轮异步评测
type: milestone
status: active
milestone: M18
version_range: 1.0.0b7 (+ morphdoc-py 0.1.1)
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A05-excel-report-hitl-pipeline-and-streaming]]"
---

# M18 · Report/PDF 严格 CommonMark 闭环、环回剥离与多轮异步评测（`1.0.0b7`）

## 一、目标

围绕 [A05](../architecture/A05-excel-report-hitl-pipeline-and-streaming.md) 约束 `C46`、`C48`，完成跨仓前置 `markdown-kit/morphdoc-py v0.1.1` 预览 HTML 环回资源清洗与 `agent-plugins` 内 Report 大纲 0-LLM 修订、严格 CommonMark 围栏清洗状态机、`PdfRenderClient` 默认预设与主题锁，以及基于零额外依赖产物体检器和双传输引擎的多轮异步评测框架，收口 `agent-plugins 1.0.0b7` 本地构建。

## 二、非目标

- ❌ 严禁在 `agent-plugins` 硬编码 `formal-feasibility` 等业务模板名或特定企业合规词替换字典；
- ❌ 严禁在 `agent-plugins/pyproject.toml` 硬写未发布 `tidaltolabs-morphdoc>=0.1.1` 远程下界（保持既有声明并在本地隔离安装 `morphdoc-py 0.1.1` wheel 验收）；
- ❌ 前端可视化阅读器与 Demo 集成由 `M19` 承接。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `markdown-kit/repos/morphdoc-py/src/tidaltolabs/morphdoc/{__init__.py,client.py}`；`agent-plugins` `report/{pipeline.py,hitl.py,__init__.py}`、`pdf/client.py`（`PdfRenderRequest`、`PdfRenderClient`）、`eval/{__init__.py,runner.py,trace.py}`、`hitl_confirm.py`（`MultiRoundHitlConfirmHook`） |
| 哪些接口需增删调整 | 1. `morphdoc-py`：新增 `strip_loopback_assets(html)` 与 `MorphdocClient(..., strip_loopback_assets=True)`（`0.1.1`）。<br>2. `report/`：新增 `report/postprocess.py`（`0..3` 空格围栏状态机、6 个纯函数）；`pipeline.py` 固化 Stage-4 执行序；`ReportPlanHitlSpec` 增表单项隐藏与锁定态支持；`ReportCapability` 接入 `ReportOutlineDraft`/`ReportOutlinePlannerFn`。<br>3. `pdf/client.py`：`PdfRenderRequest.theme` 改 `str \| None = None`；`PdfRenderClient` 增 `default_margins`、`default_export_config`（深合并+`deepcopy`）、`default_theme`、`locked_theme`、`default_echarts_auto_polish`、`default_mermaid_auto_fallback`、`strip_loopback_assets=True`。<br>4. `eval/`：新增 `eval/artifacts.py`（`XlsxArtifactValidator`、`MarkdownReportValidator`、`PdfArtifactValidator`、`PreviewHtmlValidator`）与 `eval/async_runner.py`（`AsyncMultiTurnEvalRunner`、`InProcessRuntimeEvalTransport`、`RemoteHttpSseEvalTransport`、`load_async_eval_cases()`）。 |
| 冲突点与强约束 | 遵守 `D15`（`locked_theme > request.theme > default_theme > "formal-report"`）与 `D19`；`XlsxArtifactValidator` 仅用标准库 `zipfile`+`ElementTree` 实现，`PreviewHtmlValidator` 必须泛化拦截所有环回端口。 |
| 受哪些决策约束 | `C46`、`C48`、`D15`、`D19`。 |

## 四、交付物

- [ ] `markdown-kit/repos/morphdoc-py`（`0.1.1`）：`strip_loopback_assets` + `MorphdocClient` 集成 + 本地 wheel；
- [ ] `agent_plugins/report/`：严格 CommonMark `postprocess.py` + Stage-4 固定执行序 + `ReportPlanHitlSpec` 与大纲 0-LLM 修订；
- [ ] `agent_plugins/pdf/client.py`：`PdfRenderRequest.theme` 可空与 `PdfRenderClient` 默认配置/主题锁/环回清洗透传；
- [ ] `agent_plugins/eval/`：`artifacts.py` 4 类零额外依赖产物体检器 + `async_runner.py` 双传输多轮异步评测引擎；
- [ ] 构建 `tidaltolabs_agent_plugins-1.0.0b7-py3-none-any.whl` 至隔离产物目录。

## 五、数据模型变更

- `PdfRenderRequest.theme` 默认值由 `"formal-report"` 变更为 `None`；
- 新增 `ReportOutlineDraft`、`ArtifactValidationIssue`/`ArtifactValidationReport`、`AsyncEvalCase`/`AsyncEvalResult`/`AsyncEvalSuiteReport`（兼容 `.to_eval_case_result()` 与 `.to_eval_suite_report()`）。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 | `strip_loopback_assets` 多端口/IPv6 防误伤；4 空格代码块与嵌套围栏不误改；`dataset.source` 全零图识别；`locked_theme` 优先级与 `deepcopy` 隔离；4 类 `ArtifactValidator` | `morphdoc-py/tests/`、`agent-plugins/tests/` |
| 集成测试 | `ReportCapability` 大纲手工改 0-LLM 与带 `custom_input` 重规划；`InProcessRuntimeEvalTransport` 驱动完整异步 Excel/Report 多轮+HITL 评测并转换 `EvalSuiteReport` | `agent-plugins/tests/` |
| 故障注入测试 | `PreviewHtmlValidator` 检出残留环回地址；`RemoteHttpSseEvalTransport` 异步超时与 `LeakDetector`/`CleanupCallback` 触发验证 | `agent-plugins/tests/` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] morphdoc-py (0.1.1) 与 agent-plugins (1.0.0b7) 均通过各自 ruff / mypy / pytest 并满足 AGENTS.md 覆盖率标准
[x] 挂载 M16+M17+morphdoc 本地 wheels 全量回归全绿
[x] 波尾独立只读审查 -> 修复 -> 复审达成 0 P0 / 0 P1 并本地提交
```

## 八、风险与未决

- 若底层环境中接入旧版 `morphdoc-py`（`0.1.0`）时，已通过 `inspect.signature` 探测在 `PdfRenderClient` 中安全兼容降级。

## 九、验收记录

- **Wave 0（`morphdoc-py` `0.1.1`, `588e349d83c47abfab8102b5d72779b82075d8c5`, tag `v0.1.1`）**：独立审查员 `26baa76f` 两轮复审确认 **PASS**，15 passed，覆盖率 91.27%，已通过 PyPI OIDC 公开发布（PEP 740 HTTP 200）。
- **Wave 3（`agent-plugins` `1.0.0b7`, `f036a60a8b7a45d35697ee9a0450c5643f8f0cb7`, tag `v1.0.0-beta.7`）**：独立审查员 `d9104449` 复审确认 **PASS（0 P0 / 0 P1 / 0 P2）**；升齐 `tidaltolabs-morphdoc>=0.1.1` 与 `agent-core/agent-runtime>=1.0.0b7` 后实测 `ruff` 0 错、`mypy` 50 文件 0 错、76 passed（覆盖率 **90.34%**），已发布 PyPI。
