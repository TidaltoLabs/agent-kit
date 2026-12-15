---
title: A06 · 运行时懒解析、自适应分块重写、主从步骤同构与全仓锁步发版规格（v1.0.0-beta.8）
type: architecture
status: active
constraints: C49-C54
updated: 2026-12-15
related:
  - "[[ROADMAP]]"
  - "[[A05-excel-report-hitl-pipeline-and-streaming]]"
---

# A06 · 运行时懒解析、自适应分块重写、主从步骤同构与全仓锁步发版规格（`v1.0.0-beta.8`）

> 本规格确立 `TidaltoLabs/agent-kit` `v1.0.0-beta.8`（及前置基座 `markdown-kit/@tidaltolabs/markdown-mermaid@0.1.1`）在运行时连接懒解析与属主取消、Excel 零派生表原位分块重写、子代理步骤 Depth=0/1 全链路同构、公共 API 去反射化以及全 8 仓严格锁步发版纪律上的架构边界，对应工程里程碑 `M20`–`M23`。

---

## 一、演进背景与二次甄别裁定

在 `v1.0.0-beta.7` 发布后的业务宿主接缝对账中，排查出若干影响生产多副本部署、大表自适应分块与打包器生态兼容的关键接缝问题，并经三仓（`agent-kit`、`markdown-kit`、`big-data-project`）源码交叉甄别确立如下处置边界：

1. **P0 运行时断层（接缝 1）**：`RedisStreamBroker.__init__` 在构造期急切求值 `redis_provider()` 且单次瞬时异常会把 `_using_fallback` 永久锁死为 `True`，导致 FastAPI 模块导入期实例化单例时多 Pod 断点续流静默退化为单机内存模式；同时 `RunMeta` 缺少通用 `metadata` 透传，且缺省 `cancel_run` 属主校验与动态 `ttl_provider`。
2. **P0 Excel 自适应分块硬伤与隐藏缺陷（接缝 2）**：`excel/chunker.py` 包装 `FROM ({safe_base}) AS _t_probe` 会在中文列别名与多表 `JOIN` `u.dt` 下直接报错，均匀假定忽略真实数据倾斜，且二次源码审计额外检出 3 处真缺陷：截断检测在 `limit_cap` 精确停止导致外层 `truncated=False` 误判、`null_sentinel` 碰撞真实前缀值静默丢数、首块 0 行返回丢失列头且漏检取消。
3. **P1 Excel 导出扩展点与 Profile 口径缺陷（接缝 3）**：`StreamingDualSheetWorkbookWriter` 未自动渲染多工作表分片摘要、`extra_summary_sections`/`caliber_note_suffix` 无法基于运行期 `sheetPartitions` 延迟构造、`_write_profile_sheet` 漏写 `caliberNote`，且 `ExcelExportExecutor` 写死 `"profile"` 摘要风格与硬编码裁剪字段。
4. **P1 Mermaid 打包器兼容性（接缝 4）**：`@tidaltolabs/markdown-mermaid@0.1.0` 的变量 `import(mermaidPkg)` 破坏 Vite 拆包；但直接在根入口改静态字面量会立刻炸毁未安装可选 `peerDependencies` 的打包消费方（含本生态 `agent-web-demo`）。故采用「纯零耦合核心 `.`（`"sideEffects": false` + 惰性 `defaultRenderer`）+ 官方子路径 `/loader`（仅 `mermaid`）与 `/loader-elk`（`mermaid` + `elk`）」。
5. **P2 洁净度与主从同构闭环（接缝 5a/5b/5c + `b7` P2-2）**：
   - `pdf/client.py` 清除 `inspect.signature` 反射并公开 `build_render_payload()`；
   - `safe-sql` 严守 `D13` 不导出 `_NO_EXAMPLE`，仅将真实外部需要的引号占位符检测公开为 `find_quoted_placeholders()`；
   - Depth=0/1 步骤同构并非 `StepCardView` 漏传，而是 `SubagentStepPayload` / `_SubagentEventProjector` / `SubagentStepView` 链路缺失 `stepIndex`/`phase`/`category`/`resultSummary`；
   - 同步修复 `excel/policies.py` 中 `allow_initial_probe_fallback=True` 下 `len(columns)==1, row_count>=2` 打包 JSON 穿透漏洞，并确立全 8 仓严格锁步发版规范。

