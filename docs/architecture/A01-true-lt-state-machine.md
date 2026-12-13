---
title: A01 · 真 LT（水平触发）状态机与全生态加固架构规格
type: design-spec
status: calibrated-v2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[SEAMS]]"
---

# A01 · 真 LT（水平触发）状态机与全生态加固架构规格

> 本文回答：**`v1.0.0-beta.2` 的真水平触发（Level-Triggered）控制平面、跨语言协议、持久化数据模型与各层安全边界长什么样，哪些是不能违反的。**
> 决策取舍依据见 [演进路线图](../../ROADMAP.md)（`D01`–`D03`）；本文锁定约束、DDL、接口契约与状态机流程。

---

## 一、设计约束（`C01`–`C16`）

| # | 约束 | 类型 | 来源 | 对架构的强制影响 |
| --- | --- | --- | --- | --- |
| **C01** | 8 个子仓只聚合不合并，各自独立发包；Python 仓严格使用 PEP 420 原生命名空间（`src/tidaltolabs/` 下禁放 `__init__.py`）；跨仓依赖与发版严格遵循 `L0 -> L1 -> L2 -> Demo` 单向无环拓扑。 | 客观 | `AGENTS.md` §1 / §2 / §3 | 禁止总仓直引子仓源码或下层反向依赖上层；发版按拓扑波次推进。 |
| **C02** | `agent-protocol` Python 与 TypeScript 契约 100% 同源；SSE v1 帧 `seq` 必须单调递增正整数；双端 `parse_sse_frame` / `parseSseFrame` 必须通过 `fixtures/protocol-v1/sse-events.json` 与 `contract-check.mjs` 深度载荷比对。 | 客观 | [01-agent-protocol.md](../specs/01-agent-protocol.md) | 任何事件增改必须双端同步并扩充黄金夹具，未过 `contract` 门禁不得推进下游。 |
| **C03** | SSE v1 事件白名单升级为 19 类，新增 `phase_changed` 实时状态跃迁事件；`TurnPhase` 升级为 12 态（在原 11 态基础上增补 `synthesis`）；`done.telemetry` 保留兼容读取。 | 工程 | `D01` + `D02` | `agent-core` 每次跃迁发射 `phase_changed`；`TurnFrameAccumulator` 与 `@tidaltolabs/agent-state` 直接归约 12 态及轨迹，`service.py` 不得保留硬编码阶段补丁。 |
| **C04** | 合法状态跃迁矩阵 `ALLOWED_TRANSITIONS` 在 `agent-protocol` 单一事实源定义（Py + TS）；4 个终态（`done`/`failed`/`cancelled`/`parked_hitl`）出边必须为空；`TurnState.transition_to()` 检测到未授权跃迁必须抛出 `InvalidTransitionError`。 | 工程 | `D02` | 杜绝过程流漏转或终态逆转；`TurnSnapshot` 与 `TransitionRecord` 跨端严格对齐。 |
| **C05** | `ReconcileLoopKernel` 必须采用「不可变期望 `TurnSpec` × 强类型观测 `TurnState` × 表驱动 `PhaseHandler`」三分离模型；单方法不得跨阶段堆砌；全部步前消息/工具/预算/思考改写（含 `BudgetNudgeReconciler`）必须收归 `reconcile` 阶段，且每个 `StateReconciler` 必须声明并执行 `failure_policy`。 | 工程 | 项目定位 | 拆解 `kernel.py` 单体长函数，合并单/并发工具批为统一 `ToolBatchExecutor`；工具可见性以指纹比对取代易漏的 `tools_dirty` 标志。 |
| **C06** | `agent-llm` 严禁依赖 `agent-protocol`；流式调用向调用方吐出首个有效分片（`emitted_any=True`）后绝不静默重连或切模型重拼；`JudgmentSpec` 为 `fail_closed` 时禁止设 `fallback`，且必须经 `is_malformed_tool_args` 拦截畸形 JSON 参数、落实 `confidence=0.0` 非 falsy 判定与截断翻倍。 | 工程 | [SEAMS.md](../SEAMS.md) 接缝 2 | 彻底封堵残缺 JSON 穿透 `fail_closed` 决策门禁与 `0.0` 置信度被篡改漏洞。 |
| **C07** | 流式 HTTP 非 2xx 响应必须先 `await resp.aread()` 再读取错体摘要；`LlmRouter.reload()` 在存在在途流式请求时不得立即 `aclose()` 旧 `httpx.AsyncClient`。 | 客观 | `httpx` 流式传输行为 | 修复真实网络流报错详情为空的盲区，保障配置热重载期间在途对话不断流。 |
| **C08** | 主代理与 `SubagentRunner`（硬锁 `max_depth=1`）共享 `ReconcileLoopKernel`，但必须透传父轮 `is_cancelled`、按 `subagent_id` 隔离追踪轨迹，并将子代理 `error` 帧明确映射为 `SubagentResult(ok=False)`。 | 工程 | 项目定位 | 杜绝主轮取消后子代理失控空转、并发子代理污染父轨迹及子代理报错被误报成功。 |
| **C09** | 元工具 `search_tools` / `expand_tool_access` 必须基于当前回合真实 `ModeSpec` 校验 `access_policy` 与 `risk_policy`（严禁构造空 `ModeSpec`）；`agent-core` 默认正则与核心模块严禁硬编码任何特定宿主业务词表（如数仓表前缀或特定业务字段名）。 | 工程 | 安全边界 | 彻底封堵 RBAC 角色隔离与只读模式工具枚举旁路，保持内核 100% 领域无关。 |
| **C10** | `safe-sql` 静态沙箱必须：将 `blocked_columns` 统一小写归一；按 CTE 定义顺序与作用域校验物理表白名单；全树扫描 `exp.Star` 仅豁免 `exp.Count` 并禁止含敏感列查询使用 `NATURAL JOIN`；拦截 `exp.Lock`（`FOR UPDATE`）；拦截跨方言引号注入（含 PostgreSQL `$$...$$`）并限制浮点展开长度。 | 工程 | `D03` + 安全边界 | 封堵 `safe-sql` 4 处实证可绕过漏洞，保障只读固定查询安全沙箱闭环。 |
| **C11** | `agent-runtime` 与 `agent-plugins[scheduler]` 所有会话、任务与定时作业的查询、修改、启停和取消接口，必须在存储查询层强制按 `user_id`/`owner_id` 隔离；禁止先全库查 Top-N 再内存过滤，禁止跨用户静默覆盖已有 `conversation_uid`。 | 工程 | 多租户安全 | 消除 `/tasks`、`/tasks/{uid}/cancel`、`ensure_conversation` 与 `schedule_*` 的多租户越权及饥饿漏洞。 |
| **C12** | 同会话消息追加与异步任务交付卡片回写必须由数据库唯一约束 + 会话行锁（或冲突重试）保障幂等；`agent_async_task` 必须记录 `owner_id` 与 `worker_id`，多 Pod 启停仅允许将本节点 `worker_id` 名下残留任务标为 `interrupted`。 | 客观 | PostgreSQL `READ COMMITTED` 与多 Pod 部署 | 消除并发写 `IntegrityError` / 重复交付卡片，杜绝滚动发布时误杀其他健康节点任务。 |
| **C13** | 所有内存态 Broker、QuotaStore、Cache 必须落实有界容量或 TTL 淘汰并保证线程/协程安全；`RedisStreamBroker` 必须配置 `maxlen`、Pipeline 批量写、`is_cancelled` 时间窗节流与原子 `SET NX` 锁；磁盘大产物读写及下载必须使用异步线程/流式分块。 | 工程 | 运行时可靠性 | 消除长跑服务 OOM、事件循环持锁阻塞与 Redis RTT 放大风险。 |
| **C14** | 前端冷启动刷新续流（内存 `TurnViewState` 为空且未水合半程快照）必须从 `afterSeq=0` 回放全量事件或先水合快照再续接；`hydrateTurnState` 必须严格区分合法空串 `""` 与 `undefined`；`TurnController` 必须提供 `applyFrames()` 批量单次通知以配合 `FrameBatcher`。 | 工程 | 前端无头体验 | 消除 F5 刷新后前半段回答与步骤卡片消失的问题，发挥合帧降频收益。 |
| **C15** | `agent-plugins[safety]` 二阶段语义复核必须围绕 AC 自动机命中词位置提取滑动上下文窗口（禁止对超长输入只截 `text[:2000]`），且独立调用 `check()` 发生任何初始化/路由异常必须稳定返回 `fail_closed`；`DecisionTraceCollector` 与 `EvalTraceView` 必须使用同源顶层事件结构。 | 工程 | 安全闸门与评测闭环 | 消除长文前置无害文本绕过语义安全闸漏洞，并打通 LT 状态机评测追踪链。 |
| **C16** | 图表、Mermaid、主题与 PDF 能力统一通过包管理复用 `TidaltoLabs/markdown-kit`；跨仓调用严禁读取上游内部私有属性（如 `._modes`、`._capabilities`、`._tools`），必须通过公开只读访问方法交互。 | 工程 | [SEAMS.md](../SEAMS.md) 接缝 7 | 维护跨仓封装边界与零重复造轮子原则。 |

