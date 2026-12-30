# R14：`TidaltoLabs/agent-kit v1.5.0` 双轨独立只读红队盲审报告

- **审计日期**：2026-12-30
- **审计范围**：本地 `feat/v1.5.0` 分支（相对 `main / v1.4.1`，尚未推送远端、未打 Tag、未发布 PyPI/npm）
- **审计模式**：双轨全新独立只读红队审计（非代码作者），2 轮闭环（首轮打回修复 → 第 2 轮原 PoC 实测重放复核）
  - **Python 轨**（`audit150-py`）：`agent-llm`、`agent-plugins/packages/agent-eval`、`agent-runtime`（3 包）、`agent-evolve`、`scripts/e2e/test_v150_e2e.py`
  - **Web SDK 与文档轨**（`audit150-web`）：`agent-web-core`、`ROADMAP.md`、`docs/MIGRATION.md`、`docs/SEAMS.md`
- **最终结论**：**PASS（`P0=0, P1=0, P2=0`）**

---

## 一、最终候选 Commit 与测试基线

| 子仓 | 本地分支 | 第 1 轮 Commit | 最终 Commit（第 2 轮） | 测试 / 类型 / 静态门禁结果 |
| --- | --- | --- | --- | --- |
| `agent-plugins`（`agent-eval`） | `feat/v1.5.0` | `99771b9` | `99771b9` | `56 passed`（`88.83%` cov），`ruff` / `mypy`（33 文件）通过 |
| `agent-llm` | `feat/v1.5.0` | `cecd5dd` | `cc5d144` | `156 passed`（`90.90%` cov），`ruff` / `mypy`（49 文件）通过 |
| `agent-runtime`（3 包） | `feat/v1.5.0` | `5d6564b` | `0b647ab` | 主包 `155 passed`（`86.33%` cov）、SA `59 passed`、FastAPI `73 passed`、`ruff` / `mypy`（109 文件）通过、零 `getattr` |
| `agent-evolve` | `feat/v1.5.0` | `e1a40c5` | `55a6818` | `119 passed`（`88.28%` cov），`ruff` / `mypy src`（32 文件）通过、无 `uv.lock`、`src/` 全 `<800` 行 |
| `agent-web-core` | `feat/v1.5.0` | `a671b8f` | `85cacb9` | `typecheck` / `build` / `22 test files, 197 passed` |
| `agent-protocol` / `safe-sql` / `agent-core` / `agent-web-demo` | `main`（`v1.4.1`） | 未改动 | 未改动 | 保持干净 `v1.4.1` 基线 |

### 跨仓 E2E 回归（本地 wheel + 真实 Node 子进程）
- `scripts/e2e/test_v150_e2e.py`：**5/5 PASSED**（G1 Epoch Guard + FastAPI `409`/`422`、G2/G4 顶层 6 指标与 Node 字段级合并 + `durationMs`、B-P0 `AgentTransportPort` 并发 401 单飞刷新 + SSE + 异步 `SeqCheckpointStore`、B-P1 `ThinkingEncoderRegistry` + 共享 `BudgetLedgerStore`、B-P1 `JobDispatcherPort` + SSRF + G3 `evaluate_three_sets` + G4 3 级继承）
- `scripts/e2e/test_v141_e2e.py`：**5/5 PASSED**
- `scripts/e2e/test_v140_e2e.py`（scenario 1–3）：**3/3 PASSED**
- `scripts/e2e/test_v132_e2e.py`：**V132_OK**
- `scripts/e2e/test_v131_e2e.py`：**V131_OK**

---

## 二、静态红线门禁实测

- PEP 420 `src/tidaltolabs/__init__.py`：`0` 违规
- `agent-runtime` 主包 AST 扫描 `getattr`：`0 hits`；禁用依赖（SQL/FastAPI/Starlette/`agent_evolve`）：`0 hits`；`src/` 无超 800 行文件
- `agent-evolve` 仓库 `uv.lock`：`0`；反向依赖（`agent_runtime`/`safe_sql`）：`0 hits`；`src/` 无超 800 行文件（最大 `_state_core.py` 774 行）
- `agent-web-core` 原型污染防护（`mergeHeadersCaseInsensitive` / `normalizeTransportHeaders`）：`globalPolluted: false`
- `git diff --check`：通过

