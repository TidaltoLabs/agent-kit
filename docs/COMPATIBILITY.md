# 版本兼容矩阵

最后更新：2026-12-30

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单及跨仓依赖对齐状态：
- **当前公网正式稳定基线**：**`v1.5.1` GA**（**9 子仓 / 13 公开包：10 PyPI + 3 npm**，npm `dist-tags.latest=1.5.1`，历史 `rc=1.3.0-rc.2`；协同 `markdown-kit@0.9.2`；详见下方「零」节）。
- **上一公网正式稳定基线（历史留档）**：**`v1.5.0` GA** / **`v1.4.1` GA** / **`v1.4.0` GA** / **`v1.3.2` GA**（9 子仓 / 13 公开包：10 PyPI + 3 npm）。
- **更早正式稳定基线（历史留档）**：**`v1.3.1` GA** / **`v1.3.0` GA**（9 子仓 / 13 公开包） / **`v1.2.0` GA**（8 子仓 / 12 公开包）。
- **上一公网预发布基线（历史留档）**：**`v1.3.0-rc.2`**（9 子仓 / 13 公开包：PyPI `1.3.0rc2` + npm `rc: 1.3.0-rc.2`）。

跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.4.0 -> v1.4.1`、`v1.3.2 -> v1.4.0`、`v1.3.1 -> v1.3.2`、`v1.3.0 -> v1.3.1`、`v1.2 -> v1.3` / `v1.1 -> v1.2` 演进与 `v1.0 -> v1.1` 历史迁移对照见 [迁移指南](MIGRATION.md)。

## 零、`v1.5.1` GA 锁步正式版子仓库矩阵（✅ 已公网正式发布）

> [!NOTE]
> 基于 **`v1.5.0` 宿主接入实测微瑕修复**与既定 **B 刀 P2 窄端口收口**（零破坏、零新依赖、零 DDL），已在 3 个改动子仓落地并经 [R15 双轨两轮独立只读红队盲审](reviews/R15-v1-5-1-redteam-audit.md) 取得 **`R15-WEB PASS (P0=0, P1=0, P2=0)` / `R15-PY PASS (P0=0, P1=0, P2=2)`**，通过 `scripts/e2e/test_v151_e2e.py`（4/4）、`test_v150_e2e.py`（5/5）、`test_v141_e2e.py`（5/5）、`test_v140_e2e.py`（scenario 1–3）与 `CONTRACT_OK` 后，全部 9 个子仓已锁步升版至 **`1.5.1`**、跨仓依赖统一对齐 `>=1.5.1,<2.0` / `^1.5.1` 并完成 `L0 -> L1 -> L2 -> Demo` 拓扑公网正式发布（8 个发包仓均推送正式 Tag `v1.5.1`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.5.1`（`rc` 保持 `1.3.0-rc.2`）。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.5.1` / `1.5.1` | `c6604c9` / `v1.5.1` | 是 | 锁步对齐 `1.5.1`（无功能代码改动）；Release Actions `52739662190` `success`（PyPI + npm `latest`） |
| `agent-llm` | L0 | Python | `1.5.1` | `efc7406` / `v1.5.1` | 是 | 锁步对齐 `1.5.1`（无功能代码改动）；Release Actions `52739651651` `success` |
| `safe-sql` | L0 | Python | `1.5.1` | `a5d372b` / `v1.5.1` | 是 | `DialectSpec`/`DialectRegistry`（17 内置方言与只读全局保护）、收敛 4 处方言表、`SqlAstGuardHook` 单趟 AST 拷贝隔离与异常 Fail-Closed、3 新稳定错误码、`strict_dialect` 及 `explain_prefix` 严格 ASCII 白名单（零顶层 `sqlglot`）；Release Actions `52739668861` `success` |
| `agent-core` | L1 | Python | `1.5.1` | `1d3a6f0` / `v1.5.1` | 是 | 锁步对齐 `1.5.1` 与 L0 依赖 `>=1.5.1,<2.0`（保持 `__all__ == 80`）；Release Actions `52740156777` `success` |
| `agent-web-core` | L1 | Node / TS | `1.5.1`（2 包） | `8bf2b2d` / `v1.5.1` | 是 | `body.cancel` 安全守卫与幂等一次性取消、`readSseStream` 防双次 cancel 与同步抛错隔离、401 裸 port 异常隔离、`getHeaders` 放宽 `string \| undefined`；Release Actions `52740188199` `success` |
| `agent-runtime` | L1 | Python | `1.5.1`（3 包） | `6829335` / `v1.5.1` | 是 | 锁步对齐 `1.5.1` 与跨包依赖 `>=1.5.1,<2.0`；Release Actions `52741143024` `success` |
| `agent-plugins` | L2 | Python | `1.5.1`（2 包） | `5f71eb2` / `v1.5.1` | 是 | `pdf`/`safety`/`excel`/`agent-eval` 四组窄端口与参考桩、外部复核器支持 `ctx=None`、`StreamingDualSheetWorkbookWriter.write_row`/`finalize`、`writer_factory` 及 R15 修复（`abort()` 安全隔离、无 `tell`/`seek` 流兼容、文件名 Bidi 过滤与回退、消除私有属性穿透）；Release Actions `52742150522` `success` |
| `agent-evolve` | L2 | Python | `1.5.1`（第 10 PyPI 包） | `8dc5848` / `v1.5.1` | 是 | 锁步对齐 `1.5.1` 与依赖下界 `>=1.5.1,<2.0`（零 `uv.lock`）；Release Actions `52742845008` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.5.1`（`private`） | `a4bc686` / 无 Tag | 是 | 锁步对齐 `@tidaltolabs/agent-*@^1.5.1`；CI `52741228047` `success`（仅推 `main`） |