---

## 二、新增全局强制约束（`C49`–`C54`）

| 编号 | 约束名称与硬性要求 | 类型 |
| --- | --- | --- |
| **C49** | **运行时懒解析与不锁死降级契约**：`RedisStreamBroker` 在提供 `redis_provider` / `sub_redis_provider` 时禁止构造期急切求值与永久锁死 `_using_fallback`；通过运行期按需解析（同步/异步均支持）与按客户端对象惰性计算 `xadd_kwargs` 实现断线与延迟初始化自动恢复；仅在未传入任何 `redis_client`/`redis_provider`/`redis_url` 且 `auto_fallback=True` 时视为静态内存降级。`RunMeta` 支持通用 `metadata: dict[str, Any]`（Hash 缺失或损坏 JSON 兼容回退 `{}`）；支持动态 `ttl_provider`；`cancel_run(run_id, *, user_id=...)` 归属不匹配时抛出 `RunAccessError(status_code=403)`（`D20=A`）。 | 可靠性 / 安全 |
| **C50** | **Depth=0/1 步骤主从同构契约**：`agent-protocol`（Py+TS）`SubagentStepPayload` 与 `SnapshotSubagentStepRecord`、`agent-core` `_SubagentEventProjector`、`agent-web-core` `SubagentStepView` 及 `hydrate`/`dehydrate`/`toSubagentStepRecord` 统一支持可选 `stepIndex`、`phase`、`category`、`resultSummary`（禁止 Wire 层出现 `snake_case` 别名），`TurnFrameAccumulator` 与前端归约器均采用增量保留策略确保 start/end 字段不互覆；`AuditStepInput` 补齐 `pack` 回退映射。 | 协议 / 同构 |
| **C51** | **零派生表原位 SQL 分块与截断保真契约**：`excel/chunker.py` 保持零外部依赖，全面淘汰探测派生表包装，改为顶层 `PlainSelect` 结构解析 + 原表空间 `GROUP BY` 真实行数分布贪心合并（支持 `DateRangeChunkStrategy(date_column=None)` 自动日期范围发现 + 严格纯 `YYYY-MM-DD` 校验 + 余下界折叠 `1=1`），并在多表 JOIN `u.dt` 与中文列别名下无损运行；`KeyPrefixBucketChunkStrategy` 使用配置化列名、两段式 NULL/空串标志消除哨兵碰撞，生成 `IN (...)` 谓词并支持 `ChainedChunkStrategy`；`stream_chunked_export_rows` 提供 `ChunkExecutionStats`，修复 `+1` 行真实截断探测、首块空行丢表头与首块前取消检查。 | 工程 / 正确性 |
| **C52** | **Excel 多表分片摘要、全扩展执行器与防穿透契约**：`StreamingDualSheetWorkbookWriter` 默认自动将多 Sheet 分片说明写入 `caliberNote` 并渲染「多工作表分片明细」表，支持 `extra_summary_sections`/`caliber_note_suffix` 接收 `Callable[[Mapping[str, Any]], ...]` 延迟构建，且修复 `_write_profile_sheet` 漏写 `caliberNote` 缺陷（全摘要保持 `camelCase`）；`ExcelExportExecutor` 与 `ExcelExportCapability` 开放 `summary_style`/`header_resolver`/`masked_headers`/`row_transformer`/`space_name`/`scope_name_sanitizer`/`limit_meta`/`escape_formulas`/`filename_builder`/增量进度与完整摘要键透传；`DefaultExportSqlCapturePolicy` 通过 `packedSingleColumn` 元数据阻断单列多行打包 JSON 穿透初始探针兜底。 | 工程 |
| **C53** | **公共 API 去反射与纯零耦合打包器边界**：`PdfRenderClient` 移除 `inspect.signature` 反射并公开 `build_render_payload(request, ...)` 委托 `RenderRequest.to_payload()`；`safe-sql` 公开无下划线 `find_quoted_placeholders(template)` 且 `__all__` 保持零 `_` 符号；`@tidaltolabs/markdown-mermaid` 根入口保持 `"sideEffects": false` + 惰性默认实例，静态字面量打包器导入隔离到 `/loader` 与 `/loader-elk` 子路径（`D21=A`）。 | 架构 / 工程 |
| **C54** | **全 8 仓严格锁步统一版本号纪律**：自 `v1.0.0-beta.8` 起，每次 `agent-kit` 发布版本（预发布或正式版）时，全部 7 个发包子仓（6 PyPI + 3 npm）与 `agent-web-demo` 必须锁步统一升版、刷新 `CHANGELOG.md`、对齐跨仓依赖下界并同步拓扑发布，严禁出现同一大版本号下子仓版本参差不齐的混用基线（`D22=A`）。 | 发布治理 |

