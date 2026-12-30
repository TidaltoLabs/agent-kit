# R15：`TidaltoLabs/agent-kit v1.5.1` 双轨独立只读红队盲审报告

- **审计日期**：2026-12-30
- **审计范围**：本地 `feat/v1.5.1` 分支（相对 `main / v1.5.0`）
  - **Python 轨**（`audit151-py`）：`safe-sql`（`597e550` → `6a6066d`）、`agent-plugins`（含 `packages/agent-eval`，`26a4262` → `2b10ed8`）、`scripts/e2e/test_v151_e2e.py`
  - **Web SDK 与文档轨**（`audit151-web`）：`agent-web-core`（`c875b9d` → `00d1bff`）、`ROADMAP.md`、`docs/SEAMS.md`、`docs/MIGRATION.md`
- **最终结论**：**`R15-WEB PASS (P0=0, P1=0, P2=0)` / `R15-PY PASS (P0=0, P1=0, P2=2)`**（保留 2 项非阻塞架构备注，无任何 P0/P1）

---

## 一、最终候选 Commit 与测试基线

| 子仓 | 本地分支 | 第 1 轮 Commit | 最终 Commit（第 2 轮） | 验证结果 |
| --- | --- | --- | --- | --- |
| `agent-web-core` | `feat/v1.5.1` | `c875b9d` | `00d1bff` | `typecheck` / `build` / `vitest` `23 files, 206 passed` |
| `safe-sql` | `feat/v1.5.1` | `597e550` | `6a6066d` | `145 passed, 5 skipped`（`94.01%` cov），`ruff` / `mypy --strict` / 零顶层 `sqlglot` / PEP 420 |
| `agent-plugins`（含 `agent-eval`） | `feat/v1.5.1` | `26a4262` | `2b10ed8` | `agent-eval` `61 passed`（`88.84%` cov）；主包 `158 passed`（`91.05%` cov）；`ruff` / `mypy` / 隔离导入 / PEP 420 |

### 跨仓 E2E 回归（本地 wheel + 真实 Node 子进程）
- `scripts/e2e/test_v151_e2e.py`：**4/4 PASSED**（无 `body.cancel` 精简流、单次 cancel 计数、`getHeaders` 过滤 `undefined`、5 大方言 `DialectSpec` + `SqlAstGuardHook` + `forbidden_schemas` + `strict_dialect` + 无 `sqlglot` 导入、`pdf`/`safety`/`excel` 三组窄端口与零 `agent_runtime`、`agent-eval` 传输/裁判窄端口与 `None != 0`）
- `scripts/e2e/test_v150_e2e.py`：**5/5 PASSED**
- `scripts/e2e/test_v141_e2e.py`：**5/5 PASSED**
- `scripts/e2e/test_v140_e2e.py`（scenario 1–3）：**3/3 PASSED**
- `scripts/contract-check.mjs`：**`CONTRACT_OK`**

---

## 二、两轮发现与闭环矩阵

### A. Python 轨（`R15-PY`：首轮 `FAIL (P0=2, P1=6, P2=3)` → 第 2 轮 `PASS (P0=0, P1=0, P2=2)`）