## 零-1、`v1.5.0` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于 **`v1.4.1` 实机验收回传的 G1–G4** 与既定 **`v1.5.0` B 刀 P0/P1 全生态积木纯化**（零破坏、零新依赖、零 DDL；B 刀 P2 顺延至 `v1.5.1`），已在 5 个改动子仓落地并经 [R14 双轨两轮独立只读红队盲审](reviews/R14-v1-5-0-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0, P2 = 0)`**，通过 `scripts/e2e/test_v150_e2e.py`（5/5）、`test_v141_e2e.py`（5/5）、`test_v140_e2e.py`（scenario 1–3）、`test_v132_e2e.py` 与 `test_v131_e2e.py` 后，全部 9 个子仓已锁步升版至 **`1.5.0`**、跨仓依赖统一对齐 `>=1.5.0,<2.0` / `^1.5.0` 并完成 `L0 -> L1 -> L2 -> Demo` 拓扑公网正式发布（8 个发包仓均推送正式 Tag `v1.5.0`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.5.0`（`rc` 保持 `1.3.0-rc.2`）。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.5.0` / `1.5.0` | `ff3ee7b` / `v1.5.0` | 是 | 锁步对齐 `1.5.0`（无功能代码改动）；Release Actions `52723581506` `success`（PyPI + npm `latest`） |
| `agent-llm` | L0 | Python | `1.5.0` | `0382faf` / `v1.5.0` | 是 | B-P1 `ThinkingEncoderRegistry`（12 内置策略）、`BudgetLedgerStore`/`InMemoryBudgetLedgerStore`（`record_on_exceed` 纳入 Protocol、守卫实例级 `_latched_dimension` 隔离）、`preset_registry`、adapter `ping`、`AsyncHttpClientLike` 及 `' ZAI '` 归一化；Release Actions `52723552754` `success` |
| `safe-sql` | L0 | Python | `1.5.0` | `11dd6cd` / `v1.5.0` | 是 | 锁步对齐 `1.5.0`（`DialectSpec` 顺延至 `v1.5.1`）；Release Actions `52723522721` `success` |
| `agent-core` | L1 | Python | `1.5.0` | `6635a1a` / `v1.5.0` | 是 | 锁步对齐 `1.5.0` 与 L0 依赖 `>=1.5.0,<2.0`（保持 `__all__ == 80`）；Release Actions `52724183909` `success` |
| `agent-web-core` | L1 | Node / TS | `1.5.0`（2 包） | `b645f3b` / `v1.5.0` | 是 | B-P0 `AgentTransportPort`/`FetchAgentTransport`/`createCustomTransport`/`withUnauthorizedSingleFlight`（防双层刷新）、异步 `SeqCheckpointStore`、结构端口与 `frameBatcherOptions`；G1/G2/G4（`mergeEvalReportDiagnostics`、`durationMs` 严格 ISO）；R14 修复静默 SSE abort、异步 resume 竞态、`seqStore` 隔离、`TriggerEvolveRunResponse`、`304` 语义统一、`surfaceFiles` 去重与纯 JS UTF-8 兜底；Release Actions `52724288232` `success` |
| `agent-runtime` | L1 | Python | `1.5.0`（3 包） | `463b52a` / `v1.5.0` | 是 | G1 Epoch Guard（`is_checkpoint_epoch_compatible`、`DefaultCheckpointResolver`、`409 CHECKPOINT_STALE_EPOCH` + `forceOverride`/`reason` 审计日志）；G3 顶层导出 `WORKER_COMPLETION_EVOLVE_STAGES`；B-P1 `JobDispatcherPort`（`InProcessAsync`/`Webhook` 加固 SSRF 与路径穿越防护/`Callable`）、`CompositeAuditStore` 与 `runner/_pairing_rules.py` 上移主包、`CheckpointResolver.is_superadmin`/`lease`；Release Actions `52724903068` `success` |
| `agent-plugins` | L2 | Python | `1.5.0`（2 包） | `de797cf` / `v1.5.0` | 是 | G3 `HasThreeSetSummaries` 与 `ThreeSetGate.evaluate_three_sets` 及锁步依赖对齐；Release Actions `52725578678` `success` |
| `agent-evolve` | L2 | Python | `1.5.0`（第 10 PyPI 包） | `3dab05d` / `v1.5.0` | 是 | G2 `compute_always_on_prompt_chars`、顶层 6 指标与 `build_unified_eval_summary(..., surface_spec=...)`；G4 `StrongLlmSlotConfig.for_role` 继承与 `_timing_budget_ms`；R14 空样本/零步数严格 `None != 0`（零 `uv.lock`）；Release Actions `52726209378` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.5.0`（`private`） | `dbcce86` / 无 Tag | 是 | 锁步对齐 `@tidaltolabs/agent-*@^1.5.0`；CI `52725068106` `success`（仅推 `main`） |

## 零-1、`v1.4.1` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于 `big-data-project` 对 `v1.4.0` 生产实机接入回传的 **6 项向后兼容精细缺口（F1–F6）**与 **2 项 CI 稳定性问题**（零破坏、零新依赖、零 DDL），已在 4 个改动子仓落地并经 [R13 双路独立只读红队盲审](reviews/R13-v1-4-1-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0)`**（累计核销 5 P1 / 11 P2），通过 `scripts/e2e/test_v141_e2e.py`（5/5，含真实 Python → Node `@tidaltolabs/agent-state` 联调）、`test_v140_e2e.py`（场景 1–3）、`test_v132_e2e.py` 与 `test_v131_e2e.py` 后，全部 9 个子仓已锁步升版至 **`1.4.1`**、跨仓依赖统一对齐 `>=1.4.1,<2.0` / `^1.4.1` 并完成 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑公网正式发布（8 个发包仓均推送附注正式 Tag `v1.4.1`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.4.1`。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.4.1` / `1.4.1` | `aae2bd2` / `v1.4.1` | 是 | 锁步对齐 `1.4.1`（无功能代码改动）；Release Actions `52704311712` `success`（PyPI + npm `latest`） |
| `agent-llm` | L0 | Python | `1.4.1` | `e7c17d8` / `v1.4.1` | 是 | 锁步对齐 `1.4.1`（无功能代码改动）；Release Actions `52704296271` `success` |
| `safe-sql` | L0 | Python | `1.4.1` | `7527067` / `v1.4.1` | 是 | 锁步对齐 `1.4.1`（无功能代码改动）；Release Actions `52704302217` `success` |
| `agent-core` | L1 | Python | `1.4.1` | `2efbd7b` / `v1.4.1` | 是 | 锁步对齐 `1.4.1` 与上游依赖 `>=1.4.1,<2.0`（无功能代码改动）；Release Actions `52704823495` `success`（PyPI simple CDN 同步后重跑 `--failed` 通过） |
| `agent-web-core` | L1 | Node / TS | `1.4.1`（2 包） | `8be8a67` / `v1.4.1` | 是 | F1 收紧 `parseEvolveReplayStats` / `flattenThreeSetDiagnostics` / `formatShortSha`、F6 新增纯结构化 `buildEvolveNarrativeFacts` 与 R13 全 3 P1 + 3 P2 修复；Release Actions `52704827669` `success` |
| `agent-runtime` | L1 | Python | `1.4.1`（3 包） | `8457734` / `v1.4.1` | 是 | F5 `WORKER_COMPLETION_EVOLVE_STAGES`、`awaiting_review` 写入并保留 Worker `finished_at` 及 R13 P2-5 乱序守卫；Release Actions `52705464209` `success` |
| `agent-plugins` | L2 | Python | `1.4.1`（2 包） | `5c30438` / `v1.4.1` | 是 | F2 `EvalSetSummary.pass_rate: float \| None`、`reject_ungraded`、`runmark.py` 去重常量与 R13 P2-1 空集/越界校验；Release Actions `52706090868` `success` |
| `agent-evolve` | L2 | Python | `1.4.1`（第 10 PyPI 包） | `b23c601` / `v1.4.1` | 是 | F2 全/部分 `ungraded` 严守 `pass_rate=None`、F3 `normalize_openai_compat_url` 循环解码防穿越与幂等 + 槽位/角色级 `max_tokens`/`temperature`/`top_p`、F4 `EvolveStateDecodeError`（BOM/多信封/`experience_library`）+ `cursor_commit_every_pages`、CI 递归回落与 R13 2 P1 + 4 P2 核销（零 `uv.lock`）；Release Actions `52706775655` `success`（`--cov` 抖动重跑 `--failed` 通过） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.4.1`（`private`） | `27eb53e` / 无 Tag | 是 | 锁步对齐 `^1.4.1`，同步适配 `parseEvolveReplayStats` 全 `null` 返回 `null` 的 `P1-6` 测试；CI `52706166413` `success`（仅推 `main`） |

## 零-前、`v1.4.0` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于 [A13](architecture/A13-v1-4-harness-framework-consolidation.md) 与方案 1 **A 刀全部 6 项硬耦合解耦**（另顺手收口 `P2-R4-1` 与 Demo `htmlSanitizer.ts` 畸形属性名 mXSS 隐患），经 [R12 四轮独立只读红队盲审](reviews/R12-v1-4-0-redteam-audit.md) 取得全票 **`PASS (P0 = 0, P1 = 0)`**（累计核销 3 P0 / 21 P1 / 27+ P2），通过 `scripts/e2e/test_v140_e2e.py`（6/6）、`test_v131_e2e.py`（6/6）与 `test_v132_e2e.py`（4/4）零 Mock 闭环 E2E 后，全部 9 个子仓已合入 `main`、锁步升版至 **`1.4.0`**、跨仓依赖统一对齐 `>=1.4.0,<2.0` / `^1.4.0`，按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑完成公网正式发布（8 个发包仓均推送附注正式 Tag `v1.4.0`；`agent-web-demo` 仅推 `main` 不打 Tag 且 CI 首跑全绿）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.4.0`。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.4.0` / `1.4.0` | `aa2be6b` / `v1.4.0` | 是 | 锁步对齐 `1.4.0`（无功能代码改动）；Release Actions `52675825897` `success`（PyPI + npm `latest`） |
| `agent-llm` | L0 | Python | `1.4.0` | `27df472` / `v1.4.0` | 是 | 锁步对齐 `1.4.0`（无功能代码改动，保留多模型预配置定位）；Release Actions `52675837087` `success` |
| `safe-sql` | L0 | Python | `1.4.0` | `a50fcfd` / `v1.4.0` | 是 | 锁步对齐 `1.4.0`（无功能代码改动）；Release Actions `52675832776` `success` |
| `agent-core` | L1 | Python | `1.4.0` | `7290c93` / `v1.4.0` | 是 | `ReadonlyStubInvocationError` / `build_readonly_stub_registry`、`ToolReplayFixture.clone()` 与 `_raw_args` 深度冻结 `freeze_json_value`；顶层 `__all__ == 80`；Release Actions `52676315013` `success` |
| `agent-web-core` | L1 | Node / TS | `1.4.0`（2 包） | `a9187da` / `v1.4.0` | 是 | 5 大纯函数诊断解析器 + `detectOverfitWarnings`/`formatShortSha`、框架无关 `EvolveAdminRawResponse`、跨环境 `fetch`/`Headers`/`URLSearchParams`/`sessionStorage` 加固与 `R12` 全部修复；Release Actions `52676270437` `success` |
| `agent-runtime` | L1 | Python | `1.4.0`（3 包） | `1748ab2` / `v1.4.0` | 是 | A 刀 #4 `ObjectStorageBackend` 上移主包、A 刀 #1 归档纯内存/流化+严格单成员 gzip、A 刀 #3 领域控制下沉主包消除旧 `handlers.py` 分叉、`EvolveStateStore` + 可选 `GET/PUT/DELETE /internal/evolve/state/{ns}` + SQL 第 4 表、严格 RFC 9110 CAS 与租户归档键隔离；Release Actions `52677609286` `success`（`1748ab2` 含 5 测试文件 `mypy` 修复） |
| `agent-plugins` | L2 | Python | `1.4.0`（2 包） | `3c5e4ff` / `v1.4.0` | 是 | A 刀 #5 `agent-eval` 抽 `RunMarkStore` Protocol + `FileRunMarkStore`/`InMemoryRunMarkStore`（逐段祖先防软链、POSIX `dir_fd`/`O_NOFOLLOW` 原子写、目录读返 `None`）；Release Actions `52678178968` `success` |
| `agent-evolve` | L2 | Python | `1.4.0`（第 10 PyPI 包） | `9956aa2` / `v1.4.0` | 是 | 存储无关两层窄端口、A 刀 #1/#2 解耦、7 大高内聚内收模块、严格 `O(n)` JSON/围栏线段树/防泄密 `\u` 扫描、单成员 gzip 严格校验、`engine.py 729 LOC`、零 `uv.lock`；Release Actions `52679077394` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.4.0`（`private`） | `58c9415` / 无 Tag | 是 | 锁步对齐 `^1.4.0`；`src/types/checkpoint.ts` 741→253 行、示范非 WHATWG `mockCheckpointTransport`、`htmlSanitizer.ts` 原始属性名 ASCII 白名单与 `<style>` 外带 URL 清洗；CI `52677214255` `success`（仅推 `main`） |

