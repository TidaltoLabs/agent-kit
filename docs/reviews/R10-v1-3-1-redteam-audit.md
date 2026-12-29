---
title: R10 · v1.3.1 六项生产调优三轮独立红队盲审报告
type: review
status: completed
review_id: R10
version_target: v1.3.1
updated: 2026-12-30
related:
  - "[[R09-v1-3-rc2-redteam-audit]]"
  - "[[SEAMS]]"
  - "[[MIGRATION]]"
  - "[[ROADMAP]]"
---

# R10 · `v1.3.1` 六项生产调优三轮独立红队盲审报告

> **审计时间**：2026-12-30
> **审计对象**：`v1.3.1` 6 项生产调优改动域（6 个改动子仓 `feat/v1.3.1` 分支 + `agent-kit` 零 Mock 闭环 E2E 脚本）
> **Round 1 结论**：**`FAIL (P0 = 0, P1 = 5, P2 = 7)`**（只读探针复现，冻结发版并逐项修复）
> **Round 2 结论**：**`FAIL (P0 = 0, P1 = 1, P2 = 1)`**（首轮 5 P1 + 7 P2 全部独立实测清零；在 `agent-evolve@0818dcb` 修复中发现 1 项新回归 `P1-4r` 与 1 项小瑕疵 `P2-8`）
> **Round 3 结论**：**`PASS (P0 = 0, P1 = 0, P2 = 0)`**（累计 14 项发现全部独立实测清零，准予进入锁步发版阶段）

> [!NOTE]
> 本报告记录 `v1.3.1` **本地验收态**（`feat/v1.3.1` 分支，尚未 push / 打 Tag / 发版）的完整三轮独立红队盲审与验证证据。3 个无代码改动子仓（`agent-protocol`、`safe-sql`、`agent-web-demo`）维持 `v1.3.0` 基线，待波次收口时全 9 仓锁步升版发布。

---

## 一、三轮盲审演进总览

| 轮次 | 审计范围与对象 | 结论 | P0 | P1 | P2 | 关键摘要 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **Round 1**（看板 `#174`） | 6 个改动仓首提 SHA（`agent-llm@075c3db`、`agent-core@0be95a7`、`agent-plugins@216d375`、`agent-web-core@ef94ad2`、`agent-runtime@5774da4`、`agent-evolve@50ea825`） | **FAIL** | 0 | **5** | **7** | 检出首轮流式超时漏计账、局部摘要覆写丢失、零 DDL 下 `reasoningTokens` 恒 `null`、`rebuild_index()` 未清洗/自愈与嵌套 JSON 字符串漏脱敏等 5 项 P1，以及 7 项 P2 |
| **Round 2**（看板 `#186`） | 首轮修复后 6 仓 SHA（`agent-core@92d45f5`、`agent-web-core@499593e`、`agent-runtime@eabc79c`、`agent-evolve@0818dcb` 等） | **FAIL** | 0 | **1** | **1** | 首轮 5 项 P1 与 7 项 P2 独立探针复测全部通过；但 `agent-evolve@0818dcb` 自愈改写 `domain` 引发新回归 `P1-4r`，`_sanitize_three_set_dict` 清洗键碰撞覆写丢失计数（`P2-8`） |
| **Round 3**（看板 `#190`） | `agent-evolve@292f024` 增量复核与静态红线确认 | **PASS** | **0** | **0** | **0** | `P1-4r` 与 `P2-8` 实测清零，未发现回归；累计 5 初始 P1 + 7 初始 P2 + 1 新回归 P1-4r + 1 新瑕疵 P2-8 = **14 项全部清零** |

---

## 二、已验收分支与 SHA 映射