| 编号 | 级别 | 定位 | 发现摘要 | 修复 Commit | 第 2 轮复核 |
| --- | --- | --- | --- | --- | --- |
| `R15-PY-P0-01` | P0 | `safe-sql/ast_guard.py` | `SqlAstGuardHook` 可原地篡改 `ctx.tree` / `ctx.raw_table_refs` 绕过静态校验注入 `explain_sql` | `6a6066d` | ✅ CLOSED（传 `tree.copy()` 与重新提取的节点） |
| `R15-PY-P0-02` | P0 | `safe-sql/dialects.py` | `explain_prefix` 未拦 `#` 行注释、`\x0b`/`\x0c`/`\u00a0`/`\u2028` 与任意 SQL 载荷 | `6a6066d` | ✅ CLOSED（严格 ASCII 白名单正则 + 16 恶意用例全拦） |
| `R15-PY-P1-01` | P1 | `safe-sql/dialects.py` | `DEFAULT_DIALECT_REGISTRY` 可经 `_specs`/`_readonly` 绕过只读保护 | `6a6066d` | ✅ CLOSED（`MappingProxyType` + `__setattr__`/`__delattr__` 阻断） |
| `R15-PY-P1-02` | P1 | `safe-sql/profile.py` | `SafeSqlProfile(dialect="", strict_dialect=True)` 静默回退 `"ansi"` | `6a6066d` | ✅ CLOSED（保留 `""` 并在 `check_query_static` 报 `UNSUPPORTED_DIALECT`） |
| `R15-PY-P1-03` | P1 | `safe-sql/ast_guard.py` | 钩子仅捕 `Exception` 且覆写守卫自带 `details["guard_code"]` | `6a6066d` | ✅ CLOSED（捕 `BaseException` 放行 `KeyboardInterrupt`/`SystemExit`，保留原 `guard_code`） |
| `R15-PY-P1-04` | P1 | `agent-plugins/excel/exporter.py` | `writer.abort()` 缺失或抛错掩盖原始异常并泄露临时文件 | `2b10ed8` | ✅ CLOSED（安全调用并保证 `tmp_path.unlink`） |
| `R15-PY-P1-05` | P1 | `agent-plugins/excel/workbook.py` | `finalize()` 未捕获无 `tell()`/`seek()` 流产生的 `AttributeError` | `2b10ed8` | ✅ CLOSED（捕获 `(AttributeError, OSError, ValueError, io.UnsupportedOperation)`） |
| `R15-PY-P1-06` | P1 | `agent-plugins/pdf/ports.py` | `fallback_normalize_pdf_filename` 未过滤 `Cc`/`Cf` 控制/Bidi 字符且纯非法名未回退 `fallback_title` | `2b10ed8` | ✅ CLOSED |
| `R15-PY-P2-01` | P2 | `agent-eval/{async_runner,ports}.py` | `RemoteSseSingleTurnTransport` 仍穿透 6 个私有属性 | `2b10ed8` | ✅ CLOSED（补 6 个公开只读属性） |
| `R15-PY-P2-02` | P2 | `safe-sql` | `mssql`/`sqlserver -> tsql` 正向修复；`render_literal(True, "boolean", dialect="")` 保持兼容 `"1"` | — | ℹ️ 非阻塞备注 |
| `R15-PY-P2-03` | P2 | `agent-plugins` / `test_v151_e2e.py` | `pdf.ports`/`safety.ports` 文件本体零依赖但经所属 `__init__.py` 间接加载 `httpx`/`agent_llm`（零 `agent_runtime`）；E2E 环境已装 `morphdoc` | — | ℹ️ 非阻塞备注（已于 `SEAMS.md §11.3` 明示） |

### B. Web SDK 与文档轨（`R15-WEB`：首轮 `FAIL (P0=0, P1=2, P2=4)` → 第 2 轮 `PASS (P0=0, P1=0, P2=0)`）

| 编号 | 级别 | 定位 | 发现摘要 | 修复 Commit | 第 2 轮复核 |
| --- | --- | --- | --- | --- | --- |
| `R15-WEB-P1-1` | P1 | `agent-client/sse-reader.ts` | `abort()` 时 `onAbort` 与 `finally` 重复调用 `reader.cancel()` / `asyncIter.return()`（`bodyCancelCount: 2 !== 1`） | `00d1bff` | ✅ CLOSED（`sourceCancelled` 一次性守卫，全部路径 `cancelCount === 1`） |
| `R15-WEB-P1-2` | P1 | `agent-client/sse-reader.ts` | `reader.cancel()` / `asyncIter.return()` 同步抛错逃逸且预取消分支跳过 `releaseLock()` | `00d1bff` | ✅ CLOSED（`try/catch` + `finally { reader.releaseLock(); }`） |
| `R15-WEB-P2-1` | P2 | `agent-client/{http-transport,transport-port}.ts` | 401 重放前裸 `AgentTransportPort` 同步 `cancel()` 抛错未隔离 | `00d1bff` | ✅ CLOSED |
| `R15-WEB-P2-2` | P2 | `docs/SEAMS.md §11.1` | 响应同时提供 `body` 与独立 `raw.cancel()` 契约未明示 | 文档 | ✅ CLOSED |
| `R15-WEB-P2-3` | P2 | `docs/SEAMS.md §11.1` / `MIGRATION.md` | 跳过 `undefined` 不删除既有同名头语义提醒 | 文档 | ✅ CLOSED |
| `R15-WEB-P2-4` | P2 | `docs/SEAMS.md §11.3` / `MIGRATION.md` | 区分 `pdf/ports.py` 本体零依赖与包入口加载 `httpx`；标注未从包根导出的内部符号 | 文档 | ✅ CLOSED |

---

## 三、发版结论

- **双轨红队门禁**：✅ **`R15-WEB PASS (P0=0, P1=0, P2=0)` / `R15-PY PASS (P0=0, P1=0, P2=2)`**
- 按用户授权连续推进全 9 仓 / 13 公开包 **`v1.5.1`** 锁步正式发版。
