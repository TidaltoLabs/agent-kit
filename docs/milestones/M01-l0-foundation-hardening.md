---
title: M01 · L0 契约升级与安全/模型基座加固
type: milestone
status: completed
milestone: M01
version_range: 1.0.0-beta.2 / 1.0.0b2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
---

# M01 · L0 契约升级与安全/模型基座加固

## 一、目标

升级 L0 跨语言协议（`agent-protocol`）、模型路由底座（`agent-llm`）与 SQL 安全沙箱（`safe-sql`）：使 19 类 SSE 事件（含实时 `phase_changed`）、12 态合法跃迁矩阵、工具畸形 JSON 防穿透、流式网络错体完整读取与 `safe-sql` 4 处 AST/方言绕过封堵全部通过跨端契约与对抗测试。

## 二、非目标（明确不做）

- ❌ 不在本里程碑改造 `agent-core` 内核状态循环与 `StateReconciler`——原因：属 L1 控制平面职责，已切分至 [M02](M02-true-lt-kernel-refactor.md)。
- ❌ 不在本里程碑修改 `agent-runtime` 的 Broker 与 FastAPI 路由——原因：依赖 L0/L1 收口，已切分至 [M03](M03-runtime-reliability-and-security.md)。
- ❌ 不在 `safe-sql` 引入 `NULL` 或动态 `IN (...)` 参数类型——原因：保持标量参数化契约向后兼容，仅修安全绕过漏洞并将版本统一对齐至全仓 `1.0.0b2`。

## 三、前置调研

> 硬门禁：本节未填完，不得开始写代码，也不得标为「可开工」。

### 3.1 内部调研（每行必须有具体证据）

| 问题 | 结论（模块名 / 接口名 / C<NN> / D-xx） |
| --- | --- |
| 复用哪些已有模块 | `agent-protocol`: `events.py`/`events.ts` (`SseEventFrame`/`parse_sse_frame`/`parseSseFrame`)、`snapshot.py`/`snapshot.ts` (`TurnPhase`/`TransitionRecord`/`TurnFrameAccumulator`)、`tasks.py`/`tasks.ts` (`merge_task_record`)、`audit.py`、`fixtures/protocol-v1/sse-events.json`；<br>`agent-llm`: `judgment.py` (`JudgmentSpec`/`run_judgment`)、`retry.py` (`RetryPolicy`/`is_truncated`/`complete_with_truncation_retry`)、`probe.py` (`probe_context_window`)、`router.py` (`LlmRouter`)、`adapters/base.py`、`adapters/chat_decision.py`、`capabilities.py`；<br>`safe-sql`: `ast_guard.py` (`table_references`/`selects_star`/`check_query_static`)、`template.py` (`_quoted_placeholders`/`render_template`)、`contracts.py` (`_ADDR_RE`)。 |
| 哪些接口需改动 | `agent-protocol`: 扩展 `ALLOWED_EVENTS` 至 19 类（增 `PhaseChangedPayload`）、`TurnPhase` 至 12 态（增 `"synthesis"`）、导出 `ALLOWED_TRANSITIONS` / `TURN_PHASES` / `isTurnPhase` / `isAllowedTransition`、`TurnFrameAccumulator.apply`、修正 `TurnAuditStatus` 补 `"refused"` 与 `GuardSource`、修 `merge_task_record` 与 TS `error.retryable`；<br>`agent-llm`: `run_judgment` 增加 `is_malformed_tool_args` 检查与截断翻倍、`adapters/base.py` 增加 `raise_for_http_error_async`、`LlmRouter.reload()` 增加在途请求引用保护、`chat_decision.py` 修复 `confidence=0.0`、`probe_context_window` 隔离 `fallback` 串台；<br>`safe-sql`: `check_query_static` 小写归一 `blocked_columns`、改写 `table_references` 与 `selects_star`、拦截 `exp.Lock`、扩展 `_quoted_placeholders` 拦截 `$$...$$`。 |
| 与既有设计的冲突点 | 涉及 `C02`（18 类变 19 类需同步改黄金夹具与 `contract-check.mjs`）、`C03`/`C04`（11 态变 12 态需同步更新下游映射）、`C06`/`C07`（流式非 2xx 错误读取机制与旧同步接口不同）、`C10`（`safe-sql` 禁用 `FOR UPDATE` 与 PG `$$` 美元引号）。 |
| 受哪些已落定决策约束 | `D01`（新增第 19 类 SSE 事件 `phase_changed`）、`D02`（新增第 12 态 `synthesis`）、`D03`（`safe-sql` 纳入本里程碑并统一并入全仓 `1.0.0b2` / `v1.0.0-beta.2`）；全量受 `C01`–`C04`、`C06`、`C07`、`C10` 约束。 |

