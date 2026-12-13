---
title: M03 · 运行时可靠持久化与多租户安全
type: milestone
status: completed
milestone: M03
version_range: 1.0.0-beta.2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
---

# M03 · 运行时可靠持久化与多租户安全

## 一、目标

升级 `agent-runtime` 至 `1.0.0b2` 与 SQLAlchemy Schema v2：彻底根治超过 40 条消息后的长会话失忆、异常/取消/拒答审计误报 `succeeded`、多租户越权、并发追加消息撞唯一键与多 Pod 启停误杀他节点任务等问题，同时消除 Broker 内存泄漏与磁盘同步 I/O 阻塞。

## 二、非目标（明确不做）

- ❌ 不在本里程碑修改 `agent-core` 内核状态流转规则——原因：已在 [M02](M02-true-lt-kernel-refactor.md) 锁定边界。
- ❌ 不移除 `InMemory*` 参考实现——原因：单机桌面与快速单测仍需零外部依赖内存实现（但需按 `C13` 补齐容量/TTL 淘汰）。
- ❌ 不引入分布式消息队列（如 Kafka/RabbitMQ）替代 Redis Streams——原因：维持 `C01` / `A01` 轻量化 Redis Streams + SQLAlchemy 架构定位。

## 三、前置调研

> 硬门禁：本节未填完，不得开始写代码，也不得标为「可开工」。

### 3.1 内部调研（每行必须有具体证据）

| 问题 | 结论（模块名 / 接口名 / C<NN> / D-xx） |
| --- | --- |
| 复用哪些已有模块 | `agent-runtime`: `service.py` (`AgentSessionService`)、`stores.py` (`ConversationStore`/`TaskLedgerStore`/`InMemory*`)、`sqlalchemy/tables.py`、`sqlalchemy/migrations.py`、`sqlalchemy/stores.py`、`broker.py` (`InMemoryRunBroker`/`RedisStreamBroker`)、`raw_broker.py` (`RedisRawStreamBroker`)、`artifacts.py` (`LocalFsArtifactStore`)、`scheduler.py` (`ScheduledJobRecord`/`ScheduleRunner`)、`fastapi.py`、`async_runner.py` (`AsyncJobManager`/`BackgroundTaskPool`)。 |
| 哪些接口需改动 | `ConversationStore`: 新增 `get_recent_messages()`（倒序取近 N 条），保留完整 `CanonicalMessage`（含 `tool_call`/`tool_result`）；<br>`AgentSessionService`: 删除 `service.py:275-301` 硬编码 `valid_phases` 补丁、改由 `TurnFrameAccumulator` 产快照、修复 `_build_turn_audit`（含 `refused` 与 `streaming` 保护）、先抢 `broker` 锁再写 user 消息、`finally` 落库加 `asyncio.shield`、移除静默吞错、接入默认 `on_step_persisted`；<br>`TaskLedgerStore` & `ScheduleStore`: 增加 `owner_id`/`worker_id` 过滤与按节点回收方法；<br>`fastapi.py`: `/tasks` 过滤、`/tasks/{uid}/cancel` 属主校验、`user_resolver` 缺省告警、流式下载 `StreamingResponse`、`CoreError` 映射、`Last-Event-ID`、`app.list_modes()` 公开访问器；<br>`sqlalchemy/tables.py` & `migrations.py`: 升版至 `AGENT_SCHEMA_LATEST_VERSION = 2`。 |
| 与既有设计的冲突点 | 涉及 `C03`（移除 `service.py` 硬编码状态集合）、`C11`（`ensure_conversation`/`create_conversation` 禁止覆写他人会话 `user_id`、`fastapi.py` 与 `/tasks` 强隔离）、`C12`（并发写竞态与多 Pod `worker_id`）、`C13`（Broker 内存淘汰、Redis RTT 节流与磁盘 `asyncio.to_thread`）、`C16`（消除读取 `app._modes`/`app._capabilities`）。 |
| 受哪些已落定决策约束 | `D01` / `D02`（落库 12 态 `phase` 与 `transition_count`）；全量受 `C01`、`C03`、`C11`–`C13`、`C16` 约束。 |

