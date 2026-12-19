---
title: M31 · 运行时两层收口/防泄漏/真 PG 安全与无头前端 DX 闭环
type: milestone
status: completed
milestone: M31
version_range: 1.1.0rc1 / 1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D34-runtime-two-layer-and-explicit-ports]]"
  - "[[D35-webcore-controller-cohesion-and-auth]]"
---

# M31 · 运行时两层收口/防泄漏/真 PG 安全与无头前端 DX 闭环（`1.1.0rc1` / `1.1.0-rc.1`）

> **依赖**：`M31a`（`agent-runtime` 3 包）依赖 `M29` + `M30`；`M31b`（`agent-web-core` 2 包）仅依赖 `M29`（可与 `M30` 并行开发）。

---

## 一、目标

彻底清零服务端运行时与前端无头 SDK 的高危泄漏、双删、死循环与权限漏洞，同时完成运行时两层正交收口与前端控制器高内聚升级：在 `agent-runtime` 砍除 `AgentSessionService` 冗余壳与历史垫片、显式化全部窄端口、封堵 SSE 断连泄漏 / `save_file(move=True)` 双删 / Redis `xread` 空转与跨 Worker 取消 / 真 PG SAVEPOINT / FastAPI 权限漏洞；在 `agent-web-core` 根治 `streamRun` 无限重连 / 并发子代理碰撞 / 幽灵轮询 / `maxRevisions=0` 反转，并实现 `ConversationSessionController` 自动联动与 `AgentClient` 受鉴权通用请求。

---

## 二、非目标

- ❌ **不改变 SQLAlchemy Schema v1 的 7 表物理结构**：专注修真 PostgreSQL 事务/锁/时区与适配器缺陷，避免无谓建表迁移（见 `A09` §七）；
- ❌ **不在此里程碑建设全量 Docker 容器 CI 流水线**：本里程碑补齐 `pytest.mark.infra` 用例并可在本地容器验证，全仓统一 `check:infra` 脚本与全子仓 GitHub Actions Service Container 门禁由 `M33` 集中收口；
- ❌ **不改动 `agent-plugins` 与 `agent-web-demo`**：交由 Wave 3 `M32` 对接。

---

## 三、前置调研

### 3.1 内部调研（四问与源码证据）

| 问题 | 具体证据 |
| --- | --- |
| **复用哪些已有模块** | `repos/agent-runtime/src/tidaltolabs/agent_runtime/{runner,coordinator,service,broker,artifacts,ports,hitl_store,async_runner,scheduler,testing}.py`；`packages/agent-runtime-fastapi/src/tidaltolabs/agent_runtime_fastapi/router.py`；`packages/agent-runtime-sqlalchemy/src/tidaltolabs/agent_runtime_sqlalchemy/{session,stores,adapters,tables,migrations}.py`；<br>`repos/agent-web-core/packages/agent-client/src/{client,sse-reader,seq-store,errors}.ts`；`packages/agent-state/src/{turn-reducer,turn-controller,conversation-session,task-board,hitl-form,audit-steps,frame-batcher}.ts` |
| **哪些接口需增删调整** | 1. **`agent-runtime`**：删除 `service.py`（`AgentSessionService`）以及 `sqlalchemy.py` / `fastapi.py` 兼容垫片；`ToolResultPairingPort` / `TurnHistoryPort` 显式声明 `upsert_tool_results` 与 `user_id` 属主参数（清零 `getattr`）；`create_fastapi_router` 直接绑定 `TurnLifecycleCoordinator` 与显式端口；`LocalFsArtifactStore` 增 `max_size_bytes`；`RedisStreamBroker` 增 Pub/Sub 取消通道与 `EVALSHA`；<br>2. **`agent-web-core`**：`AgentClient` 公开 `request()`、`requestBlob()`、`maxBackoffMs` 与 `jitter` 选项；`ConversationSessionController` 暴露 `resumeIfActive()` 并自动同步 `turnController`/`taskBoard`；`TaskBoardController` 新增 `dispose()`；`hydrateTurnState` 新增可选 `lastSeq` 参数保留游标。 |
| **与既有设计的冲突点** | 1. `D29`/`D34` 正式移除 `A07`/`A08` 曾保留的 `AgentSessionService` 与 4 处垫片；<br>2. `D35` 修正 `circuit_breaker` 在前端的归约终态为 `error`/`failed`（此前与后端 `runner.py:526` 冲突），并使 `selectConversation` 自动联动 `turnController`。 |
| **受哪些已落定决策约束** | `C11`–`C14`、`C24`、`C25`、`C41`、`C49`、`C55`–`C57`、`C61`–`C63`、`C72`–`C74`、`D29`、`D34`、`D35`。 |

