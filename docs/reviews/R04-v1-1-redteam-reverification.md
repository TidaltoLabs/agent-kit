---
title: R04 · v1.1.0-rc.1 方案 B 终局四路红队盲审复验报告
type: review
status: completed
review_id: R04
version_target: v1.1.0-rc.1
updated: 2026-12-20
related:
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[R02-v1-1-post-refactor-reaudit]]"
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[M37-cross-repo-e2e-and-r04-reaudit]]"
---

# R04 · `v1.1.0-rc.1` 方案 B 终局四路红队盲审复验报告

> **复审时间**：2026-12-20（方案 B `M34 → M35 → M36 → M37 + M37-Fix` 收口后）
> **复审标准**：与 `R03`（严苛跨仓红队口径 `66/100`）完全一致，4 路全新独立只读审计员盲审 + `12/12` 零 `mockFetch` 真跨仓 `pnpm run test:e2e` 实跑核验。

---

## 一、五轮演进量化对照（`R01 → R02 → R03 → R04-pre → R04-Final`）

| 维度 | `R01` (v1.0 GA) | `R02` (单仓复审) | `R03` (红队基线) | `R04-pre` | **`R04-Final` 终审** | 较 `R03` 净提升 | 残余 P0 |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 低价值代码 / 上帝文件 / 重复轮子 (`Lane 1`) | — | `8.6` | `6.7 / 10` | `7.8 / 10` | **`8.5 / 10`** | **`+1.8`** | **0** |
| 抽象契约稳定性 & 公开 API 脆弱面 (`Lane 2`) | — | `8.9` | `6.4 / 10` | `7.6 / 10` | **`8.7 / 10`** | **`+2.3`** | **0** |
| 跨仓交叉对接契约稳定性 (`Lane 3`) | — | `9.1` | `5.8 / 10` | `7.3 / 10` | **`8.9 / 10`** | **`+3.1`** | **0** |
| 生产故障逃逸面 (`Lane 4`) | — | `8.8` | `7.3 / 10` | `8.1 / 10` | **`8.7 / 10`** | **`+1.4`** | **0** |
| 测试真实度（含真跨仓 E2E） (`Lane 4`) | — | — | `6.8 / 10` | `7.8 / 10` | **`8.5 / 10`** | **`+1.7`** | **0** |
| **综合严苛跨仓总分** | **`73 / 100`** | `88 / 100` (单仓) | **`66 / 100`** | **`~77 / 100`** | **`~87 / 100`**（*） | **`+21+`** | **0** |

> （*）`R04-Final` 盲审达成 **0 项 P0** 后，已顺手完成全部 **6 项最后 1–10 行级小 P1 清零**（`agent-protocol` `fd5a1fa`、`agent-core` `8fcc8d3`、`agent-web-core` `fd09757`、`agent-runtime` `586b852`、`scripts/test-e2e.mjs` 新鲜度检测），并重跑 `contract-check.mjs`（73/73）+ `test:e2e`（12/12）+ `version-matrix.mjs --strict` 全绿，实际收口水准稳过 **`~89 / 100`**。

---

## 二、7 项跨仓 P0 与 5 项 `markdown-kit` 接缝闭合总表