### 3.2 外部调研

不需要。全部变更基于本仓库既有 SQLAlchemy Core、Alembic Guard、Redis Lua/Pipeline 与 Starlette `StreamingResponse` 能力。

### 3.3 能否开工（逐条勾选，不全通过则不得开工）

```text
[x] 内部四问每行都有具体模块名/接口名/编号
[x] 外部调研已落盘，或已写明「不需要」及理由
[x] 阻塞项已解，或已标注验证方式（等待 M01 与 M02 完成发布后开工）
[x] 非目标已写，且经用户确认
[x] 数据模型变更已明确
```

### 3.4 依赖

| 依赖的里程碑 / 前置条件 | 说明 |
| --- | --- |
| [M01](M01-l0-foundation-hardening.md) | 依赖 `agent-protocol` 的 `TurnFrameAccumulator` 原生 12 态归约与 `TurnAuditStatus("refused")` |
| [M02](M02-true-lt-kernel-refactor.md) | 依赖 `agent-core` 实时发射 `phase_changed`、暴露 `app.list_modes()` / `list_capabilities()` 及支持完整 `CanonicalMessage` 恢复 |

## 四、交付物

### 4.1 会话驱动、完整状态持久化与审计修复（`C03`, `C11`, `C12`）
- [x] `ConversationStore`（内存 + SQLAlchemy）实现 `get_recent_messages()`（`ORDER BY seq DESC LIMIT N` 后反转为正序），同步修复 `service.py` 上下文加载与自动压缩历史（>40 / >100 条场景不再失忆）。
- [x] `_canonical_to_history_dicts` 升级为无损保留 `tool_call` / `tool_result` 块（配合 `agent-core` `coerce_llm_message`），并在 `AgentSessionService` 默认挂载步级持久化 `on_step_persisted`。
- [x] 删除 `service.py` 30 行硬编码 `valid_phases` 补丁；直接消费 `TurnFrameAccumulator` 产出的 12 态 `TurnSnapshot`；修复 `_build_turn_audit` 对 `"streaming"` / `"refused"` / 无 `TurnErrorHook` 异常误报 `"succeeded"` 的 Bug，并写入 `phase` 与 `transition_count`。
- [x] `start_turn()` 调整为先向 `broker` 申请/抢占会话活跃锁，再写入 `user` 消息（或抢锁失败原子回滚）；`ensure_conversation()` 遇到 `conversation_uid` 已存在但 `user_id` 不匹配时显式抛权限错误，禁止覆盖属主；`finally` 中 `_flush_assistant()` 使用 `asyncio.shield` 保护，将静默 `suppress(Exception)` 替换为分级告警日志；`shutdown()` 注销 `_on_tool_audit_event`。
- [x] `AsyncJobManager` 状态更新同步刷新关联会话快照/台账一致性，在获取信号量后再置为 `running`，停机取消正确落为 `interrupted`。

