# 版本兼容矩阵

最后更新：2026-12-15

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.8`（`M20`–`M23`，前置关联 `markdown-kit/@tidaltolabs/markdown-mermaid@0.1.1` `9ad9504fa2b5126f02994c5172be99fafd323213`）全 8 仓已严格遵循 `D22` 锁步统一版本号纪律与 `markdown-mermaid v0.1.1 -> L0 -> L1 -> L2 -> Demo` 拓扑顺序同步对齐下游依赖下界、刷新锁文件、完成 GitHub Actions OIDC 公开发布，并通过公网 9 包 PEP 420 共存冒烟、全部 12 份产物 PyPI PEP 740 Provenance（HTTP 200）与 npm `beta` dist-tag 全量验收！**（各子仓在 `v1.0.0-beta.8` 发版标签之后已追加纯 `.md` 详尽开发文档提交，代码与发布包内容零变更。）

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b8` / `1.0.0-beta.8`） | `54bc023c24e69e31256ee90f40a405ac6d4e9c43` | `v1.0.0-beta.8` | Py+TS `SubagentStepPayload` & `SnapshotSubagentStepRecord` 补齐 `stepIndex`/`phase`/`category`/`resultSummary` 与双端累加/禁 snake_case（Py 22 passed / TS 17 passed / 契约 54/54） |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b8`） | `1db2ed66b6781b5881d683386972c63a342d7f99` | `v1.0.0-beta.8` | 遵循全 8 仓严格锁步统一版本号纪律（`D22`）同步升版并刷新 `CHANGELOG.md`（49 passed, 88.99%） |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b8`） | `c8d1da2a882c785c83561f60d04676bde4dd198b` | `v1.0.0-beta.8` | 公开无下划线 `find_quoted_placeholders()`（严守 `D13` 不导出 `_NO_EXAMPLE`；24 passed, 92.42%） |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b8`） | `f18517b34c3aa624e3546a5103746f480a801d1e` | `v1.0.0-beta.8` | 锁定 `agent-protocol/agent-llm>=1.0.0b8`；`_SubagentEventProjector` 保留 `stepIndex=0` 边界与 `phase`/`category`/`resultSummary` 实时透传（59 passed, 91.48%） |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b8`） | `3b01c2ccf8ba0f0a8864d2e95b59f4d14e800320` | `v1.0.0-beta.8` | 锁定 `agent-protocol/agent-core>=1.0.0b8`；`RedisStreamBroker` 懒解析与不锁死自动恢复、`RunMeta.metadata`、`ttl_provider`、`RunAccessError(403)` 属主取消（41 passed, 85.88%） |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.8`） | `383d4a0bcb7d18346407b70c97f1cac510942773` | `v1.0.0-beta.8` | 锁定 `@tidaltolabs/agent-protocol@1.0.0-beta.8`；`SubagentStepView` 4 字段归约与水合/脱水全链路同构、`AuditStepInput.pack` 兜底（6 files / 35 passed, 90.19% stmts） |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b8`） | `0311311ad04b859ae72561cb4d5b49ac9cd08efe` | `v1.0.0-beta.8` | 锁定全部 L0/L1 `>=1.0.0b8`；原位 `GROUP BY` 分块引擎与 3 缺陷修复、`StreamingDualSheetWorkbookWriter`/`ExcelExportExecutor` 全扩展、`policies.py` `P2-2` 与 `pdf/client.py` 去反射（81 passed, 90.16%） |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐线上 `beta.8` | `6dd9a95d9424d8246f9edfdff1e6f0e7362de486` | `private` | 锁定公网 `@tidaltolabs/agent-{protocol,client,state}@^1.0.0-beta.8` 与 `@tidaltolabs/markdown-mermaid@^0.1.1`；Mock 演示与断言 `subagent_step` 4 字段，通过 `vue-tsc` + 12/12 `vitest` + `vite build` |

## 二、公开 PyPI 包清单（共 6 个 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b8` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.1.1` | ✅ 已通过 PyPI OIDC 发布上线（`588e349d`, tag `v0.1.1`, PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个 + 协同 `markdown-mermaid`）

