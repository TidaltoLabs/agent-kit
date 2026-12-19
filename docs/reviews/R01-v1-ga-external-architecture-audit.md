---
title: R01 · v1.0.0 GA 外来视角全局架构与源码深度审计基线
type: review-record
status: completed
updated: 2026-12-19
baseline_version: v1.0.0
baseline_score: 73/100
related:
  - "[[ROADMAP]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# R01 · `v1.0.0` GA 外来视角全局架构与源码深度审计基线

> 本文件为 **`v1.0.0` GA 基线的正式外部视角审查记录（`R01`）**，忠实记录本轮审计的客观发现、量化指标与评分基线，作为 `v1.1.0-rc.1` 架构纯化与真实故障淬火专项（`A09` / `M29`–`M33`）完成后产出 `R02` 复审报告的唯一对照基准。
> 编号遵循 `eng-audit` 规范使用 `R<N>`，与决策编号 `D<N>`、架构编号 `A<N>` 隔离。

---

## 一、范围与方法

| 项 | 内容 |
| --- | --- |
| **审计对象** | `TidaltoLabs/agent-kit` 总仓及全部 8 个子仓 / 12 个公开包（`v1.0.0` GA 基线，总计 169 个源码文件 / 62,984 LOC，74 个测试文件 / 38,020 LOC） |
| **对标参照** | Mario Zechner 开源的 `pi` / `pi-mono`（`pi-ai` / `pi-agent-core` / `pi-coding-agent` / `pi-web-ui`）——尊重二者问题域差异（企业级 Server-Driven 多租户控制平面 vs 本地优先极简编码智能体原语），仅从**设计逻辑与复杂度控制、积木式拆分与边界纯洁度、契约合理性、源码健壮性、测试真实度**五大工程维度横向对标 |
| **审计方法** | ① 运行总仓 `status` / `version-matrix` / `contract-check`（54/54 通过）与 `check:fast`（393 测试 + `mypy`/`tsc`/`vue-tsc` 全绿，27 秒）；② 逐仓通读核心生产源码与测试套件；③ 对全部关键缺陷执行源码行号复核与逻辑/安全绕过实证 |
| **审计结论** | **综合基线评分：73 / 100**（`pi-mono` 对照参考：89 / 100）；共检出 **14 项 P0 阻断级源码缺陷**、**20+ 项 P1 高影响缺陷**及 **6 大结构性架构债务** |

---

## 二、量化基线快照（供 `v1.1.0` `R02` 复审逐项对照）

### 2.1 五维度横向评分基线

| 评审维度 | `v1.0.0` (`R01` 基线) | `pi` (`pi-mono` 参照) | `v1.1.0-rc.1` (`R02` 目标) |
| --- | :---: | :---: | :---: |
| **1. 设计逻辑与复杂度控制** | **7.0 / 10** | 9.5 / 10 | ≥ 8.5 / 10 |
| **2. 积木式拆分与边界纯洁度** | **7.2 / 10** | 9.2 / 10 | ≥ 8.8 / 10 |
| **3. 契约合理性与跨端一致性** | **7.5 / 10** | 8.5 / 10 | ≥ 9.0 / 10 |
| **4. 源码健壮性与故障韧性** | **6.5 / 10** | 8.8 / 10 | ≥ 8.8 / 10 |
| **5. 测试真实度与工程可维护性** | **7.5 / 10** | 8.6 / 10 | ≥ 8.8 / 10 |
| **综合评分** | **73 / 100** | **89 / 100** | **≥ 88 / 100** |

### 2.2 全仓代码规模与工程复杂度基线

