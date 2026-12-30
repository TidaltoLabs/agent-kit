# R13：`TidaltoLabs/agent-kit v1.4.1` 独立只读红队盲审报告

- **日期**：2026-12-30
- **版本候选**：`v1.4.1`（✅ 已随全 9 仓 / 13 公开包锁步正式发布 GA，Tag `v1.4.1`）
- **最终结论**：**`PASS（P0 = 0, P1 = 0）`**（两路独立只读盲审，共 2 轮对抗复审）
  - Python 侧（`audit141-py`）：Round 1 `FAIL (P0=0, P1=2, P2=7)` → 修复核销 → Round 2 **`PASS (P0=0, P1=0)`**（3 条非阻塞 P2 边角备注）
  - Web/TS 与文档侧（`audit141-web`）：Round 1 `FAIL (P0=0, P1=3, P2=4)` → 修复核销 → Round 2 **`PASS (P0=0, P1=0)`**（1 条非阻塞 P2 边角备注）

---

## 一、审计范围与独立性

| 审计员 | 独立写权 | 审查范围 | 最终 commit |
| --- | --- | --- | --- |
| `audit141-py` | 严格只读（未参与编码） | `repos/agent-plugins/packages/agent-eval` (`three_set_gate.py`, `runmark.py`, tests) | `1f79892`（原 `f841176`） |
| `audit141-py` | 严格只读（未参与编码） | `repos/agent-runtime` (`_evolve_service_helpers.py`, `evolve_services.py`, tests) | `9cf0bfe`（原 `8745947`） |
| `audit141-py` | 严格只读（未参与编码） | `repos/agent-evolve` (F2/F3/F4、`_json_scan_helpers.py`, tests) | `e967dbb`（原 `cc91c99`） |
| `audit141-py` | 严格只读（未参与编码） | `scripts/e2e/test_v141_e2e.py` | 已更新并全绿 |
| `audit141-web` | 严格只读（未参与编码） | `repos/agent-web-core` (`checkpoint-series.ts`, `evolve-diagnostics.ts`, `evolve-narrative.ts`, `index.ts`, tests) | `1da3e93`（原 `4995cf6` / `034b34f`） |
| `audit141-web` | 严格只读（未参与编码） | 总仓 `ROADMAP.md`、`docs/MIGRATION.md`、`docs/SEAMS.md` | 工作区已更新 |

---

## 二、Round 1 发现与 Round 2 核销矩阵

### A. Python 侧（`audit141-py`）— 2 P1 + 7 P2 全部闭环

| 编号 | 级别 | 位置 | 问题描述 | 修复commit / 核销结果 |
| --- | --- | --- | --- | --- |
| `PY-P1-1` | P1 | `agent-evolve/llm_helpers.py` | `normalize_openai_compat_url` 漏拦 `endpoint_path` 单层编码（`%2e%2e`/`%2f`/`%5c`）与 `base_url` 双重编码（`%252e%252e`），且反代子路径完整 URL 不幂等 | `e967dbb`：**PASS**（循环 `unquote` 至收敛上限 8 轮并拦截 `%2e`/`%2f`/`%5c`/`%25`/`%00`/控制符；补齐 `base_path.endswith(ep)` 与 `ep == "/v1"` 幂等） |
| `PY-P1-2` | P1 | `agent-evolve/evaluator.py` | `on_judge_error="ungraded"` 下部分漏评样本被静默剔除出分母导致 `pass_rate` 虚高绕过 `ThreeSetGate` | `e967dbb`：**PASS**（只要 `ungraded_count > 0` 即返 `pass_rate=None, passed_count=None, sample_size=len(cases)`，触发 `reject_ungraded`） |
| `PY-P2-1` | P2 | `agent-eval/three_set_gate.py` | `from_suite_report`/`from_baseline` 空集仍返回 `0.0`；`__post_init__` 未禁 `sample_size==0` 非空 `pass_rate` 及 `passed_count > sample_size` | `1f79892`：**PASS** |
| `PY-P2-2` | P2 | `agent-evolve/_state_core.py`, `_state_adapters.py`, `_state_bridges.py` | UTF-8 BOM、非 `code` 错误信封（`statusCode`/`detail`/`status+message`）、`x-ndjson`/`text/plain` 单行信封及 `experience_library` 漏防 | `e967dbb`：**PASS**（统一 `utf-8-sig`、扩展错误信封识别并零误杀合法扩展字段、`StateStoreExperienceLibrary` 抛 `EvolveStateDecodeError`） |
| `PY-P2-3` | P2 | `agent-evolve/trace_source.py` | `save_cursor` 自身异常时 `finally` 重复提交；未将初始游标预置 `seen_cursors` | `e967dbb`：**PASS** |
| `PY-P2-4` | P2 | `agent-evolve/llm_router.py` | `complete()` 直传参数未校验；`extra_body={"top_p": None}` 下发 `top_p: null` | `e967dbb`：**PASS**（严格校验直传参数及非空 `extra_body["top_p"]`；`None` 自动 `pop`） |
| `PY-P2-5` | P2 | `agent-runtime/evolve_services.py` | 存量 `awaiting_review`（`finished_at=None`）收到乱序旧阶段事件时写入早于 `started_at` 的 `finished_at` | `9cf0bfe`：**PASS**（限定 `event.stage in WORKER_COMPLETION_EVOLVE_STAGES`） |
| `PY-P2-6` | P2 | `agent-evolve/_json_scan_helpers.py` | `_try_parse_fence_dict` 未同步开启 `reraise_recursion=False` | `e967dbb`：**PASS** |
| `PY-P2-7` | P2 | `scripts/e2e/test_v141_e2e.py` | 场景 1 固化旧 `reject_multiple` 断言 | 已更新为全/部分 ungraded → `reject_ungraded`：**PASS** |