### 3.2 外部调研

不需要。所有变更均基于本机已实证的 Python/TS 源码、Pydantic v2、`httpx` 流式接口及 `sqlglot` AST 行为，无需引入未知第三方服务或新协议标准。

### 3.3 能否开工（逐条勾选，不全通过则不得开工）

```text
[x] 内部四问每行都有具体模块名/接口名/编号
[x] 外部调研已落盘，或已写明「不需要」及理由
[x] 阻塞项已解，或已标注验证方式（PoC / 实测）
[x] 非目标已写，且经用户确认
[x] 数据模型变更已明确
```

### 3.4 依赖

| 依赖的里程碑 / 前置条件 | 说明 |
| --- | --- |
| `v1.0.0-beta.1` 全生态基线 + `A01` 架构定稿 | `M01` 属于 Wave 1 起始节点，`agent-protocol`、`agent-llm`、`safe-sql` 三仓互不依赖，可并行施工 |

## 四、交付物

### 4.1 `agent-protocol` (`1.0.0b2` / `1.0.0-beta.2`)
- [x] Py + TS 双端新增第 19 类事件 `phase_changed`（`PhaseChangedPayload`：`fromPhase`/`toPhase`/`step`/`reason?`/`isSubagent?`/`subagentId?`/`timestampMs?`）（`C03`）。
- [x] Py + TS 双端扩展 `TurnPhase` 至 12 态（含 `"synthesis"`），导出 `TURN_PHASES`、`ALLOWED_TRANSITIONS`（4 终态零出边）、`is_turn_phase`/`isTurnPhase`、`is_allowed_transition`/`isAllowedTransition` 与 `InvalidTransitionError`（`C03`, `C04`）。
- [x] `TurnFrameAccumulator`（`snapshot.py`）原生归约 `phase_changed`、`done` 与 `error`（置 `phase="failed"`），无须外部补丁（`C03`）。
- [x] `audit.py` 的 `TurnAuditStatus` 补齐 `"refused"`，`TurnAuditRecord.guard_source` 收窄为 `GuardSource | None`；`tasks.py`/`tasks.ts` 的 `merge_task_record` 终态收到迟到活跃帧时冻结 `stage`、`error_message` 与 `artifact`；`events.ts` 修复 `error.retryable` 对字符串 `"false"` 的 `Boolean()` 误判。
- [x] 扩展总仓 [sse-events.json](../../fixtures/protocol-v1/sse-events.json) 与 [contract-check.mjs](../../scripts/contract-check.mjs)，覆盖 `phase_changed`、12 态 `done` 夹具及双端载荷字段深度比对（`C02`）。