| 仓库 | 层级 | 源码文件 | 源码 LOC | 测试文件 | 测试 LOC | 测试数 | >1000 LOC 文件数 | 顶层导出 / 典型特征 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `agent-protocol` | L0 | 20 | 3,856 | 8 | 1,796 | 39 | 0 | TS 0 依赖；Py/TS/`contract-check.mjs` 三份手写校验，5 处漂移 |
| `agent-llm` | L0 | 25 | 8,764 | 9 | 5,482 | 59 | 3 | 仅 `httpx`+`PyYAML`；2,350 行硬编码模型/预设表；私有 `SystemOne` 升格 L0 |
| `safe-sql` | L0 | 7 | 1,866 | 4 | 1,040 | 27 | 0 | 0 运行依赖 + `mypy strict`；但混入 `SpaceTable` 与 BI 中文 Top-N 意图正则 |
| `agent-core` | L1 | 20 | 9,877 | 14 | 7,717 | 65 | 3 | 0 Web/DB 依赖；92 字段三袋混装；184 扁平导出；12 文件硬编码中文；平均 118 行/测试 |
| `agent-runtime` | L1 | 28 | 12,907 | 14 | 8,134 | 70 | 4 | 3 包物理拆分解耦优秀；4 层门面包装漂移；0 真 Redis/Lua 与 0 真 PG 测试 |
| `agent-web-core` | L1 | 16 | 4,943 | 6 | 3,666 | 39 | 1 | **0 `any` / 0 `@ts-ignore`**；`turn-reducer.ts` 1,303 行；Session/Turn/TaskBoard 联动需胶水 |
| `agent-plugins` | L2 | 39 | 16,522 | 18 | 9,530 | 99 | 4 | `agent-eval` 0 runtime 依赖；主包 `__init__.py` 751 行导出 228 符号；34/29 参构造 |
| `agent-web-demo` | Demo | 14 | 4,249 | 1 | 655 | 12 | 1 | 0 `v-html`；仅 1 测试文件；350 行胶水暴露 SDK DX 痛点 |
| **合计** | **8 仓 / 12 包** | **169** | **62,984** | **74** | **38,020** | **393** | **16** | **0 裸 `except:`、0 `TODO/FIXME`；但纯 Mock 孤岛导致 14 项 P0 逃逸** |

---

## 三、值得保留的硬核工程优势（不得在重构中退化）

1. **依赖树极度克制与打包纪律**：`safe-sql` 0 依赖、`agent-protocol/ts` 0 依赖、`agent-llm` 零重型厂商 SDK、`agent-core` 零 Web/ORM、`agent-runtime` 物理三拆、`tidaltolabs-agent-eval` 零 `agent-runtime` 强依赖；全 Python 严守 PEP 420（0 命名空间 `__init__.py` 违规）、全量 `py.typed`、npm 声明 `"sideEffects": false`、TS 全仓零 `any`。
2. **KV Prefix 缓存保鲜机制**：易变日历/HITL 回执/路由指令下沉 `user` 尾块、`ephemeral_tail_messages` 发包瞬态投影、80K KV 水印与 `tools_tokens` 偏移核算。
3. **分布式并发原语意识**：`RedisStreamBroker` 单条 Lua 原子发帧与终态前 CAS 解锁、`RedisHitlDraftStore` 5-ARGV Lua 原子消费、`Gateway` `{user_id}` hash-tag 同槽扣减、`McpToolAdapter` 按用户隔离 LRU + CAS 过期重建。
4. **存量库适配与评测工程化**：`agent-runtime-sqlalchemy` 独立 `MetaData` + 列时区自省 + `alembic_guard` + 公开 `verify_*_contract`；`agent-eval` 纯 AST `KernelBoundaryGuard`、三纪律棘轮 `CoverageGuard` 与配对 z 检验脱敏基线。
5. **前端无头底座与零 `v-html`**：原生对齐 React `useSyncExternalStore`、`leadingImmediate` RAF 合帧器、占位符增量剪枝防 $O(N^2)$、Demo 零 `v-html` 渲染。

---

## 四、阻断级问题清单（14 项一手复核 P0 缺陷）