### B. Web/TS 与文档侧（`audit141-web`）— 3 P1 + 4 P2 全部闭环

| 编号 | 级别 | 位置 | 问题描述 | 修复commit / 核销结果 |
| --- | --- | --- | --- | --- |
| `WEB-P1-1` | P1 | `agent-state/src/evolve-narrative.ts` | `aggregateOutcomeReplayStats` 漏计 `replayStats: null` 项、混合缺失 `hits`/`misses` 丢弃低 `hitRate`、重算忽略矛盾显式低 `hitRate` | `1da3e93`：**PASS**（全部严格 Fail-Closed 并兼容原始 `snake_case`） |
| `WEB-P1-2` | P1 | `agent-state/src/evolve-narrative.ts` | `deltas` 回退链穿透显式 `null`（破坏 F2 `null != 0`） | `1da3e93`：**PASS**（`candidate[setName]` / `evalView[setName]` 对象存在时锁定其 `passRate`） |
| `WEB-P1-3` | P1 | `agent-state/src/evolve-diagnostics.ts`, `evolve-narrative.ts` | `evalView.decision === "PROMOTE_CANDIDATE"` 未透传为死路径 | `1da3e93`：**PASS** |
| `WEB-P2-4` | P2 | `agent-state/src/evolve-diagnostics.ts` | `flattenThreeSetDiagnostics` 未防御手工传入的 `Infinity`/`NaN`/`-2`/`1.5`/`"4"` | `1da3e93`：**PASS**（严格 `typeof === "number" && Number.isSafeInteger && >= 0`） |
| `WEB-P2-5` | P2 | `agent-state/src/evolve-narrative.ts` | `buildDeltaItem` 未限制 `[0, 1]`；`highReasoningRatioThreshold: null` 静默回退 `0.5` | `1da3e93`：**PASS** |
| `WEB-P2-6` | P2 | `agent-state/src/evolve-diagnostics.ts` | `parseEvolveReplayStats({ missed_tools: [123] })` 返回 `[]` 而非 `null` | `1da3e93`：**PASS** |
| `WEB-P2-7` | P2 | `docs/MIGRATION.md`, `docs/SEAMS.md` | FastAPI 示例 `message: None` 转 `"None"`；`SEAMS.md` 未注 `probe_temperature`/`probe_top_p` 仅透传 `ProbeLlmSlotConfig` | 已更新：**PASS** |

---

## 三、非阻塞 P2 边角备注（留待后续按需收紧）

1. `agent-evolve/llm_helpers.py`：`_assert_safe_url_path_text` 仍放行 Tomcat 分号穿越片段 `'/v1/..;/admin'` 与 `'/v1/%2e%2e%3b/admin'`（内部 LLM 网关低风险）。
2. `agent-evolve/_state_adapters.py`：`json_expected` 分支仅检查 `ctype.endswith("json")`，若网关以 `text/plain` 返回错误信封将透传至上层 JSON 解码器。
3. `agent-evolve/llm_router.py`：`extra_body={"top_p": None}` 被 `pop` 后仍会被后续槽位默认 `top_p` 填充（不发 `null`；若需“显式 `None` 取消默认”，可另加布尔标志）。
4. `agent-state/src/evolve-narrative.ts`：多条 outcome 全部 `realHandlerCalls === 0` 且 1 条 `misses: 0`、另 1 条 `misses: null` 时，可进一步要求 `allHaveMisses` 才透传 `misses: 0`。

---

## 四、真实验证与门禁证据汇总

- **`agent-plugins/packages/agent-eval`（`1f79892`）**：`pytest --cov` **55 passed / 88.79%**，`ruff` / `mypy`（33 files）/ PEP 420 / 零 `agent-runtime` 隔离全绿。
- **`agent-runtime`（`9cf0bfe`）**：主包 **145 passed / 85.66%**、SA **59 passed**、FastAPI **71 passed**，`ruff` / `mypy`（106 files）/ 零 `getattr` / PEP 420 / 单文件 `< 800 LOC` 全绿。
- **`agent-evolve`（`e967dbb`）**：`pytest --cov` **114 passed / 88.21%**，`ruff` / `mypy src`（32 files）/ PEP 420 / 零 `uv.lock` / 隔离导入 / 全 `src/` `< 800 LOC` 全绿。
- **`agent-web-core`（`1da3e93`）**：`vitest run` **20/20 文件、181/181 用例**，`typecheck` 与 `build` 全绿。
- **跨仓 E2E 与契约检查**：
  - `scripts/e2e/test_v141_e2e.py`：**5/5 PASSED**（含全/部分 ungraded → `reject_ungraded` 与真实 Python → Node `@tidaltolabs/agent-state` 联调）
  - `scripts/e2e/test_v140_e2e.py -k "scenario_1 or scenario_2 or scenario_3"`：**3/3 PASSED**
  - `scripts/e2e/test_v132_e2e.py`：**OK**
  - `scripts/e2e/test_v131_e2e.py`：**OK**
  - `node scripts/contract-check.mjs`：**73/73 + 5/5 PASSED**
  - `examples/minimal_host_evolve_adapter.py`：`190 LOC`，`--check-config` 退出码 `0`
  - 最小隔离 venv（`agent-evolve` 零反向泄漏 + PEP 420）：`MIN_EVOLVE_ISOLATION_OK EvolveStateDecodeError`
