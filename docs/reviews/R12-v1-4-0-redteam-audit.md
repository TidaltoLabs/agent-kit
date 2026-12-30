---
title: R12 · v1.4.0 独立多轮红队盲审报告（全票 PASS）
type: review
status: passed
review_id: R12
updated: 2026-12-30
related:
  - "[[A13-v1-4-harness-framework-consolidation]]"
  - "[[SEAMS]]"
  - "[[MIGRATION]]"
  - "[[ROADMAP]]"
---

# R12 · `v1.4.0` 独立多轮红队盲审报告

- **审计对象**：`TidaltoLabs/agent-kit v1.4.0`（`A13` + 方案 1 A 刀 6 项硬耦合解耦 + `P2-R4-1` + Demo `fast-check` 偶发修复），覆盖 6 个改动子仓（`agent-core`、`agent-runtime` 3 包、`agent-plugins/packages/agent-eval`、`agent-web-core`、`agent-evolve`、`agent-web-demo`）、最小宿主示例 [minimal_host_evolve_adapter.py](../../examples/minimal_host_evolve_adapter.py) 与跨仓闭环 E2E [test_v140_e2e.py](../../scripts/e2e/test_v140_e2e.py)。
- **审计方式**：每轮独立只读红队 Worker 分域（Runtime/Core/Eval、`agent-evolve`、WebCore/Demo）执行源码审阅 + 隔离 venv/Node/happy-dom 真实 PoC 攻击复现。
- **终局裁决**：**全票 `PASS（P0 = 0, P1 = 0）`**（三域终审分别为 `r12-r2-runtime` `PASS 0/0/2`、`r12-r2-web` `PASS 0/0/7`、`r12-r4-evolve` `PASS 0/0/0`）。

---

## 一、各轮裁决总览

| 域 | Round 1 | Round 2 | Round 3 | Round 4 | 终审代码基线（`feat/v1.4.0`） |
| --- | --- | --- | --- | --- | --- |
| **Runtime / Core / Eval** | `FAIL (0 / 5 / 7)` | **`PASS (0 / 0 / 2)`** | — | — | `agent-core @ a9e6d4f`、`agent-runtime @ d5120f0`、`agent-eval @ d3e00d4` |
| **WebCore / Demo** | `FAIL (0 / 6 / 7)` | **`PASS (0 / 0 / 7)`** | — | — | `agent-web-core @ c94c6fa`、`agent-web-demo @ 95c5405` |
| **`agent-evolve` / E2E** | `FAIL (3 / 7 / 10)` | `FAIL (0 / 2 / 4)` | `FAIL (0 / 1 / 3)` | **`PASS (0 / 0 / 0)`** | `agent-evolve @ 211c21c`（+ `test_v140_e2e.py` 已加固） |

> 累计在发版前捕获并经 PoC 核销 **3 项 P0、21 项 P1 与 27+ 项 P2**（含 1 项 Demo `htmlSanitizer.ts` 畸形属性名 mXSS 加固缺口与 1 项 `O(n²)` 反斜杠 ReDoS）。

---

## 二、Round 1 → 终轮关键 `P0` / `P1` 核销清单

### 2.1 Runtime / Core / Eval 域（`r12-r2-runtime` 全量核销）

