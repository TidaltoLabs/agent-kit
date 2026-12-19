---
title: R03 · v1.1.0-rc.1 四路红队深度审计报告（跨仓契约、低价值代码、上帝文件与生产故障面）
type: review
status: completed
review_id: R03
version_target: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[R02-v1-1-post-refactor-reaudit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[M34-l0-contracts-and-god-file-split]]"
  - "[[M35-l1-core-webcore-slimming-and-defense]]"
  - "[[M36-runtime-plugins-demo-hardening]]"
  - "[[M37-cross-repo-e2e-and-r04-reaudit]]"
---

# R03 · `v1.1.0-rc.1` 四路红队深度审计报告

> **审计时间**：2026-12-19（`M33` 收口本地就绪态、`R02` 自评 `88/100` 之后）
> **审计范围**：`TidaltoLabs/agent-kit` 全 8 子仓 / 12 发行包（版本统一为 `1.1.0rc1` / `1.1.0-rc.1`）+ 与 `markdown-kit` 的 3 处跨生态接缝
> **审计方式**：4 路独立只读红队审计（不信既有自评，直接核验源码行号与真实调用链）

---

## 一、红队校准总分（对照 `R01` / `R02`）

| 审计维度 | `R02` 自评 | `R03` 红队校准 | 差值 | 关键扣分锚点 |
| --- | --- | --- | --- | --- |
| **低价值代码 / 上帝文件 / 重复轮子**（RedTeam 1） | `8.6 / 10` | **`6.7 / 10`** | `-1.9` | `htmlSanitizer.ts` 854 LOC、`seq-store.ts` 897 LOC、`router.py` 1,521 LOC、`ast_guard.py` 1,512 LOC、SQL 词法 4 模块 9 处造轮子、44 个 `>10` 参函数 |
| **抽象契约稳定性 & 公开 API 脆弱面**（RedTeam 2） | `8.9 / 10` | **`6.4 / 10`** | `-2.5` | TS `SseEventFrame` 非判别联合（19 处 `as`）、`0/159` Dataclass 用 `kw_only=True`、58 个 `frozen=True` 暴露裸可变容器、`HitlFormField.metadata` 被剥离、`RECONCILER_ORDER_CUSTOM_DEFAULT=60` 排在安全守卫后 |
| **跨仓交叉对接契约稳定性**（RedTeam 3） | `9.1 / 10` | **`5.8 / 10`** | `-3.3` | **7 项跨仓实锤 P0 断链与安全漏洞**（远程系统提示词劫持、HITL `revise` 全线 422、脱敏键集合零交集、Thinking 签名全丢、`circuit_breaker` 三端裂脑、Demo 4 路由 404、>100 条消息截断） |
| **生产故障逃逸面 & 测试真实性**（RedTeam 4） | `8.8 / 10` | **`7.3 / 10` 健壮性**<br>**`6.8 / 10` 测试真实度** | `-1.5` ~ `-2.0` | **0 条真跨仓 E2E**；10 份 VCR 均为手写合成 JSON；真 Redis 仅 1 用例；`BoundSessionProvider` 并发撞车；`ScheduleRunner` 失锁无 Fencing；`RedisStreamBroker` 缺口与脑裂 |
| **综合总分** | **`88 / 100`** | **`66 / 100`（严苛跨仓口径）**<br>（单仓口径 **`79 / 100`**） | **`-22`** | 单仓各自测试绿、但跨仓一接就炸；发版前必须走 **方案 B** 一次根治 |

---

## 二、7 项实锤跨仓 P0 断链与安全漏洞

