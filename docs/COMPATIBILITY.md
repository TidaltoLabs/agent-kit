# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.7`（`M16`–`M19`，关联 `markdown-kit/morphdoc-py v0.1.1`）全部变更仓库已严格遵循 `morphdoc-py -> L0 -> L1 -> L2 -> Demo` 拓扑顺序同步提升下游依赖下界、推送 Tag 完成 GitHub Actions OIDC 公开发布，并通过公网 9 包隔离共存、PEP 740 Provenance（全部 HTTP 200）与 npm `beta` dist-tag 全量验收；`agent-protocol` 与 `agent-llm` 维持 `1.0.0b6` / `1.0.0-beta.6` 稳定基线不变。**

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b6` / `1.0.0-beta.6`） | `338d4075da86ef1f39a66be878488671dc96242e` | `v1.0.0-beta.6` | 协议 19 类事件帧与 12 态强约束双端基线（本轮维持不变） |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b6`） | `64a7bbe797780919b33a7bd2a7626b57f304fb46` | `v1.0.0-beta.6` | 模型路由与语义判断协议隔离基线（本轮维持不变） |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b7`） | `5eb9a2aad73e99610d7b7b5bed24501b1de21c42` | `v1.0.0-beta.7` | 新增多方言 `extract_select_physical_columns` / `inject_hidden_select_columns`、JOIN/ORDER BY 扫描与纯物理列校验（23 passed, 92.19%） |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b7`） | `b3f2cda18cb05111d7a3df054f5dbc8f5122c3e5` | `v1.0.0-beta.7` | 文件句柄型 `ArtifactResult(file_path)`、`emitted_task_uids` 去重与 `FinalizePhaseHandler` 受控 `terminal_phase_override`（58 passed, 91.45%） |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b7`） | `bb76203a7e17aadd28f314df6be4f5a3aac74662` | `v1.0.0-beta.7` | 依赖升齐 `agent-core>=1.0.0b7`；`LocalFsArtifactStore.save_file`（`shield` 原子落盘回滚）与 `AsyncJobManager` 孤儿清理（40 passed, 85.83%） |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.7`） | `b392c6f81b8a7a710e34b32a98c23fdbf8574ae3` | `v1.0.0-beta.7` | 新增 `hitl-form`（含 Py-TS `round`/`roundNum` 兼容、C17/C18 防死锁剥离）与 `audit-steps` 并发归组（6 files / 34 passed, 90.19% stmts） |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b7`） | `f036a60a8b7a45d35697ee9a0450c5643f8f0cb7` | `v1.0.0-beta.7` | 依赖升齐 `agent-core/agent-runtime>=1.0.0b7` 与 `morphdoc>=0.1.1`；`RedisHitlDraftStore` 5-`ARGV` Lua（`D16`）、`excel/chunker.py` + `spool_to_disk=True`（`D17`）、`D18`、`report/postprocess.py`、`D15` 主题优先级与多轮异步评测（76 passed, 90.34%） |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐线上 `beta.7` | `46139702cbb13ba949c4d7975fbcc97620afe4b0` | `private` | 锁定公网 `@tidaltolabs/agent-{client,state}@^1.0.0-beta.7`；`HitlPromptCard.vue` 折叠态/防死锁、`ReportReaderDrawer.vue` 在线阅读器与 4 模拟端点（`vue-tsc` + 12/12 `vitest` + `vite build`） |

## 二、公开 PyPI 包清单（共 6 个 + 协同 `morphdoc` 1 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b7` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b7` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b7` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b7` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.1.1` | ✅ 已通过 PyPI OIDC 发布上线（`588e349d`, tag `v0.1.1`, PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.6` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.7` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.7` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧（`1.0.0b7` + `morphdoc 0.1.1` 公网全通）**：干净隔离环境下执行 `uv run --isolated --no-project --no-cache --refresh --default-index https://pypi.org/simple --with tidaltolabs-morphdoc==0.1.1 --with "tidaltolabs-safe-sql[ast]==1.0.0b7" --with tidaltolabs-agent-protocol==1.0.0b6 --with tidaltolabs-agent-llm==1.0.0b6 --with tidaltolabs-agent-core==1.0.0b7 --with tidaltolabs-agent-runtime==1.0.0b7 --with "tidaltolabs-agent-plugins[all]==1.0.0b7"` 实测通过，验证 `tidaltolabs.__file__ is None` 且 9 个子包无遮蔽共存（输出 `PUBLIC_SMOKE_OK 9 0.1.1 1.0.0b7 1.0.0b6 1.0.0b6 1.0.0b7 1.0.0b7 1.0.0b7`）；新发布 5 个 PyPI 包全部 wheel 与 sdist 的 PyPI Integrity API PEP 740 Provenance 均返回 **HTTP 200**。
- **Node 侧（`1.0.0-beta.7` 公网全通）**：`@tidaltolabs/agent-client@1.0.0-beta.7` 与 `@tidaltolabs/agent-state@1.0.0-beta.7` 均已进入 npm `beta` dist-tag（`latest` 安全维持 `0.5.0`），`agent-web-demo` 的 `pnpm-lock.yaml` 已直接锁定公网 `1.0.0-beta.7` 并通过 `vue-tsc` + 12/12 `vitest` + `vite build`。

---

## 五、`v1.0.0-beta.7` 隔离功能链路与终局审查验收记录

- **全生态跨仓 E2E 冒烟**：打通 `safe-sql` 隐藏列投影 -> `ExcelExportExecutor(spool_to_disk=True)` -> `AsyncJobManager` / `LocalFsArtifactStore.save_file` -> `XlsxArtifactValidator` -> `post_process_report_markdown` -> `PdfRenderClient(strip_loopback_assets=True)` -> `PreviewHtmlValidator`（`E2E_COEXISTENCE_OK 9`）。
- **终局双路并发只读零基审查**：Python 全栈（`457420d2`）PASS（0 P0 / 0 P1），Web 双仓 + 总仓文档（`0255b174`）复审 PASS（0 P0 / 0 P1 / 0 P2）。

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