| 仓库 | 分支 | 基线（`v1.3.0`） | 演进与修复 Commit 链 | 最终验收 SHA | 改动定位 |
| --- | --- | --- | --- | --- | --- |
| `agent-llm` | `feat/v1.3.1` | `09fa0b0` | `075c3db` | **`075c3db`** | 预算只读预检、`charge_id` 幂等防双计、4 项 Token 细项累加 |
| `agent-core` | `feat/v1.3.1` | `c76cd39` | `0be95a7` → `92d45f5`（R10-fix） | **`92d45f5`** | `TraceToReplayFixtureBuilder` 与嵌套脱敏/深度循环防护/硬上限截断 |
| `agent-plugins` / `agent-eval` | `feat/v1.3.1` | `f1c7426` | `216d375` | **`216d375`** | `sanitize_verdict_markers`、`EvalSetSummary` 诊断字段与 `to_dict()` |
| `agent-web-core` | `feat/v1.3.1` | `3953975` | `ef94ad2` → `499593e`（R10-fix） | **`499593e`** | TS 评测/提案/Token 细项强类型、`reasoningTokens` 零 DDL 回落读取 |
| `agent-runtime` | `feat/v1.3.1` | `c89de3e` | `5774da4` → `eabc79c`（R10-fix） | **`eabc79c`** | `WorkerRunEventBody` 4 细项、拒 `bool`、局部摘要保留与双键单调 `max` 合并 |
| `agent-evolve` | `feat/v1.3.1` | `2dbe254` | `50ea825` → `0818dcb`（R10-fix）→ `292f024`（R10-fix2） | **`292f024`** | 6 项演进增强 + R10 两轮全部修复（`P1-1`/`P1-4`/`P1-4r`/`P2-1`/`P2-2`/`P2-3`/`P2-5`/`P2-8`） |
| `agent-kit` | `main` | `eacfa26` | `91ea089` → `6d54b8f` | **`6d54b8f`** | `scripts/e2e/test_v131_e2e.py` 六场景零 Mock 闭环 E2E 与 R10 回归断言 |

---

## 三、Round 1 逐项核验矩阵与全量问题核销台账

### 3.1 Round 1 直接通过项（无改动即 PASS）

| 审计项 | 核验结论 | 关键实测/源码证据 |
| --- | :---: | --- |
| `EvolveBudgetGuard.assert_within_budget` & `charge_id` | PASS | `==max_tokens` 与 `max_tokens=0` 均阻断且快照零突变；50 线程同 `charge_id` 去重为 50 tokens / 1 call；熔断态重放仍抛 `BudgetExceededError`；空白 `charge_id` 不误去重（`evolve_budget.py`） |
| `KEEP_BASE` `eval_summary` 完备性 | PASS | 实测含 `baseline` / `best_candidate` / `outcomes` / `token_breakdown` / `gate_verdict` / `gatePassed=False` 且 `selected_eval == baseline_eval` |
| `sanitize_verdict_markers` 零命中/防误杀 | PASS | 18 种形态（snake/kebab/camel/Pascal/大写/引号/JSON 键）全部 `ZERO_HIT`；`unrubricated` 不误伤；重叠 `a_b`/`b_c` 合并零命中；`replacement` 命中 marker 抛 `ValueError` |
| `proposal_concurrency=1` 串行与异常传播 | PASS | 实测执行顺序 `['INV_start','INV_end','DOM_start','DOM_end']`；`INV` 抛 `RuntimeError` 直接传播无死锁无吞错 |
| `SharedDiagnosisProposalGenerator` 并发/失败 | PASS | 首轮 `diagnose()` 抛错不缓存异常、无死锁；队列中次维会重试一次同 `charge_id` 诊断 |
| `split_three_sets` 互斥与确定性 | PASS | `n=0/2/9/10/15/30` 与重复 `case_id` 全部两两交集为空；反转输入顺序结果完全一致 |
| `collect_with_backfill` 游标保护 | PASS | 冷启动回填传 `cursor='old-0', persist_cursor=False`，`FileTraceCursorStore` 游标保持 `'cur-inc-99'` |
| `allowed_tools=[]` vs `None` | PASS | 实测 `None` 录 1 条，`[]` 录 0 条 |
| `proposal_helpers.py` ReDoS 与 JSON 提取 | PASS | 2000 嵌套 `<think>` 0.5 ms，50k 围栏 1.1 ms，转义引号/括号解析正确，数组严格拒收 |

