---
title: M36 · Runtime/Plugins/Demo 全链路修复、高并发红线与 markdown-kit 对齐
type: milestone
status: completed
milestone: M36
version_range: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[M35-l1-core-webcore-slimming-and-defense]]"
---

# M36 · Runtime / Plugins / Demo 全链路修复、高并发红线与 `markdown-kit` 对齐

> **依赖**：`M34`、`M35` 本地验收通过。**并行批次**：`方案 B · Wave 3`。

---

## 一、目标

在 `agent-runtime`（3 包）、`agent-plugins`（2 包）与 `agent-web-demo` 中闭合全部剩余 P0 断链（`P0-A/B/C/D/E/F/G`），清除 `htmlSanitizer.ts`（~70 LOC）、`excel/` 重复词法与 7 个空壳 Dialect、`conversation.py` `4×4` 嵌套重试等低价值代码，对齐 `markdown-kit` 3 处接缝，并修复多 Pod 生产红线缺陷。

---

## 二、非目标

- ❌ 不改动 `markdown-kit` 源码（除非仅靠本侧兼容无法解决并单独确认）；
- ❌ 不执行 `git push`/发包。

---

## 三、前置调研

- `agent-runtime` (3 包)：`StartTurnBody.metadata` & `converters.py` 保留键劫持；`converters.py` 漏存思考签名；`session.py` 熔断终态审计对齐；`seq ASC LIMIT 100` 无游标与无表模式路由；`id_codec`/`status_to_db` 漏调；`EmbeddedJsonAuditStore` 复合主键退化；`BoundSessionProvider` 并发/后台撞车；`SessionFactoryProvider(commit_on_write=False)` 丢写；`RedisStreamBroker` 缺口检测与 `auto_fallback=True` 脑裂；`LocalFsArtifactStore` 多 Pod 锁与 `glob`；`stream_sse_response` 返空 200；`POST /runs/stream` 断连取消；`conversation.py` 5 处 `4×4` 重试与锁内无界 `SELECT *`。
- `agent-plugins` (2 包)：复用 `safe-sql/lexer.py` 删除 3 处手写词法；7 个零方法空壳 Dialect；`ScheduleRunner` 失锁无 Fencing；`markdown-mermaid-py` `option.code`/`diagramCode`；`report/postprocess.py` 丢弃 `parse_echarts_fence` 修复返回值与漏 `stat` `items`；`ChartArtifactView.height`/`aspectRatio`/`echartsTheme`；`extra_events` falsy 陷阱；`mapper.py` 11 个 `async_task_created` 字段；HITL `revise` 先 `consume()` 丢草案；`excel/dialects.py` 派生表重复列名、`KeyPrefixBucket` 全表扫、宽表画像 OOM；`PdfRenderClient.build_render_payload` 漏转 `MorphdocError`；7 处 `_utc_now()`。
- `agent-web-demo`：`useAgentWorkbench.ts:155` `revise` 参数与 4 条 404 路由对齐真 FastAPI；`htmlSanitizer.ts` 854 LOC 收敛至 ~70 LOC（保留 `sanitizeSafeUrl` + CSP `<meta>` + `<script>`/`</style>` 剥离）。

---

## 四、拆分设计

- **`M36a` (`repos/agent-runtime`)**：闭合 P0-A/D/E/G + 修复全部 `sqlalchemy`/`fastapi`/`broker`/`artifact` 生产红线与嵌套重试去重。
- **`M36b` (`repos/agent-plugins`)**：复用 `safe-sql/lexer.py`、合并空壳 Dialect、`ScheduleRunner` Fencing、对齐 `markdown-kit` 3 处接缝、修 HITL 修订事务与 Excel/PDF/mapper 缺陷。
- **`M36c` (`repos/agent-web-demo`)**：4 条产物/报告路由对齐、`revise` 修复、`htmlSanitizer.ts` 瘦身至 ~70 LOC、校验 `vite build` 与单测。

---

## 五、执行步骤

1. 隔离消费 `M34`/`M35` 最新本地产物；
2. 并行执行 `M36a` / `M36b` / `M36c`；
3. 独立只读审查 → 全量修复 → 重打产物 → 全新独立只读复审 `PASS`；
4. 本地提交 3 子仓 + 总仓文档。

---

## 六、测试矩阵

- `agent-runtime` 3 包 `pytest` + 真 Redis 7 + 真 PG 16；
- `agent-plugins` 2 包 `pytest` + 真 Redis 7 + 真 PG 16；
- `agent-web-demo` `typecheck` / `test` / `vite build`。

---

## 七、验收门禁

- 7 项跨仓 P0 在三端全量闭合，无残留高并发/脑裂/丢草案红线，独立只读复审 `PASS`。

---

## 八、风险与回滚

- 路由对齐后需同步更新 Demo Mock 与单测，并在 `M37` 以真 FastAPI E2E 兜底验真。

---

## 九、进度与变更记录

- `2026-12-19`：待 `M35` 收口后开工。
- `2026-12-19`：**本地验收收口（最终只读复审 `PASS`）**：
  - `agent-runtime` (`4f574d7`)：`ruff`/`mypy` 3 包全 0 错；主包 `75 passed / 88.21%`、`sqlalchemy` `37 passed / 90.26%`、`fastapi` `19 passed / 92.83%`；真 Redis 7 + 真 PG 16 `6 passed`（含 `test_postgres_p1_1_id_codec_integer_columns`）；闭合 `P0-A/D/E/F/G`、`id_codec`/`status_to_db`/`BoundSessionProvider` 防死锁/`RedisStreamBroker` 缺口 410 与默认 `auto_fallback=False`/`LocalFsArtifactStore` `flock` + `weakref.finalize`/`ScheduleStore` `lease_expires_at > cur`。
  - `agent-plugins` (`6f14216`)：`ruff`/`mypy` 0 错（92 文件）；主包 `124 passed / 90.34%`、`agent-eval` `26 passed / 89.95%`；真 Redis 7 + 真 PG 16 `3 passed`；复用 `safe-sql.iter_sql_tokens`、7 个空壳 Dialect 数据驱动化、对齐 `markdown-kit` 3 处接缝、`KeyPrefixBucket` 默认 collation 安全 `SUBSTR`、`hitl_confirm` 锁池与防复活、`excel/dialects.py` 与 `report/fences.py`/`pdf/client.py` 边界修复；全 `src/` `< 655 LOC`。
  - `agent-web-demo` (`c90bb3c`)：`vue-tsc` 0 错、`28 passed`、`vite build` `278ms`；`htmlSanitizer.ts` 854→110 LOC（含不动点剥离/Raw Text 标签/外带属性/SSR 降级）；修复 `revise` 422 与 `mockFetch.ts` 误判、对齐 `/artifacts/{artifactUid}` 与 404 优雅降级、`ReportReaderDrawer` `blob.text()` 后二次竞态校验。
  - `agent-web-core` (`20453a0`)：顺修 `ChartArtifactView` 对齐 `markdown-echarts-py`（`height: string | number | null`、`aspectRatio: number | string | null`、`echartsTheme?: string | null`），`65 passed / Stmts 91.71%`。
  - 全部 12 个 `1.1.0rc1`/`1.1.0-rc.1` 产物已重打至 `/tmp/agent-kit-1.1rc1-dist/` 并跨仓复验全绿。