---

## 二、模块图（真 LT 架构与跨仓分层）

```mermaid
flowchart TB
    subgraph L0["L0 · 同源契约、模型路由与 SQL 安全基座"]
        Proto["agent-protocol (Py + TS)<br/>19类SSE帧 / 12态TurnPhase / ALLOWED_TRANSITIONS / TurnFrameAccumulator"]
        Llm["agent-llm (Py)<br/>JudgmentSpec(防畸形JSON/翻倍) / 流式aread() / reload引用排空 / RetryPolicy"]
        SafeSql["safe-sql (Py 1.0.0b2)<br/>CTE作用域 / 全树Star白名单 / 禁FOR UPDATE / 多方言引号防护"]
    end

    subgraph L1["L1 · 真 LT 控制平面、运行时与无头前端"]
        subgraph Core["agent-core · ReconcileLoopKernel"]
            KernelLoop["表驱动状态循环 (ingress -> ... -> finalize)"]
            Handlers["PhaseHandlers (8 个非终态表驱动处理器 + ToolBatchExecutor)"]
            Reconcilers["5+1 StateReconciler (含 BudgetNudge & failure_policy)"]
            Sub["SubagentRunner + SubagentFrameProjector (同构/取消/隔离)"]
        end

        subgraph Runtime["agent-runtime · 可靠运行时"]
            Svc["AgentSessionService (倒序近N条 / 完整Canonical / 修正审计)"]
            Brokers["RedisStreamBroker(maxlen+节流) / InMemoryBroker(TTL淘汰)"]
            Stores["SQLAlchemy Schema v2 (行锁 / 部分唯一索引 / worker_id)"]
            Api["FastAPI 16端点 (租户强隔离 / 流式产物下载)"]
        end

        subgraph WebCore["agent-web-core · 无头前端 SDK"]
            Client["AgentClient (F5冷启动seq=0回放 / SeqStore一致性)"]
            State["TurnReducer(实时phase_changed) + TurnController.applyFrames"]
        end
    end

    subgraph L2["L2 · 插件与样板"]
        Plugins["agent-plugins<br/>safety(滑窗) / scheduler(owner_id) / eval(Trace打通) / gateway / excel / StateReconciler示例"]
        Demo["agent-web-demo<br/>LT 12态实时跃迁轨 / getVisibleSteps / SessionController"]
    end

    Proto --> Core & Runtime & WebCore
    Llm --> Core & Plugins
    SafeSql -.-> Plugins
    Core --> Runtime & Plugins
    Runtime --> WebCore & Plugins
    WebCore --> Demo
```