### 3.2 外部调研判定

- **不需要新增外部调研**。原因：Python `contextlib.aclosing` 异步生成器回收语义、PostgreSQL `SAVEPOINT`/`FOR UPDATE`/事务中止行为与 WHATWG EventSource 规范均为成熟标准且已在 `R01` 完成逐行取证。

---

## 四、交付物

### M31a · `repos/agent-runtime`（3 包）
- [x] **架构收口（`C72`）**：
  - [x] 移除 `AgentSessionService`（`service.py`）以及 `agent_runtime.sqlalchemy` / `agent_runtime.fastapi` 两处兼容垫片，收敛为 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型并统一 `persist_empty_deliverable_assistant`、超时语义与 `history_limit` 传播；
  - [x] 显式化窄端口消除 `runner.py` 全部 `getattr` 隐式探测，同步升级 `testing.py` 契约自检套件；拆分 `broker.py`(1,475)、`runner.py`(1,392)、`adapters.py`(1,681)、`stores.py`(1,330) 超千行文件。
- [x] **全链路防泄漏与并发韧性（`C72`）**：
  - [x] **P0-4**：修复 `LocalFsArtifactStore.save_file(move=True)` 两阶段提交（`target` 落盘后进入阶段 2 删除 `src`，任何异常/取消绝不回滚 `target`）；修复 `validate_object_key` 拦截反斜杠与 NUL、增加 `max_size_bytes`、细化锁粒度消除 `open_stream` TOCTOU、`get_ref` 校验过期、`save` 原子写盘；
  - [x] **P0-5**：`InMemoryRunBroker`/`RedisStreamBroker` `subscribe_sse` 与 FastAPI `_sse_generator` 全链路包裹 `contextlib.aclosing(...)`，`frames_to_sse_with_heartbeat` 队列设 `maxsize` 背压；
  - [x] **P0-6**：修复 `RedisStreamBroker.subscribe` `xread` 异常指数退避休眠（根治 100% CPU 空转）；新增 Redis Pub/Sub 跨 Worker 取消频道毫秒级打断阻塞；写帧改走 `EVALSHA`；重连回放分段读取；`shutdown()` 关闭 `_url_client`；`_conv_by_run` 有界淘汰；终态发布失败仍更新 `meta.status`；修复 `InMemoryRunBroker` `frames` 有界、重复 `run_id` 冲突保护与取消终态语义统一；
  - [x] 修复 `runner.py:774` 先判 handler 非空再 pop 载荷、审计监听器改按实例唯一键防互卸与强引用泄漏、`scheduler.py` 补夏令时往返校验与 `stop()` 取消任务、`async_runner.py` `BackgroundTaskPool` 清理按 task 引用比对。