> 注：跨仓存量非回归 CI 观察项：① `agent-protocol` / `agent-core` / `agent-runtime` / `agent-plugins` 的 `Test (Python 3.10)` 因既有测试/检查脚本无条件 `import tomllib` 失败（与 `v1.3.2` 同源）；② `agent-evolve` `main` CI `52679069380` 在 `Python 3.10/3.11/3.13` 命中 `test_r12_r2_p1_1` 深层 JSON 递归限值与 3.11 耗时阈值抖动（Python 3.12 与 Release 全绿，留待小版本跟进）。

## 零-0、`v1.3.2` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于生产类 K8s 宿主 `v1.3.1` 实机烟测反馈的 1 项 P0 确定性 Bug 修复 + 3 项 P1 高 ROI 工程增强（另顺手根治 `agent-web-demo` `m49` 归档下载测试的 `fake-timer`/异步 `CompressionStream` 偶发抖动），已在 4 个改动子仓落地并经 [R11 四轮独立只读红队盲审](reviews/R11-v1-3-2-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0, P2 = 1)`**（仅 1 项存量非阻塞 CPython `linecol()` 备注），通过 `scripts/e2e/test_v132_e2e.py` 4 场景零 Mock 闭环 E2E 与 `test_v131_e2e.py` 回归后，全部 9 个子仓已合入 `main`、锁步升版至 **`1.3.2`**、跨仓依赖统一对齐 `>=1.3.2,<2.0` / `^1.3.2`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑完成公网正式发布（8 个发包仓均推送附注正式 Tag `v1.3.2`；`agent-web-demo` 仅推 `main` 不打 Tag 且 CI 首跑全绿）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.3.2`（历史 `rc` 保持 `1.3.0-rc.2`）。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.2` / `1.3.2` | `477d890` / `v1.3.2` | 是 | 锁步对齐 `1.3.2`（无功能代码改动）；Actions `52589682240` `success` |
| `agent-llm` | L0 | Python | `1.3.2` | `f1159b7` / `v1.3.2` | 是 | 锁步对齐 `1.3.2`（无功能代码改动）；Actions `52589707564` `success` |
| `safe-sql` | L0 | Python | `1.3.2` | `6d2d146` / `v1.3.2` | 是 | 锁步对齐 `1.3.2`（无功能代码改动）；Actions `52589730446` `success` |
| `agent-core` | L1 | Python | `1.3.2` | `61cde54` / `v1.3.2` | 是 | `ToolRecordReplayInterceptor.stats_dict()`、`TraceToReplayFixtureBuilder._rollback_cut_for_markers` 防切碎 `[REDACTED]` 等哨兵；保持顶层 `__all__ == 80`；Actions `52590346187` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.2`（2 包） | `0831516` / `v1.3.2` | 是 | 根导出 `EvolveReplayStats`、`EvolveOutcomeSummary`/`CheckpointEvalSummary` 补齐 `replayStats`/`replay_stats`/`candidate`；Actions `52590370082` `success` |
| `agent-runtime` | L1 | Python | `1.3.2`（3 包） | `98174bc` / `v1.3.2` | 是 | 锁步对齐 `1.3.2` 与依赖下界 `>=1.3.2,<2.0`（无功能代码改动）；Actions `52591262288` `success` |
| `agent-plugins` | L2 | Python | `1.3.2`（2 包） | `9d0bcf9` / `v1.3.2` | 是 | 锁步对齐 `1.3.2` 与依赖下界 `>=1.3.2,<2.0`（无功能代码改动）；Actions `52591863081` `success` |
| `agent-evolve` | L2 | Python | `1.3.2`（第 10 PyPI 包） | `579e048` / `v1.3.2` | 是 | P0-1 `<think>` 字面量防截断/线性抗 DoS/防 `RecursionError`/围栏配对、P1-1 `reasoning_content`/`finish_reason`/`service_tier`/JSON 回退、P1-2 `replay_stats` 递归冻结/白名单/`EVIDENCE.md`、P1-3 `NETWORK_PRIVACY_TRACE_KEYS`；`engine.py` 797 LOC、零 `uv.lock`；Actions `52592348004` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.2`（`private`） | `2d3e819` / 无 Tag | 是 | 锁步对齐 `^1.3.2`；根治 `m49` 归档下载测试 `fake-timer` + 异步 `CompressionStream` 抖动（真实 `setTimeout` 轮询）；CI `52591275649` `success`（首跑通过，仅推 `main`） |

