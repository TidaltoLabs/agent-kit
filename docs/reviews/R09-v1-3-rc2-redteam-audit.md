---
title: R09 · v1.3.0-rc.2 本地候选双路红队盲审、修复与二轮复审报告
type: review
status: completed
review_id: R09
version_target: v1.3.0-rc.2
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[R08-v1-3-redteam-audit]]"
  - "[[COMPATIBILITY]]"
  - "[[MIGRATION]]"
  - "[[SEAMS]]"
---

# R09 · `v1.3.0-rc.2` 本地候选双路红队盲审、修复与二轮复审报告

> **审计时间**：2026-12-29
> **审计对象**：`v1.3.0-rc.2` 本地候选改动域（6 个有代码改动子仓 + 3 个无改动锁步子仓 + `agent-kit` 端到端闭环回归脚本）
> **第一轮结论**：**`FAIL（P0 = 0, 去重后 P1 = 9, 去重后 P2 = 16）`**（全部为只读探针复现，冻结 RC2 发版并逐项修复）
> **第二轮结论**：**`PASS（P0 = 0, P1 = 0）`**（9 项 P1 全部核销清零，闭环 E2E 与静态/隔离红线全通过）

> [!NOTE]
> 本报告仅代表 `v1.3.0-rc.2` **本地候选态**通过发版前红队门禁。全部改动目前均为本地分支未 `git push`、未打 Tag、未发布状态；公网线上 RC 渠道基线仍为 **`v1.3.0-rc.1`**，正式稳定基线仍为 **`v1.2.0` GA**（见 [COMPATIBILITY.md](../COMPATIBILITY.md)）。

---

## 一、第一轮双路只读红队盲审概览

| 审查路 | 覆盖范围 | 首轮结论 | P0 | P1 | P2 | 核心拦截成果 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **R09-1 · 安全/门禁/隔离** | `agent-runtime`、`agent-evolve`、`agent-core` | FAIL | 0 | **4** | 10 | 嵌套 `gate_verdict.passed` 审批门禁绕过、`PUT /routing` 激活 `rejected`/`draft`、Worker 事件终态互覆与跨租户/运行时窜改、`/inspection` 与归档防泄密大小写及路径漏扫 |
| **R09-2 · 契约/跨端/并发** | `agent-protocol`、`agent-web-core`、`agent-web-demo`、`agent-runtime`、`agent-evolve` | FAIL | 0 | **6** | 6 | TS `CheckpointDetailResponse` 嵌套错位、`CheckpointInspectionResponse` 3 字段不匹配、`EvolveStageEvent` 8 字段静默丢弃（含 `overfit_suspected` 与 `timestamp`）、`list_reviews` 预截取丢旧回执、终态互覆与跨租户校验、`set_routing` 并发首次写入缺 `IntegrityError` 保护 |
| **去重合计** | **全 9 子仓 + 总仓 E2E** | **FAIL** | **0** | **9** | **16** | R09-1 P1-3 与 R09-2 P1-5 合并去重为 **P1-05**；全部 9 项 P1 已修复复审清零 |

---

## 二、修复后全 10 仓本地候选 Commit SHA

| 仓库 | 分支 / 位置 | 基于 `v1.3.0-rc.1` | 候选首提 / 演进 SHA | R09 修复后 SHA | 状态说明 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | `feat/v1.3-rc2` | `907b9e4` | `5515737` | `5515737` | 本轮无 P1（`AsyncTaskRecord` 双端契约首轮已通过） |
| `agent-llm` | `main` | `5ab20c4` | — | `5ab20c4` | 无代码改动（保持 `v1.3.0-rc.1`） |
| `safe-sql` | `main` | `5b1b26d` | — | `5b1b26d` | 无代码改动（保持 `v1.3.0-rc.1`） |
| `agent-core` | `feat/v1.3-rc2` | `f1c49a9` | `fdf2756` | `fdf2756` | 本轮无 P1（`ShadowWriteInterceptor` 与录播回放核心首轮已通过） |
| `agent-web-core` | `feat/v1.3-rc2` | `4bc046e` | `29f108d` | `af12de9` | 修复 P1-01、P1-02 与 P2-1 |
| `agent-runtime` | `feat/v1.3-rc2` | `47b795e` | `1c6a321` | `89fef54` | 修复 P1-03..P1-09 与同文件低风险 P2 |
| `agent-plugins` | `main` | `ab9946a` | — | `ab9946a` | 无代码改动（保持 `v1.3.0-rc.1`） |
| `agent-evolve` | `feat/v1.3-rc2` | `315f6a4` | `e6004b3` | `518cffe` | 修复 P1-03、P1-07 与低风险 P2 |
| `agent-web-demo` | `feat/v1.3-rc2` | `8174f7c` | `6f30786` | `4f3ba7d` | 修复 P1-02 与 P2-3（阈值对齐 `0.15`） |
| `agent-kit` | `main` | `7975103` | `bf3137e` | `bacfe22` | 新增闭环 E2E 与 7 项 R09 P1 回归断言（本地领先未推） |