| 所属仓库 | npm 包名 | 当前 `beta`/目标版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.8` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.8` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.8` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `markdown-kit/markdown-mermaid` | `@tidaltolabs/markdown-mermaid` | `0.1.1` | `0.1.1` | ✅ 已通过 npm OIDC 发布上线（`9ad9504`, tag `v0.1.1`） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明（`v1.0.0-beta.8`）

- **Python 侧（`1.0.0b8` + `morphdoc 0.1.1` 公网全通）**：干净隔离环境下执行 `uv run --isolated --no-project --no-cache --refresh --default-index https://pypi.org/simple --with tidaltolabs-morphdoc==0.1.1 --with "tidaltolabs-safe-sql[ast]==1.0.0b8" --with tidaltolabs-agent-protocol==1.0.0b8 --with tidaltolabs-agent-llm==1.0.0b8 --with tidaltolabs-agent-core==1.0.0b8 --with tidaltolabs-agent-runtime==1.0.0b8 --with "tidaltolabs-agent-plugins[all]==1.0.0b8" --with tidaltolabs-markdown-echarts --with tidaltolabs-markdown-mermaid python -c "..."` 实测通过，验证 `tidaltolabs.__file__ is None` 且 9 个子包无遮蔽共存（输出 `PUBLIC_SMOKE_OK 9 0.1.1 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8`）；全部 6 个 `1.0.0b8` PyPI 包共 12 份 `.whl`/`.tar.gz` 产物的 PyPI Integrity API PEP 740 Provenance 均返回 **HTTP 200**。
- **Node 侧（`1.0.0-beta.8` + `markdown-mermaid@0.1.1` 公网全通）**：`@tidaltolabs/agent-protocol@1.0.0-beta.8`、`@tidaltolabs/agent-client@1.0.0-beta.8` 与 `@tidaltolabs/agent-state@1.0.0-beta.8` 均已进入 npm `beta` dist-tag（`latest` 安全保留 `0.5.1`/`0.5.0`），`@tidaltolabs/markdown-mermaid@0.1.1` 进入 `latest`；`agent-web-demo` 的 `pnpm-lock.yaml` 已直接锁定公网版本并保留原受控 `pnpm-workspace.yaml`，实测通过 `pnpm install --frozen-lockfile && pnpm run check`（`vue-tsc` + 12/12 `vitest` + `vite build`）。
- **跨语言契约核验**：总仓 `node scripts/contract-check.mjs --build` 校验 **54/54** 用例及 Python/TS 常量与错误码双端全一致。

---

## 五、`v1.0.0-beta.8` & `v1.0.0-beta.7` 验收记录

- **`v1.0.0-beta.8`（`M20`–`M23`）**：Wave 0 (`markdown-mermaid@0.1.1`, `699b2bd1`)、Wave 1 (`8f9be0cb`)、Wave 2 (`64cb20cf` 复审)、Wave 3 (`3cfde1e1` 复审) 及 Wave 4 双路零基交叉审查（Track A `d5883970` PASS + Track B `15738aa9` 复审 PASS）均零遗留通关，并已完成拓扑公开发版、公网 9 包共存与 PEP 740 Provenance（HTTP 200）验收。
- **`v1.0.0-beta.7`（`M16`–`M19`）**：已完成公网 `PyPI / npm OIDC` 拓扑发布、PEP 740 Provenance（HTTP 200）及 9 包公网隔离共存验收。

---

## 六、`b5 / b6 -> b7` 业务方升级迁移对照清单（6 项）

| 迁移项 | 影响范围 | `b5 / b6` 旧行为 | `b7` 新契约与默认值 | 业务宿主接入动作 |
| --- | --- | --- | --- | --- |
| 1. Excel 大表默认临时文件落盘（`D17`） | `ExcelExportExecutor` / `ExcelExportCapability` | 默认 `spool_to_disk=False`（内存 `BytesIO` 返回 `content: bytes`） | 默认 **`spool_to_disk=True`**（流式写盘返回 `file_path` 交由 `AsyncJobManager` 搬运并原子删除） | 挂载共享持久化目录 `temp_dir`（若需旧内存直返需显式传 `spool_to_disk=False`） |
| 2. Redis HITL 故障策略收紧（`D16`） | `RedisHitlDraftStore` | 旧习惯依赖故障静默降级（`fail_open=True`） | 默认 **`fail_open=False`**（Redis 不可用直接抛出显式错误；Lua 删除后缺失草案返回 `None`） | 检查生产 Redis 可用性监控，仅明确允许降级的非关键环境显式配置 `fail_open=True` |
| 3. PDF 主题解析优先级修复（`D15`） | `PdfRenderRequest` / `DeepReportExecutor` / `PdfRenderClient` | `PdfRenderRequest.theme` 与 `DeepReportExecutor.default_theme` 硬编码 `"formal-report"` 覆盖客户端配置 | 新增 **`theme: str \| None = None`**；统一执行 `locked_theme > request.theme > default_theme > "formal-report"` | 清理下游强制覆写主题的绕行代码，改用 `PdfRenderClient(default_theme=..., locked_theme=...)` 配置 |
| 4. 分块防污染开关与安全复核（`D18` & `Safety`） | `DefaultExportSqlCapturePolicy` / `safety` | 探针宽列错晋升与空探针回退混合在宽松策略中 | 3 项纯防污染开关默认 `True`（`reject_packed_single_column`、`protect_range_against_narrow_probe`、`protect_multicolumn_against_scalar`）；2 项行为兼容项默认 `False`（`promote_multicolumn_sample_to_detail`、`allow_initial_probe_fallback`）；安全拦截钩子为 **`TwoStageSafetyGuardHook`**（`fail_closed`） | 如旧模板依赖宽列晋升或无探针回退，显式传 `True` 开启兼容；安全 Hook 统一引用 `TwoStageSafetyGuardHook` |
| 5. 前端 `HitlPromptCard` 与在线阅读器对接 | `@tidaltolabs/agent-state` / `HitlPromptCard` | 仅依赖 `roundNum`；`number` 默认填 `0`；`revisionsExhausted` 下若留自定义文本会死锁 | `getHitlRevisionMeta` 同时兼容 `round` 与 `roundNum`；缺失 `number` 置 `null`；`revisionsExhausted` 禁转 `revise`；`morphdoc-py 0.1.1` 自动剥离 `/renderer/assets/` 环回 URL | 升级 `@tidaltolabs/agent-state` 与 `tidaltolabs-morphdoc>=0.1.1`，在报表任务成功态挂载 `ReportReaderDrawer`（或宿主等价预览器） |
| 6. `b6` 既定强类型 & `camelCase` 约束延续 | `RichCoverageProfiler` / `AgentContext` | 部分字典混用 `snake_case` 与 `ctx.metadata` 魔法键 | `RichCoverageProfiler` 等遥测/摘要全面收敛为 `camelCase`；`AgentContext` 使用强类型字段（如 `ctx.latest_user_text`、`ctx.emitted_task_uids`） | 确保宿主消费侧与测试夹具同步使用 `camelCase` 键名与强类型 `AgentContext` 属性 |