- [x] **真实 PostgreSQL 事务与 FastAPI 零越权（`C73`）**：
  - [x] **P0-7**：`BoundSessionProvider` 6 处 `IntegrityError` 恢复路径全改用 `session.begin_nested()` SAVEPOINT（或方言原生 `ON CONFLICT`）；`coerce_session_provider` 从 `session_factory` 绑定引擎自动探测方言；`SqlAlchemyStoreSuite.upgrade_schema()` 透传 `include`；
  - [x] 修复 `MappedSqlTaskLedgerStore` 扁平产物模式真实 `artifact_uid` 存储/回读、空串 `owner_id` 防崩溃、缺失过滤列改 Fail-Closed；`SqlAlchemyAuditStore` 补 `tool_post_sanitizer` 与幂等批量写；`EmbeddedJsonAuditStore` 写加 `FOR UPDATE`、未命中打 warning、SQL 层按属主过滤消除 `LIMIT 500` 跨租户饿死；`MessageCodecAdapter` 多进程写 `seq` 加咨询锁/冲突重试；
  - [x] FastAPI：`GET /capabilities` 按 `access_policy` 过滤可见模式；无表模式要求 `TurnHistoryPort` 校验 `user_id`；`POST /conversations` 校验模式权限；`TurnLifecycleCoordinator` 路径先鉴权再建会话；SSE 流内异常兜底发 `error` 帧；全部 16 路由统一 `_raise_http_for_domain_error`；产物下载加 `X-Content-Type-Options: nosniff`；拒绝矛盾 HITL 载荷。

### M31b · `repos/agent-web-core`（2 包）
- [x] **客户端韧性与通用鉴权（`C74`）**：
  - [x] **P0-8**：修复 `AgentClient._streamRunInternal` 严格区分用户 `onFrame` 异常（立即上抛）与网络断流异常（带 jitter + `maxBackoffMs`），并将 `state.cursor` 推进移至 `onFrame` 成功后；
  - [x] 401 单飞刷新引入 `refreshEpoch` 防延迟请求二次触发刷新；`seqStore` 改节流写入（终态/间隔 flush）+ 有界/TTL 淘汰 + 清理旧 run 孤儿键 + `QuotaExceededError` 可恢复；`sse-reader` 支持纯 `\r` 行尾与预中止 `reader.cancel()`；`requestJson` 支持 HTTP 204；公开受鉴权保护的 `request()` / `requestBlob()`。
- [x] **状态归约与控制器高内聚联动（`C74`）**：
  - [x] 修复 `turn-reducer.ts:712` 并发子代理按 `(subagentId, stepId)` 联合键匹配、`hydrateTurnState` 保留真实 `lastSeq` 防续流文本翻倍、`circuit_breaker` 归约为 `error`/`failed`、`error` 终态与 `markCancelled` 补齐折叠与占位符/属性清理、深拷贝易变嵌套字段防可变引用泄漏；
  - [x] 修复 `TaskBoardController` 幽灵任务回收（服务端缺失即移除非活跃或过久失联项）、`startAutoRefresh` 停止函数代际隔离与 `dispose()`；
  - [x] 修复 `hitl-form.ts` `maxRevisions === 0` 语义反转（且默认上限对齐后端 `3`）、`/g` 正则无状态匹配、`initialValues` `null` 回落默认值、`select`/`multiselect`/`date` 校验；
  - [x] `ConversationSessionController` 自动联动 `turnController` 与 `taskBoard`、暴露 `resumeIfActive()`、`loadConversations` 加 `disposed` 与 `opEpoch` 保护、消除 `selectConversation` 重复 `/active-run` 请求、`cancelActiveRun` 先 flush 再取消；修复 `frame-batcher` 首帧多调度空转 RAF。

---

## 五、数据模型变更