> 注：公网 PyPI **纯稳定版（不带 `--prerelease`、`--no-cache`）** 全 10 包 `==1.3.2` 隔离共存验证通过（`tidaltolabs.__file__ is None`、`R132_PUB_FULL_10_OK`），`tidaltolabs-agent-evolve==1.3.2` 最小隔离零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql` 验证通过（`R132_PUB_MIN_EVOLVE_ISOLATION_OK`）；npm 3 包 `dist-tags` 均已核验 `latest="1.3.2"` 且 `rc="1.3.0-rc.2"`。

## 零-A、`v1.3.1` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于数据中台生产首轮实机冒烟反馈的 6 项向后兼容、零 DDL 生产调优需求，已在 6 个改动子仓落地并经 [R10 三轮独立只读红队盲审](reviews/R10-v1-3-1-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0, P2 = 0)`**（14 项发现全部独立实测清零），通过 `scripts/e2e/test_v131_e2e.py` 6 场景零 Mock 闭环 E2E 与 `test_v13_rc2_closed_loop_e2e.py` 回归后，全部 9 个子仓已合入 `main`、锁步升版至 **`1.3.1`**、跨仓依赖统一对齐 `>=1.3.1,<2.0` / `^1.3.1`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑完成公网正式发布（8 个发包仓均推送附注正式 Tag `v1.3.1`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.3.1`（历史 `rc` 保持 `1.3.0-rc.2`）。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.1` / `1.3.1` | `ea8798f` / `v1.3.1` | 是 | 锁步对齐 `1.3.1`（无功能代码改动）；Actions `52569148885` `success` |
| `agent-llm` | L0 | Python | `1.3.1` | `1c1b6c2` / `v1.3.1` | 是 | `EvolveBudgetGuard.assert_within_budget()`、`charge_id` 幂等防双计、`BudgetSnapshot` 4 Token 细项；Actions `52569165347` `success` |
| `safe-sql` | L0 | Python | `1.3.1` | `0fe7c77` / `v1.3.1` | 是 | 锁步对齐 `1.3.1`（无功能代码改动）；Actions `52569141081` `success` |
| `agent-core` | L1 | Python | `1.3.1` | `9376b52` / `v1.3.1` | 是 | `checkpoint/replay_builder.py`（`TraceToReplayFixtureBuilder` / `ReplayFixtureBuildResult`，嵌套 JSON 脱敏与硬上限截断）；保持顶层 `__all__ == 80`；Actions `52570194484` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.1`（2 包） | `babf32f` / `v1.3.1` | 是 | TS 评测/Token 细项类型、`EvolveRunRecord` 扩展与 `normalizeCheckpointConvergencePoint` `reasoningTokens` 零 DDL 回落；Actions `52570129619` `success` |
| `agent-runtime` | L1 | Python | `1.3.1`（3 包） | `9f9fb89` / `v1.3.1` | 是 | 零 DDL `WorkerRunEventBody` 4 Token 字段（拒 `bool`）、`_merge_token_breakdown` 单调 `max` 合并与 `tokenBreakdown` 归一化；AST 0 `getattr`；Actions `52570814062` `success` |
| `agent-plugins` | L2 | Python | `1.3.1`（2 包） | `7c872e5` / `v1.3.1` | 是 | `sanitize_verdict_markers()`、`EvalSetSummary.failure_breakdown` / `sample_notes` / `to_dict()`、`from_suite_report` 聚合；Actions `52571600843` `success` |
| `agent-evolve` | L2 | Python | `1.3.1`（第 10 PyPI 包） | `344c3b2` / `v1.3.1` | 是 | 统一 `eval_summary`、`proposal_concurrency`/共享诊断/`OpenAiCompatEvolveClient`（attempt 级计账与同源禁重定向）、`TracePoolStore`、`split_three_sets`、`collect_with_backfill`、`ExperienceLibrary` 防自锁自愈、敏感键常量预设；Actions `52572293651` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.1`（`private`） | `f087e2c` / 无 Tag | 是 | 锁步对齐 `^1.3.1`（仅推 `main`）；CI `52571035532` `success`（rerun 通过；另记 `m49_checkpoint_observability.test.ts:306` fake-timer 偶发抖动可后续修稳） |