### 3.2 全部 14 项发现核销台账（Round 1 → Round 2 → Round 3）

| 编号 | 发现轮次 | 级别 | 归属仓库 | 问题摘要 | 修复方式 | 修复 SHA | 最终结论 |
| --- | :---: | :---: | --- | --- | --- | --- | :---: |
| **P1-1** | R1 | P1 | `agent-evolve` | 首轮流式断流/504 超时后降档重试漏计首轮局部 `usage` 与调用次数（仅记次轮 120 tokens / 1 call） | `llm_helpers.py` 新增 `_StreamAttemptError` 捕获局部 `usage`（含无换行残帧刷新），重试或抛错前按 `f"{charge_id}:attempt{attempt_idx}"` 独立入账；`BudgetExceededError` 立即上抛终止重试 | `0818dcb` | R2 **PASS** |
| **P1-2** | R1 | P1 | `agent-runtime` | `_merge_token_breakdown` 在顶层 4 项全 `None` 时直接覆写返回 `incoming_summary`，抹除既有 `baseline` 与 `token_breakdown` | `evolve_worker_handlers.py` 以既有摘要为基底叠加新摘要，只要任一方为映射即保留合并，并对其内 Token 细项做单调 `max`；无有效细项时不强加 `token_breakdown` 键 | `eabc79c` | R2 **PASS** |
| **P1-3** | R1 | P1 | `agent-web-core` | 零 DDL 下 `EvolveRunRecord` 顶层无 `reasoningTokens`，`normalizeCheckpointConvergencePoint` 读不到 `evalSummary.token_breakdown.reasoning_tokens` 而恒返 `null` | `checkpoint-series.ts` 新增 `readReasoningTokensCandidate` 与 `toNullableNonNegativeInt`：顶层优先（`0` 与非法值不穿透），缺失时按 `acceptSnakeCase` 回落 `evalSummary.token_breakdown.reasoning_tokens` | `499593e` | R2 **PASS** |
| **P1-4** | R1 | P1 | `agent-evolve` | `ExperienceLibrary.rebuild_index()` 未清洗 `INDEX.md` 元数据字段，且存量 `entries.jsonl`/`human_reviews.jsonl`/`no_entry_log.jsonl` 脏行未自愈重写 | `library.py` 对 `INDEX.md` 全部插值字段统一 `_clean()`；新增 `_heal_jsonl_file()`（`mkstemp` + `os.replace` + symlink 防护）在 `sanitize_verdict_markers=True` 时原地原子自愈 3 份 JSONL，`INDEX.md` 亦原子写 | `0818dcb` | R2 **PASS**（引出 P1-4r） |
| **P1-5** | R1 | P1 | `agent-core` | `TraceToReplayFixtureBuilder` 对 JSON 字符串内嵌 JSON（如 `raw-token`/`PASS_WORD`）漏脱敏 | `replay_builder.py` 对剥离空白后以 `{`/`[` 开头的字符串尝试 `json.loads` 递归脱敏并规范回写（遇 NaN/Inf 回退紧凑 `json.dumps`），无变化保留原串 | `92d45f5` | R2 **PASS** |
| **P2-1** | R1 | P2 | `agent-evolve` | `TracePoolStore._assert_no_symlink` 未检查祖父/祖先目录，允许 `gp_link/sub/pool.jsonl` 穿透写入 | `trace_pool.py` 保留原始 `..` 分段并逐级检查目标与全部祖先目录（仅排除 macOS 系统顶层软链 `/var`/`/tmp`/`/etc`） | `0818dcb` | R2 **PASS** |
| **P2-2** | R1 | P2 | `agent-evolve` | 外部注入 `follow_redirects=True` client 时跨域 302 未被拦；`timeout_sec` 未拒绝 `NaN`/`Inf` | `llm_helpers.py` 以 `math.isfinite` 校验 `timeout_sec > 0`；发送时强制 `follow_redirects=False`，叠加 `assert_same_origin(self._base_origin, resp.url)` 并拒收 3xx | `0818dcb` | R2 **PASS** |
| **P2-3** | R1 | P2 | `agent-evolve` | 归档 `EVIDENCE.md` 与 `eval_report.json` 未用 `extra_verdict_markers` 清洗 `rationale` 与动态字段 | `_summary_helpers.py` 使用透传的 `markers`（含 `DEFAULT_VERDICT_MARKERS` 与 `extra_verdict_markers`）清洗 `rationale`、`gate_verdict.reasons`、`failure_breakdown`、`sample_notes`、`validation_errors` | `0818dcb` | R2 **PASS**（引出 P2-8） |
| **P2-4** | R1 | P2 | `agent-core` | 1200 层嵌套 JSON 与循环 dict 抛 `RecursionError`；`max_output_chars=15` 截断后长度超长 14 字符 | `replay_builder.py` 增加 `max_depth=32` 与活动栈 `seen`（共享 DAG 放行、循环返 `"[CIRCULAR]"`、超深返 `"[DEPTH_LIMITED]"`）；新增 `_truncate_output` 确保总长严格 `<= max_output_chars` | `92d45f5` | R2 **PASS** |
| **P2-5** | R1 | P2 | `agent-evolve` | `DEFAULT_SENSITIVE_TRACE_KEYS` 精确匹配遗漏 9 项常见敏感键 | `trace_source.py` 增补 `client_secret`、`private_key`、`x_api_key`、`set_cookie`、`id_token`、`auth_token`、`session_id`、`dsn`、`raw_token`（`forbidden_keys=()` 默认零破坏） | `0818dcb` | R2 **PASS** |
| **P2-6** | R1 | P2 | `agent-runtime` | `WorkerRunEventBody` 未拒 `bool`（`True` 强转为 `1`）；`eval_summary["tokenBreakdown"]` 与 `token_breakdown` 双键未合并 | `evolve_schemas.py` 新增 `mode="before"` 校验拒绝 `bool`（返 HTTP 422）；`_extract_and_merge_breakdown` 识别双键做单调 `max` 合并并统一收口写入 `token_breakdown`，移除 `tokenBreakdown` 别名 | `eabc79c` | R2 **PASS** |
| **P2-7** | R1 | P2 | `agent-web-core` | `CheckpointEvalSummary` TS 类型缺显式声明 `tool_error_rate`/`avg_steps`/`tokens_used`/`cost_usd`/`gate_verdict` | `checkpoint-types.ts` 显式补齐上述字段及对应驼峰形式（`tokensUsed`/`costUsd`/`gateVerdict`） | `499593e` | R2 **PASS** |
| **P1-4r** | R2 | P1 | `agent-evolve` | `_heal_jsonl_file` 清洗改写 JSON 内的 `"domain"` 字段（如 `rubric_check` → `[verdict_term]_check`），重启后 `_load_checkpoint_domain_index()` 读入非法域，导致 `record_human_review()` 抛 `ValueError` | `library.py` 的 `_load_checkpoint_domain_index()` 跳过 symlink 与非法目录名，仅信任通过校验的 `domain_dir.name`；`record_human_review()` 校验缓存域，非法则安全回落 `"general"` | `292f024` | R3 **PASS** |
| **P2-8** | R2 | P2 | `agent-evolve` | `_sanitize_three_set_dict()` 字典推导式对清洗后碰撞的 `failure_breakdown` 键覆写丢失计数（`2` 与 `3` 覆写为 `3`） | `_summary_helpers.py` 改为累加计数：`cleaned_fb[safe_k] = cleaned_fb.get(safe_k, 0) + v`（`err_SK1: 2, err_SK2: 3` → `err_[verdict_term]: 5`） | `292f024` | R3 **PASS** |