- 数据库表结构（Schema v1 7 表）**无物理 DDL 变更**；
- `MappedSqlTaskLedgerStore` 扁平产物模式可选映射列增 `artifact_uid`（向后兼容有该列的存量表，未配置时拒绝伪造 `task_uid`）；
- `agent-web-core`：`TurnViewState` 新增/保留 `lastSeq` 水合输入；`AgentClient` 新增 `request`/`requestBlob` 与 `maxBackoffMs`/`jitter` 配置项。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元** | `save_file` 对象键反斜杠/NUL 拦截；`coerce_session_provider` SQLite/PG 自动方言探测；`hitl-form` `maxRevisions=0` 与 `/g` 正则；`turn-reducer` 并发同 `stepId` 子代理与 `hydrateTurnState` 续流幂等 | `repos/agent-runtime/**/tests/`、`repos/agent-web-core/tests/` |
| **集成** | FastAPI 全 16 路由越权/模式权限/错误映射/无表属主隔离；`ConversationSessionController` 切会话自动同步 `turnController` 与 `taskBoard`；`AgentClient.requestBlob` 带 401 刷新 | 同上 |
| **E2E** | SSE 流经 FastAPI -> `RedisStreamBroker` -> `AgentClient` -> `ConversationSessionController` 全链路续流、跨 Worker 取消与 `circuit_breaker` 双端状态一致 | 同上 |
| **故障注入** | **核心必过**：SSE 客户端中途断连断言 `pump_task` 已取消且 `Queue` 释放；`save_file(move=True)` 在 `unlink_task` 精确注入 `CancelledError` 断言 `target` 完好存在；`xread` 连续抛错断言触发退避非空转；PG `BoundSessionProvider` 并发 `IntegrityError` 不破坏外层事务；`AgentClient.streamRun` `onFrame` 抛 `TypeError` 断言立即上抛零重连；`TaskBoardController` 服务端删任务断言自动停止轮询 | 同上 |

---

## 七、验收门禁