| 编号 | 缺陷 | 实证源码链路 | 真实影响 | 归属里程碑 |
| --- | --- | --- | --- | --- |
| **P0-A** | **远程系统提示词劫持** | `agent-runtime-fastapi/schemas.py:50`（`StartTurnBody.metadata`）→ `router.py:200` → `converters.py:169-172` 未过滤系统保留键；`if "system_prefix_override" in turn_input.metadata: return turn_input` 让客户端值压过服务端 `PreparedTurn.system_prefix_override` 并穿透至 `agent-core/subagent/runner.py:435`（`guard_system_prefix_append` 同理） | 任意外部请求可覆盖服务端系统提示词与安全前缀 | `M35` / `M36` |
| **P0-B** | **HITL `revise` 全线 HTTP 422** | `agent-web-core/packages/agent-state/src/hitl-form.ts:381-382`、`turn-controller.ts:171-174` 与 Demo `useAgentWorkbench.ts:155` 对 `action="revise"` 默认发 `approved: true`，被 `agent-runtime-fastapi/schemas.py:36-37`（`action in ("cancel","revise") and approved is True`）100% 拒绝 | 真实后端下多轮 HITL 修订功能完全不可用 | `M35` / `M36` |
| **P0-C** | **前后端脱敏键集合零交集 & 高风险审批死循环** | 后端 `_sanitize.py:12-14` 保护 `sql`/`export_ticket`/`ticket_id`/`space_code`/`datasource_id`；前端 `hitl-form.ts:9-24` 却剥掉 `toolName`/`draftId`/`roundNum` 等，破坏 `RiskApprovalBeforeToolHook`（`hooks/builtins.py:390-446`）闭环 | 敏感键可能泄漏且前端回传字段破坏服务端高风险审批 | `M35` / `M36` |
| **P0-D** | **Anthropic/Gemini Thinking 签名跨层全丢** | `agent-core/phases/loop_steps.py:157-177,231-239` 未接 `chunk.thinking_signature`/`thinking_blocks`/`thought_signatures`/`source_model`/`source_api`；`agent-runtime/runner/converters.py:34-122` 落库回载再次丢弃（`reasoning_tokens` 全链路同样断档） | 多步工具调用在 Anthropic/Gemini 下必报 HTTP 400 | `M34` / `M35` / `M36` |
| **P0-E** | **`circuit_breaker` 终态三端裂脑** | `agent-core/phases/egress.py:332-338` 与 `agent-protocol/snapshot.py:627-642` 落 `completed`/`done`；`agent-web-core/turn-reducer.ts:777-802` 判 `error`/`failed`；`agent-runtime/runner/session.py:239-245` 审计记 `failed` | 熔断终态在协议快照、前端 UI 与审计日志间自相矛盾 | `M34` / `M35` / `M36` |
| **P0-F** | **Demo 4 条产物/报告路由全 404** | `agent-web-demo/useAgentWorkbench.ts:179` 与 `ReportReaderDrawer.vue:135-138,206,250` 硬编码 `/tasks/{uid}/artifact/download` 与 `/tasks/{uid}/report/{preview,paged-preview,pdf}`；真 FastAPI（`router.py:527`）仅挂 `GET /artifacts/{artifact_uid}`（被 `mockFetch.ts:1421-1487` 遮蔽） | Demo 接真后端时所有下载、预览、分页、PDF 全部 404 | `M36` |
| **P0-G** | **长会话 `>100` 条消息回刷丢最新回复** | `agent-runtime/stores.py:292-307` 与 `sqlalchemy/stores/conversation.py:354-375` 写死 `seq ASC LIMIT 100` 无游标；前端 `conversation-session.ts:715` 无参全量覆盖；无表模式 `router.py:300` 未挂该路由却被调用报 404 | 超过 100 条的长会话刷新页面后最新消息永久不可见 | `M35` / `M36` |

---

## 三、Top 10 低价值代码 / 上帝文件 / 重复轮子（RedTeam 1）