> 经 Round 3 核验，全部 14 项问题均已在独立 `/tmp` 探针与零 Mock 闭环 E2E 中复现清零。

---

## 四、六场景闭环 E2E 与回归门禁证据

### 4.1 `scripts/e2e/test_v131_e2e.py`（提交 `91ea089` + `6d54b8f`）

在隔离环境 `/tmp/agent-kit-1.3.1-e2e-venv`（安装全部最新重打 wheel）执行 **exit `0`**，6 个零 Mock 端到端场景全部 `"status": "ok"`：

| 场景 | 验证目标 | 关键实测证据 |
| :---: | --- | --- |
| **1** | 摘要统一与归档脱敏 | `KEEP_BASE` 输出完整 `eval_summary`（`baseline`/`best_candidate`/`outcomes`/`token_breakdown`/`failure_breakdown`/`sample_notes`），顶层三集得分维持基线（`diag: 0.5, regression: 0.8, holdout: 0.7`）；`PROMOTE_CANDIDATE` 归档过 `CheckpointArchiver.verify()` 且 `EVIDENCE.md` 零裁决敏感词 |
| **2** | 预算守卫、Worker 上报与零 DDL 合并 | `EvolveBudgetGuard` 只读预检与多线程 `charge_id` 防双计通过；真实 `EvolveWorker -> RestStageReporter(HMAC) -> FastAPI ASGITransport + SQLite` 闭环验证：局部 `eval_summary={"note":"partial"}` 保留既有 `baseline` 与 `token_breakdown`（`partial_summary_preserved=true`）；`tokenBreakdown` + `token_breakdown` 双键单调 `max` 合并为 `{"prompt_tokens": 250, "completion_tokens": 160, "cached_tokens": 50, "reasoning_tokens": 45}` 并移除别名；`prompt_tokens=true` 返 HTTP `422`；终态不可覆写 |
| **3** | 串行提案、共享诊断与 LLM 客户端防护 | `proposal_concurrency=1` 严格 `INV -> DOM`（`peak_concurrency=1`）；`SharedDiagnosisProposalGenerator` 单次诊断挂账（`diagnose_call_count=1`）；`OpenAiCompatEvolveClient` 流式解析 `reasoning_tokens`/`cached_tokens`、504 单次降档（`always_504_single_downgrade=["xhigh","high"]`）按 attempt 计次（`calls_used == 2`, `tokens_used=165, cached_tokens=24, reasoning_tokens=19`）；首轮流式收到局部 usage 后 `ReadTimeout` 计账 `{"calls_used": 2, "tokens_used": 180}`；`timeout_sec=NaN` 拒绝与跨域 302 阻断（`cross_origin_redirect_blocked=true`）；`strip_think_blocks`/`extract_json_object`/`apply_surgical_prompt_edits` 闭环通过 |
| **4** | 样本池、互斥切分与游标保护 | `TracePoolStore` 原子写、高信号淘汰与祖父目录 symlink 拦截通过；`split_three_sets` 跨轮确定性互斥且 `holdout_count=10`；`collect_with_backfill` 冷启动 `persist_cursor=False` 保留磁盘游标 `"cur-100"` 且跳过零 Token 样本 |
| **5** | 经验库防自锁自愈与敏感键过滤 | 脏元数据（`rubric_check`/`ckpt-pass-rate-2`/`ep-golden-answer-1`）与脏摘要 JSONL 经 `rebuild_index()` 后 `INDEX.md` 脱敏、JSONL 原地原子自愈且无 `.tmp` 残留，`build_evidence_tree()` 零 `LeakageError`（`evidence_tree_zero_leakage=true`）；`DEFAULT_SENSITIVE_TRACE_KEYS` 新增 9 项敏感键与 `SQL_BI_FORBIDDEN_TRACE_KEYS` 组合过滤生效 |
| **6** | 离线回放夹具构建与 Fail-Closed 回放 | `agent_evolve` 再导出的 `TraceToReplayFixtureBuilder` 验证白名单、嵌套 JSON 字符串脱敏（`nested_json_redacted=true`）、1200 层嵌套/循环引用零 `RecursionError`（`deep_and_circular_safe=true`）、`max_output_chars=80` 严格硬上限截断（`truncated_len=80`, `sha256="87f5bfb379123aafdf85fc8d282bd94c122b2559ba85c3c7dff39eaf92d703b9"`）；`ToolRecordReplayInterceptor(on_miss=fail_closed)` 零调真实 handler（`real_handler_calls=0`），未命中返 `REPLAY_FIXTURE_MISS` |