> 注：公网 PyPI **纯稳定版（不带 `--prerelease`、`--no-cache`）** 全 10 包 `==1.3.1` 隔离共存验证通过（`tidaltolabs.__file__ is None`、`R131_PUB_FULL_10_OK`），`tidaltolabs-agent-evolve==1.3.1` 最小隔离零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql` 验证通过（`R131_PUB_MIN_EVOLVE_ISOLATION_OK`）；npm 3 包 `dist-tags` 均已核验 `latest="1.3.1"` 且 `rc="1.3.0-rc.2"`。

## 零-B、`v1.3.0` GA 锁步正式版子仓库矩阵（历史留档）

> [!NOTE]
> 基于 `v1.3.0-rc.2` 获两大真实业务宿主（数据中台与寰汐）双双签字 **`Go`**，并合入 10 项 GA 前零破坏细节修瑕（`feat/v1.3-ga-polish`，通过全量单测、静态门禁与全新隔离 venv 闭环 E2E 回归），全部 9 个子仓已合入 `main`、锁步切正至 **`1.3.0`**、跨仓依赖统一对齐 `>=1.3.0,<2.0` / `^1.3.0`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑完成公网正式发布（8 个发包仓均推送附注正式 Tag `v1.3.0`，`agent-evolve` 分类器升级为 `Development Status :: 5 - Production/Stable`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 均已切换至 `1.3.0`（历史 `rc` 保持 `1.3.0-rc.2`）。**

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.0` / `1.3.0` | `d78bc48` / `v1.3.0` | 是 | `runtimeKey`/`checkpointId`/`checkpointSha` 溯源、`AsyncTaskRecord` 双端可选溯源与 Pin-on-Ingress；Actions `52482803975` `success` |
| `agent-llm` | L0 | Python | `1.3.0` | `09fa0b0` / `v1.3.0` | 是 | `EvolveBudgetGuard`、匿名判别辅助；锁步切正 `1.3.0`；Actions `52482809057` `success` |
| `safe-sql` | L0 | Python | `1.3.0` | `4f83347` / `v1.3.0` | 是 | 纯净兼容基线确认；锁步切正 `1.3.0`；Actions `52482809588` `success` |
| `agent-core` | L1 | Python | `1.3.0` | `c76cd39` / `v1.3.0` | 是 | `agent_core.checkpoint`、`ShadowWriteInterceptor`（含空串 Fail-Closed）、`ToolRecordReplayInterceptor`、`hook_param_bounds`、`resolve_prompt_slot`、自定义 `risk_ceiling` 与 `role_extractor`；Actions `52483953839` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.0`（2 包） | `3953975` / `v1.3.0` | 是 | 独立 `CheckpointAdminClient`、`CheckpointPageResult<T>`/`EvolveRunListResult`、`listCheckpointsPage`/`listEvolveRunsPage`、`unwrapResponse`、`overfitSuspected`/`evalSummary`；Actions `52483843023` `success` |
| `agent-runtime` | L1 | Python | `1.3.0`（3 包） | `c89de3e` / `v1.3.0` | 是 | 无表 Checkpoint 套件、`CheckpointArchiveStorage`/对象存储适配、独立管理与 Worker 路由、SQLAlchemy 3 表适配器、`JSONResponse` 分页头保留、全声明式 `surfaceDiff`、服务端提取 `reviewed_by_name`、`open_archive_stream(max_bytes=...)`、`default_is_superadmin` 对称性与 `role_extractor`；Actions `52484953385` `success` |
| `agent-plugins` | L2 | Python | `1.3.0`（2 包） | `f1c7426` / `v1.3.0` | 是 | `agent-eval` 五件套与 `ThreeSetGate`、`tools_manifest`；锁步切正 `1.3.0` 与下界 `>=1.3.0,<2.0`；Actions `52485543161` `success` |
| `agent-evolve` | L2 | Python | `1.3.0`（第 10 PyPI 包） | `2dbe254` / `v1.3.0` | 是 | Harness² 离线自进化引擎、按代归零 Git、跨代经验库、双向控制面闭环、`tenant_scope`、UTC 游标比较、`upload_mode="multipart"` + HMAC、分类器 `Production/Stable`；Actions `52486156947` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.0`（`private`） | `4a7540f` / 无 Tag | 是 | 依赖切正 `^1.3.0`、三线收敛曲线、7 态/审阅预览对齐、`mockFetch.ts` 版本 `1.3.0`；CI `52484871370` `success`（仅推 `main`） |

