---
title: A05 · Excel/Report 工业级全链路、零内存落盘与分布式 HITL 架构规格（v1.0.0-beta.7）
type: architecture
status: active
constraints: C41-C48
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
  - "[[A03-llm-model-adaptation-and-assembly]]"
  - "[[A04-rc-api-freeze-and-legacy-purge]]"
---

# A05 · Excel/Report 工业级全链路、零内存落盘与分布式 HITL 架构规格（`v1.0.0-beta.7`）

> 本规格确立 `TidaltoLabs/agent-kit` `v1.0.0-beta.7`（及前置基座 `markdown-kit/morphdoc-py v0.1.1`）在 Excel 大表流式分片导出、零内存产物落盘、分布式多轮 HITL 0-LLM 修订、Report/PDF 严格 CommonMark 清洗与多轮异步评测方面的架构边界，对应工程里程碑 `M16`–`M19`。

---

## 一、演进背景与内收边界原则

`v1.0.0-beta.6` 完成了 RC 冻结前的全生态 API 清扫；而在上游业务宿主（如大数据分析平台）的深度实践过程中，Excel 导出与深度报告场景沉淀出大量具有通用工程价值的**处理流骨架**：

- 大表导出容易因整包缓存造成网关或执行节点 OOM，亟需贯穿 `agent-core -> agent-runtime -> agent-plugins` 的**零内存临时文件落盘与取消/失败原子清理链**，以及 OOXML 单 Sheet 超限后的**写前懒切换原生多 Sheet 分片**与**自适应只读 SQL 分块执行引擎**；
- 生产多 Pod 场景下 HITL 草案需要可插拔的**Redis Lua 原子消费存储**与 **0-LLM 表单修订闭环**（如勾选字段或手工微调大纲直接生成下一轮确认卡，无需主循环再走一轮大模型推理）；
- 报告与 PDF 阅读链路暴露了浏览器 `iframe[srcdoc]` 加载预览 HTML 时的环回 `/renderer/assets/` 混源阻塞、正则表达式误伤 4 空格缩进代码块与 `dataset.source` 全零图表误判等真实缺陷；
- 前端与评测层面需要零 0.x 垫片的无头表单校验/死锁消除（`hitl-form.ts`）、并发双子代理归组修复（`audit-steps.ts`）、参考阅读器抽屉样板及多轮异步评测引擎。

坚持「**底座承载流程骨架，宿主承载输入输出与领域语义**」原则，严禁将业务专属关键词、表名规则、合规词表或硬编码路由协议渗入通用库，由此立定架构约束 **`C41`–`C48`**。

---

## 二、新增全局强制约束（`C41`–`C48`）