---

## 三、进程与部署模型

| 项 | 决定 | 依据约束 |
| --- | --- | --- |
| **进程形态** | 服务端核心与 8 大插件运行在无状态 Python ASGI/FastAPI 多 Worker 进程中；PDF 排版独立部署于 `morphdoc-server`；前端仅消费无头 SDK 与标准 REST/SSE | `C01`, `C16` |
| **状态与流式传输存储** | 生产环境使用 PostgreSQL（SQLAlchemy Core 独立 `MetaData` 7 表 v2）承接持久化会话、消息、任务台账、定时任务与双审计；使用 Redis Streams 承接跨 Worker SSE 断点续流与活跃锁 | `C11`, `C12`, `C13` |
| **并发模型** | 单进程内使用 `asyncio` 协程并发与 `LoopAwareConcurrencyGate` 信号量；只读并发工具受 `concurrency_limits` 限流；文件磁盘 I/O 通过 `asyncio.to_thread` 卸载出事件循环 | `C13` |
| **多 Pod 扩缩容与故障恢复** | 数据库迁移使用 `pg_advisory_xact_lock` 防并发冲突；Cron 调度使用数据库条件 `UPDATE` 租约锁；异步任务按 `worker_id` 标记归属，Pod 启停仅回收自身残留任务 | `C12` |
| **不可扩展的部分** | `InMemoryRunBroker`、`InMemoryConversationStore`、`InMemoryQuotaStore`、`BoundedTtlCache` 与单进程内存型 `ScheduleStore` 仅限单进程开发、测试或桌面单机模式使用，不具备跨进程共享状态能力 | `C13` |