| # | 所属子仓 | 问题与线上后果 | 源码位置 | 归属里程碑 |
| --- | --- | --- | --- | :---: |
| **P0-1** | `agent-core` | **`LlmMessage.plain_text()` 语义误用**：仅提取 `type=="text"`，对 `tool_result`/`tool_call` 返回 `""` -> **Tier 2 滚动摘要 100% 静默丢弃全部工具结果**，**Subagent 观测兜底永远为空壳** | `repos/agent-core/src/tidaltolabs/agent_core/compaction.py:408`, `tool_batch.py:676,737` | `M30` |
| **P0-2** | `agent-core` | **作用域级熔断器彻底失效**：`before_tool` 构造 `ToolCallRequest` 永远是默认 `scope_key="default"`，`after_tool` 才传入真实 `scope_key`，非默认作用域永不拦截 | `repos/agent-core/src/tidaltolabs/agent_core/tool_batch.py:511` vs `698`, `hooks.py:857` | `M30` |
| **P0-3** | `agent-core` | **高风险审批安全门禁三连破防**：默认 `AgentRuntimeApp` 空 pipeline 且 `ToolRegistry.dispatch` 对 `require_approval` 直接放行；`RiskApprovalBeforeToolHook` 默认 `fail_open`；回执不校验参数且 `action="revise"` 仍 `approved=True` 反手直接执行 | `repos/agent-core/src/tidaltolabs/agent_core/tools.py:790-804`, `hooks.py:911-954`, `context.py:27-37` | `M30` |
| **P0-4** | `agent-runtime` | **`LocalFsArtifactStore.save_file(move=True)` 取消竞态双删数据丢失**：在 `unlink_task` 删 `src` 期间被取消，等待 `src` 删完后 `raise`，被外层 `except BaseException:` 捕获回滚再删 `target`，源与目标双失 | `repos/agent-runtime/src/tidaltolabs/agent_runtime/artifacts.py:470-488` | `M31` |
| **P0-5** | `agent-runtime` / `fastapi` | **SSE 客户端断连确定性泄漏**：`subscribe_sse`、FastAPI `_sse_generator`、`service.stream_*` 均漏 `contextlib.aclosing(...)`，客户端断连后 `pump_task` 持续驻留、占用 Redis 订阅连接并灌入无界 `asyncio.Queue()` | `repos/agent-runtime/src/tidaltolabs/agent_runtime/broker.py:104,425,1205`, `packages/agent-runtime-fastapi/.../router.py:238-243,278-283` | `M31` |
| **P0-6** | `agent-runtime` | **Redis `xread` 异常 100% CPU 零退避空转 + 跨 Worker 无法中断阻塞**：`xread` 异常跳过 `wake.wait()` 死循环狂刷；跨 Worker `cancel_run` 无 Pub/Sub 中断通道；`shutdown()` 漏关 `_url_client` | `repos/agent-runtime/src/tidaltolabs/agent_runtime/broker.py:1130-1182,1211-1242,1362-1410` | `M31` |
| **P0-7** | `agent-runtime-sqlalchemy` | **PostgreSQL 事务中止崩溃与方言误判**：`BoundSessionProvider` 未开 `begin_nested()` SAVEPOINT，6 处 `except IntegrityError` 必在 PG 炸 `InFailedSqlTransaction`；`coerce_session_provider` 默认方言 `"postgresql"` 致 SQLite 撞 `FOR UPDATE`；`upgrade_schema()` 忽略 `include` | `repos/agent-runtime/packages/agent-runtime-sqlalchemy/src/tidaltolabs/agent_runtime_sqlalchemy/session.py:160-177`, `stores.py:174-208,1286-1312` | `M31` |
| **P0-8** | `agent-web-core` | **`AgentClient.streamRun` 无限重连死循环**：`state.cursor` 在调用用户 `onFrame` 前推进；`onFrame` 抛业务异常未被排除重试，`cursor > cursorBefore` 每次重置 `attempt=0`，永远耗不尽 `maxRetries` | `repos/agent-web-core/packages/agent-client/src/client.ts:669,785-828` | `M31` |
| **P0-9** | `agent-llm` | **内联错误重试 `or True` 逻辑永真 + 带日期模型窗口塌陷 32K**：`insufficient_quota` 被标 `retryable=True`；`context_window` 仅 `exact` 匹配致 `claude-sonnet-4-5-20250929`/`gpt-4o-2024-11-20`/`gemini-2.5-pro-preview-*` 全塌陷至 32K（缩水 4–31 倍） | `repos/agent-llm/src/tidaltolabs/agent_llm/adapters/base.py:137`, `capabilities.py:799-805` | `M29` |
| **P0-10** | `agent-llm` | **Responses 复制粘贴 Google `generationConfig` + Anthropic 多 thinking 块毁签名 + 连接池锁空窗竞态**：多 thinking 块拼接仅留末尾 signature 下轮必 400；`_borrow_http_client` 释放锁后增 `_inflight_counts` 引发 `reload`/`aclose` 关闭在途客户端 | `repos/agent-llm/src/tidaltolabs/agent_llm/assembly.py:672-676`, `adapters/anthropic_messages.py:216-219`, `router.py:699-746` | `M29` |
| **P0-11** | `safe-sql` | **3 处已实证 AST 沙箱绕过 + `render_literal` SQL 注入**：PG 别名 `JOIN org AS public` 绕过整行 PII；DuckDB `SELECT COLUMNS('.*')` 绕过列黑名单；`SELECT pg_read_file(...)`/`query_to_xml(...)`/`LOAD_FILE(...)` 零拦截；公开 `render_literal` 在 MySQL 反斜杠转义下可闭合引号注入 | `repos/safe-sql/src/tidaltolabs/safe_sql/ast_guard.py:252-340`, `template.py:137-161` | `M29` |
| **P0-12** | `agent-plugins` | **安全与配额双边策略镜像反转**：`TwoStageSafetyGuardHook(fail_open)` 因 `SemanticSafetyRechecker` 硬编码 fail-closed 仍拦截；`GatewayQuotaReconciler(fail_closed)` 因 `DailyTurnQuotaGuard.charge` 吞错返回 `over=False` 全放行 | `repos/agent-plugins/src/tidaltolabs/agent_plugins/safety/guard.py:303-342`, `gateway/admission.py:245-247`, `gateway/reconciler.py:26-47` | `M32` |
| **P0-13** | `agent-plugins` | **Excel 分块破坏全局 `ORDER BY` + 满额全表扫 + 公式注入绕过**：`PLAIN_SELECT_FORBIDDEN_KEYWORDS` 未禁 `ORDER BY` 致全局排序破坏；满额探测对后续 5 万行分块无 `LIMIT 1` 全量拉取；公式注入漏防前导空格与 `\n` | `repos/agent-plugins/src/tidaltolabs/agent_plugins/excel/chunker.py:31-49,1001,1359-1379`, `exporter.py:64,125-129` | `M32` |
| **P0-14** | `agent-plugins` | **HITL `max_revisions` 竞态丢草案/无限续命 + 3 处敏感载荷漏脱敏**：先 `consume()` 后检 `max_revisions` 再 `max(60, ...)` 写回；`on_before_confirm` 返 `RouteHitlPause`、`report/pipeline.py:958`、`pdf/client.py:483` 漏剥受保护键 | `repos/agent-plugins/src/tidaltolabs/agent_plugins/hitl_confirm.py:359-395,484-497`, `report/pipeline.py:958-964`, `pdf/client.py:483-501` | `M32` |