### 4.2 其他跨仓与总仓门禁快照

| 门禁 / 测试套 | 结果 / 退出码 | 关键数据 |
| --- | :---: | --- |
| `scripts/e2e/test_v13_rc2_closed_loop_e2e.py --min5-venv /tmp/agent-kit-1.3.1-min5-venv` | exit `0` | `r09_regressions_passed=7`, `ga_http_regressions_passed=5`, `real_handler_calls=0`, `contract_suite_passed=true`, `leaked_modules=[]` |
| `node scripts/contract-check.mjs` | exit `0` | Schema `v1.1.0`，73 条夹具与 5 项归约双端一致性校验全部通过 |
| `node scripts/status.mjs` | exit `0` | 6 改动仓位于干净 `feat/v1.3.1`，其余 3 仓干净 `main` |
| `node scripts/version-matrix.mjs --strict` | exit `0` | `[P1-15 门禁通过]` |
| `agent-web-core`（`@499593e`） | PASS | `vitest` 16/16 文件、139/139 用例（Lines `95.21%`），`pack-verify` `ESM consumer smoke OK` |
| `agent-runtime` 3 包（`@eabc79c`） | PASS | 主包 `130 passed`（`86.89%`）、`fastapi` `68 passed`（`87.68%`）、`sqlalchemy` `56 passed`（`90.63%`），`ruff`/`mypy` 全绿 |
| `agent-core`（`@92d45f5`） | PASS | `280 passed`（`91.17%`，`replay_builder.py` `95%`），`ruff`/`mypy`（85 files）全绿 |
| `agent-evolve`（`@292f024`） | PASS | `52 passed`（`89.11%`，`library.py` `90%`、`_summary_helpers.py` `97%`），`ruff`/`mypy --strict`（14 files）全绿 |