---

## 四、数据模型（SQLAlchemy Schema v1 → v2 DDL）

> 基于 `repos/agent-runtime/src/tidaltolabs/agent_runtime/sqlalchemy/tables.py`（当前 `AGENT_SCHEMA_LATEST_VERSION = 1`），`M03` 升级至 **`AGENT_SCHEMA_LATEST_VERSION = 2`**。以下为 PostgreSQL 标准迁移 DDL（SQLite 等后端通过 `migrations.py` 方言分支等效建表/补列/建索引）。

```sql
-- 1. agent_message：支持异步交付卡片跨 Worker 严格幂等；隔离维度：按 conversation_uid
-- 若存在历史重复 (conversation_uid, task_uid) 需先在迁移前置检查清理
CREATE UNIQUE INDEX IF NOT EXISTS uq_agent_msg_conv_task
  ON agent_message (conversation_uid, task_uid)
  WHERE task_uid IS NOT NULL; -- 幂等边界：防止双 Worker 重复回写同一任务卡片（C12）

-- 2. agent_async_task：补齐租户属主与执行节点隔离；隔离维度：按 owner_id + worker_id
ALTER TABLE agent_async_task
  ADD COLUMN IF NOT EXISTS owner_id  VARCHAR(128) NULL,  -- 无会话异步任务的创建者标识，用于 /tasks 与 /cancel 属主校验（C11）
  ADD COLUMN IF NOT EXISTS worker_id VARCHAR(128) NULL;  -- 认领执行该任务的节点标识，防止单 Pod 启停误杀其他节点任务（C12）

CREATE INDEX IF NOT EXISTS ix_agent_task_owner_created
  ON agent_async_task (owner_id, created_at); -- 支撑 GET /tasks 在 SQL 层按属主直接分页过滤（C11）

CREATE INDEX IF NOT EXISTS ix_agent_task_worker_status
  ON agent_async_task (worker_id, status);    -- 支撑按 worker_id 精确回收本节点中断任务（C12）

-- 3. agent_scheduled_job：补齐按 owner_id 隔离列表索引；隔离维度：按 owner_id
CREATE INDEX IF NOT EXISTS ix_agent_sched_owner_next
  ON agent_scheduled_job (owner_id, next_run_at); -- 支撑 SchedulerCapability 按当前用户查询与启停任务（C11）

-- 4. agent_turn_audit：沉淀真 LT 状态机终态与跃迁深度；隔离维度：按 user_id
ALTER TABLE agent_turn_audit
  ADD COLUMN IF NOT EXISTS phase            VARCHAR(32) NULL,                 -- 回合结束时的 TurnPhase（12 态，含异常/取消终态）（C03）
  ADD COLUMN IF NOT EXISTS transition_count INTEGER NOT NULL DEFAULT 0;       -- 本轮状态机跃迁总次数，便于异常空转监测（C03）

-- 5. agent_schema_version：记录 Schema v2 迁移完成（全局元数据表）
INSERT INTO agent_schema_version (version, description, applied_at)
VALUES (2, 'v1.0.0-beta.2 LT 状态审计字段、任务多租户属主与节点隔离及交付幂等索引', CURRENT_TIMESTAMP)
ON CONFLICT (version) DO NOTHING;
```