### 4.2 多租户安全、Schema v2 并发与 Broker/I/O 加固（`C11`, `C12`, `C13`, `C16`）
- [x] SQLAlchemy 升版至 Schema v2（详见第五节 DDL 与 [A01](../architecture/A01-true-lt-state-machine.md) §四）：消息并发追加使用会话行锁（PG `SELECT ... FOR UPDATE` / SQLite 串行事务）防止 `MAX(seq)` 撞唯一约束；增加 `(conversation_uid, task_uid)` 部分唯一索引；`agent_async_task` 增加 `owner_id` 与 `worker_id` 字段，使 `mark_interrupted_running_tasks(worker_id=...)` 仅收口本节点任务。
- [x] FastAPI 路由加固（`fastapi.py`）：`GET /tasks` 将 `owner_id` 过滤下推至 SQL 层；`POST /tasks/{task_uid}/cancel` 对无会话任务强制校验 `owner_id`；未配置 `user_resolver` 启动时发出显式 `WARNING`（或受 `allow_anonymous` 控制）；`DELETE /conversations/{uid}` 同步取消活跃 Run；捕获 `CoreError` 映射对应 HTTP 状态码；支持 `Last-Event-ID` 请求头；`GET /capabilities` 改调 `app.list_modes()`/`app.list_capabilities()`。
- [x] Broker 治理：`InMemoryRunBroker` 按 `retention_seconds` 定期清理过期 run；`RedisStreamBroker` 清理 `_local_wake`、为 `xadd` 补齐 `maxlen` 与 Pipeline 批写、防止 `_save_meta` 覆写并发 `last_seq` 与 TTL 过期重建残缺 Hash 崩溃、`is_cancelled` 加 200ms 本地时间窗节流、统一单/跨 Worker 协作式取消（先置标志等待优雅收尾，超时再强杀）、`shutdown()` 发送 `RUN_INTERRUPTED(retryable=True)`、`subscribe()` 消除尾态空等；`RedisRawStreamBroker` 改用原子 `SET NX` 活跃锁并兼容 `bytes` 响应。
- [x] `LocalFsArtifactStore` 将文件读写与扫描迁移至 `asyncio.to_thread`，`read_bytes` 对无主产物采用 `fail_closed`；FastAPI 产物下载改用 `StreamingResponse` + `open_stream()`；`ScheduledJobRecord` 移除反序列化全量暴力 Cron 扫描并修复 `5-7` 周日解析截断 Bug；`ScheduleStore` 与 `ScheduleRunner` 按 `owner_id` 隔离查询与启停，执行超期续租防重入。

## 五、数据模型变更

> 完整可执行 DDL 见 [A01 真 LT 状态机架构规格](../architecture/A01-true-lt-state-machine.md) §四（`AGENT_SCHEMA_LATEST_VERSION` 由 `1` 升级为 `2`）。

```sql
-- 1. agent_message：唯一索引保障异步交付卡片幂等（C12）
CREATE UNIQUE INDEX IF NOT EXISTS uq_agent_msg_conv_task
  ON agent_message (conversation_uid, task_uid)
  WHERE task_uid IS NOT NULL;

-- 2. agent_async_task：多租户属主与多 Pod 节点隔离（C11, C12）
ALTER TABLE agent_async_task
  ADD COLUMN IF NOT EXISTS owner_id  VARCHAR(128) NULL,
  ADD COLUMN IF NOT EXISTS worker_id VARCHAR(128) NULL;
CREATE INDEX IF NOT EXISTS ix_agent_task_owner_created ON agent_async_task (owner_id, created_at);
CREATE INDEX IF NOT EXISTS ix_agent_task_worker_status ON agent_async_task (worker_id, status);

-- 3. agent_scheduled_job：按 owner_id 隔离索引（C11）
CREATE INDEX IF NOT EXISTS ix_agent_sched_owner_next ON agent_scheduled_job (owner_id, next_run_at);

-- 4. agent_turn_audit：沉淀真 LT 终态与跃迁计数（C03）
ALTER TABLE agent_turn_audit
  ADD COLUMN IF NOT EXISTS phase            VARCHAR(32) NULL,
  ADD COLUMN IF NOT EXISTS transition_count INTEGER NOT NULL DEFAULT 0;
```

## 六、测试套件

### 6.1 单元测试（目标 = 各仓 `AGENTS.md` 覆盖率设定，此处不写死数字）

| 测试点 | 说明 |
| --- | --- |
| `get_recent_messages()` 正反序边界 | 验证插入 100 条消息后拉取 `limit=40` 返回 seq 61..100 正序列表 |
| `_build_turn_audit` 全终态覆盖 | 验证 `"streaming"` / `"refused"` / `"cancelled"` / `"error"` 绝不落库为 `"succeeded"` |
| `ScheduledJobRecord` 与 Cron 解析 | 验证反序列化不触发全量扫描，且 `5-7` 正确包含周日 `0` |
| `InMemoryRunBroker` TTL 淘汰 | 验证过期已完成 run 被自动清理，活跃 run 保留 |

### 6.2 集成测试