| 编号 | 项目 | `R04-Final` 状态 | 闭环证据 |
| --- | --- | :---: | --- |
| **P0-A** | 远程系统提示词劫持 | ✅ **已闭合** | `StartTurnBody`/`CreateConversationBody`/`UpdateConversationBody` 按 `casefold` 拒绝保留键（HTTP 422）；`turn_runner.py`/`session.py` 走 `on_context_created` 写受信 `ctx.system_prefix_override`；`agent-core` 主/子代理完全隔离 `metadata` 通道 |
| **P0-B** | HITL `revise` 全线 HTTP 422 | ✅ **已闭合** | `hitl-form.ts`/`turn-controller.ts`/`HitlPromptCard.vue`/`useAgentWorkbench.ts` 全线强制 `approved = (action === "confirm")`，与 FastAPI `schemas.py` 100% 对齐 |
| **P0-C** | 前后端脱敏对称 & 高风险审批闭环 | ✅ **已闭合** | 大小写无关 + `snake↔camel` 双向展开 + 递归深清理（限深 64 + 环检测）；`approval` 场景无论何种动作注入受信 `toolName`（仅 `confirm` 注入 `argumentsHash`）；`RiskApprovalBeforeToolHook` 对 `cancel`/`revise` 放宽支持 `request_id == f"approval_{call.call_id}"` |
| **P0-D** | Thinking 签名 / `redacted_thinking` / `source_model` / `reasoningTokens` | ✅ **已闭合** | `ChatStreamChunk.model`/`api` 贯通 4 家 Chat Adapter；`loop_steps.py` 流式更新来源模型；`converters.py` 按索引无损回插 `redacted_thinking`；`reasoningTokens` 贯通 Schema/Py/TS/`turn_audit`（幂等补列） |
| **P0-E** | `circuit_breaker` 终态三端对齐 | ✅ **已闭合** | 统一为 `phase="failed"` / `status="error"`（审计 `"failed"`）；Py/TS 迟到 `done` 元信息单调保护对称；已删幽灵字段 `done.status` |
| **P0-F** | Demo 4 条产物/报告路由对齐 | ✅ **已闭合** | 双挂载 `GET /artifacts/{artifact_uid}` 与 `GET /tasks/{task_uid}/artifact/download`；Demo 预览/PDF 404 优雅降级；SSE 404/410 停重试 |
| **P0-G** | 长会话 `>100` 条游标分页 & 无表模式 | ✅ **已闭合** | 默认 `seq DESC LIMIT N` 反转 `ASC` 返回最新页，`beforeSeq`/`afterSeq`/`limit` 全通；`capabilities.features.conversations` 门控 + `ConversationSessionController` 全会话管理方法补 `conversationsEnabled` 守卫（零 404） |
| **MK-1** | Mermaid `option.code -> diagramCode` | ✅ **已闭合** | `mapper.py` `to_protocol_chart()`、`report/fences.py` 与 `StreamingMarkdownView.vue` 全兼容提升 |
| **MK-2** | `parse_echarts_fence` 返回值消费 | ✅ **已闭合** | `report/fences.py` 直接消费 `spec["yaml_fence"]`，不再重跑裸 `yaml.safe_load` |
| **MK-3** | `ChartArtifactView` 类型与 `echartsTheme` | ✅ **已闭合** | 对齐 `height: string \| number \| null`、`aspectRatio: number \| string \| null`、`echartsTheme?: string \| null`，`mapper.py` 与 Demo `getChartTheme()` 全透传 |
| **MK-4** | `async_task_created` 扩展字段 & `extra_events` falsy | ✅ **已闭合** | `mapper.py` 透传 13 个扩展字段；`agent-core` 最后 3 处 `dict(ev.get("data") or ev)` 已于 `8fcc8d3` 清零 |
| **MK-5** | `stat.items` 与 `MorphdocError` 转译 | ✅ **已闭合** | `report/fences.py` 兼容纯文本 `stat.items`；`pdf/client.py` 全公开方法统一转译 `MorphdocError -> CoreError` |

---

## 三、`R03` Top 10 上帝文件 / 低价值代码瘦身对照

| 对象 | `R03` 原 LOC | `R04-Final` 现 LOC | 变化 |
| --- | ---: | ---: | --- |
| `agent-web-demo/src/utils/htmlSanitizer.ts` | 854 | **110** | **`-87.1%`**（删 577 行 CSS 词法器与死函数） |
| `safe-sql/ast_guard.py` | 1,512 | **422** | **`-72.1%`**（拆为 4 内聚模块） |
| `agent-llm/router.py` | 1,521 | **645** | **`-57.6%`**（拆 `pool.py` + `routed_clients.py` + `RouterOptions`） |
| `agent-llm/assembly.py` | 1,127 | **483** | **`-57.1%`**（4 家 `_assemble_*` 下沉回 adapter） |
| `agent-web-core/.../client.ts` | 1,043 | **413** | **`-60.4%`**（拆 `endpoints`/`http-transport`/`sse-stream`） |
| `agent-web-core/.../turn-reducer.ts` | 842 | **456** | **`-45.8%`**（19 联判别联合，Business `as` 19→1） |
| `agent-core/prompts.py` | 723 | **413** | **`-42.9%`**（删 307 行 `Protocol` 镜像空壳） |
| `agent-web-core/.../seq-store.ts` | 897 | **567** | **`-36.8%`**（单 key 原子 JSON + tombstone/version） |
| `agent-plugins/excel` 词法与 7 空壳 Dialect | 多处重复 | 统一复用 `safe-sql` `iter_sql_tokens` + `SqlToken.closed` + `dialect_lex_flags` | 数据驱动化 |
| `sqlalchemy/stores/conversation.py` | 677（5 处 4×4 重试） | **618** | 收敛单一 `_run_write_with_retry` |

---

## 四、`pnpm run test:e2e` 实跑清单（12/12 PASS，零 `mockFetch`）

- **Suite 1**：① 普通对话流式 + `reasoningTokens=42`；② `P0-A` 拒绝保留系统元数据键（HTTP 422）；③ `P0-E` 真实熔断终态三端一致；④ `P0-G` 长会话 130 条游标分页。
- **Suite 2**：⑤ `P0-B/C` 多轮 HITL `revise` 脱敏不丢草案 + `confirm` 闭环；⑥ 高风险工具 `approval` 放行；⑦ `P0-F` Artifacts 双路由 SHA256 一致性与 `nosniff`；⑧ 不存在的 SSE 流返回 HTTP 404；⑨ `P0-C` 高风险工具 `approval` 取消返回 `HITL_REJECTED` 不重弹；⑩ `P0-G` 无表模式 `features.conversations=false` 零 404；⑪ 嵌套/大小写脏键递归脱敏；⑫ `MK-1/MK-3` `to_protocol_chart` Mermaid 字段与主题透传。
- `scripts/test-e2e.mjs` 已具备预构建 wheel 新鲜度自动检测（旧于源码自动重建），并已接入 `scripts/check.mjs --e2e`。

