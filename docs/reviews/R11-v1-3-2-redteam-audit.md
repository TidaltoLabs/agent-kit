---
title: R11 · v1.3.2 生产反馈修复与增强四轮独立红队盲审报告
type: review
status: completed
review_id: R11
version_target: v1.3.2
updated: 2026-12-30
related:
  - "[[R10-v1-3-1-redteam-audit]]"
  - "[[SEAMS]]"
  - "[[MIGRATION]]"
  - "[[ROADMAP]]"
---

# R11 · `v1.3.2` 生产反馈修复与增强四轮独立红队盲审报告

> **审计时间**：2026-12-30
> **审计对象**：`v1.3.2`（1 项 P0 确定性 Bug 修复 + 3 项 P1 工程增强 + `agent-web-demo` 1 行 CI 抖动修复），涵盖 4 个改动子仓 `feat/v1.3.2` 分支与 `agent-kit` 零 Mock 闭环 E2E 脚本 `scripts/e2e/test_v132_e2e.py`
> **Round 1 结论**：**`FAIL (P0 = 0, P1 = 3, P2 = 5)`**（`agent-core`/`agent-web-core`/`agent-web-demo` 均 0 缺陷；全部 8 项位于 `agent-evolve@99e4e25`）
> **Round 2 结论**：**`FAIL (P0 = 0, P1 = 1, P2 = 3)`**（Round 1 全部 8 项已闭合；对抗性增补测试在 `agent-evolve@e2fac0e` 新检出 1 P1 + 3 P2）
> **Round 3 结论**：**`FAIL (P0 = 0, P1 = 1, P2 = 2)`**（Round 2 3 项 P2 已闭合；`raw_decode` 嵌套非法对象仍呈 `O(n²)` 并检出 `RecursionError` 与反引号 info string 两项 P2）
> **Round 4 结论**：**`PASS (P0 = 0, P1 = 0, P2 = 1)`**（全部 P0/P1 与 Round 3 三项全部独立实测闭合，唯一存量非阻塞 P2 登记至后续优化）

---

## 一、四轮盲审演进总览

| 轮次 | 审计范围与 SHA | 结论 | P0 | P1 | P2 | 关键摘要 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **Round 1**（看板 `#223`） | `agent-core@3c6fcc4`、`agent-web-core@6ff5780`、`agent-web-demo@8c883ee`、`agent-evolve@99e4e25` | **FAIL** | 0 | **3** | **5** | 仅 `agent-evolve` 检出 Path 3 吞 JSON 字符串内 `<think>`、`_THINK_TAG_RE` ReDoS、老宿主伪统计及 5 项 P2 |
| **Round 2**（看板 `#227`） | `agent-evolve@e2fac0e`（增量 `99e4e25..e2fac0e`）+ 伴随 3 仓复核 | **FAIL** | 0 | **1** | **3** | Round 1 8 项全闭合；新增 `_find_balanced_json_object` `O(n²)`、非 JSON 围栏、`hit_rate=10**400` 溢出、属性引号 `>` 截断 |
| **Round 3**（看板 `#231`） | `agent-evolve@5386d54`（增量 `e2fac0e..5386d54`）+ 伴随 3 仓抽查 | **FAIL** | 0 | **1** | **2** | Round 2 3 项 P2 全闭合；残留 `raw_decode` 嵌套非法对象 `O(n²)`、`RecursionError` 穿透及 info string 含反引号 |
| **Round 4**（看板 `#235`） | `agent-evolve@c4da26f`（增量 `5386d54..c4da26f`）+ 卫生门禁 | **PASS** | **0** | **0** | **1** | Round 3 3 项全闭合（`n=8000` 由 `951.52ms` 降至 `3.96ms` / `1.94x`）；仅存 1 项既有 CPython `linecol()` 非阻塞 P2 |

---

## 二、已验收分支与 SHA 映射