---

## 三、9 项 P1 核销台账与修复 Commit 映射

| 编号 | 归属仓库 | 问题摘要 | 修复方式 | 修复 Commit |
| --- | --- | --- | --- | --- |
| **P1-01** | `agent-web-core` + `agent-web-demo` | TS SDK `CheckpointDetailResponse` 声明为扁平 `extends CheckpointRecord`，与后端嵌套结构 `{ record, archiveAvailable, archiveSha256, surfaceFileCount, patchCount }` 不兼容 | 将 `CheckpointDetailResponse` 对齐为嵌套结构，同步更新 mock 与断言 | `af12de9` / `4f3ba7d` |
| **P1-02** | `agent-web-core` + `agent-web-demo` | `CheckpointInspectionResponse` 3 字段不匹配：`patches` 缺必填 `name`、`surfaceFiles` 期望 `string[]` 而非对象数组、`surfaceDiff` 期望 `string \| null` 而非对象（Demo 直接插值渲染 `[object Object]`） | 对齐 `patches: { path, content, size?, truncated? }[]`、`surfaceFiles: { path, content, size }[]`、`surfaceDiff: { hasParent, added, removed, changed, unifiedDiff } \| null`；Demo 安全渲染元信息与 `unifiedDiff` | `af12de9` / `4f3ba7d` |
| **P1-03** | `agent-runtime` + `agent-evolve` | `EvolveStageEvent` 8 个字段被 `WorkerRunEventBody` 静默丢弃；过拟合拒收态 `overfit_suspected` 与 `eval_summary` 未入 `EvolveRunRecord`/`agent_evolve_run` 导致永久丢失；Worker 发 `timestamp` 而服务端只认 `event_timestamp` | `EvolveRunRecord`、`agent_evolve_run`（`overfit_suspected`、`eval_summary_json`）与 `WorkerRunEventBody` 补齐字段并加 `AliasChoices("eventTimestamp","event_timestamp","timestamp")`；Worker 在 `KEEP_BASE` 拒收态仍上报完整 `overfit_suspected`、`eval_summary` 并双写 `timestamp`/`event_timestamp` | `89fef54` / `518cffe` |
| **P1-04** | `agent-runtime` | `EvolveWorkerHandlers.list_reviews` 内存预截取 `max(safe_limit*4, 200)` 后过滤已审状态，205 条新 `draft` 即彻底淹没旧 `rejected` 回执 | 改为 `page_size=200` + `offset` 全量分页遍历，以 UTC `datetime` 比较 `since` 并按 `(reviewed_at, checkpoint_id)` 排序截断 | `89fef54` |
| **P1-05** | `agent-runtime` | `EvolveWorkerHandlers.ingest_run_event` 4 个终态 `_STAGE_ORDER` 同为 `100` 可互相覆写（`promoted -> failed`），且未校 `existing.runtime_key`/`tenant_scope` 归属 | 引入含 `cancelled` 的 `TERMINAL_EVOLVE_STAGES` 使终态完全不可变并幂等返回 `existing`；跨运行时/租户归属不匹配抛 `CheckpointConflictError`（HTTP 409） | `89fef54` |
| **P1-06** | `agent-runtime` | `MappedSqlCheckpointStore.set_routing` 并发首次写入裸做 `SELECT` → `INSERT`，未捕获 `IntegrityError` | 改为 `begin_nested()` 捕获 `IntegrityError` 后回退 `UPDATE`（与 `put()` 对称） | `89fef54` |
| **P1-07** | `agent-runtime` + `agent-evolve` | Worker 写嵌套 `eval_summary["gate_verdict"]["passed"]`，`_gate_failed` 漏检导致门禁失败候选可直接 `approve` 返回 200 | `_gate_failed` 同时拦截顶层 `gatePassed`/`gate_passed` 及嵌套 `gate_verdict.passed`/`gateVerdict.passed`；Worker 与 `RestCheckpointPublisher` 双写顶层 `gatePassed` | `89fef54` / `518cffe` |
| **P1-08** | `agent-runtime` | `PUT /routing` 未校验目标 `rec.status`，允许激活 `rejected`/`draft`/`archived` 记录返回 200 | `EvolveAdminHandlers.update_routing` 强制校验 `active_checkpoint_id` 与全部 `canary_rules[*].checkpoint_id` 均属于 `approved`/`canary`/`active`（否则 HTTP 409 `CHECKPOINT_NOT_ROUTABLE`） | `89fef54` |
| **P1-09** | `agent-runtime` | `_scan_leak_markers` 大小写敏感（放行 `EXPECTED_ANSWER`/`SK-SECRET`）、无归档回落分支漏扫 `manifest`/`eval_report`/`surface_diff`、`CheckpointArchiver` 漏扫 `EVIDENCE.md`、`create_fastapi_router` 未传 `leak_markers` | 全面改为大小写不敏感扫描，覆盖 `EVIDENCE.md`、`manifest.json`、`eval_report.json`、无归档回落分支与 `surfaceDiff`；`create_fastapi_router` 透传 `leak_markers` 并在未传自定义 archiver 时自动注入 `verdict_markers` | `89fef54` |