| 编号 | 问题摘要 | 修复提交与关键方案 | 终审状态 |
| --- | --- | --- | --- |
| `P1-1` | `checkpoint_archive.py` 与 `_extract_tar_member_bytes` 绕过 gzip CRC32/ISIZE 与 tar EOF 后走私 | `d5120f0`：新增 `_gzip_stream.py`（`zlib.decompressobj(16 + MAX_WBITS)`）强制校验单成员 EOF、CRC32/ISIZE、无尾随垃圾/多成员拼接及拦截 tar EOF 后非零字节 | `VERIFIED FIXED` |
| `P1-2` | `If-Match: ""` / 弱 `W/` ETag / 非 `*` `If-None-Match` 绕过 CAS | `d5120f0`：拆分展示用 `normalize_etag` 与严格 CAS 解析（`parse_strict_if_match` / `parse_if_none_match` / `parse_strict_expected_etag`），3 个 store 与 HTTP 端点一律 fail-closed 412 | `VERIFIED FIXED` |
| `P1-3` | 单字节非法 UTF-8（`\xff`）与 JSON `\u0054` 转义绕过泄密/私钥扫描 | `d5120f0`：抽取 `_scan_bytes_for_leaks`（字节级私钥正则 + 大小写不敏感字节匹配 + 容错 UTF-8 + 迭代式 JSON 键/值反转义与深度护栏） | `VERIFIED FIXED` |
| `P1-4` | `RestEvolveStateStore.delete_state` 与 FastAPI 路由缺 `DELETE` 断点（405） | `d5120f0`：在 `evolve_state_routers.py` 补挂受独立 `worker_auth_dependency` 保护的 `DELETE /internal/evolve/state/{namespace}`（覆盖 `401/403/404/412/422/200`） | `VERIFIED FIXED` |
| `P1-5` | `EvolveWorkerService.register_checkpoint` 归档键缺 `tenant_scope` 跨租户覆写 | `d5120f0`：新写入键改为 `{rk}/{ts}/{cid}.tar.gz`（三段防穿越），存量记录兼容按既有 `archive_uri` 读取 | `VERIFIED FIXED` |
| `agent-eval` `P1-4` | `FileRunMarkStore` 忽略已存在中间祖先目录软链并缺 `dir_fd` 锚定 | `d3e00d4`：抽离 `_runmark_io.py`，逐段校验全部祖先（仅豁免 POSIX 根级 `/tmp`/`/var`/`/etc`），POSIX 以 `O_DIRECTORY \| O_NOFOLLOW` 锚定 `dir_fd` 并兼容 macOS `ENOTDIR -> ELOOP` | `VERIFIED FIXED` |
| `P2-1`~`P2-7` | `manifest` 深递归、超长路径/`\r\n`、`read_archive_text_entries` 直调安全与单遍解压、`If-Match: *` 并发与头校验、伪造信封 `etag`、`_raw_args` 浅拷贝、目录读抛 `OSError` | `d5120f0` / `a9e6d4f` / `d3e00d4` 全部修复并补回归用例 | `VERIFIED FIXED` |

### 2.2 WebCore / Demo 域（`r12-r2-web` 全量核销）

| 编号 | 问题摘要 | 修复提交与关键方案 | 终审状态 |
| --- | --- | --- | --- |
| `P1-1` | 过拟合阈值 IEEE 754（`0.95-0.80=0.1499999999999999`）漏报与负分未拦截 | `c94c6fa`：新增 `toNullableNonNegativeFinite` 与 `isOverfitGapReached`（`OVERFIT_GAP_EPSILON = 1e-9` + 非负有限分数与阈值校验） | `VERIFIED FIXED` |
| `P1-2` | `toNullableFiniteScore`/`toNullableNonNegativeInt` 接收 `0x10`/`0b10`/`0o10` 且小数取整归 `0` | `c94c6fa`：严格十进制正则 + 严格非负安全整数（拒收 `0.4`、`"42.6"`、`128.6`、进制串与科学计数法） | `VERIFIED FIXED` |
| `P1-3` | `parseFailureBreakdown` 原型键遮蔽与 `trim()` 撞键丢计数 | `c94c6fa`：`Object.create(null)` + 跳过 6 个危险键名 + 撞键累加计数 | `VERIFIED FIXED` |
| `P1-4` | `mergeHeadersCaseInsensitive` `__proto__` 污染与跨 realm `Headers` 丢头 | `c94c6fa`：拦截原型污染键、跳过 `undefined`、鸭子识别跨 realm `Headers`、同名数组头 `", "` 拼接 | `VERIFIED FIXED` |
| `P1-5` | `CheckpointAdminClient` 无保护 `new TextDecoder()` | `c94c6fa`：纯 JS RFC 3629 UTF-8 兜底解码（全 Unicode 标量值与原生 `TextDecoder` 100% 一致） | `VERIFIED FIXED` |
| `P1-6` | Demo `CheckpointObservabilityView.vue` 将全 `null` 回放计数伪造为 `未记录/0` | `95c5405`：仅在 `hits !== null && misses !== null` 时求和，否则返回 `null` 显示 `"未记录"` | `VERIFIED FIXED` |
| `P2-2`~`P2-7` | 显式 `null` 不穿透、空候选回落、头空值/304/空体、`appendQuery` `#fragment`、配额删除 tombstone、Demo 原始属性名 `U+212A` + `sanitizeStyleBlock` + 结构化 `AgentClientError` | `c94c6fa` / `95c5405` 全部修复并补单测 | `VERIFIED FIXED` |

### 2.3 `agent-evolve` / E2E 域（Rounds 1–4 全量核销）