| 仓库 | 分支 | 基线（`v1.3.1`） | 演进与修复 Commit 链 | 最终验收 SHA | 改动摘要 |
| --- | --- | --- | --- | --- | --- |
| `agent-core` | `feat/v1.3.2` | `9376b52` | `3c6fcc4` | **`3c6fcc4`** | `ToolRecordReplayInterceptor.stats_dict()`、`_rollback_cut_for_markers` 防切碎 `[REDACTED]` 等哨兵、`len(__all__) == 80` |
| `agent-web-core` | `feat/v1.3.2` | `babf32f` | `6ff5780` | **`6ff5780`** | `EvolveReplayStats` 根导出、`EvolveOutcomeSummary` 与 `CheckpointEvalSummary` 补齐 `replayStats`/`replay_stats`/`candidate` |
| `agent-web-demo` | `feat/v1.3.2` | `f087e2c` | `8c883ee` | **`8c883ee`** | `tests/m49_checkpoint_observability.test.ts` 限定 `toFake: ["setTimeout", "clearTimeout"]` 消除 CI 抖动 |
| `agent-evolve` | `feat/v1.3.2` | `344c3b2` | `99e4e25` → `e2fac0e` → `5386d54` → `c4da26f` | **`c4da26f`** | P0-1 `<think>` 四段/线性解析、P1-1 SSE `reasoning_content`/`finish_reason`/`service_tier`/JSON 回退、P1-2 `replay_stats` 递归冻结与白名单/Markdown 归档、P1-3 `NETWORK_PRIVACY_TRACE_KEYS` 及 R11 全轮加固（`engine.py` 797 LOC） |
| `agent-kit` | `main` | `dc1928b` | `2975f10` | **`2975f10`** | `scripts/e2e/test_v132_e2e.py` 四大场景零 Mock 闭环 E2E |

---

## 三、全量问题核销台账（Round 1 → Round 4）