> 注：针对 `agent_turn_audit.status` 枚举，同步校准 `TurnAuditStatus` 新增 `"refused"`（原仅 `"succeeded" | "failed" | "cancelled" | "hitl_paused"`），避免安全拒答回合落库误标为 `"succeeded"`。

---

## 五、接口契约

### 5.1 跨语言协议契约升级（`agent-protocol`，`C02`/`C03`/`C04`）

| 契约项 | 变更内容（Python + TS 严格同源） | 失败语义与兼容策略 |
| --- | --- | --- |
| **SSE 事件白名单（19 类）** | 新增 `phase_changed`：<br>`{ seq, fromPhase, toPhase, step, reason?, isSubagent?, subagentId?, timestampMs? }` | 非法 `fromPhase`/`toPhase` 或负 `step` 抛出 `ProtocolValidationError(INVALID_JSON_PAYLOAD)`；旧客户端未升级前若仅订阅已知事件需同步升级至 `@tidaltolabs/agent-protocol@1.0.0-beta.2` |
| **12 态 `TurnPhase` 与跃迁矩阵** | 枚举新增 `"synthesis"`；<br>导出 `TURN_PHASES`、`ALLOWED_TRANSITIONS`、`isTurnPhase()`、`isAllowedTransition(from, to)` | 终态（`done`/`failed`/`cancelled`/`parked_hitl`）出边集合为空 `frozenset()`；非法跃迁在 `agent-core` 抛出 `InvalidTransitionError` |
| **`TurnFrameAccumulator`（Py）** | 原生处理 `phase_changed`（维护 `_phase` 与 `_transitions`）、`done`（兼容 `telemetry.phase`/`transitions` 回退）与 `error`（置 `phase="failed"`） | 若 `phase_changed` 缺失（兼容旧流），`done`/`error` 仍保证推导一致终态；`service.py` 移除手写补丁 |
| **`TurnAuditStatus` & `GuardSource`** | `TurnAuditStatus` 补齐 `"refused"`；`TurnAuditRecord.guard_source` 强类型化为 `GuardSource \| None` | Pydantic 校验非法状态值拒绝落库 |
| **`merge_task_record`** | 收到终态后迟到的活跃帧（`late_active_ignored=True`）同时冻结 `stage`、`progress_pct`、`error_message`、`artifact` | 禁止旧运行帧覆盖已完成任务的阶段文案或报错 |

### 5.2 真 LT 内核与运行时接口契约（`agent-core` & `agent-runtime`，`C05`/`C08`/`C09`/`C11`/`C16`）