---

## 四、第二轮独立只读红队盲审结果：**`PASS（P0 = 0, P1 = 0）`**

### 4.1 9 项 P1 复审核验与关键防线

- **P1-01 ~ P1-09 全部 PASS**：经只读探针与闭环 E2E 逐项独立复核，`agent-web-core` `af12de9` / `agent-web-demo` `4f3ba7d` / `agent-evolve` `518cffe` / `agent-runtime` `89fef54` / `agent-kit` `bacfe22` 工作树均干净、`agent-evolve` 无 `uv.lock`，未引入任何新增 P0/P1 回归。
- **7 项新增 R09 P1 闭环 E2E 回归**（`scripts/e2e/test_v13_rc2_closed_loop_e2e.py`）：
  1. 拒收/过拟合态 `overfit_suspected` 与 `eval_summary`（含 `gate_verdict.passed` 与顶层 `gatePassed`）在 `GET /evolve/runs` 与 SQLite `agent_evolve_run` 物理表（`overfit_suspected`、`eval_summary_json`）完整落库回读；
  2. `timestamp` 与 `event_timestamp` 均正确锚定 `started_at`；
  3. `PUT /routing` 拒绝激活 `rejected`/`draft`（HTTP 409 `CHECKPOINT_NOT_ROUTABLE`），激活 `approved` 返回 200；
  4. 纯嵌套 `eval_summary={"gate_verdict": {"passed": False}}` 直接 `approve` 返回 HTTP 409 `CHECKPOINT_GATE_FAILED`；
  5. `EVIDENCE.md` 与无归档 `eval_summary` 含大小写变体 `EXPECTED_ANSWER`/`SK-SECRET` 在 `/inspection` 与 `CheckpointArchiver.verify` 中被拦截（HTTP 400）；
  6. `list_reviews` 在 205 条较新 `draft` 压境下精确返回旧的 `["cp-r09-old-rejected"]`；
  7. 终态 `promoted` 不被同归属迟到 `failed` 覆写（幂等保持 `promoted`），跨租户与跨运行时 `failed` 均返回 HTTP 409。

### 4.2 端到端回归、隔离哨兵与静态门禁结果

