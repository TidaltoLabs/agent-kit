# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.6`（RC 预冻结清扫里程碑 `M12`–`M15` + 两轮零基 RC 深度审查 9 P0 + 33 P1 + 27 P2 全量修补）全部 8 个子仓库已严格遵循 `L0 -> L1 -> L2 -> Demo` 拓扑顺序同步提升下游依赖下界、推送 `v1.0.0-beta.6` Tag 完成 GitHub Actions OIDC 公开发布，并通过 PyPI 6 包隔离共存冒烟、PEP 740 Provenance 与 npm `beta` dist-tag 全量验收。**

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b6` / `1.0.0-beta.6`） | `338d4075da86ef1f39a66be878488671dc96242e` | `v1.0.0-beta.6` | 去 0.x 兼容与 `snake_case` wire shim；修补自由字典空串/null 误剥、嵌套 `snake_case`、严格整数/ISO-8601 与 `seq` 冻结；双端 50/50 黄金夹具+常量/往返全通 |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b6`） | `64a7bbe797780919b33a7bd2a7626b57f304fb46` | `v1.0.0-beta.6` | 暴露 `resolve_context_window` 去魔数与僵尸类；修补 `openai_completions`/`google_genai` 流内错包检查、4 层能力覆写、thinking/tool_choice 冲突、多协议探活与配置校验 |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b6`） | `2c0a9c1324ec12c428179c51fb6b950618df744f` | `v1.0.0-beta.6` | `check_query_static()` 默认 `default_catalog=None`；修补 `LATERAL` / 非白名单 `From`/`Join` 逃逸、`render_literal` 非有限值与 Unix socket 脱敏 |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b6`） | `97da895c81f53e9e15965134059bf20f811499c3` | `v1.0.0-beta.6` | 强类型 `AgentContext` 去 17 魔法键、`StateReconciler` 二趟收敛、`DispatchPayloadStore`；修补 80K KV 前缀守卫与瞬态尾注按步清理、`ExitForceContinue` 越界与 `max_len` 裁剪；依赖锁定 `>=1.0.0b6` |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b6`） | `cb1bc8ef27e7a2fa108f82fa70802c90efcea072` | `v1.0.0-beta.6` | 压平 Schema `v1`、`X-Error-Code`、异步敏感载荷隔离；修补 Redis Stream 原子 Lua 发布、`terminal_handled` 防双终态、并发选定模式权限、SQLite 锁重试与异步取消清理；依赖锁定 `>=1.0.0b6` |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.6`） | `513b82febcc20d22850702f3a96a71f67fb816af` | `v1.0.0-beta.6` | 复用协议 `HitlResolution`/`HitlAction` 与结构化错误提取；修补新 `runId` 状态重置、取消态同步、表单多选/取消载荷、`TaskBoardController` 防旧响应覆写与重连耗尽显式报错；锁定协议 `1.0.0-beta.6` |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b6`） | `b2bbce249a9d0ae365ccf8fc040254339e8104f1` | `v1.0.0-beta.6` | 全 8 插件强类型适配；修补安全复核总超时与 HITL 检测、HitlDraft 深拷贝、调度校验、PDF 上下文管理/取消、报告/Excel 参数与工作表名、`camelCase` 摘要、Eval 归并与 Gateway Cluster hash tag；4 个上游依赖全升至 `>=1.0.0b6` |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐发布基线（`1.0.0-beta.6`） | `bf8070b77b45c59f7240217f6294c1601c15c433` | `v1.0.0-beta.6 (private)` | 不发包的参考样板：锁定公网 `^1.0.0-beta.6`，补全 7 剧本标准 12 态、`multiSelect` 取消出口、404 结构化错误、非流式 `cleanContent` 与会话隔离 |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.6` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.6` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.6` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧（已发布 `1.0.0b6`）**：全部 6 个公网 PyPI 包（统一 `1.0.0b6`，含 `tidaltolabs-agent-plugins[all]==1.0.0b6`）已在干净隔离环境中通过 `uv run --isolated --no-project --no-cache --refresh` 拉取并验证同进程 PEP 420 共存与 PyPI Simple + Integrity API PEP 740 Provenance 100% 校验（全部 HTTP 200）；各发版子仓 `pyproject.toml` 与 `uv.lock` 当前保持公网 `>=1.0.0b6` 下界（待 `beta.7` 统一发版时按拓扑顺序逐层提升）。
- **Node 侧（已发布 `1.0.0-beta.6`）**：`@tidaltolabs/agent-protocol@1.0.0-beta.6` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.6` 已发布至 npm `beta` dist-tag（`latest` 安全保留 `0.5.x` 稳定线）。

---

## 五、`v1.0.0-beta.7`（`M16`–`M19` + `morphdoc-py 0.1.1`）本地验收基线（待统一拓扑发布）

> 说明：以下为已完成源码开发、本地打包验收（产物位于本地隔离构建目录，**尚未推送 Git Tag、未向 PyPI / npm 发包**）的 `v1.0.0-beta.7` 基线指针；下游 `pyproject.toml` / `package.json` 刻意保持已发布下界（`>=1.0.0b6` / `>=0.1.0` / `^1.0.0-beta.6`）与无 `file:` 路径，待进入正式拓扑发布窗口时再按 `morphdoc-py 0.1.1 -> L0 (safe-sql) -> L1 -> L2 -> Demo` 逐层提升并打 tag。

| 仓库 | 层级 | 状态 | 本地基线提交（40 位 SHA） | 目标版本 | 核心演进内容（`M16`–`M19`） |
| --- | --- | --- | --- | --- | --- |
| `markdown-kit/morphdoc-py` | 协同前置 | ✅ 本地已构建验证（未推 Tag） | `588e349d83c47abfab8102b5d72779b82075d8c5` | `0.1.1` | `strip_loopback_assets` 与 `MorphdocClient(..., strip_loopback_assets=True)`（15 passed, 91.27%） |
| `agent-protocol` | L0 | ➖ 与 `b6` 保持一致 | `338d4075da86ef1f39a66be878488671dc96242e` | `1.0.0b6` / `1.0.0-beta.6` | 无新增结构或线缆破坏变更 |
| `agent-llm` | L0 | ➖ 与 `b6` 保持一致 | `64a7bbe797780919b33a7bd2a7626b57f304fb46` | `1.0.0b6` | 无新增变更 |
| `safe-sql` | L0 | ✅ 本地已提交验证（未推 Tag） | `c776fa200739d86d6177baa0c3d52a8e966602c5` | `1.0.0b7` | 多方言 `extract_select_physical_columns` / `inject_hidden_select_columns`、JOIN/ORDER BY 扫描与纯物理列校验（23 passed, 92.19%） |
| `agent-core` | L1 | ✅ 本地已提交验证（未推 Tag） | `2d4a93b673790fa0375a55147b0b79098daaa779` | `1.0.0b7` | 文件句柄型 `ArtifactResult(file_path)`、`emitted_task_uids` 去重与 `FinalizePhaseHandler` 受控 `terminal_phase_override`（58 passed, 91.45%） |
| `agent-runtime` | L1 | ✅ 本地已提交验证（未推 Tag） | `b28b292be21daf64596ec8eaed8e6983ceaad011` | `1.0.0b7` | `LocalFsArtifactStore.save_file`（`shield` 线程收敛与失败原子回滚）及 `AsyncJobManager` 孤儿清理（40 passed, 85.83%） |
| `agent-web-core` | L1 | ✅ 本地已提交验证（未推 Tag） | `ff306034ea182ec31c53cb03451c27e9ef896292` | `1.0.0-beta.7` | 新增 `hitl-form`（含 Py-TS `round`/`roundNum` 兼容、C17/C18 防死锁剥离）与 `audit-steps` 并发归组（34 passed, 90.19% stmts） |
| `agent-plugins` | L2 | ✅ 本地已提交验证（未推 Tag） | `16e0055437697d53e7e40a6c9acb81f3a15650be` | `1.0.0b7` | `RedisHitlDraftStore` 5-`ARGV` Lua、`excel/chunker.py` + `spool_to_disk`、`report/postprocess.py`、D15 主题优先级与多轮异步评测（76 passed, 90.34%） |
| `agent-web-demo` | Demo | ✅ 本地已提交验证（不发包） | `5dc6f57c402583ec40bea8e4e4f82cd09f45eca4` | `1.0.0-beta.7` | `HitlPromptCard.vue` 折叠态/防死锁升级、`ReportReaderDrawer.vue` 在线阅读与 4 模拟端点（`vue-tsc` + 12/12 `vitest` + `vite build`） |

### 独立 PEP 420 全生态隔离共存验收记录
- 干净 CPython 3.12 环境同时装入本地 `morphdoc==0.1.1`、`safe-sql[ast]==1.0.0b7`、`agent-core==1.0.0b7`、`agent-runtime==1.0.0b7`、`agent-plugins[excel,report,pdf,eval,safety]==1.0.0b7` 与 PyPI `agent-protocol==1.0.0b6`、`agent-llm==1.0.0b6`：验证 `tidaltolabs.__file__ is None` 零阴影（9 子包完整共存），并实测打通 `safe-sql` 隐藏列投影 -> `ExcelExportExecutor(spool_to_disk=True)` -> `AsyncJobManager`/`LocalFsArtifactStore.save_file` -> `XlsxArtifactValidator` -> `post_process_report_markdown` -> `PdfRenderClient(strip_loopback_assets=True)` -> `PreviewHtmlValidator`（输出 `E2E_COEXISTENCE_OK 9`）。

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