| 编号 | 发现轮次 | 级别 | 文件 | 问题摘要 | 修复提交 | 核销状态 |
| --- | :---: | :---: | --- | --- | :---: | :---: |
| **P1-1** | R1 | P1 | `proposal_helpers.py` | Path 3 `strip_think_blocks` 吞字段/篡改 JSON 字符串内 `<think>` 字面量（Repro A/B/C） | `e2fac0e` | R2 **已闭合** |
| **P1-2** | R1 | P1 | `proposal_helpers.py` | `_THINK_TAG_RE` 对 `"<think " * 15000` 呈 `O(n²)` 回溯（`303.01 ms`） | `e2fac0e` | R2 **已闭合**（`0.004 ms`） |
| **P1-3** | R1 | P1 | `engine.py` | 老宿主未接受 `replay_interceptor` 形参时仍回填全 0 伪统计 | `e2fac0e` | R2 **已闭合**（`replay_passed` 门控） |
| **P2-1** | R1 | P2 | `proposal_helpers.py` | `<think/>` 自闭合与 `<think-box>` 误匹配 | `e2fac0e` | R2 **已闭合** |
| **P2-2** | R1 | P2 | `proposal_helpers.py` | 围栏字符串内含 ```` ``` ```` 截断致后续列表围栏误抛 `list` | `e2fac0e` | R2 **已闭合** |
| **P2-3** | R1 | P2 | `_summary_helpers.py` | `hit_rate` 缺 `[0, 1]` 边界、`on_miss` 与 `fixture_sha256` 缺格式校验 | `e2fac0e` | R2 **已闭合** |
| **P2-4** | R1 | P2 | `_summary_helpers.py` | 工具列表先切片后过滤、截断劈断 `[verdict_term]`、`EVIDENCE.md` 换行/反引号注入 | `e2fac0e` | R2 **已闭合** |
| **P2-5** | R1 | P2 | `target.py` | `ProbeResult.replay_stats` 浅冻结可被嵌套容器变异 | `e2fac0e` | R2 **已闭合**（递归冻结） |
| **P1-N1** | R2/R3 | P1 | `proposal_helpers.py` | 未闭合 `{`/字符串与嵌套非法对象 `raw_decode` 呈 `O(n²)`（`11.46s` → `951.52ms`） | `5386d54` + `c4da26f` | R4 **已闭合**（`n=8000` **`3.96 ms` / `1.94x`**） |
| **P2-N1** | R2 | P2 | `proposal_helpers.py` | 非 JSON 代码围栏未跳过且闭围栏反引号错位配对 | `5386d54` | R3 **已闭合** |
| **P2-N2** | R2 | P2 | `_summary_helpers.py` | `hit_rate=10**400` 触发 `OverflowError` | `5386d54` | R3 **已闭合** |
| **P2-N3** | R2 | P2 | `proposal_helpers.py` | `<think>` 属性引号内含 `>` 及 `</think>` 提前截断标签 | `5386d54` | R3 **已闭合** |
| **P2-R3-1** | R3 | P2 | `proposal_helpers.py` | 超深 JSON/围栏 `json.loads`/`raw_decode` 穿透 `RecursionError` | `c4da26f` | R4 **已闭合**（全部转受控 `ValueError`） |
| **P2-R3-2** | R3 | P2 | `proposal_helpers.py` | `_match_fence_open` 未排除 info string 含反引号及行内代码段误吞 | `c4da26f` | R4 **已闭合** |
| **P2-R4-1** | R4 | P2 | `proposal_helpers.py:483` | 多独立坏块触发 CPython `JSONDecodeError.linecol()` `O(n²)`（`n=8000` 约 `165 ms`，存量行为非回退） | 延后登记 | **非阻塞留待后续**（可切 `scan_once`） |

---

## 四、关键验证与卫生门禁证据

- **跨仓 E2E 与契约（均基于 `c4da26f` + `agent-core@3c6fcc4` 新构 wheel）**：
  - `scripts/e2e/test_v132_e2e.py`：4 大场景全部 `"status": "ok"`（exit `0`）
  - `scripts/e2e/test_v131_e2e.py`：6 大场景全部 `"status": "ok"`（exit `0`）
  - `node scripts/contract-check.mjs`：Schema `v1.1.0` + 73 条夹具 + 5 项严格校验一致通过（exit `0`）
  - 最小隔离 `agent-evolve` 哨兵：零泄漏 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql`，`tidaltolabs.__file__ is None`
- **子仓单测与静态检查**：
  - `agent-core@3c6fcc4`：`293 passed`（覆盖率 `91.20%`），`ruff`/`mypy` 全绿，`len(__all__) == 80`
  - `agent-web-core@6ff5780`：`143/143 passed`，`typecheck`/`build` 全绿
  - `agent-web-demo@8c883ee`：抖动用例连跑 3 次稳定通过，`46/46 passed`，`build` 全绿
  - `agent-evolve@c4da26f`：`73 passed`（覆盖率 `89.76%`），`ruff` 全绿，`mypy src tests/test_v132_enhancements.py` 全绿，`engine.py` = `797 LOC`（`< 800`），无 `uv.lock`，无 `src/tidaltolabs/__init__.py`
- **Round 4 关键性能实测**：
  - `'{"x": ' * n + 'bad' + '}' * n`：`n=4000` `2.04 ms` → `n=8000` `3.96 ms`（缩放比 `1.94x`，`raw_decode` 仅调用 1 次）
  - `{"outer": {"inner": 1}, bad}` → `{'inner': 1}`；`{"bad": x, "good": {"ok": 1}}` → `{'ok': 1}`；`{"a": 1, {"b": 2}}` → `{'b': 2}`
  - `"[ " * 20000` / `'{"a": ' * 10000 + '1' + '}' * 10000` / `'{"x": ' * 12000 + 'bad' + '}' * 12000` / 围栏 12k 对象与数组：零 `RecursionError`，全部抛出受控 `ValueError`

---

## 五、非阻塞备注（后续小版本可选优化）

1. **`P2-R4-1`**：`proposal_helpers.py` 后续可将多独立坏块处 `raw_decode` 替换为 `JSONDecoder.scan_once` 以消除 CPython `linecol()` 在 `n >= 4000` 独立坏块时的 `O(n²)`（`n=8000` 可从 `~165 ms` 降至 `~1.1 ms`）。
2. **`ToolReplayFixture` 跨维度共享状态**：`EvolveEngine._evaluate_single_dimension` 当前让 `INV`/`DOM` 共享同一个 `self.config.replay_fixture` 实例；若宿主仅提供单条同键轨迹，次维度探针会因 FIFO 已消费而报 `REPLAY_FIXTURE_MISS`。本版保持既有状态语义零意外变更，建议后续评估按维度提供克隆选项。
3. **去 PVC 存储端口化（P2）**：`ExperienceLibrary`、`FileTraceCursorStore`、`TracePoolStore` 远端存储抽象继续留入 `v1.4.0` 专项规划。