---

## 三、架构演进决策记录（`D20`–`D22`）

| 编号 | 决策事项 | 拍板决定 | 放弃的备选方案 | 代价与约束 |
| --- | --- | --- | --- | --- |
| **D20** | `cancel_run(..., user_id=...)` 越权取消语义 | **选项 A**：新增 `RunAccessError(status_code=403)`，归属不匹配抛 403；不存在或已终态返回 `False`；不传 `user_id` 兼容内部取消 | 选项 B：越权时静默返回 `False` | `service.py`、`fastapi.py` 映射 `RunAccessError` 为 `403 RUN_FORBIDDEN`；内部异常回滚维持无校验调用 |
| **D21** | `@tidaltolabs/markdown-mermaid@0.1.1` 打包器兼容 | **选项 A**：主入口 `.` 补 `"sideEffects": false` + 惰性 `defaultRenderer` + `setDefaultMermaidLoader`；静态导入隔离于 `/loader` 与 `/loader-elk` | 主入口直接写死静态 `import("mermaid")` / `import("@mermaid-js/layout-elk")` | 浏览器使用 Vite/Rollup 等打包器时推荐显式导入 `/loader` 或 `/loader-elk`（或注册到 `setDefaultMermaidLoader`） |
| **D22** | `beta.8` 全仓版本策略与推进节奏 | **选项 A**：`v1.0.0-beta.8` 起严格全 8 仓锁步升版与发布；Wave 0–4 连续实施与每波「独立审查→修复→复审」，本地隔离验证全绿后待命统一发布 | 仅发有改动的仓（沿用 `b5`/`b7` 局部发版） | 零功能改动的仓（如 `agent-llm`）也同步发布小步版本号与完整变更日志 |

---

## 四、跨仓拓扑与波次图

```mermaid
flowchart LR
    subgraph W0["Wave 0 · markdown-kit"]
        MM["markdown-mermaid v0.1.1\n纯核心 + /loader & /loader-elk"]
    end

    subgraph W1["Wave 1 · M20 (L0 1.0.0b8)"]
        AP["agent-protocol\nSubagentStep 4 字段同构"]
        SS["safe-sql\nfind_quoted_placeholders"]
        AL["agent-llm\n锁步 1.0.0b8"]
    end

    subgraph W2["Wave 2 · M21 (L1 1.0.0b8)"]
        AC["agent-core\n_SubagentEventProjector 透传"]
        AW["agent-web-core\nSubagentStepView & audit-steps"]
        AR["agent-runtime\n懒解析 Broker / metadata / 403 取消"]
    end

    subgraph W3["Wave 3 · M22 (L2 1.0.0b8)"]
        PL["agent-plugins\nchunker 原位改写 + exporter 钩子\npolicies P2-2 + pdf 去反射"]
    end

    subgraph W4["Wave 4 · M23 (Demo & 终局收口)"]
        DM["agent-web-demo & agent-kit\nVite 零 peer 验证 + 双路终审"]
    end

    AP --> AC
    AP --> AW
    AP --> AR
    AL --> AC
    AC --> AR
    SS --> PL
    AC --> PL
    AR --> PL
    MM --> DM
    AW --> DM
    AR --> DM
    PL --> DM
```