---

## 五、高影响 P1 缺陷与结构性架构债务

### 5.1 高影响 P1 缺陷汇总

- **`agent-protocol`**（归 `M29`）：Py/TS 5 处实证漂移（`NaN`/`Infinity` 打崩 TS、`2026-02-30` V8 滚转、Unix 时间戳、`options[].metadata: null`、默认值输出不对称、`merge_task_record` 同终态覆写进度）；`contract-check.mjs:371-398` 用 `isEmptyDefault` 遮蔽漂移且残留无效 `finishReason`；`TurnFrameAccumulator` 不校 `ALLOWED_TRANSITIONS` 产出 `status="completed"/phase="failed"` 分裂快照；`CanonicalMessage` 错继 `extra="forbid"`。
- **`agent-llm`**（归 `M29`）：`extract_mode="reasoning_content"` 意外禁用中文网关 `<think>` 兜底；OpenAI Completions `stream()` 漏 `reasoning_fallback_into_content`、`ToolCallAccumulator` 拼坏重复 `function.name`；Responses 漏监听工具增量且 `complete()` 漏检 `status="failed"`；Google 漏检 `promptFeedback.blockReason`；`Retry-After` 缺 HTTP-date 支持且被截断至 8s；`FileConfigSource.watch` 阻塞 loop 并吞错；`SystemOneAdapter` 无界并发。
- **`safe-sql`**（归 `M29`）：`limit_strip.py` 不认 PG `OFFSET 10 ROWS LIMIT 20` 导致全量导出静默丢前 10 行、不认 `FETCH FIRST N ROWS ONLY`、ANSI 单引号末尾反斜杠 `'C:\'` 致词法器失步；`render_literal(True, "boolean")` 返 `"1"` 不兼容 PG 布尔列。
- **`agent-core`**（归 `M30`）：`micro_compact_messages(keep_recent_tool_rounds=0)` `-0 == 0` 负索引失效；`ProtocolPairingReconciler` 每步重建 `LlmMessage` 破坏幂等并抹掉 `tool.metadata`；`tier2_compaction_failed` 为死代码；并发批中段 `AfterToolHook` 早退丢弃已执行兄弟结果并写假错误占位；无 per-tool timeout；审计监听器无异常隔离；子代理 Token/LLM 漏加父账本且超时不闭合 `subagent_step`、`preserve_tool_prefix=True` 未继承主前缀且锁死渐进披露；默认 Hook `order` 冲突（审批先于 Schema 校验与熔断）；`search_tools` `producers` 逻辑写反。
- **`agent-runtime`**（归 `M31`）：`GET /capabilities` 丢弃 `user` 泄露受限模式；无表模式无跨用户 `conversationUid` 隔离；`TurnLifecycleCoordinator` 先建会话后鉴权；12 个 FastAPI 路由未走统一领域错误映射；`MappedSqlTaskLedgerStore` 扁平产物 `artifact_uid=task_uid` 致下载 404；`EmbeddedJsonAuditStore` 缺 `FOR UPDATE` 且先 SQL `LIMIT 500` 致跨租户饿死；`MessageCodecAdapter` 多进程写 `seq` 无行锁；`runner.py:774` 在判空 handler 前 pop 载荷；`scheduler.py` 漏夏令时往返校验；`artifacts.py` `validate_object_key` 漏拦反斜杠与 NUL 且全局粗锁。
- **`agent-web-core` / `demo`**（归 `M31` / `M32`）：`turn-reducer.ts:712` 并发子代理 `stepId` 碰撞；`hydrateTurnState` 设 `lastSeq=0` 致续流文本翻倍；`circuit_breaker` 归约为 `completed` 与后端冲突；`TaskBoardController` 幽灵任务无限轮询与缺 `dispose()`；`hitl-form.ts:109` `maxRevisions === 0` 语义反转与 `/g` 正则 `lastIndex` 污染；`seqStore` 每 Token 同步写 `sessionStorage` 且无淘汰；401 刷新缺代际号；HTTP 204 崩溃；Demo `exportPdf()` 未触发真实 Blob 下载、脆弱 regex sanitizer 可被 `<svg/onload=...>` 绕过、`ReportReaderDrawer` 绕过 `AgentClient` 裸调 `fetch`。
- **`agent-plugins`**（归 `M32`）：`Report` 阶段 4 重复解析 7 遍 Markdown 且 `_is_zero_series_echarts_spec` 白跑两遍；`fix_mermaid_fences` 异常原样回落；`InMemoryQuotaStore` 共享 LRU 池导致高频请求挤出用户日配额清零；`BoundedTtlCache.set` 全表 $O(N)$ 扫描；`agent-eval` 三处 P95 公式不一致、未用 `openpyxl` extra、`XlsxArtifactValidator` 无 Zip Bomb 限制。