| 验证项 | 退出码 / 统计 | 关键结果 |
| --- | :---: | --- |
| `scripts/e2e/test_v13_rc2_closed_loop_e2e.py` | exit `0` | `overfit_suspected_persisted_in_run_record: true`、`r09_regressions_passed: 7`、`sync1_applied: 1`/`sync2_applied: 0`、`v13_total_count: 4`、`shadow_blocked_count: 3`、`real_handler_calls: 0`、`contract_suite_passed: true`、`pinned_ref_verified: true`、`async_task_provenance: true`、`full10_namespace_file_is_none: true` |
| `scripts/e2e/test_v13_evolve_e2e.py` | exit `0` | 全 6 场景 + `min5_isolation_sentinel` 全绿（临时兼容 venv 已清理） |
| `min5-venv` 隔离哨兵 | exit `0` | 安装范围实为 `agent-protocol`、`agent-llm`、`agent-core`、`agent-eval`、`agent-evolve`（5 包，未装 `safe-sql`）；`{"min5_ok": true, "namespace_file_is_none": true, "leaked": []}`，零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql` |
| `node scripts/contract-check.mjs` | exit `0` | Schema `v1.1.0`，**73/73** 黄金夹具全一致 |
| `node scripts/status.mjs` | exit `0` | 子仓指针状态准确 |
| `node scripts/version-matrix.mjs --strict` | exit `0` | P1-15 依赖下界门禁通过 |
| PEP 420 静态检查 | PASS | 全仓 `src/tidaltolabs/__init__.py` 违例 **`0`** |
| `agent-runtime` AST 与文件体积门禁 | PASS | 主包 AST `getattr` **`0`** 处；`89fef54` 全部 14 个改动文件均 **`< 800 LOC`**（max `evolve_admin_handlers.py` **788 LOC**）；主包最大文件 `runner/session.py` **794 LOC**（存量未改 `handlers.py` 812 LOC 属既有基线） |
| 子仓单元与类型检查 | PASS | `agent-runtime` `126 passed, 2 skipped`、`agent-runtime-sqlalchemy` `56 passed, 6 skipped`、`agent-runtime-fastapi` `34 passed`（均过 `ruff`/`mypy`/覆盖率 85%）；`agent-evolve` `36 passed`（`88.32%`，`mypy --strict` 10 files）；`agent-web-core` `131 passed`（`95.2%` lines，pack-verify OK）；`agent-web-demo` `46 passed`（`vue-tsc` + `vite build` OK） |

### 4.3 本地 13 个构建产物清单（`/tmp/agent-kit-1.3rc2-dist/`）

恰好 **10 `.whl` + 3 `.tgz` = 13 个产物**，全部仍维持 `1.3.0rc1` / `1.3.0-rc.1` 预发布号（无旧版重复），待拍板升版发版时统一刷新为 `1.3.0rc2` / `1.3.0-rc.2`：
- 本轮已覆盖重打：`tidaltolabs-agent-client-1.3.0-rc.1.tgz`（57,618 B）、`tidaltolabs-agent-state-1.3.0-rc.1.tgz`（111,630 B）、`tidaltolabs_agent_evolve-1.3.0rc1-py3-none-any.whl`（64,233 B，SHA-256 `bcd2f1c48e15a6138ee339b2a97acce30b5cff9d9753506d291bb8c5fed0dfe3`）、`tidaltolabs_agent_runtime-1.3.0rc1-py3-none-any.whl`（177,262 B）、`tidaltolabs_agent_runtime_fastapi-1.3.0rc1-py3-none-any.whl`（41,252 B）、`tidaltolabs_agent_runtime_sqlalchemy-1.3.0rc1-py3-none-any.whl`（78,799 B）。
- 其余 6 个 `.whl` 与 `tidaltolabs-agent-protocol-1.3.0-rc.1.tgz` 均为 `1.3.0rc1` / `1.3.0-rc.1`。

---

## 五、已顺手加固的 P2 项与残余非阻塞 P2 清单

### 5.1 本轮已核验加固的 P2 项

| 来源 | 加固内容 | 归属仓库 |
| --- | --- | --- |
| R09-2 P2-1 | `TriggerEvolveRunRequest` 补齐 `reason?`/`options?`（保留 `@deprecated metadata?`），`CancelEvolveRunResponse` 补齐 `message?` | `agent-web-core` (`af12de9`) |
| R09-2 P2-3 | `agent-web-demo` `DEFAULT_OVERFIT_GAP_THRESHOLD` 由 `0.08` 调整为 `0.15`，对齐 `agent-web-core` | `agent-web-demo` (`4f3ba7d`) |
| R09-2 P2-6b | `RestCheckpointPublisher.register_checkpoint` 兼容解包 `response_wrapper` 的 `data` 信封 | `agent-evolve` (`518cffe`) |
| R09-1 P2-1 / P2-2 | `evolve_routers.py` JSON/multipart 请求体预检限长（HTTP 413）；无载荷 `archive_uri` 校验（HTTP 403） | `agent-runtime` (`89fef54`) |
| R09-1 P2-3 / P2-4 | `ObjectStorageCheckpointArchiveAdapter` 校验完整 URI 的 `prefix` 与空 `bucket`；`LocalFsCheckpointArchiveStorage._check_no_symlink_chain` 先查 `is_symlink()` 再 `break` | `agent-runtime` (`89fef54`) |
| R09-1 P2-5 / P2-6 | `manifest.json`/`eval_report.json` 计入 `maxBytes` 预算；安全提取 `dict` actor 并强制使用服务端 `admin_actor` | `agent-runtime` (`89fef54`) |
| R09-1 P2-7 / P2-8 | `validate_internal_base_url` 拦截 `0xa9fea9fe`/`2852039166`/`0177.0.0.1` 等非规范 IPv4；`forbidden_keys` 升级为大小写不敏感与 camelCase/kebab-case 分词归一化匹配 | `agent-evolve` (`518cffe`) |
| R09-1 P2-10 | `validate_checkpoint_id` 拒绝末尾 `.`/`.lock`；`FileTraceCursorStore` 增加 symlink 校验与 `mkstemp` + `os.replace` 原子写；`RestStageReporter` 增加 `max_response_bytes`（默认 16 MiB）流式上限 | `agent-runtime` (`89fef54`) / `agent-evolve` (`518cffe`) |

### 5.2 残余非阻塞 P2 清单（留后续版本按需打磨）

1. **`CheckpointAdminClient` 分页头透出**：`listCheckpoints` / `listEvolveRuns` 当前仅返回数组，未将 `X-Total-Count` / `X-Has-More` 透出为 `CheckpointListResult`。
2. **`default_is_superadmin` 对称性**：对裸 `Mapping`（如 `{'role': 'superadmin'}`）与对象属性 `ctx.role` 的回退行为仍存在轻微不对称。
3. **旧 `AgentRuntimeHandlers.list_checkpoints`**：`handlers.py:660` 旧路径仍为内存后过滤 `app_version`（新 `create_evolve_admin_router` 路径已下推至 Store）。
4. **`response_wrapper` 返回 `JSONResponse` 时的分页头**：若宿主自定义 `response_wrapper` 返回 `JSONResponse` 而非 `dict`，FastAPI 会忽略通过 `Response` 参数注入的 `X-Total-Count` / `X-Has-More`。
5. **PostgreSQL 列类型**：`checkpoint_tables.py` 当前使用跨方言 `JSON` 列，后续可按需提供 PG `JSONB` 方言变体与索引建议。
6. **`_verify_pinned_ref` 去重**：`_checkpoint_helper.py` 中局部校验函数可收敛复用 `DefaultCheckpointResolver.verify_pinned_checkpoint`。
7. **`RestReviewFeedbackSyncer` 游标比较**：`reviewed_at > next_cursor` 当前为字符串字典序比较，跨时区偏移时建议改为 UTC `datetime` 解析比较。
8. **对象存储流式读取预限长**：`open_archive_stream` 非流式后端 `_raw_get_bytes` 可补充流式前置字节上限检查，而不仅在尾端校验 SHA。
9. **探针与轨迹边缘行为（R09-1 P2-9）**：`deny_predicate` 返回空串/空白串的收紧语义、宿主 `run_probe` 未接受 `replay_interceptor` 时的显式提示、轨迹 `"ok": "false"` 字符串严格解析；以及 `validate_internal_base_url` 可选 host 白名单配置。