---

## 三、第 1 轮发现与第 2 轮闭环矩阵

### A. Python 轨（`R14-PY`：首轮 `FAIL (P0=1, P1=5, P2=4)` → 第 2 轮 `PASS (P0=0, P1=0, P2=0)`）

| 编号 | 级别 | 定位 | 发现摘要 | 修复 Commit | 第 2 轮复核 |
| --- | --- | --- | --- | --- | --- |
| `R14-PY-P0-01` | P0 | `agent-runtime/job_dispatcher.py` | `cancel`/`get_status` 存在 `job_id` 路径穿越与 Query/Fragment 注入；`_validate_ip_addr` 未拦 `100.64.0.0/10`（`not is_global`） | `0b647ab` | ✅ CLOSED（全穿越载荷与 CGNAT/IPv6-mapped 均拦截） |
| `R14-PY-P1-01` | P1 | `agent-runtime/job_dispatcher.py` | 构造期未解包 `ipv4_mapped` 与校验 IP 字面量（`[::ffff:169.254.169.254]`、`127.0.0.1`、`[fe80::1]`、`0.0.0.0` 仅运行期拦截） | `0b647ab` | ✅ CLOSED（构造期统一抛 `ValueError`，运行期统一抛 `RuntimeErrorBase`） |
| `R14-PY-P1-02` | P1 | `agent-runtime/evolve_services.py` | `update_routing(force_override=True)` 仅校验非空但静默丢弃 `reason` | `0b647ab` | ✅ CLOSED（输出去换行单行结构化 `WARNING` 审计日志） |
| `R14-PY-P1-03` | P1 | `agent-llm/evolve_budget.py` | `isinstance(InMemoryBudgetLedgerStore)` 特判导致自定义 `BudgetLedgerStore` 丢失 `record_on_exceed=True` 语义与熔断锁存 | `cc5d144` | ✅ CLOSED（`record_on_exceed` 纳入 Protocol，旧 1.x 实现签名探测兜底且超限短路） |
| `R14-PY-P1-04` | P1 | `agent-llm/evolve_budget.py` | 异构限额共享账本时紧阈值锁存永久毒化宽阈值守卫 | `cc5d144` | ✅ CLOSED（锁存下沉守卫实例 `_latched_dimension`） |
| `R14-PY-P1-05` | P1 | `agent-evolve/{target,evaluator,probe_runner,_summary_helpers}.py` | 空样本/零步数下 `tool_error_rate`/`avg_steps` 输出 `0.0` 而非 `None`；`build_unified_eval_summary` 缺 `surface_spec` 口径参数 | `55a6818` | ✅ CLOSED（严守 `None != 0`，`surface_spec` 口径与 `worker.py` 一致） |
| `R14-PY-P2-01` | P2 | `agent-runtime/checkpoint_ports.py` | `CheckpointResolver.verify_pinned_checkpoint` Protocol 缺 `*, check_epoch: bool = False` | `0b647ab` | ✅ CLOSED |
| `R14-PY-P2-02` | P2 | `agent-llm/adapters/openai_completions.py` | `eff_ctrl == "zai"` 未做 `.strip().lower()` | `cc5d144` | ✅ CLOSED（`' ZAI '` 正确触发 `tool_stream=True`） |
| `R14-PY-P2-03` | P2 | `agent-runtime/job_dispatcher.py` + `agent-llm/evolve_budget.py` | `extra_headers` 可覆盖保留头、`_read_bounded_response` 读取上界粗、`max_seen_charge_ids` LRU 淘汰边界未文档化 | `0b647ab` / `cc5d144` | ✅ CLOSED |
| `R14-PY-P2-04` | P2 | `scripts/e2e/test_v150_e2e.py` | E2E 脚本相对边界覆盖存在若干盲区 | 各子仓单测已补齐 | ℹ️ INFO（无阻塞） |

### B. Web SDK 与文档轨（`R14-WEB`：首轮 `FAIL (P0=2, P1=6, P2=2)` → 第 2 轮 `PASS (P0=0, P1=0, P2=0)`）