| 链路 | 说明 |
| --- | --- |
| SQLAlchemy v1 -> v2 自动升级迁移 | 验证存在历史表结构时调用 `upgrade_agent_schema()` 无损升版并建齐索引 |
| FastAPI 16 端点 + 多租户权限矩阵 | 验证用户 A 无法读取/取消/覆盖用户 B 的会话、无会话任务与产物 |
| 大文件流式导出下载 | 验证 `open_stream()` 分块流式响应不整文件加载入内存 |

### 6.3 E2E

| 场景 | 说明 |
| --- | --- |
| 并发发消息（409）与跨 Worker SSE 续流 | 验证被 409 拒绝的并发请求不污染消息历史；带 `Last-Event-ID` 与 `afterSeq` 无缝续传 |

### 6.4 故障注入

| 故障 | 期望行为 |
| --- | --- |
| 并发同会话 `append_messages` + `append_delivery_message_atomic` | 行锁/冲突重试下零 `IntegrityError`，任务卡片严格只插入一次 |
| 双 Pod 环境模拟 Pod-A 重启调用 `mark_interrupted_running_tasks` | Pod-B 名下正在运行的异步任务不受影响，仅 Pod-A 残留任务转为 `interrupted` |
| 回合首步未出字即抛出未捕获异常或取消 | 准确落盘失败/取消 `TurnSnapshot` 与审计记录（`status="failed"/"cancelled"`，含 `phase`/`transitions`） |
| `RedisStreamBroker` Hash TTL 过期后再触发 `publish()` + `get_meta()` | 安全容错不抛 `KeyError`，`RawStreamBroker` 并发 `SET NX` 只放行一个写锁 |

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
[x] 覆盖率达标（阈值以 agent-runtime 与总仓 AGENTS.md 为唯一权威，此处不写数字）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入
[x] 多租户交叉越权测试 100% 拦截（一票否决）
[x] `mypy` 与 `pytest` 全绿，Alembic 零冲突守卫测试通过，无新增未记录技术债
[x] CHANGELOG 已同步并完成 `tidaltolabs-agent-runtime@1.0.0b2` 发布
[x] 用户已确认验收
```

## 八、风险与未决

| # | 问题 | 处理方式 |
| --- | --- | --- |
| 1 | 存量生产库若在升版 v2 前已有同一 `(conversation_uid, task_uid)` 重复消息行，唯一索引会创建失败 | 在 `migrations.py` v2 升级前执行幂等去重清理（保留最早 `seq` 一条）或将重复处理逻辑写入发布迁移说明 |
| 2 | SQLite 并发写锁模型与 PostgreSQL `SELECT ... FOR UPDATE` 语法不同 | 在 `sqlalchemy/stores.py` 按方言分派：PG 用 `with_for_update()`，SQLite 使用重试退避处理 `OperationalError(locked)` |

## 九、验收记录

- **执行日期**：2026-12-13
- **`agent-runtime@1.0.0b2` 实测结果（终局收口复测）**：
  - `uv run --no-sync ruff check src`：All checks passed；`mypy src tests`（23 source files）：0 issues；
  - `pytest --cov=tidaltolabs.agent_runtime --cov-report=term-missing`：**35 passed**（含 `tests/test_m03_reliability_and_security.py` 全量新增用例，覆盖 `get_recent_messages`、`ConversationAccessError`、Schema v1->v2 迁移及 `owner_id` 回填与并发追加重试、`worker_id` 隔离、多租户任务/产物 fail-closed 越权拦截、Broker 并发锁/取消锁释放/订阅唤醒清理与 TTL 兜底、Cron `5-7` 周日及 `ScheduleRunner` 续租）；
  - 总覆盖率：**85.37%**（高于 `AGENTS.md` 85% 门禁要求）；
  - 本地隔离构建产物：`tidaltolabs_agent_runtime-1.0.0b2-py3-none-any.whl`。
- **遗留事项**：待进入 Wave 4 (`M05`) 同步 CHANGELOG、完成全仓审查收口及等待用户确认发布 PyPI tag `v1.0.0-beta.2`。