---

## 七、`b7 -> b8` 增量接缝增强清单（5 项）

| 迁移项 | 影响范围 | `b7` 痛点 | `b8` 新契约与能力 | 宿主接入与瘦身动作 |
| --- | --- | --- | --- | --- |
| 1. `RedisStreamBroker` 懒解析、载荷与属主取消（`C49` / `D20`） | `agent-runtime` | `__init__` 急切求值 `redis_provider()` 易锁死单机内存模式；`RunMeta` 无 `metadata`、`cancel_run` 无属主校验、无 `ttl_provider` | `redis_provider`/`sub_redis_provider` 按需解析并自动恢复；`RunMeta.metadata` 持久化入 Redis Hash；新增 `ttl_provider` 与 `cancel_run(run_id, *, user_id=...)` 抛出 `RunAccessError(403)` | 删除宿主 `ai_run_stream` 对 `RedisStreamBroker` 的自研子类绕行，直接复用标准 `RedisStreamBroker` |
| 2. Depth=0/1 子代理步骤 4 字段同构（`C50`） | `agent-protocol` / `agent-core` / `agent-web-core` | `SubagentStepPayload` / `SubagentStepView` 缺失 `stepIndex`/`phase`/`category`/`resultSummary` | 全链路新增四字段并兼容 `stepIndex=0` 与 `AuditStepInput.pack` 兜底 | 前端删除多余 `substepExtras` 状态拼装 Map，直接消费 `SubagentStepView` 原生字段 |
| 3. Excel 原位分块与截断保真（`C51`） | `agent-plugins[excel]` | 派生表 `_t_probe` 破坏中文 `AS` 别名与 `JOIN` `u.dt`，缺真实分布、+1 截断、空首块表头与取消检查 | 改用顶层 `PlainSelect` 原位改写 + 原表 `GROUP BY` 合并、`DateRangeChunkStrategy(None)`、3 列哨兵防撞与 `IN (...)`、`ChainedChunkStrategy`、`ChunkExecutionStats` | 用 `DateRangeChunkStrategy`/`KeyPrefixBucketChunkStrategy`/`ChainedChunkStrategy` 替换宿主手写分块器 |
| 4. Excel 多 Sheet 自动分片摘要、全钩子与 P2-2（`C52`） | `agent-plugins[excel]` | `close()` 未自动渲染分片明细表；`_write_profile_sheet` 漏写 `caliberNote`；`ExcelExportExecutor` 写死 `"profile"` 风格 | `auto_render_sheet_partitions=True` + Callable 延迟构造；`ExcelExportExecutor` 开放全套扩展钩子与上游 `ChunkExecutionStats` 截断透传；`packedSingleColumn` 阻断 `P2-2` | 移除子类重写 `close()` 穿透 `_sheet_partitions` 的旧代码，改用配置化 `ExcelExportExecutor` |
| 5. Mermaid 打包子路径、`find_quoted_placeholders` 与 PDF 去反射（`C53` / `D21`） | `markdown-mermaid` / `safe-sql` / `agent-plugins[pdf]` | 变量动态 `import()` 破坏 Vite 打包；`safe-sql` 导入私有符号；`PdfRenderClient` 用 `inspect.signature` 与私有 `_to_render_request` | `markdown-mermaid@0.1.1` 提供 `/loader` & `/loader-elk` 与 `"sideEffects": false`；`safe-sql` 公开 `find_quoted_placeholders()`；`PdfRenderClient` 公开 `build_render_payload()` | 删除前端自研 Mermaid 加载器补丁，切换 `/loader-elk`；宿主 PDF 代理改调 `build_render_payload()` |