| 编号 | 级别 | 定位 | 发现摘要 | 修复 Commit | 第 2 轮复核 |
| --- | --- | --- | --- | --- | --- |
| `R14-WEB-01` | P0 | `agent-client/{transport-port,sse-stream,sse-reader}.ts` | 静默 SSE `abort()` 时 `AsyncGenerator` 包装导致挂起且 `cancel` 不执行；缺 `reader.releaseLock()` | `85cacb9` | ✅ CLOSED（`POC1A`/`POC1B` 均及时取消并退出） |
| `R14-WEB-02` | P0 | `agent-state/evolve-narrative.ts` | `computeDurationMs` 直调 `Date.parse()` 导致 naive ISO 错算、`2026-02-30` 进位、垃圾串 `"1"` 误解析 | `85cacb9` | ✅ CLOSED（严格 ISO 8601 + UTC 分量回读校验） |
| `R14-WEB-03` | P1 | `agent-state/conversation-session-stream.ts` | `executeResumeIfActive` 异步 `getConversationRun` 竞态（`dispose` 后发请求、抢占 `sendMessage` epoch）及异常逃逸 | `85cacb9` | ✅ CLOSED（`POC8`/`POC10` 通过） |
| `R14-WEB-04` | P1 | `agent-client/{transport-port,http-transport}.ts` + `MIGRATION.md` | 叠用 `withUnauthorizedSingleFlight` 与 `AgentHttpTransport.onUnauthorized` 触发 3 次刷新 / 4 次请求 | `85cacb9` + 文档 | ✅ CLOSED（抛 `DUPLICATE_UNAUTHORIZED_MIDDLEWARE` 并文档明示二选一） |
| `R14-WEB-05` | P1 | `agent-client/{sse-stream,client}.ts` | 异步 `seqStore` 抛错导致终态 `done` 后误重连或 `startTurn` 抛错 | `85cacb9` | ✅ CLOSED（读写隔离 / `SEQ_STORE_ERROR` 不可重试） |
| `R14-WEB-06` | P1 | `agent-client/{checkpoint-types,checkpoint-admin-client}.ts` + `SEAMS.md` | `POST /evolve/runs` 在 `job_dispatcher` 模式下返回 `JobDispatchRef` 与前端 `EvolveRunRecord` 类型不一致 | `85cacb9` + 文档 | ✅ CLOSED（新增 `TriggerEvolveRunDispatchRef` / `TriggerEvolveRunResponse`） |
| `R14-WEB-07` | P1 | `ROADMAP.md` | 残留 `JobRef`、`KubernetesJobDispatcher` 与 `IndexedObjectArtifactStore` 命名/范围漂移 | 总仓文档 | ✅ CLOSED |
| `R14-WEB-08` | P1 | `agent-client/{transport-port,http-transport}.ts` | HTTP `304` 在 `FetchAgentTransport` 与 `createCustomTransport` 间 `ok` 语义分裂 | `85cacb9` | ✅ CLOSED（统一 `ok: true` 且 `requestJson` 返 `undefined`） |
| `R14-WEB-09` | P2 | `agent-state/evolve-diagnostics.ts` | `surfaceFiles` 未按 `path` 去重；嵌套诊断对象整对象 `??` 丢字段 | `85cacb9` | ✅ CLOSED（`POC4`/`POC5` 通过） |
| `R14-WEB-10` | P2 | `agent-client/sse-reader.ts` + `SEAMS.md` + `MIGRATION.md` | `SEAMS.md` `to_metadata_dict()` 描述误差、`MIGRATION.md` 继承级数描述粗、`sse-reader.ts` 缺纯 JS UTF-8 兜底 | `85cacb9` + 文档 | ✅ CLOSED（`POC11` 无 `TextDecoder` 逐字节流式 UTF-8 解码通过） |

---

## 四、发版就绪状态

- **红队门禁**：✅ **PASS（`P0=0, P1=0, P2=0`）**
- **硬熔断确认**：当前所有修改仍保留在本地 `feat/v1.5.0` 分支与总仓工作区，**未执行**任何 `git push`、合并远端 `main`、打 Tag 或发布 PyPI/npm，等待用户明确批准后启动全 9 仓 / 13 包 `v1.5.0` 锁步发版。