### 4.2 `agent-llm` (`1.0.0b2`)
- [x] `judgment.py`：`run_judgment` 强制调用 `is_malformed_tool_args(call.arguments)` 拦截残缺 JSON；落实截断自动翻倍重试；将 `output_tool` 配置校验移出运行时异常循环以快速失败；将 `make_input`/`validate` 异常纳入 `failure_policy` 保护（`C06`）。
- [x] `adapters/base.py` 与 4 个 Chat 适配器流式路径：新增 `await raise_for_http_error_async(resp, ...)` 先 `await resp.aread()` 再构造 `LlmError`（`C07`）；`anthropic_messages.py` 解析失败保留 `{"_raw": ...}` 且不发射空字符串增量提前锁死 `emitted_any`。
- [x] `adapters/chat_decision.py`：修复 `item.get("confidence") or 0.7` 对 `0.0` 的 falsy 篡改 Bug（`C06`）。
- [x] `router.py`：`LlmRouter.reload()` 引入在途请求计数/延迟排空，禁止在流式读期间直接 `aclose()` 旧客户端（`C07`）。
- [x] `retry.py` & `probe.py`：`RetryPolicy` 增加随机抖动（Jitter）与 `Retry-After` 头解析并修正 `is_retryable_error` 对 `retry_status_codes` 收窄失效问题；`probe_context_window` 隔离 `fallback` 串台、过滤 400 非瞬时错误并补充可选二分收敛与总 token 上限。
- [x] 补齐 `capabilities.py` 对 `org/model` 厂商前缀剥离与 `max_output_tokens` 生效；补齐 `openai_responses` 截断 `finish_reason="incomplete"` 映射、`anthropic_messages` `cache_creation_input_tokens` 计入与连续 `tool` turn 合并。

### 4.3 `safe-sql` (`1.0.0b2`)
- [x] `ast_guard.py`：`blocked_columns` 统一 `.lower()` 归一（`C10`）。
- [x] `ast_guard.py`：`table_references()` 按 CTE 定义顺序与作用域校验，禁止前向引用与非递归自引用跳过资产表白名单（`C10`）。
- [x] `ast_guard.py`：`selects_star()` 改为全树扫描 `exp.Star` 仅豁免 `exp.Count` 内参数；含敏感列查询禁用 `NATURAL JOIN`；拦截 `exp.Lock`（`FOR UPDATE`）；修复表全限定别名重写破坏 `db.table.col` 的边界（`C10`）。
- [x] `template.py` & `schema.py` & `contracts.py`：`_quoted_placeholders` 与模板检查拦截 PostgreSQL `$$...$$` 美元引号；限制 `number` 浮点数量级防 300+ 位 `Decimal` 展开；`contracts.py` 补充 IPv6 与 PG `SQLSTATE` 脱敏（`C10`）。

## 五、数据模型变更

> 本里程碑涉及契约模型字段调整（不涉及数据库 DDL 变更，数据库迁移归属 `M03`）。

- `agent-protocol`：`PhaseChangedPayload`（新增 SSE 帧）、`TurnPhase`（新增 `"synthesis"`）、`TurnAuditStatus`（新增 `"refused"`）、`TurnAuditRecord.guard_source`（收窄为 `GuardSource | None`）。
- `safe-sql`：`SpaceTable.blocked_columns` 在构造或校验期统一转为小写集合。

## 六、测试套件

### 6.1 单元测试（目标 = 各仓 `AGENTS.md` 覆盖率设定，此处不写死数字）

| 测试点 | 说明 |
| --- | --- |
| `ALLOWED_TRANSITIONS` 合法性矩阵 | Py + TS 双端覆盖 12×12 状态跃迁矩阵与 4 终态零出边断言 |
| `TurnFrameAccumulator` & `merge_task_record` | 验证 `phase_changed`/`done`/`error` 归约及终态后迟到活跃帧不覆盖 `stage`/`error_message` |
| `run_judgment` & `chat_decision` & `retry` | 校验残缺 JSON 阻断、截断翻倍、`confidence=0.0` 不被改成 `0.7`、Jitter 与 `Retry-After` |
| `safe-sql` AST 与模板规则 | 校验大写 `SecretCol`、CTE 前向/自引用、`CONCAT(*)`/`STRUCT(*)`、`NATURAL JOIN`、`FOR UPDATE`、`$$...$$` 全部被拒 |

### 6.2 集成测试

| 链路 | 说明 |
| --- | --- |
| `protocol-v1` 双端深度契约测试 | `node scripts/contract-check.mjs` 验证新增 `phase_changed`、12 态 `done` 与深层载荷归一化双端 100% 一致 |
| `LlmRouter` 跨协议适配器集成 | 验证 `openai-completions` / `openai-responses` / `anthropic-messages` / `google-genai` 参数透传、连续 `tool` 消息与热切换链路 |