| 排名 | 对象 | 量化证据 | 治理方向 | 归属里程碑 |
| --- | --- | --- | --- | --- |
| 1 | `agent-web-demo/src/utils/htmlSanitizer.ts` | 854 LOC（577 行手写 CSS 词法器 + 零调用 `sanitizeHtmlFragment` L828；`ReportReaderDrawer.vue:414` 已有 `sandbox=""`） | 改零依赖 CSP `<meta>` + 极简 `<script>`/`</style>` 剥离 + 保留 `sanitizeSafeUrl`（收敛至 ~70 行） | `M36` |
| 2 | `agent-web-core/packages/agent-client/src/seq-store.ts` | 897 LOC（3-key + 5 内存 Map + 155 行伪事务回滚） | 改单 key 原子 JSON（收敛至 ~150 行） | `M35` |
| 3 | **SQL 词法 4 模块 9 处造轮子** | `safe-sql/limit_strip.py`（L178-391 内部 3 遍）+ `template.py`（L46-108 2 遍）+ `agent-plugins/excel/{sql_parser.py:89-261, dialects.py:13-52, granularity.py:61-198}` | 下沉 `safe-sql/lexer.py` 统一 `iter_sql_tokens(sql, *, dialect="ansi")` | `M34` / `M36` |
| 4 | `agent-llm/router.py` | 1,521 LOC（含 0 调用死函数 `_should_use_slot` L1057、4 遍 10 参工厂、6 遍查表、孪生 `Routed*Client`） | 拆 `pool.py` + `routed_clients.py` + `RouterOptions` | `M34` |
| 5 | `agent-llm/assembly.py` | 1,127 LOC（硬编码 4 家 `if/elif` 架空 `WireApiRegistry`、与 `handoff.py` 双遍 thinking 清洗、`handoff.py:163` 21 行手写克隆替代 `dataclasses.replace`） | 4 个 `_assemble_*` 下沉回各 adapter + 合并单趟清洗 + `dataclasses.replace` | `M34` |
| 6 | `safe-sql/ast_guard.py` | 1,512 LOC（3 套子系统混装、3 处复制粘贴、375 行隐藏列注入器全仓 0 内部调用） | 拆 `forbidden_functions.py` / `column_scope.py` / `projection_rewrite.py` / `ast_guard.py` | `M34` |
| 7 | `agent-core/prompts.py` | 723 LOC（307 行零运行价值 `PromptCatalog(Protocol)` 镜像空壳） | 收敛为单一 `frozen=True` dataclass | `M35` |
| 8 | `agent-web-core/packages/agent-client/src/client.ts` & `turn-reducer.ts` | `client.ts` 1,043 LOC；`turn-reducer.ts` 842 LOC（557 行巨型 `switch`） | 按职责拆分 `http.ts`/`sse.ts`/`endpoints.ts` 与子 reducer 映射表 | `M35` |
| 9 | **全仓 44 个 `>10` 参函数** | 最高 25 参：`TurnState` 25、`local_tool` 23、`HitlConfirmHook` 22、`Coordinator` 20、`TurnRunner` 18 等 | 收敛为 `Options`/`Config`/`Spec` 参数对象与 `kw_only=True` | `M34` / `M35` / `M36` |
| 10 | **样板重复与空壳类** | `sqlalchemy/stores/conversation.py` 5 处 `4×4=16` 嵌套写重试；`excel/dialects.py:183-250` 7 个零方法空壳 Dialect 子类；7 处 `_utc_now()`；`CompositeAuditStore` 纯转发 | 抽公共重试辅助、数据驱动 Dialect 表、共享 `utc_now()` | `M36` |

---

## 四、其他关键抽象契约 / 接缝 / 生产红线问题

### 4.1 L0 `agent-protocol`
- TS `SseEventFrame`（`ts/src/events.ts:235-239`）非判别联合，逼出 19 处 `as` 类型断言；
- `HitlFormField.metadata` 被 `extra="ignore"` 剥光（Demo `HitlPromptCard.vue:122-128` 读 `rows` 失效）；
- `evidence_meta.citations`（追加 vs 覆盖）与 `step_start` 重复帧（清空 vs 保留）Py/TS 归约分叉；
- `contract-check.mjs` 的 `matchesSchemaObject` 未校 `additionalProperties: false`；
- `reasoningTokens` 在 Schema/Py/TS 全链路缺失。

### 4.2 L1 `agent-core` & `agent-web-core`
- `0/159` Dataclass 使用 `kw_only=True`；58 个 `frozen=True` 暴露裸可变容器（`ModeSpec.model_slots` / `ToolSpec.parameters_schema` 存在跨租户污染风险）；
- `TurnState` 可变且并发工具 `replace(ctx)` 共享 dict/list；
- `RECONCILER_ORDER_CUSTOM_DEFAULT=60` 排在安全守卫（30/50）之后；
- `WorkingMemory(10)` 尾部 `guidance_note` 被 `ToolResultBudget(20)` 截掉；
- `pipeline.py:286` 漏合并 `result_summary`；重复 `tool_call_id` 吃掉真实结果；无 `CONTEXT_LENGTH_EXCEEDED` 自愈；`subagent/runner.py:514` 缺 `aclosing`；
- `agent-web-core`：14 个 REST 方法缺 `AbortSignal`；`cancelActiveRun` 在 `startTurn` 返回前取消制造孤儿 Run/409；`TaskBoardController.bindConversation` 切会话永久杀轮询；`resumeIfActive` 刚结束不回刷详情；`batchFrames: true` `onFrame` 读旧状态；TS 状态缺 `readonly`；`seqStore` 双 Tab 竞争。