> 注：公网 PyPI **纯稳定版（不带 `--prerelease`、`--no-cache`）** 全 10 包 `==1.3.0` 隔离共存验证通过（`tidaltolabs.__file__ is None`），`tidaltolabs-agent-evolve==1.3.0` 最小隔离零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql` 验证通过；npm 3 包 `dist-tags` 均已核验 `latest="1.3.0"` 且 `rc="1.3.0-rc.2"`。

## 零-C、`v1.3.0-rc.2` 锁步预发布子仓库矩阵（历史留档）

> [!NOTE]
> 基于 `v1.3.0-rc.1` 叠加真实宿主（寰汐管理后台与数据中台）联审校准，全部 9 个子仓已合入 `main`、锁步升版至 `1.3.0rc2` / `1.3.0-rc.2`、对齐跨仓依赖（`>=1.3.0rc2,<2.0` / `^1.3.0-rc.2`）并完成 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑公网预发布（8 个发包仓均推送附注 Tag `v1.3.0-rc.2`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 仍安全保留 `1.2.0` GA，`rc` 已切换至 `1.3.0-rc.2`。**

| 子仓库 | 层级 | 运行时 | 已发布预发布版 | Commit / Tag | 入 `.gitmodules` | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.0rc2` / `1.3.0-rc.2` | `003dd43` / `v1.3.0-rc.2` | 是 | `AsyncTaskRecord` 双端可选溯源三字段与 Pin-on-Ingress 合并语义；Actions `52453178167` `success` |
| `agent-llm` | L0 | Python | `1.3.0rc2` | `ae7afbf` / `v1.3.0-rc.2` | 是 | 全仓锁步对齐 `1.3.0rc2`（无功能代码变更）；Actions `52453150481` `success` |
| `safe-sql` | L0 | Python | `1.3.0rc2` | `7550f66` / `v1.3.0-rc.2` | 是 | 全仓锁步对齐 `1.3.0rc2`（无功能代码变更）；Actions `52453161205` `success` |
| `agent-core` | L1 | Python | `1.3.0rc2` | `5ab47bc` / `v1.3.0-rc.2` | 是 | `ShadowWriteInterceptor` `deny_tools`/`deny_predicate`、`ToolRecordReplayInterceptor`、`hook_param_bounds`、`resolve_prompt_slot`；Actions `52453665796` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.0-rc.2`（2 包） | `acd3e71` / `v1.3.0-rc.2` | 是 | 独立 `CheckpointAdminClient`、`unwrapResponse`、`detectOverfitSuspected`、R09 P1-01/P1-02 与 P2-1 对齐；Actions `52453652700` `success` |
| `agent-runtime` | L1 | Python | `1.3.0rc2`（3 包） | `50da8b7` / `v1.3.0-rc.2` | 是 | `CheckpointArchiveStorage`/对象存储适配、独立管理与 Worker 路由、SQLAlchemy 3 表适配器、`checkpoint_pinning`、R09 P1-03..P1-09；Actions `52454450565` `success` |
| `agent-plugins` | L2 | Python | `1.3.0rc2`（2 包） | `e4ea8eb` / `v1.3.0-rc.2` | 是 | 全仓锁步对齐 `1.3.0rc2` 与依赖下界 `>=1.3.0rc2,<2.0`（无功能代码变更）；Actions `52454938574` `success` |
| `agent-evolve` | L2 | Python | `1.3.0rc2`（第 10 PyPI 包） | `8178a8b` / `v1.3.0-rc.2` | 是 | 双向控制面闭环、`tenant_scope`、敏感键归一化拦截、录播回放、R09 P1-03/P1-07 与 SSRF/原子写加固（同步 `Dockerfile.evolve`）；Actions `52455399285` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.0-rc.2`（`private`） | `22b47f5` / 无 Tag | 是 | `approved` 7 态、预览/审阅面板、R09 P1-02 对齐、过拟合阈值 `0.15`；CI `52454780766` `success`（仅推 `main`） |