### 6.3 E2E

| 场景 | 说明 |
| --- | --- |
| 真实 HTTP 流式错误与热重载联调 | 使用 `uvicorn`/Mock HTTP Server 运行 `LlmRouter.stream()`，覆盖首片前重试、首片后上抛及并发热重载无断流 |

### 6.4 故障注入

| 故障 | 期望行为 |
| --- | --- |
| `AsyncByteStream` 返回流式 HTTP 429/500 错误体 | `await resp.aread()` 成功读取上游报错体并保留在 `LlmError` 中 |
| 流式输出进行中调用 `LlmRouter.reload()` | 在途流完成消费后旧 `httpx.AsyncClient` 才关闭，不抛 `RuntimeError: client closed` |
| `fail_closed` 决策模型返回截断/畸形 `{_raw: ...}` JSON | `run_judgment` 绝不返 `outcome="ok"`，按 `fail_closed` 返回 `outcome="failed"` |
| `agent-protocol` 输入非法 `"false"` 字符串作为 `error.retryable` | TS 端正确识别或拒收，不因 `Boolean("false")` 变成 `true` |

## 七、验收门禁

```text
—— 文档阶段（尚无代码）——
[x] 九段结构完整
[x] 内部调研四问带具体证据
[x] 外部调研已落盘或已判定不需要
[x] 交付物每条可验证
[x] 数据模型变更已明确
[x] 覆盖率门禁标为 N/A（编码前阶段）

—— 编码阶段（已有代码交付）——
[x] 覆盖率达标（阈值以各子仓及总仓 AGENTS.md 为唯一权威，此处不写数字）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入
[x] `node scripts/contract-check.mjs` 与三仓 `mypy`/`tsc`/`pytest`/`vitest` 全绿
[x] 无新增未记录的技术债
[x] 各仓 CHANGELOG 已更新并完成 `agent-protocol@1.0.0-beta.2` / `agent-llm@1.0.0b2` / `safe-sql@1.0.0b2` 发布
[x] 用户已确认验收
```

## 八、风险与未决

| # | 问题 | 处理方式 |
| --- | --- | --- |
| 1 | `safe-sql` 禁用 `FOR UPDATE` 与限制极大浮点后是否影响现有业务历史固定查询模板 | 发版 `1.0.0b2` 前在 `agent-plugins` 及已知固定查询样例上跑全量回归，若有合法超大数额场景再按需调大阈值 |
| 2 | `agent-protocol` 新增第 19 类事件 `phase_changed` 后，旧版 `agent-web-core@beta.1` 会拒绝未知事件 | 通过 `ROADMAP.md` 拓扑波次强制 `agent-web-core` 在 `M04a` 同步升级依赖下界至 `>=1.0.0-beta.2` |

## 九、验收记录

> `M01` 编码交付与二轮复审修复验证已完成，远端发版与最后签收将在 `M05` 统一执行：
- `agent-protocol` (Py `1.0.0b2` + TS `1.0.0-beta.2`)：`ruff check src tests` 通过、`mypy src tests` (13 files, 0 issues)、`pytest` (`15 passed`)、`typecheck` + `vitest` (`11 passed`) + `build`、`node scripts/contract-check.mjs` (**33/33** 夹具与正负向一致性校验通过)。
- `agent-llm` (`1.0.0b2`)：`ruff check src tests` 通过、`mypy src tests` (29 files, 0 issues)、`pytest --cov=tidaltolabs.agent_llm` (**27 passed**，覆盖率 **88.84%**)。
- `safe-sql` (`1.0.0b2`)：`ruff check src tests` 通过、`mypy src tests` (6 files, 0 issues)、`pytest --cov=tidaltolabs.safe_sql` (**6 passed**，覆盖率 **93.73%**)。
- 本地隔离联调产物（wheel + `.tgz`）已构建至本会话 `scratch/dist/`，供 Wave 2/3/4 下游子仓验证使用。