### 4.3 L1 `agent-runtime`（含 `sqlalchemy` / `fastapi`）
- `TableMappingSpec.id_codec` 在 Conversation/TaskLedger/ParentJoin/EmbeddedAudit 0 调用；`status_to_db` 在 ToolAudit 0 调用且 TaskLedger 硬编码 `"failed"`；
- `EmbeddedJsonAuditStore` 复合主键退化多行覆盖；
- `BoundSessionProvider` 在并发工具审计/后台摘要/Coordinator 后台流 3 路径必撞并发或已关闭错误；
- `SessionFactoryProvider(commit_on_write=False)` 静默丢写入；
- `ScheduleRunner` 续约失锁吞错且 `record_execution` 无 `lease_owner` Fencing；
- `RedisStreamBroker` `MAXLEN~5000` 裁剪无缺口检测且默认 `auto_fallback=True` 多 Pod 脑裂；
- `LocalFsArtifactStore` 多 Pod 无跨进程锁且 `glob` 扫描；
- `stream_sse_response` `RunNotFoundError` 返空 200；`POST /runs/stream` 断连不取消后台；`ConversationStore` 锁内无界 `SELECT *`。

### 4.4 L2 `agent-plugins` 与 `markdown-kit` 跨生态错位
- `markdown-mermaid-py` 返回 `option.code`，但 `mapper.py`/Demo 只认 `diagramCode`；
- `report/postprocess.py:565-596` 丢弃 `parse_echarts_fence` 修复返回值重跑裸 `yaml.safe_load`；
- `ChartArtifactView.height`/`aspectRatio` 类型与 `markdown-echarts-py` 倒置且 `echartsTheme` 被丢弃；
- `extra_events` `dict(ev.get("data") or ev)` falsy 污染陷阱；
- `mapper.py` 11 个 `async_task_created` 扩展字段双端全丢；
- HITL `revise` 先 `consume()` 删草案再跑 LLM，中断即丢草案；
- `excel/dialects.py` 派生表重复列名报错、`KeyPrefixBucket` `SUBSTR(CAST(...))` 33× 全表扫、宽表画像 OOM；
- `PdfRenderClient.build_render_payload` 漏转 `MorphdocError`；`postprocess.py:473` 漏 `stat` `items`。

### 4.5 测试真实性盲区（RedTeam 4）
- 全 8 仓 **0 条真跨仓集成测试**；
- `agent-llm` 10 份 VCR 均为手写合成 JSON；
- `agent-runtime` 真 Redis 仅 1 用例，PG/Excel 仅玩具数据；
- Demo `remote-faults.test.ts` 喂的是 `mockFetch` 而非真 FastAPI 协议响应。

---

## 五、整改路线图（方案 B）

经拍板走 **方案 B**，在 `v1.1.0-rc.1` 发版前一次性根治以上问题，并以 `R04` 复审目标 **`≥ 88/100`（红队严苛口径）** 验收：

1. **阶段 0**：落盘 `R03`、`A10`（`C77`–`C84`）、`D37`–`D40`、`M34`–`M37` 与 `ROADMAP.md`；
2. **`M34`（L0）**：`agent-protocol`、`agent-llm`、`safe-sql` 契约加固、上帝文件拆分与 SQL 词法下沉；
3. **`M35`（L1）**：`agent-core`、`agent-web-core` 瘦身、防劫持/Thinking 签名/终态对齐/不可变容器与韧性加固；
4. **`M36`（Runtime / Plugins / Demo）**：`agent-runtime` 3 包、`agent-plugins` 2 包、`agent-web-demo` 路由/脱敏/游标/高并发生产红线与 `markdown-kit` 3 处错位修复；
5. **`M37`（真跨仓 E2E + `R04` 红队复审）**：落地 `pnpm run test:e2e`（2 套真跨仓端到端门禁）+ 全新 4 路红队复审产出 `R04` + 重打 12 包 `1.1.0-rc.1` 本地就绪。