```
—— 文档阶段（当前状态）——
[x] 九段结构完整
[x] 内部调研四问带具体模块路径/接口名/编号证据
[x] 外部调研已判定不需要并给出理由
[x] 交付物每条可客观验证
[x] 数据模型变更已明确
[x] 覆盖率门禁：N/A（尚未进入本里程碑编码阶段）

—— 编码阶段（已本地验收，待 M33 锁步升版发版与真容器 CI 强跑）——
[x] 覆盖率达标（主包 87.98%、SQLA 91.84%、FastAPI 95.74%、WebCore 90.04%）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入（全部 P0-4 ~ P0-8 均有真故障注入用例通过）
[x] agent-runtime 3 包与 agent-web-core 2 包零 __getattr__ 垫片、零 getattr 隐式端口探测、零 TS any
[x] 生成本地 wheel/tarball 供 M32 隔离验测；CHANGELOG 完整记录 ### 破坏性变更
[x] 无新增未记录技术债，ROADMAP 状态已同步（待 M33 统一发版确认）
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| 移除 `AgentSessionService` 将影响现有测试与内部示例 | 在 `M31a` 同步迁移全部 `agent-runtime` 与 `agent-runtime-fastapi` 单测至 `TurnLifecycleCoordinator`，并在 `MIGRATION.md` 给出逐行替换模板 |
| 真 Redis Pub/Sub 取消与真 PG SAVEPOINT 需真实引擎确认 | 本里程碑先编写 `@pytest.mark.infra` 集成用例，于 `M33` 纳入统一容器 CI 强跑验收 |

---

## 九、验收记录

### M31b（`repos/agent-web-core`）阶段验收记录（已完成）
- **本地提交**：`repos/agent-web-core` `f52b80d`（版本号暂维持 `1.0.0`，锁步升版留至 `M33`；未推远端）。
- **门禁与构建结果**（隔离消费 M29a `@tidaltolabs/agent-protocol` 本地 tarball，探针 `{ hasScopeCode: false, hasSqlTrace: false }`；结束后已干净复原 `pnpm-workspace.yaml` 与 `pnpm-lock.yaml`，零 `file:/tmp` 残留，且经临时目录确认兼容 npm `1.0.0`）：
  - `pnpm run check`（build + typecheck + test:coverage）：**`7 passed / 51 passed`**，覆盖率 **`Stmts 90.04% | Branch 82.75% | Funcs 93.91% | Lines 90.66%`**（`agent-client` `88.66%`、`agent-state` `90.86%`）；
  - `node .github/scripts/pack-verify.mjs`：`ESM consumer smoke OK`；
  - 零 `any` 静态扫描通过；`git diff --check` 通过；
  - 本地 tarball：`/tmp/agent-kit-1.1rc1-dist/tidaltolabs-agent-client-1.0.0.tgz`（`41K`）、`/tmp/agent-kit-1.1rc1-dist/tidaltolabs-agent-state-1.0.0.tgz`（`69K`）。
- **独立审查与复审闭环**：
  - 首轮审计 `ecdaf88d`（6 P1 + 7 P2）→ 修复 → 第二轮复审 `32fc3962`（2 P1）→ 修复 → 终审 `db89c57c`（检出 `recordUnpersisted` 1 处同源 P1）→ 根治修复 → 终审签字 **`PASS`（零 P0/P1）**。
### M31a（`repos/agent-runtime` 3 包）阶段验收记录（已完成）
- **本地提交**：`repos/agent-runtime` `26432d0`（版本号暂维持 `1.0.0`，锁步升版留至 `M33`；未推远端）。
- **门禁与构建结果**（隔离消费 `/tmp/agent-kit-1.1rc1-dist/` 中 M29/M30 新版 `agent-protocol`/`agent-llm`/`agent-core` 本地 wheel；全部 `src/` 单文件 `< 800 LOC`，PEP 420 零 `tidaltolabs/__init__.py`）：
  - 主包 `agent-runtime`：`.venv/bin/ruff check` 零错误、`mypy src tests` 37 文件零错误、**`pytest -m "not infra"` `61 passed, 1 deselected`（覆盖率 `87.98%`）**、**0 处 `getattr(` / `__getattr__`**、最大单文件 `broker/redis_broker.py` `736 LOC`（`artifacts.py` 拆出 `_artifact_io.py` 降至 `730 LOC`）；
  - `agent-runtime-sqlalchemy`：`ruff` 零错误、`mypy` 25 文件零错误、**`pytest -m "not infra"` `26 passed, 1 deselected`（覆盖率 `91.84%`）**、最大单文件 `stores/conversation.py` `677 LOC`；
  - `agent-runtime-fastapi`：`ruff` 零错误、`mypy` 6 文件零错误、**`pytest -m "not infra"` `13 passed`（覆盖率 `95.74%`）**、最大单文件 `router.py` `569 LOC`；
  - 本地 wheel：`/tmp/agent-kit-1.1rc1-dist/tidaltolabs_agent_runtime-1.0.0-py3-none-any.whl`（`105K`、`31` entries，不含 `service.py`/`fastapi.py`/`sqlalchemy/`）、`tidaltolabs_agent_runtime_sqlalchemy-1.0.0-py3-none-any.whl`（`54K`）、`tidaltolabs_agent_runtime_fastapi-1.0.0-py3-none-any.whl`（`14K`）；无表微内核孤立冒烟 `tableless smoke OK`。
- **独立审查与复审闭环**：
  - 首轮审计：主包 `5c5d435f`（3 P0 + 10 P1 + 弱测试）、SQLA+FastAPI `35f565e1`（3 P1 + P2）→ 全量修复 → 复审：SQLA+FastAPI `af92f5cf` **`PASS`**；主包 `c626c529`（检出 1 伴生 P1：终态提交未 `shield` + 测试补强）→ 修复（`redis_broker.py`/`memory.py` 终态提交全加 `shield`、`_artifact_io.py` 补 `cancel_flag` 复查、测试改为确定性 `Event` 触发）→ 终审签字 `4a5d202b` **`PASS`（零 P0/P1）**。
- **非阻断观察（留待 `M33` 真容器 CI 与复核）**：
  - `tests/test_infra_redis_real.py` 与 `packages/agent-runtime-sqlalchemy/tests/test_postgres_infra.py` 已标 `@pytest.mark.infra`，待 `M33` 真 Redis 7 + 真 PG 16 容器 CI 强跑验收；
  - SQLA/FastAPI 4 项 P3 观察（`nested_key` 含双引号转义、PG `jsonb_typeof` 脏数据防护、`MessageCodecAdapter.parent_join` `encoded_owner` 比较、`test_postgres_infra` 并发 `append_messages` 压测）留待 `M33` 顺手复核。