| 模块 / 接口 | 契约定义 | 失败语义 |
| --- | --- | --- |
| **`TurnState`（`agent-core`）** | 将 `active_packs`、`extra_tool_names`、`context_window_override`、`latest_user_text`、`desired_tool_fingerprint`、`resolved_tool_fingerprint`、`pending_tool_calls`、`pending_hitl`、`draft_text`、`retry_budget`、`terminal_reason`、`error_outcome` 设为强类型字段，并提供只读双向镜像兼容旧 `ctx.metadata` | 非法阶段跃迁 `transition_to()` 抛 `InvalidTransitionError` |
| **`StateReconciler` 协议** | 新增可选属性 `failure_policy: Literal["fail_open", "fail_closed"] = "fail_open"`；内置协调器扩展为 6 个（`ExternalMessage(10)`、`BudgetNudge(15)`、`ToolVisibility(20)`、`ContextBudget(30)`、`ProtocolPairing(40)`、`ThinkingPolicy(50)`） | `fail_open` 异常记录 warning 并跳过；`fail_closed` 异常立即转入 `failed` 并触发 `TurnErrorHook` |
| **`AgentRuntimeApp` / `ToolRegistry`** | 新增公开只读方法：`app.list_modes() -> dict[str, ModeSpec]`、`app.list_capabilities() -> dict[str, Capability]`、`registry.list_all_specs() -> list[ToolSpec]` | 替代跨包直接读取 `._modes`、`._capabilities`、`._tools` |
| **`ConversationStore`（`agent-runtime`）** | 新增 `get_recent_messages(conversation_uid, *, limit=40, before_seq=None)`：存储层 `ORDER BY seq DESC LIMIT limit` 取最新 N 条后再正序返回；支持保留完整 `tool_call`/`tool_result` 块 | 超过 `limit` 历史后稳定返回最近窗口，不再倒退回第 1~40 条 |
| **`ScheduleStore`（`agent-runtime`）** | `list_jobs(*, owner_id: str \| None = None, enabled_only: bool = False)`、`toggle_job(job_uid, *, enabled: bool, owner_id: str \| None = None)` | 传入 `owner_id` 时若属主不匹配直接返回权限拒绝或空，绝不越权修改 |
| **`TurnController`（`agent-web-core`）** | 新增 `applyFrames(frames: SseEventFrame[]): TurnViewState`，在循环内纯归约全部帧后仅触发一次 `setState` 订阅广播 | 与 `FrameBatcher.onFlush` 对接，避免逐帧重渲染 |

---

## 六、关键流程

### 6.1 真 LT 12 态状态机跃迁图（`C03` / `C04`）

```mermaid
stateDiagram-v2
    [*] --> ingress : "run_started"

    ingress --> route : "PreTurnGuard 允许"
    ingress --> finalize : "GuardRefuse / GuardSuggestMode"
    ingress --> failed : "ModeAccessError 或未捕获异常"

    route --> reconcile : "RouteContinue 进入调谐循环"
    route --> finalize : "RouteDirectAnswer / RouteDispatchAsync / RouteHitlPause"
    route --> failed : "Router fail_closed 异常"

    reconcile --> call_llm : "6大 Reconciler 达成稳态"
    reconcile --> synthesis : "达到 max_steps 且需收口"
    reconcile --> finalize : "协作取消或无须收口直出"
    reconcile --> failed : "Reconciler fail_closed 异常"

    call_llm --> act_tools : "模型产出 tool_calls"
    call_llm --> exit_gate : "模型产出纯文本草稿"
    call_llm --> finalize : "流中取消"
    call_llm --> failed : "LLM 不可恢复异常"

    act_tools --> reconcile : "工具批次完成，进入下一轮调谐"
    act_tools --> synthesis : "局部或全局熔断触发"
    act_tools --> finalize : "工具执行期取消 / HITL 暂停收口"
    act_tools --> failed : "工具编排未捕获异常"

    exit_gate --> reconcile : "空回复/畸形草稿/ExitForceContinue 重试"
    exit_gate --> synthesis : "草稿重试耗尽，转无工具兜底"
    exit_gate --> finalize : "出口守卫通过且表面净化完成"
    exit_gate --> failed : "PreExitGate fail_closed 异常"

    synthesis --> finalize : "无工具收口完成或生成结构化兜底"
    synthesis --> failed : "收口阶段未捕获异常"

    finalize --> done : "正常 / 拒答 / 超步 / 熔断收尾"
    finalize --> parked_hitl : "HITL 挂起暂停收口"
    finalize --> cancelled : "取消收尾"
    finalize --> failed : "TurnFinalizeHook fail_closed 异常"

    done --> [*]
    cancelled --> [*]
    failed --> [*]
    parked_hitl --> [*]
```