| 编号 | 约束名称与硬性要求 | 类型 |
| --- | --- | --- |
| **C41** | **零内存文件产物与原子双清理契约**：`ArtifactResult` 保持前 4 字段向后兼容，支持 `content: bytes` 与 `file_path: Path` 严格互斥（`b""` 合法，禁止 `falsy` 判空）；`AsyncJobManager._run_job()` 按 `is_file_backed` 分流至 `ArtifactStore.save_file(..., move=delete_source_after_save)`，并在 `finally` 中经 `asyncio.shield` 执行「未成功删孤儿对象 + 兜底清理本地临时文件」；`LocalFsArtifactStore` 采用 `.part`/`.meta.json.tmp` 原子落盘，绝不在成功落盘前提前删除源文件。 | 工程 |
| **C42** | **内核任务发射去重与终态覆写接缝**：`AgentContext` 维护强类型 `emitted_task_uids: set[str]`，由 `TurnRunContext.next_frame` 在发射 `async_task_created` 时自动登记，供 `emit_finalizers_and_done` 去重；`TurnFinalizeOutcome` 暴露 `terminal_phase_override: TurnPhase \| None = None`，经 `ALLOWED_TRANSITIONS` 校验后允许 finalizer 发射 `hitl_request` 时合法切至 `"parked_hitl"`。 | 工程 |
| **C43** | **`safe-sql[ast]` 多方言只读投影原语**：`extract_select_physical_columns()` 与 `inject_hidden_select_columns()` 延迟导入 `sqlglot` 保持基础包零额外依赖；强制剔除 `blocked_columns` 不突破 C01 敏感列防线；保留 JOIN 驱动表原 `Identifier.quoted` 属性防 PostgreSQL/DuckDB 大小写误改；注入后必须通过二次 `parse_single_sql` 投影数与尾别名回环验证，任一异常 100% 无损回退原 SQL。 | 安全 |
| **C44** | **分布式多轮 HITL 原子控制平面**：`RedisHitlDraftStore` 仅以鸭子类型异步 Redis / `redis_provider` 接入，默认启用 Cluster `{draft_id}` 哈希标签与 `fail_open=False`（Fail-Closed），通过 5-`ARGV` Lua 脚本精确区分 `mode=None` 与 `mode=""`、仅在过期时清理且归属不匹配绝不删键；`MultiRoundHitlConfirmHook` 提供 `draft_enricher` 与 0-LLM `on_revise`，强制递增 `round_num`、换新 `draft_id` 与不可变 `protected_payload` 合并，暴露蛇形/驼峰双形态 `sanitize_hitl_request_payload()` 与只读 `verify_resolution()`。 | 安全 / 工程 |
| **C45** | **Excel 工业级流式分片与零外部依赖分块引擎**：`StreamingDualSheetWorkbookWriter` 实现「写前懒切换」原生多 Sheet 分片（防 `\x00-\x1f\x7f` 控制字符与大小写不敏感三方表名碰撞）、严格执行 `row_transformer -> 分片检查 -> Profiler -> 公式转义写盘 -> 统计` 热路径序，并在 `camelCase` 摘要与摘要页游标渲染中同步输出 `sheetCount`/`sheetNames`/`sheetMaxRows`/`sheetPartitions`；`excel/chunker.py` 全模块零外部依赖实现保守 `PlainSelect` 判定、`DateRangeChunkStrategy`、参数化 `KeyPrefixBucketChunkStrategy(column=...)` 与 `chunk_wrote_any` 防重行重试硬红线。 | 工程 |
| **C46** | **Report/PDF 严格 CommonMark 清洗与环回资产剥离**：`report/postprocess.py` 使用统一 `0..3` 空格围栏状态机（不误伤 4 空格代码块与嵌套围栏），支持 `dataset.source` 全零图识别并固化 Stage-4 执行序（`sanitize -> expand_and_dedupe_echarts -> normalize_heading_hierarchy -> host post_process -> 终态统计`）；`morphdoc-py` 默认精确剥离环回 `/renderer/assets/` 引用而不误伤 Data URI/CDN/正文 URL；`PdfRenderClient` 严格遵守 `locked_theme > request.theme > default_theme > "formal-report"` 优先级。 | 工程 |
| **C47** | **前端无头 HITL 状态工具与并发审计归组**：`@tidaltolabs/agent-state` 新增 `hitl-form.ts`（严格 1.0 `camelCase` 无 0.x 垫片、拒收布尔伪数字、`revisionsExhausted && action === "confirm"` 剥离 `customInput` 消死锁）与 `audit-steps.ts`（通过 `claimedRoots` 按 `maxIdx` 升序绑定修复并发子代理折叠 Defect）；`agent-web-demo` 以纯 Vue 3 提供 `ReportReaderDrawer.vue` 连续/分页双模式防抖阅读样板。 | 工程 |
| **C48** | **多轮异步交付评测闭环**：`eval/artifacts.py` 以零额外依赖（含标准库 `zipfile` + `xml.etree.ElementTree`）校验 `.xlsx` / Markdown / PDF / 预览 HTML 产物质量与环回零泄漏；`eval/async_runner.py` 支持进程内直驱与远端 HTTP/SSE 双传输模式下的多轮 HITL 动作回放、异步轮询与残余清理校验。 | 工程 |

---

## 三、总体架构与关键协同流程