---

## 五、架构静态红线核验证据

| 静态红线 | 核验结果 | 实测细节 |
| --- | :---: | --- |
| **PEP 420 原生命名空间包** | **PASS** | 全 7 个 Python 子仓 `src/tidaltolabs/__init__.py` 违例数 **`0`** |
| **`agent-runtime` 零 `getattr`** | **PASS** | `agent-runtime/src` 与 `packages/agent-runtime-fastapi/src` AST `getattr` 调用数 **`0`** |
| **`agent-evolve` 无 `uv.lock`** | **PASS** | `repos/agent-evolve/uv.lock` 不存在（`False`） |
| **`agent-evolve` `min5` 零泄漏** | **PASS** | `/tmp/agent-kit-1.3.1-min5-venv` 导入 `tidaltolabs.agent_evolve` 实测 `{"namespace_file_is_none": true, "leaked": []}`，零加载 `sqlalchemy` / `fastapi` / `uvicorn` / `tidaltolabs.agent_runtime` / `tidaltolabs.safe_sql` |
| **`agent-core` `__all__` 完整性** | **PASS** | `len(__all__) == 80`，去重后 `unique == 80` |
| **源码文件体积（`< 800 LOC`）** | **PASS** | `agent-evolve` 全 `src/` 最大文件为 `engine.py`（**796 LOC**）；其余核心改动文件：`trace_source.py` 666 LOC、`replay_builder.py` 536 LOC、`library.py` 457 LOC、`evolve_worker_handlers.py` 452 LOC、`llm_helpers.py` 425 LOC、`trace_pool.py` 347 LOC、`_summary_helpers.py` 282 LOC、`evolve_schemas.py` 217 LOC |

---

## 六、收口结论

`agent-kit v1.3.1` 6 项生产调优经 **R10 三轮独立只读红队盲审**达成 **`PASS (P0 = 0, P1 = 0, P2 = 0)`**，6 场景零 Mock 闭环 E2E 与全部架构静态红线均核验通过，准予推进全 9 仓锁步升版与发版收口。
