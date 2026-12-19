---
title: M36 · Runtime/Plugins/Demo 全链路修复、高并发红线与 markdown-kit 对齐
type: milestone
status: pending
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