### 6.2 实时 `phase_changed` 与 F5 冷启动续流闭环时序（`C03` / `C14`）

```mermaid
sequenceDiagram
    participant FE as "agent-web-core (前端会话)"
    participant API as "agent-runtime (FastAPI + Broker)"
    participant Core as "agent-core (ReconcileLoopKernel)"

    FE->>API: "POST /runs (发起新回合)"
    API->>API: "1. 先抢 Broker 会话活跃锁 (SET NX)，失败返 409"
    API->>API: "2. 落库 user CanonicalMessage & 启动 _runner"
    API-->>FE: "202 Accepted { conversationUid, runId }"

    FE->>API: "GET /runs/{runId}/stream?afterSeq=0"
    Core-->>API: "run_started#1 + phase_changed(ingress->route)#2"
    API-->>FE: "SSE 实时推送 (seq=1..N)，TurnViewState 实时显示当前 LT 阶段"

    Note over FE: "用户按 F5 刷新页面，内存 TurnViewState 重置为空"
    FE->>API: "GET /conversations/{cid} (查 activeRunId)"
    API-->>FE: "{ messages: [...], activeRunId: runId }"
    FE->>API: "冷启动判定内存无快照 -> GET /runs/{runId}/stream?afterSeq=0"
    API-->>FE: "从 Redis Stream 重放 seq 1..N 全量帧并无缝接续后续实时帧"

    alt "发生未捕获异常或用户取消"
        Core->>Core: "transition_to('failed' / 'cancelled') 校验合法出边"
        Core-->>API: "发射 phase_changed + error / done 终态帧"
        API->>API: "TurnFrameAccumulator 归约含 phase/transitions 的 TurnSnapshot"
        API->>API: "写入 TurnAuditRecord (status='failed'/'cancelled'/'refused', phase, transition_count)"
    end
```

---

## 七、明确不做的（架构级）

| 不做 | 原因 | 依据 |
| --- | --- | --- |
| 不引入 LangGraph / Temporal 等外部重型状态机/工作流引擎 | 保持 `agent-core` 零重型编排框架耦合、轻量化且完全自主可控 | `AGENTS.md` §1 & `C01` |
| 不在 `agent-web-core` 封装 Vue / React UI 组件库 | 坚持无头 SDK 定位，UI 展现由业务产品及 `agent-web-demo` 各自定制 | `AGENTS.md` §1 |
| 不在 `v1.0.0-beta.2` 覆盖 npm `latest` (`0.5.x`) 稳定通道 | 必须等待 `beta.2` 全量验收及下游宿主联调完成后，再在 `v1.0.0` GA 统一切正 | [RELEASING.md](../RELEASING.md) §3 |
| 不开放 `depth > 1` 的多层递归子代理嵌套 | 硬锁定 `max_depth=1` 防止无限委派环路与上下文/成本失控 | `C08` |
| 不在 `safe-sql` 支持 DDL/DML 写入或动态拼接表名 | `safe-sql` 定位为固定只读查询参数化模板与 AST 沙箱 | `C10` |

---

## 八、校准记录

> 后续执行 `M01`–`M05` 过程中若发现与实际实现或依赖限制存在偏差，**按节追加在此**，不重写以上正文；每次追加后同步更新 frontmatter `status`。

### 基线定稿锚点（`v1.0.0-beta.2` 规划初始版本 · `draft-v1`）

- 于 `2026-12-13` 基于 `v1.0.0-beta.1` 全生态源码审计结果及 `D01`–`D03` 架构拍板定稿，尚未进入编码校准阶段。

### 编码与首轮全量审查校准（`v1.0.0-beta.2` · `calibrated-v1`）