| 编号 | 问题摘要 | 修复提交与关键方案 | 终审状态 |
| --- | --- | --- | --- |
| `P0-1` | `EvolveLlmRouter` 漏计 66.7% 候选 Judge 调用 + `EvolveEngine` 导致 `BudgetGuard` 双计 | `ea183ac`：`evaluator.py` 与 `surgical_proposer.py` 绑定指纹/轮次 `charge_id`；`engine.py` 对同一 `budget_guard` 已记账路径跳过重复 `record`；E2E 实测 `judge=9`、`total=30 == router == budget_guard`、`900 tok == router == budget_guard` | `VERIFIED FIXED` |
| `P0-2` | 非法 UTF-8 字节绕过状态防泄密与归档私钥/标记词扫描 | `ea183ac`：新增 `_scan_helpers.py`，严禁 `UnicodeDecodeError` 早退，拒收非二进制文本资产非法 UTF-8 并展开 JSON 转义 | `VERIFIED FIXED` |
| `P0-3` | `StateStoreExperienceLibrary` 未清洗评判标记词导致永久自锁 DoS | `ea183ac`：全入口与 `render_index_markdown` 默认开启 `sanitize_verdict_markers` | `VERIFIED FIXED` |
| `P1-1` | `proposal_helpers._scan_json_dict` `O(n²)` CPU DoS（含 Round 2 检出的 5 种 `{"a":1 ` 变体） | `68c63e8`：抽离 `_json_scan_helpers.py` 单遍严格 `O(n)` 状态机预标合法对象边界，`num1_no_comma @ n=5000` 从 `2898.9ms` 降至 **`5.70ms`** | `VERIFIED FIXED` |
| `P1-2` | `EvolveWorkerApp.run` 小样本池 `split.diag or decision.pool_cases` 三集泄漏 | `ea183ac`：`split.diag` 为空直接返回 `status="skipped"`（`diag_split_empty`） | `VERIFIED FIXED` |
| `P1-3` | `RestEvolveStateStore` 等客户端缺 `follow_redirects=False` 与同源校验 | `ea183ac`：全部 5 客户端显式 `follow_redirects=False` 并拦截 3xx 与响应同源偏移 | `VERIFIED FIXED` |
| `P1-4` | `RestEvolveStateStore.delete_state` 对接 `DELETE /internal/evolve/state/{ns}` | `ea183ac` + `d5120f0`：全状态码 `404->False`/`200->True`/`412->Conflict` 实测对齐 | `VERIFIED FIXED` |
| `P1-5` | `CheckpointArchiver.verify_bytes`/`verify_stream` 放行尾随 NUL 与多 gzip 拼接 | `ea183ac`：新增 `_archive_gzip.py`（`zlib.decompressobj(16+MAX_WBITS)`），拦尾随垃圾/多成员/预读缓冲内走私 | `VERIFIED FIXED` |
| `P1-6` | 空引号 `""` 与弱 `W/` ETag 跳过 CAS | `ea183ac`：拆分严格 `parse_strict_cas_etag`，4 个 store 遇非法/弱 ETag 一律抛 `EvolveStateConflictError` | `VERIFIED FIXED` |
| `P1-7` | `LlmSurgicalProposalGenerator` `skill_trigger_required` 双重绕过 | `ea183ac`：`replace_blocks` 新增行同步校验并收紧泛化单字关键词为边界句式正则 | `VERIFIED FIXED` |
| `P1-NEW-1` | UTF-8 BOM + JSON `\u` 转义穿透 `_scan_helpers.py` 防泄密扫描 | `68c63e8`：整段与 NDJSON 逐行统一剥离 `\ufeff` 并递归展开嵌套 JSON 字符串 | `VERIFIED FIXED` |
| `P1-NEW-2` | `68c63e8` 引入的 `_UNICODE_ESCAPE_RUN_RE` 反斜杠 `O(n²)` ReDoS | `211c21c`：改用纯 `str.find("\\u")` 严格 `O(n)` 线性扫描，`bs_80000_u123` 从 `1785.97ms` 降至 **`0.198ms`**、`json_40k_u123` 从 `580.73ms` 降至 **`0.191ms`**（4MB `11.214ms`） | `VERIFIED FIXED` |
| `P2-1`~`P2-10`、`P2-NEW-1`~`P2-NEW-5` | E2E 假断言与漏测、`env_config` `nan/inf` 与漏键、`partial_usage`、负单价、`copy_evolve_state` 两阶段、去重键碰撞、对象存储元数据、`probe_runner` 透传、审阅冲突标、重复 `case_id`、递减未闭合围栏（`3847ms -> 25ms`）、8 轮未收敛 fail-closed、`BytesIO` 零输出块计数 | `ea183ac` / `68c63e8` / `211c21c` / `test_v140_e2e.py` 全部修复验证 | `VERIFIED FIXED` |