```mermaid
flowchart TB
    subgraph BASE["前置基座 markdown-kit (v0.1.1)"]
        MD["morphdoc-py\nstrip_loopback_assets() 仅剥离环回资产"]
    end

    subgraph L0L1["Wave 1 · M16 L0/L1 底座与内核接缝 (1.0.0b7)"]
        SQL["safe-sql[ast]\n物理列提取 & 安全隐式列注入\n二次解析回环 fail-safe"]
        CORE["agent-core\nArtifactResult(file_path)\nemitted_task_uids / terminal_phase_override"]
        RT["agent-runtime\nAsyncJobManager save_file + 原子双清理\nLocalFs / InMemory 原子与异步加固"]
        WEB["agent-web-core\nhitl-form.ts (消死锁)\naudit-steps.ts (修并发归组)"]
    end

    subgraph L2E["Wave 2 · M17 分布式 HITL & Excel 全链路 (1.0.0b7)"]
        HITL["hitl_confirm.py\nRedisHitlDraftStore (5-ARGV Lua)\n0-LLM on_revise & verify_resolution"]
        XLS["excel/\n原生多 Sheet + chunker.py 零依赖分块\n防污染政策 + 真实行数 HITL + 零内存落盘"]
    end

    subgraph L2R["Wave 3 · M18 Report/PDF & 多轮评测 (1.0.0b7)"]
        RPT["report & pdf\nCommonMark 状态机清洗 & 固定 Stage-4\n大纲 0-LLM 修订 & locked_theme"]
        EVAL["eval/\n4 类产物体检器\nInProcess + HTTP/SSE 多轮异步评测"]
    end

    subgraph DEMO["Wave 4 · M19 样板对齐与生态收口"]
        UI["agent-web-demo & agent-kit\nHitlPromptCard / ReportReaderDrawer\n双轮零基审查 & b5->b7 迁移矩阵"]
    end

    MD --> RPT
    SQL --> XLS
    CORE --> RT
    CORE --> HITL
    CORE --> XLS
    RT --> XLS
    RT --> EVAL
    HITL --> XLS
    HITL --> RPT
    WEB --> UI
    XLS --> UI
    RPT --> UI
    EVAL --> UI
```

```mermaid
sequenceDiagram
    participant U as "用户 / Eval Runner"
    participant H as "MultiRoundHitlConfirmHook"
    participant R as "RedisHitlDraftStore"
    participant E as "ExcelExportExecutor + Chunker"
    participant J as "AsyncJobManager + ArtifactStore"

    U->>H: "发起导出请求 (触发首轮 HITL)"
    H->>H: "draft_enricher 执行 COUNT(*) 行数预估"
    H->>R: "save(draft_1) with {draft_id} hash tag"
    H-->>U: "HITL 卡片 (含 realTotalEstimated 与页数预告)"
    U->>H: "action=revise 修改导出列/时间窗"
    H->>R: "Lua 原子校验消费 draft_1"
    H->>H: "on_revise() 0-LLM 生成 draft_2 (round+1)"
    H->>R: "save(draft_2)"
    H-->>U: "HITL 新卡片 (0 主循环 LLM 消耗)"
    U->>H: "action=confirm"
    H->>R: "Lua 原子校验消费 draft_2"
    H-->>E: "派发后台异步导出任务"
    E->>E: "PlainSelect probes -> 贪心分块 -> 写前懒切多 Sheet 至临时文件"
    E-->>J: "返回 ArtifactResult(file_path, delete_source_after_save=True)"
    J->>J: "save_file() 流式落库 -> finally asyncio.shield 双清理"
```

---

## 四、「底座 vs 业务宿主」职责边界矩阵

| 能力域 | 底座承载（`agent-kit` / `markdown-kit`） | 业务宿主承载（消费方负责注入） |
| --- | --- | --- |
| **SQL 投影与隐式列** | AST 方言剥离、JOIN 限定符保引号、`blocked_columns` 隔离、二次解析回环 | 业务字段白名单与隐式锚点映射规格（如员工/组织 ID 富化规则） |
| **Excel 分块与表名** | `PlainSelect` 词法、日期范围打包、参数化前缀分桶、`chunk_wrote_any` 防重行重试 | 传入分桶列名（如 `column="org_code"`）、短期 JWT 刷新回调、合规词 `row_transformer` |
| **Excel 捕获与快车道** | 防打包/防窄探针污染规则、跨空间裁决、真实行数 `COUNT(*)` 包装与卡面渲染 | `preaggregated_classifier` 预聚合表判定、`allowed_spaces_resolver`、业务额外提示语 |
| **分布式 HITL** | Redis Lua 原子消费、0-LLM `on_revise` 状态守卫、双形态 C17/C18 清洗 | 具体受保护内部键（如 `queryCode`/`sql`/`spaceCode`）、大纲规划 LLM 提示词 |
| **Report & PDF** | 严格 CommonMark 围栏状态机、固定 Stage-4 排序、`strip_loopback_assets`、锁定主题优先级 | 领域合规词后处理函数、业务模板名、自定义字体包服务 |
| **前端 & 评测** | 无头表单校验/消死锁、并发子代理归组、双传输多轮异步评测引擎与 4 类产物体检器 | Ant Design 业务样式壳、租户鉴权登录态与具体业务回归用例集 |