> 注：公网 PyPI 全 10 包 `==1.3.0rc2` 无缓存隔离共存验证通过（`tidaltolabs.__file__ is None`），`tidaltolabs-agent-evolve==1.3.0rc2` 最小隔离零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql` 验证通过；npm 3 包 `dist-tags` 均已核验 `rc="1.3.0-rc.2"` 且 `latest="1.2.0"`；已通过 [R09 第二轮独立只读红队盲审](reviews/R09-v1-3-rc2-redteam-audit.md)（**`PASS · P0=0, P1=0`**）。

## 零-D、`v1.3.0-rc.1` 锁步预发布子仓库矩阵（历史留档）

> [!NOTE]
> 上一预发布基线（已由上方 `v1.3.0-rc.2` 取代），第 9 独立仓 `TidaltoLabs/agent-evolve` 在本版首次建仓入 `.gitmodules` 并正式迁入 `scripts/repos.mjs`。

| 子仓库 | 层级 | 运行时 | 已发布预发布版 | Commit / Tag | 入 `.gitmodules` | 核心内容与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.0rc1` / `1.3.0-rc.1` | `907b9e4` / `v1.3.0-rc.1` | 是 | M44a：可选可空 `runtimeKey`/`checkpointId`/`checkpointSha`（缺省零 diff）；Actions `52438542848` `success` |
| `agent-llm` | L0 | Python | `1.3.0rc1` | `5ab20c4` / `v1.3.0-rc.1` | 是 | M44b：`EvolveBudgetGuard`、盲评辅助、`R08 P2-9`；Actions `52438610993` `success` |
| `safe-sql` | L0 | Python | `1.3.0rc1` | `5b1b26d` / `v1.3.0-rc.1` | 是 | M44c：只读契约边界测试（62 项导出、零 `sqlglot` 顶层导入）；Actions `52438561062` `success` |
| `agent-core` | L1 | Python | `1.3.0rc1` | `f1c49a9` / `v1.3.0-rc.1` | 是 | M45：`agent_core.checkpoint`、`ShadowWriteInterceptor`、R08 加固；补齐 `--prerelease=allow` 冒烟；Actions `52439218965` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.0-rc.1`（2 包） | `4bc046e` / `v1.3.0-rc.1` | 是 | M46b：`CheckpointSeriesState`、5 管理端点、`O2` 拆分、R08 对齐；Actions `52439013042` `success` |
| `agent-runtime` | L1 | Python | `1.3.0rc1`（3 包） | `47b795e` / `v1.3.0-rc.1` | 是 | M46a：无表 Checkpoint 套件、Pin-on-Ingress、FastAPI 管理路由、R08 加固；Actions `52439598377` `success` |
| `agent-plugins` | L2 | Python | `1.3.0rc1`（2 包） | `ab9946a` / `v1.3.0-rc.1` | 是 | M47：`agent-eval` 五件套 + `ThreeSetGate`、`tools_manifest`、R08 加固；Actions `52440009742` `success` |
| `agent-evolve` | L2 | Python | `1.3.0rc1`（第 10 PyPI 包） | `315f6a4` / `v1.3.0-rc.1` | 是 | M48：第 9 独立仓、统一 `release.yml` + 首次 PyPI OIDC 发布、闭环 **P1-15**；Actions `52440412369` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.0-rc.1`（`private`） | `8174f7c` / 无 Tag | 是 | M49：三线收敛图、审批警示、依赖对齐 `^1.3.0-rc.1`（仅推 `main`） |

> 注：已通过 [R08 双轮红队盲审](reviews/R08-v1-3-redteam-audit.md)（**`PASS · P0=0, P1=0`**）。

## 一、`v1.2.0` GA 锁步正式版子仓库矩阵（✅ 已公网正式发布并终验全绿）

> 说明：基于 `v1.2.0-rc.2` 双宿主联审与 [R07 终局深度自审与三轮红队复审](reviews/R07-v1-2-ga-pre-release-audit.md)（**`PASS · 0 P0 / 0 P1`**），经 `v1.2.0-rc.3` 获两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）双双签字 **`Go for v1.2.0 GA`** 后，全部 8 个子仓零业务逻辑差异锁步切正至 **`v1.2.0` GA**。跨仓依赖统一对齐 `>=1.2.0,<2.0` / `^1.2.0`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网发布（7 个发包仓均已推送正式 Tag `v1.2.0`；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。npm 3 包 `dist-tags.latest` 均已切换至 **`1.2.0`**（历史 `rc` dist-tag 保持 `1.2.0-rc.3`）。

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.2.0` / `1.2.0` | `9255f51` / `v1.2.0` | `ToolResultKind`、随包 Golden Fixtures、`release_check` 精确边界 + `__version__` 校验、`release.yml` npm 幂等/回退、`TurnUsage.cache_hit_pct` 拒收字符串；Actions `50688143033` `success` |
| `agent-llm` | L0 | Python | `1.2.0` | `d236cd7` / `v1.2.0` | `LlmCallInterceptor`、`KeyedRouterPool`（活跃命中回收 TTL 过期路由器 + `evicted_total`）、`aclose_current_loop`/`aclose` 加固、`OpenAiEmbeddingsAdapter` 内联错误检测；Actions `50688155668` `success` |
| `safe-sql` | L0 | Python | `1.2.0` | `6986c65` / `v1.2.0` | `AllowedTableSpec[TMeta]`、`SafeSqlProfile`、封堵 2/3/4 段结构体点号列及 `EXISTS / COUNT (<struct>.*)` 绕过（零误杀）、`StaticCheckIssue.details` 只读 `MappingProxyType`；Actions `50688169440` `success` |
| `agent-core` | L1 | Python | `1.2.0` | `985f792` / `v1.2.0` | `LocaleProfile`/`AgentKitProfile`、聚合门面、`compat_check` CLI、`DisclosureMode` + KV 前缀保真、`AgentContext.step: int = 0` 同步/复位、`agent_core.testing` 双打；Actions `50688498336` `success` |
| `agent-web-core` | L1 | Node / TS | `1.2.0`（2 包） | `fe994a7` / `v1.2.0` | `hydratePersistedTurn` / `cloneMutable`、`mergeLegacyMetadata` 三档确定性优先级（`原键 > alias > camelize`）、`customArtifacts` 贯通 `itemOptions`；Actions `50688493107` `success` |
| `agent-runtime` | L1 | Python | `1.2.0`（3 包） | `c844825` / `v1.2.0` | `ObjectStorageSqlArtifactStore` 对称 `owner_codec`/`base_where`/防劫持/TOCTOU/`wait_background_tasks`、`AgentRuntimeHandlers`、FastAPI 首帧超时断连修复、终态超时竞态与 `_flush_task` 5 路径纳管、Redis Lua `stream_maxlen`/禁用 `SCRIPT` 回退；Actions `50688761715` `success` |
| `agent-plugins` | L2 | Python | `1.2.0`（2 包） | `530b2b9` / `v1.2.0` | `SingleAsyncDispatchPerTurnHook` 跨步释放、`AsyncTaskDeliveryCardBridge` 并发锁/全终态互斥单调保护/延迟记忆、`excel/granularity` `sql_profile`、`ReportFastRouteHook` 双语、`GoldenEvalRunner` 富遥测；Actions `50689200998` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.2.0`（`private`） | `a9a43f3`（仅 `main`） | 依赖对齐 `^1.2.0`（`markdown-kit` `^0.8.1`）、`mockFetch.ts` 版本对齐 `1.2.0`；40/40 测试与远端 CI `50689096265` `success` |