---

## 三、残余非阻塞 `P2` 与后续观察项（不影响 `v1.4.0` 放行）

1. **Runtime / Eval（2 项，来自 `r12-r2-runtime`）**：
   - `P2-new-1`：`evolve_state_routers.py:305` 多 ETag `If-Match` 匹配使用 `normalize_etag(existing.etag)`（内置 3 store 恒产强 SHA-256 hex，且入站 `If-Match` 已拒 `W/`）。
   - `P2-new-2`：`agent-eval/runmark.py:20,63` 存在重复赋值 `RUNMARK_SCHEMA_VERSION = 1`。
2. **WebCore / Demo（7 项，来自 `r12-r2-web`）**：
   - `P2-W1`：`endpoints.ts:216` 跨 realm `Map` 排除可补 `Object.prototype.toString.call(src) === "[object Map]"`。
   - `P2-W2`：纯 JS UTF-8 兜底解码器遇到截断 3/4 字节序列按单字节输出多个 `U+FFFD`。
   - `P2-W3`：`seq-store.ts:552-555` `clearConversationRun` 配额失败后紧接 `saveRunCheckpoint` 会提前清理 tombstone。
   - `P2-W4`：`checkpoint-series.ts:510-555` `detectOverfitSuspected` 未校验负值 `minDiagGain`/`minRegressionDrop`/`minHoldoutDrop`。
   - `P2-D1`/`P2-D2`/`P2-D3`：Demo `htmlSanitizer.ts` `\r\n` 归一化、CSS `image-set(...)` 拦截与 `content: "url(foo)"` 轻微误杀。
3. **`agent-evolve` 既有观察注（来自 `r12-r4-evolve`）**：
   - `_json_scan_helpers.py:686` 未闭合围栏行内 `text.find("`" * fence_len)` 在极端 2MB 构造下呈 `O(k*L)`；`_archive_gzip.py` 在 `total_out < max_bytes` 前的空 deflate 块受上游 `max_member_bytes` 间接约束。
4. **Demo 联调态提示**：提交本身干净无 `/tmp/` 或 `file:` 路径；发版后升级 `package.json` 至 `^1.4.0` 并执行 `--frozen-lockfile` 回归。

---

## 四、测试与静态门禁证据矩阵（终态）

- **子仓单测 / 静态检查**：
  - `agent-core @ a9e6d4f`：`319 passed`、`ruff`/`mypy` 0 错误、`__all__ == 80`
  - `agent-runtime @ d5120f0`：主包 `144 passed (85.66%)`、FastAPI `71 passed (92.48%)`、SQLAlchemy `59 passed (90.71%)`、零 `getattr`、全 `src < 800 LOC`、`ruff`/`mypy` 0 错误
  - `agent-plugins/packages/agent-eval @ d3e00d4`：`54 passed (88.48%)`、`ruff`/`mypy` 0 错误、`clean_import_ok`
  - `agent-web-core @ c94c6fa`：`166/166 passed`（`Stmts 93.48% / Branch 86.69% / Funcs 96.66% / Lines 94.7%`）、`build`/`typecheck` 0 错误
  - `agent-evolve @ 211c21c`：`103 passed`、`ruff`/`mypy`（36 source files）0 错误、`engine.py 729 LOC`、全 `src < 800 LOC`、`CLEAN_IMPORT_OK`、`PEP420_OK`、`NO_UV_LOCK_OK`
  - `agent-web-demo @ 95c5405`：`51/51 passed`、`typecheck`/`build` 0 错误
- **跨仓零 Mock 闭环 E2E**（`/tmp/agent-kit-1.4.0-e2e-venv`，装入最新 6 wheel + 公网 `1.3.2` 基线 4 包）：
  - `scripts/e2e/test_v140_e2e.py`：**6/6 全绿**（纯内存零磁盘、REST↔FastAPI↔SQLAlchemy + `DELETE` + `ObjectStorage` + 412 耗尽、`_AtomicCounter` 双维克隆录播、零 `/tmp` + 严格 `If-Match` + 防泄密 + 跨租户隔离、`190 LOC` 示例 + `P0-1` 计账对齐 + 退出码 `0/1/2/3/4`、最小 `agent-evolve` 零泄漏哨兵）
  - `scripts/e2e/test_v131_e2e.py`：**6/6 全绿**
  - `scripts/e2e/test_v132_e2e.py`：**4/4 全绿**