### 5.2 六大结构性架构债务（需在 `v1.1.0` 刮骨疗毒）

1. **三袋混装 + 7-flag 开关汤**：`agent-core` `TurnState`(42) + `AgentContext`(32) + `TurnRunContext`(18) 合计 92 字段状态归属模糊；子代理用 7 个布尔开关关闭控制平面并在 `phases.py` 散布 6 处 `is_subagent` 特判；顶层扁平导出 184 符号。
2. **领域与语言倒灌 L0/L1**：`safe-sql` 混入 BI 意图正则与数仓模型；`agent-protocol` L0 固化 `exportTicket`/`scopeCode`/`sqlTrace`；`agent-llm` 将私有 `SystemOne` 升格 L0；`agent-core` 12 文件硬编码简体中文提示词与 BI/运维模板。
3. **三份手写协议校验器缺乏单一事实源**：Py / TS / `contract-check.mjs` 手写维护已出现 5 处漂移。
4. **`agent-runtime` 4 层包装与 4 处历史垫片债务**：`TurnRunner -> TurnLifecycleCoordinator -> AgentSessionService -> FastAPI Router` 产生死字段、默认值分裂与重复鉴权；4 处 `__getattr__` 垫片削弱强类型检查。
5. **`agent-plugins` 杂物抽屉化**：无 `entry_points` 发现协议，3 个空依赖 extras，顶层导出 228 符号，`ExcelExportCapability` 34 参、`ReportCapability` 29 参，`excel` 强绑 Doris/StarRocks 方言。
6. **纯 Mock 孤岛测试反模式**：0 真 Redis/Lua、0 真 PostgreSQL、0 真模型 VCR 录播、0 真 SQL 引擎验证；测试按里程碑堆砌出 500 行巨无霸函数，多处 monkey-patch 死代码制造高覆盖率幻觉。

---

## 六、冻结基线与待办映射

| 项 | 基线值 |
| --- | --- |
| **冻结基线版本** | `v1.0.0` GA（全 8 仓 / 12 公开包，2026-12-19） |
| **既有决策 / 架构 / 里程碑** | `D01`–`D28` / `A01`–`A08`（`C01`–`C65`） / `M01`–`M28` |
| **触发的新一轮演进** | `D29`–`D36` → `A09`（`C66`–`C76`） → `M29`–`M33`（目标：`v1.1.0-rc.1`） |
| **复审对照计划** | `M33` 编码与真基础设施门禁全绿后，按同维度同标准执行 **`R02` 复审**，对比 `R01` 逐项核验评分与缺陷清零率 |