## 二、上一正式版基线矩阵（`v1.1.0` GA，历史留档）

> 说明：以下 8 个子仓已经两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）基于 `v1.1.0-rc.3` 联合验收并签字确认 **`Go for v1.1.0 GA`**，按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网正式版发布（7 个发包仓均已推送正式 Tag `v1.1.0`；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 主要演进与收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0` / `1.1.0` | `5995c33` / `v1.1.0` | 单一 JSON Schema 源、19 联判别联合、`HitlResolution` 对称校验、`EvidenceTablePayload<TMeta>`；锁步切正 `1.1.0` |
| `agent-llm` | L0 | Python | `1.1.0` | `8d64d82` / `v1.1.0` | 外置模型目录、`SystemOne` 插件化、`RouterOptions` 双参构造、`strip_version_suffix`、`probe` `locale`；锁步切正 `1.1.0` |
| `safe-sql` | L0 | Python | `1.1.0` | `8439ca2` / `v1.1.0` | 纯 SQL 化、统一 `lexer.py`、3 处 AST 绕过封堵、`unresolved_tables` + `extract_referenced_tables`；锁步切正 `1.1.0` |
| `agent-core` | L1 | Python | `1.1.0` | `a1aae3c` / `v1.1.0` | 正交子状态、`ExecutionProfile`、`PromptCatalog`、5 构造器 `*Config`、`ToolPauseHitl` 修复与 `loop_steps` 防御；锁步切正 `1.1.0` |
| `agent-web-core` | L1 | Node / TS | `1.1.0`（2 包） | `abbb8ce` / `v1.1.0` | 控制器自动联动、受鉴权 `request`/`requestBlob`、`EvidenceTableView<TMeta>` 与根入口规范化函数导出；锁步切正 `1.1.0` |
| `agent-runtime` | L1 | Python | `1.1.0`（3 包） | `9c20d01` / `v1.1.0` | 两层正交收口、`Ports × Config` 7 构造器规整、`MessageCodecAdapter` `ParentJoinSpec` 双拓扑与 Fail-Closed；锁步切正 `1.1.0` |
| `agent-plugins` | L2 | Python | `1.1.0`（2 包） | `e0eb3f1` / `v1.1.0` | 插件分层、`entry_points`、11 构造器 `*Config` 收敛、`ThrottledCardStreamSink` 熔断态对齐、零 `agent-runtime` 渗漏；锁步切正 `1.1.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0`（`private`） | `908edb4`（仅 `main`） | 依赖对齐 `^1.1.0`、`mockFetch.ts` 对齐 `1.1.0`、`htmlSanitizer.ts` 注释节点修复；37/37 测试通过、远端 CI 绿灯 |

## 三、公开 PyPI 包清单（10 包已正式发布 `1.3.2` GA，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 正式稳定线 (`GA`) | 历史 RC 线（`v1.3.0-rc.2`） | 上一正式版 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.3.2` | `1.3.0rc2` | `1.3.1` |
| `agent-evolve` | `tidaltolabs-agent-evolve` | `tidaltolabs.agent_evolve` | `1.3.2` | `1.3.0rc2` | `1.3.1` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 四、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `latest` 稳定线（已发布） | `rc` 历史线 | 更早 `rc` 历史线 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.3.2` | `1.3.0-rc.2` | `1.3.0-rc.1` / `1.2.0-rc.3` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.3.2` | `1.3.0-rc.2` | `1.3.0-rc.1` / `1.2.0-rc.3` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.3.2` | `1.3.0-rc.2` | `1.3.0-rc.1` / `1.2.0-rc.3` / `1.1.0-rc.3` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 五、`v1.2.0` GA 公网纯稳定版终验摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.2.0`，全部跨仓内部依赖统一对齐 `>=1.2.0,<2.0` / `^1.2.0`（`markdown-kit` 依赖维持 `>=0.8.1,<1.0` / `^0.8.1`）。
- `node scripts/contract-check.mjs`：全部黄金夹具及 5 项严格 Schema / 归约语义一致性校验一致通过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.2.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_12GA_OK: 9`**（`tidaltolabs.__file__ is None`、`load_golden_fixtures("sse-events.json")`、`AgentContext.step == 0`、`ObjectStorageSqlArtifactStore.wait_background_tasks` 全部核验通过）。
- 公网 PyPI 裸装 `tidaltolabs-agent-plugins==1.2.0` + `tidaltolabs-agent-eval==1.2.0` 导入 19 个非 runtime 模块：**`PUBLIC_PYPI_12GA_ZERO_LEAK_OK: 19`**（零 `tidaltolabs.agent_runtime` 与零 `tidaltolabs.safe_sql` 渗漏）。
- 公网 npm `dist-tags` 核验：**`PUBLIC_NPM_3PKG_12GA_LATEST_OK`**（3 包 `latest` 均已切换至 **`1.2.0`**，历史 `rc` 保持 `"1.2.0-rc.3"`）。
- 真基础设施与真跨仓 E2E（[R07 报告](reviews/R07-v1-2-ga-pre-release-audit.md)）：真 Redis 7 + 真 PG 16 **`16/16 PASSED (0 skipped)`**；`scripts/test-e2e.mjs` 现构 9 个 wheels 内存模式 **`12/12 PASS`**、真基建模式 **`14/14 PASS`**。
- 双宿主联合终审（基于 `v1.2.0-rc.3`，与 `v1.2.0` GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.2.0 GA`**。
- `agent-web-demo`（`a9a43f3`，`private: true`，仅 `main`）：远端 CI **`50689096265` success**（40/40 用例 + `vite build` 全绿）。

## 六、`v1.1.0` GA 公网纯稳定版终验摘要（历史留档）

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0`，内部依赖边界统一 `>=1.1.0,<2.0` / `^1.1.0`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性全过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.1.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_GA_OK`**（`tidaltolabs.__file__ is None`）。
- 公网 npm `dist-tags` 核验：3 包 `latest` 均已切换至 **`1.1.0`**。
- 双宿主联合终审（基于 `v1.1.0-rc.3`，与 GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.1.0 GA`**。