- **状态机处理器数量校准**：12 态 `TurnPhase` 由 **8 个** 非终态表驱动 `PhaseHandler` 显式驱动（`ingress`、`route`、`reconcile`、`call_llm`、`act_tools`、`exit_gate`、`synthesis`、`finalize`），其余 4 个终态（`done`、`failed`、`cancelled`、`parked_hitl`）由终结路径 `emit_finalizers_and_done(..., terminal_phase=...)` 收口；延迟 `parked_hitl` 跃迁在终结钩子执行完成后再转入并写入 `TurnFinalizeHook` 与 `done(hitl_paused)`，确保 HITL 暂停前钩子策略完整落地。
- **协议跃迁校验命名校准**：Py + TS 双端实际导出校验函数为 `is_allowed_transition` / `isAllowedTransition` 与 `validate_transition` / `validateTransition`（TS 同时导出 `ALLOWED_TRANSITIONS` 与 `InvalidTransitionError` 等价校验异常）。
- **步前协调器与工具批流式化**：`ReconcileLoopKernel` 步前 `reconcile` 阶段内置 **6 个** 按 `order` 排序的 `StateReconciler`（含 `BudgetNudgeReconciler(order=15)`）；`ToolBatchExecutor.execute_step` 改为 `AsyncIterator[SseEventFrame]`，并发工具与子代理进度实时流式吐出，HITL 阻塞或异常中止时调用 `_close_unrun_entries` 闭合前序挂起步骤。
- **FastAPI 端点数量与租户隔离**：`agent-runtime` 暴露 **16 个** REST/SSE 端点，`owner_id=None` 或缺失时 fail-closed 拒绝 403，SQLAlchemy Schema v2 迁移时从 `agent_conversation.user_id` 回填既有异步任务 `owner_id` 并补全复合索引。
- **首轮全量审查修复校准**：完成 8 个子仓全部 P0/P1/P2 修复、全仓统一版本前置对齐与 `agent-web-demo` 集成测试。

### 全仓统一版本与真 LT / 接缝终局收口校准（`v1.0.0-beta.2` · `calibrated-v2`）

- **全仓版本统一（`D03` 修订）**：自 `v1.0.0-beta.2` 起，将 `safe-sql` 同步纳入全仓统一版本号（PyPI `1.0.0b2` / Git Tag `v1.0.0-beta.2`），并升级 `safe-sql` 的 `.github/workflows/release.yml` 与 `.github/scripts/release_check.py` 支持 Pre-release 映射，统一 6 个 Python 包与 3 个 npm 包（+ Demo）版本标识。
- **HITL 挂起单一终态出口激活**：`RoutePhaseHandler`（`RouteHitlPause`）与 `ActToolsPhaseHandler`（`outcome.hitl_paused`）不再绕过 `finalize` 直接调 `emit_finalizers_and_done`，统一 `transition("finalize")` 后由 `FinalizePhaseHandler` 根据 `finish_reason` 映射至 `cancelled` / `parked_hitl` / `done`，彻底激活 `ALLOWED_TRANSITIONS["finalize"] -> "parked_hitl"`。
- **调谐事件与摘要状态闭环**：`ReconcileResult` 新增 `events` 字段，`_reconcile_all()` 返回调谐结果并由 `ReconcilePhaseHandler` 实时发射 `context_compacted` SSE 帧；`TurnState` 新增强类型 `rolling_summary` / `compacted_layers` / `budget_nudged_steps`，Tier 2 压缩持续复用 `rolling_summary` 并将触发层沉淀至 `telemetry.compactedLayers`。
- **并发只读批 Stage 3 诚实收敛**：`ToolBatchExecutor._close_unrun_entries` 对 `dispatched=True` 的已执行条目发射真实 `ok`/`error` `step_end`，仅对真正未执行的条目补发 `blocked` 审计与 `step_end(status="blocked")`，消除 `AuditStore` 与 SSE 事件的语义分裂；同步清理 `_SearchToolsEffect` 死类与多余 `_refresh_tools` ET 写入，补齐 `OutputSanitizerExitGateHook` 对悬空 `[[artifact:...]]` 的清理。