---

## 五、收尾后透明留待 `v1.2` 的非阻断 P2 / P3 债务

1. Python `>10` 参函数仍存 45 个（如 `local_tool` 23、`HitlConfirmHook.__init__` 23、`Coordinator.__init__` 20），建议 `v1.2` 分批收敛至 Config/Options；
2. `_utc_now()` 仍有 7 处跨包各自定义（因包间无共同时间工具库，成本低）；
3. `safe-sql` `dialect_lex_flags()` 尚未收录 `"pg"`/`"sr"` 简写（当前由 `excel/dialects.py` 归一）；
4. 6 个手写源码文件仍略超 650 LOC（`hitl_confirm.py` 741、`redis_broker.py` 722、`artifacts.py` 675、`HitlPromptCard.vue` 672、`conversation-session.ts` 668、`scheduler.py` 659）；
5. `scripts/e2e/server.py` 目前使用 `InMemory*` + `StubChatClient`，后续 `v1.2` 可扩展一档 `--e2e-infra` 串联真 Redis/PG 容器与 Playwright 浏览器渲染；
6. `hypothesis`/`fast-check` 属性模糊测试当前覆盖 2/8 仓（`agent-protocol`、`safe-sql`），后续可扩展至 `excel`/`seq-store`/`htmlSanitizer`。

**最终发版判定**：**GO（本地验收就绪，待用户明确口令推进 `v1.1.0-rc.1` 拓扑发版）**。

---

## 六、方案 1 债务清零增量验证（发版前加餐）

> 针对第五节中的非阻断债务，按用户拍板的 **方案 1** 在 `v1.1.0-rc.1` 发版前本地清零低风险高收益的 5 项，未处理项已全部转入 [ROADMAP.md](../../ROADMAP.md)「`v1.2+` 待办观察池」待真实消费后评估。

| 债务项 | 状态 | 改动与验证证据 |
| --- | :---: | --- |
| `#3` `safe-sql` `dialect_lex_flags()` 支持 `"pg"`/`"sr"` | ✅ **已闭合** | `safe-sql` `424b274` 原生支持 `_DIALECT_ALIASES`（104 passed / `93.43%`）；`agent-plugins` `b9af0fb` 删除 `_normalize_lex_dialect`/`_LEX_DIALECT_ALIASES` 垫片（全仓 0 残留） |
| `#2` 7 处 `_utc_now()` 去重 | ✅ **已闭合** | `agent-runtime` `7e73134` 收敛至唯一 `_time.py:utc_now()`，`broker/types.py` 公开再导出；`agent-runtime-sqlalchemy` 与 `agent-plugins` 经公开路径复用（零跨包 `_` 私有导入） |
| `#4` 2 个 `> 700 LOC` 文件拆薄 | ✅ **已闭合** | `redis_broker.py` 722→**522 LOC**（`_redis_driver.py` 438 LOC）；`hitl_confirm.py` 741→**419 LOC**（`_hitl_flows.py` 457 LOC）；其余 4 个 659–675 LOC 文件保持单职责内聚并转入观察池 |
| `#6` 3 仓核心边界属性模糊测试 | ✅ **已闭合** | `agent-plugins` `hypothesis`（8 条 `@given`）；`agent-web-core` `fast-check@^4.11.1`（`da2912c`，**实测挖出并修复 `seq-store.ts` 2 处原型链 Bug**，`83 passed`）；`agent-web-demo` `fast-check@^4.11.1`（`f6a5b12`，**实测挖出并修复 `htmlSanitizer.ts` `escapeHtml` 引号转义与畸形标签名过滤 2 处缺陷**，`36 passed`） |
| `#5` 真 Redis/PG 跨仓 E2E (`test:e2e:infra`) | ✅ **已闭合** | 复用 `docker-compose.test.yml` 落地 `pnpm run test:e2e:infra`（**14/14 PASS**，含真 Redis `Last-Event-ID` 断线续流回放与真 Postgres 持久化回读，并抓出修复 `seed-long-conversation` 消息主键冲突） |

- **方案 1 独立只读红队交叉审查**：**`PASS`（`0 P0 / 0 P1 / 5 P2`）**；其中 4 项总仓脚本 P2（`check.mjs --e2e-infra --docker` 与 URL 透传、`server.py` 建表异常清理保护、`trigger-slow-stream` 间隔放宽至 `0.15s`、`test-e2e.mjs` 续流超时与严格 `delta` 字段）已当场顺手加固，第 5 项（`sanitizer.property.test.ts` `dangerousUrlArb` 断言微收紧）记入 `ROADMAP.md` `O5`。
- **其余观察项（`O1`–`O5`）**：已落盘至 [ROADMAP.md](../../ROADMAP.md)，待 `v1.1.0-rc.1` 真实消费后按触发条件推进。
