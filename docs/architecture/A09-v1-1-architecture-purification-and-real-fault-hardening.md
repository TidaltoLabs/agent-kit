---
title: A09 · v1.1.0 架构纯化、边界重塑、14 项 P0 清零与真实故障淬火规格
type: architecture
status: active
constraints: C66-C76
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D30-protocol-single-schema-source]]"
  - "[[D31-llm-data-catalog-and-pluggable-systemone]]"
  - "[[D32-safesql-purity-and-plugins-layering]]"
  - "[[D33-core-substate-profile-and-i18n]]"
  - "[[D34-runtime-two-layer-and-explicit-ports]]"
  - "[[D35-webcore-controller-cohesion-and-auth]]"
  - "[[D36-real-infra-vcr-and-property-testing]]"
---

# A09 · `v1.1.0` 架构纯化、边界重塑、14 项 P0 清零与真实故障淬火规格

> 本规格直接承接 [R01 外部架构审计基线](../reviews/R01-v1-ga-external-architecture-audit.md) 与 [D29–D36 架构决策](../decisions/README.md)，锁定 `v1.1.0-rc.1` 周期（`M29`–`M33`）全部跨仓硬约束、模块边界、受控 Breaking Cleanup 清单、接口契约与真实基础设施测试标准。决策取舍理由见对应 `D29`–`D36` 文件，本规格仅声明系统规格与不可违反约束。

---

## 一、新增全局强制约束（`C66`–`C76`）

> 既有约束 `C01`–`C65` 编号含义保持不变；若 `v1.1.0` 受控 Breaking Cleanup 取代早期过渡方案（如 `1.x` 垫片冻结窗口与 `AgentSessionService` 门面），均以 `D29`–`D36` 及下表新约束号为准，不得改写旧约束编号定义。

| 编号 | 约束（可客观判真伪） | 类型 | 来源 |
| --- | --- | --- | --- |
| **C66** | **协议单一 Schema 事实源与零隐性漂移**：`agent-protocol` 必须维护唯一 `schema/protocol-v1.schema.json` 事实源并驱动 Py/TS/`contract-check.mjs` 三端一致；`contract-check.mjs` 禁止使用 `isEmptyDefault` 放行默认值漂移；Python 序列化必须 `allow_nan=False`、TS 日期校验必须拒绝 `2026-02-30` 等非法日历日期、同终态任务帧禁止倒退 `progressPct`/`stage`；`TurnFrameAccumulator` 必须调用 `is_allowed_transition`；`CanonicalMessage` 必须继承 `PersistedProtocolModel(extra="ignore")`；`evidence_table`/`evidence_meta` 的数仓私有属性统一收敛至 `metadata` 扩展位。 | 客观 / 工程 | `R01` + `D30` |
| **C67** | **模型数据目录外置、四协议保真与 `SystemOne` 插件化**：`agent-llm` 内置预设与能力表必须外置为打包 JSON 数据目录（`agent_llm/data/{presets,capabilities}.json`）并支持外部覆写；`resolve_context_window` 必须支持精确匹配与去日期/预览后缀前缀回退；`raise_for_inline_error` 禁止恒真重试（`insufficient_quota` 必须 `retryable=False`）；`_assemble_openai_responses` 禁止出现 `generationConfig` 且完整支持工具增量与 `status="failed"` 判定；Anthropic 适配器必须逐块保留多 `thinking` 独立 `signature` 与 `redacted_thinking`；Google 适配器必须处理 `promptFeedback.blockReason`；`_borrow_http_client` 必须在同一锁临界区内完成引用计数递增；`SystemOneAdapter` 降格为经 `WireApiRegistry` 显式注册的外部适配器；`handoff.py` 清除硬编码中文降级文案。 | 客观 / 工程 | `R01` + `D31` |
| **C68** | **`safe-sql` 纯 SQL 安全原语与全 AST 标量/方言封堵**：`check_query_static` 必须拦截 PG 别名碰撞绕过整行 PII、DuckDB `COLUMNS(...)` 列投影绕过，以及 `SELECT` 标量位置的危险函数（`pg_read_file`/`pg_ls_dir`/`dblink*`/`query_to_xml`/`table_to_xml`/`LOAD_FILE` 等）；公开 `render_literal` 必须先执行字符安全校验防 MySQL 反斜杠注入并按方言渲染布尔值；`limit_strip` 必须正确处理 `OFFSET N ROWS LIMIT M`、`FETCH FIRST N ROWS ONLY` 与 ANSI 单引号末尾反斜杠；移除数仓 `SpaceTable` 私有字段与中文 BI Top-N 意图正则，统一提供纯 SQL `AllowedTableSpec` 与语法级 `LIMIT` 原语。 | 客观 / 工程 | `R01` + `D32` |
| **C69** | **`agent-core` 正交子状态收敛与 `ExecutionProfile` 主从同构**：将 `TurnState`/`AgentContext`/`TurnRunContext` 92 字段拆解收敛为职责单一的子状态组合（`TurnUsageState`/`CompactionState`/`ToolVisibilityState`/`RetryState` + 通用 `EmittedResourceTracker`），消除双向 `@property` 镜像写与重复计数器；引入可组合 `ExecutionProfile`（`MAIN_TURN_PROFILE`/`SUBAGENT_PROFILE`）消除 `TurnSpec` 7-flag 与 `phases.py` 6 处 `is_subagent` 特判；子代理 `usage`/`llm_calls` 必须回加父账本，超时必须闭合未结 `subagent_step`，`preserve_tool_prefix=True` 必须继承主系统前缀且不锁死渐进工具披露；收敛 `agent-core/__init__.py` 扁平导出并拆分超千行单文件。 | 工程 | `R01` + `D33` |
| **C70** | **内核语言/领域中性与核心正确性红线**：`agent-core` 全部内置提示词必须收归可注入 `PromptCatalog`（提供 `DefaultEnPromptCatalog` / `DefaultZhPromptCatalog`），将 `egress_guards.py` 与 BI/运维中文兜底模板迁出至 `agent-plugins`；消息文本提取必须覆盖 `text`、`tool_call`、`tool_result.content`（恢复 Tier 2 摘要与 Subagent 观测）；`ToolSpec.scope_key` 必须贯通 `before_tool` 恢复作用域熔断；修复 `micro_compact_messages(keep_recent_tool_rounds=0)` 索引 bug、`ProtocolPairingReconciler` 幂等与 `metadata` 保留、Tier 2 故障熔断状态显式透传、并发批早退不丢已执行兄弟工具结果，以及本地工具 `timeout_sec` 硬保护与 `emit_audit_event` 异常隔离。 | 客观 / 工程 | `R01` + `D33` |
| **C71** | **高风险审批零裸奔与 Hook 强策略契约**：`ToolRegistry.dispatch` 对未持有已消费审批回执的 `verdict == "require_approval"` 必须 Fail-Closed 拒绝执行；`RiskApprovalBeforeToolHook` 默认 `failure_policy="fail_closed"`，续跑必须严格校验 `action == "confirm"`、工具名与规范化参数哈希；全部 7 类 Hook Protocol 显式声明 `failure_policy` 并统一 `fail_closed` 行为语义；修正内置 `BeforeToolHook` 默认顺序为 `SchemaValidate(10) < WorkingMemory(20) < RiskApproval(30)`，`AfterToolHook` 为 `WorkingMemory(10) < ToolResultBudget(20)`。 | 安全 / 工程 | `R01` + `D33` |
| **C72** | **`agent-runtime` 两层收口、清零四大垫片与全链路防泄漏/防双删**：移除 `AgentSessionService` 冗余壳及全部 4 处 `1.0` 历史兼容垫片，确立 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型，显式化全部窄端口（零 `getattr` 隐式探测）；`subscribe_sse` / FastAPI `_sse_generator` 全链路强制 `contextlib.aclosing(...)` 且心跳队列必设 `maxsize` 背压；`LocalFsArtifactStore.save_file(move=True)` 在 `unlink_task` 取消时严禁回滚删除已落盘 `target`，`validate_object_key` 必拦反斜杠与 NUL 并支持 `max_size_bytes`；`RedisStreamBroker` `xread` 异常必须指数退避休眠、新增跨 Worker Pub/Sub 取消通道、写帧改走 `EVALSHA`、`shutdown()` 必关 `_url_client`、`_conv_by_run` 必须有界淘汰。 | 客观 / 工程 | `R01` + `D29` + `D34` |
| **C73** | **真实 PostgreSQL 事务安全与 FastAPI 零越权边界**：`BoundSessionProvider` 在捕获 `IntegrityError` 的全部 6 处写路径必须使用 `session.begin_nested()` SAVEPOINT（或原生 `ON CONFLICT`）；`coerce_session_provider` 必须从绑定引擎自动探测方言；`SqlAlchemyStoreSuite.upgrade_schema()` 必须透传 `include`；`MappedSqlTaskLedgerStore` 扁平产物模式必须存储并回读真实 `artifact_uid`；`EmbeddedJsonAuditStore` 写路径加 `FOR UPDATE`、按条件过滤而非 SQL 先 `LIMIT 500` 致跨租户饿死；`MessageCodecAdapter` 多进程写 `seq` 加行锁/冲突重试；FastAPI `GET /capabilities` 必须按 `access_policy` 过滤可见模式、无表模式强要求属主校验、先鉴权再建会话、全部 16 路由统一领域错误映射、下载响应必带 `X-Content-Type-Options: nosniff`。 | 客观 / 安全 | `R01` + `D34` |
| **C74** | **`agent-web-core` 零死循环韧性与控制器自动联动**：`AgentClient.streamRun` 必须严格区分用户 `onFrame` 业务异常（直接上抛不重连）与网络断流异常（带 jitter 与 `maxBackoffMs` 上限退避），`state.cursor` 在 `onFrame` 成功返回后推进；401 单飞刷新必须带 `refreshEpoch` 防延迟二次刷新；`seqStore` 必须节流写入与有界/TTL 淘汰；`requestJson` 支持 HTTP 204；公开受鉴权保护的通用 `request()`/`requestBlob()`；`turn-reducer` 子代理按 `(subagentId, stepId)` 联合匹配、`hydrateTurnState` 保留真实 `lastSeq`、`circuit_breaker` 映射 `error`/`failed`；`TaskBoardController` 回收幽灵任务并提供 `dispose()`；`hitl-form` 修复 `maxRevisions === 0` 与 `/g` 正则污染；`ConversationSessionController` 自动联动 `turnController` 与 `taskBoard` 并暴露 `resumeIfActive()`。 | 客观 / 工程 | `R01` + `D35` |
| **C75** | **`agent-plugins` 分层去抽屉化、策略对齐与 Demo 标杆化**：`agent-plugins` 清晰分层为通用控制面（`hitl`/`safety`/`gateway`/`scheduler`）与垂直交付（`excel`/`report`/`pdf`/`im`），接入 `importlib.metadata.entry_points(group="tidaltolabs.agent_plugins")` 发现契约、移除空依赖 extras、收窄顶层 `__init__.py` 导出；以 `ExcelExportConfig`/`ReportPipelineConfig` 取代 34/29 参构造；`excel/chunker` 抽象 `SqlDialectAdapter`、含 `ORDER BY` 禁分块或降级、满额用 `limit_cap + 1` 行探测零全表扫、公式注入补齐 `lstrip()` 与 `\n`；根治 Safety `fail_open` 与 Gateway `fail_closed` 双边策略反转；`hitl_confirm` `max_revisions` 前移至 `consume()` 前且全路径递归脱敏；Report 合并阶段 4 为单趟解析；`agent-eval` 统一 P95 公式并删冗余 `openpyxl`；Demo 落地真 Blob PDF 下载、安全 HTML 净化、多轮历史渲染与远端错误态 E2E，删除 40%+ 胶水代码。 | 安全 / 工程 | `R01` + `D29` + `D32` |
| **C76** | **真实基础设施、VCR 录播与对抗属性测试硬门禁**：总仓与子仓 CI 必须分离 `check:fast` 与 `check:infra`：`check:infra` 在真实 Redis 容器运行全部 4 段生产 Lua 脚本与跨 Worker 取消、在真实 PostgreSQL 容器运行 SAVEPOINT / `FOR UPDATE` / `pg_advisory_xact_lock` / `asyncpg` UTC、在真实 SQLite/DuckDB/PG 引擎验证 `safe-sql` 与 `excel/chunker`；`agent-llm` 必须具备 4 协议脱敏 VCR 录播夹具；`agent-protocol` 与 `safe-sql` 必须接入 `hypothesis`/`fast-check` 属性模糊测试；拆解 500 行级巨无霸测试并建立 `conftest.py`，严禁通过 monkey-patch 死代码替代真实故障路径；验收须产出 `R02` 复审报告对照 `R01`。 | 客观 / 工程 | `R01` + `D36` |

---

## 二、目标模块拓扑与纯净边界图（`v1.1.0-rc.1`）

```mermaid
flowchart TB
    subgraph L0["L0 · 纯协议、可外置模型网关与纯 SQL 安全原语"]
        Schema["schema/protocol-v1.schema.json<br/>单一契约事实源"]
        Proto["agent-protocol (Py + TS)<br/>0 隐性漂移 / BI 属性归 metadata"]
        Llm["agent-llm<br/>4 协议纯适配器 + data/*.json 目录<br/>(SystemOne 降格显式注册)"]
        Sql["safe-sql<br/>纯 SQL 词法/AST 沙箱 + AllowedTableSpec<br/>(零 BI 意图正则 / 零数仓模型)"]
        Schema --> Proto
    end

    subgraph L1["L1 · 语言中性核心、两层微内核运行时与高内聚无头前端"]
        Core["agent-core<br/>正交子状态 + ExecutionProfile + PromptCatalog<br/>(零中文硬编码 / 零 BI 模板 / 强 Fail-Closed 审批)"]
        Runtime["agent-runtime (3 包)<br/>TurnRunner + TurnLifecycleCoordinator (两层)<br/>显式窄端口 / SSE aclosing / PG SAVEPOINT / PubSub 取消"]
        WebCore["agent-web-core (2 包)<br/>AgentClient(request/requestBlob/epoch) +<br/>ConversationSessionController 自动联动"]
    end

    subgraph L2["L2 · 分层插件生态与标杆 Demo"]
        CtrlPlugins["agent-plugins · 通用控制面<br/>hitl / safety / gateway / scheduler / egress"]
        VertPlugins["agent-plugins · 垂直交付能力<br/>excel(SqlDialectAdapter) / report(单趟) / pdf / im"]
        Eval["tidaltolabs-agent-eval (零 runtime 依赖)"]
        Demo["agent-web-demo (瘦身标杆样板)"]
    end

    subgraph QA["横切测试淬火体系 (C76)"]
        Infra["check:infra · 真 Redis(Lua) + 真 PostgreSQL + 真 SQL"]
        VCR["4 协议脱敏 VCR 录播 + hypothesis/fast-check 模糊测试"]
    end

    Proto --> Core & Runtime & WebCore
    Llm --> Core & CtrlPlugins & VertPlugins
    Core --> Runtime & CtrlPlugins & VertPlugins & Eval
    Runtime --> CtrlPlugins & VertPlugins
    Sql --> VertPlugins
    WebCore --> Demo
    Infra -.-> L0 & L1 & L2
    VCR -.-> L0 & L1
```

---

## 三、进程、并发与真容器测试模型

1. **生产多 Worker 模型（Redis + PostgreSQL）**：
   - `RedisStreamBroker` 每个运行实例绑定两个通道：数据面采用 Redis Streams（`EVALSHA` 原子递增 `seq` + `XADD MAXLEN ~`），控制面新增 **Redis Pub/Sub 取消广播频道**（`{prefix}:cancel_ch:{run_id}`），Worker A 的 `_drive_redis_run` 挂载轻量取消监听协程，任何其他 Worker 调用 `cancel_run` 可在毫秒级取消阻塞中的 LLM 流或工具任务。
   - SSE 出口链条（`FastAPI StreamingResponse` -> `subscribe_sse` -> `frames_to_sse_with_heartbeat` -> `subscribe_frames`）**逐层强制 `contextlib.aclosing(...)`**，心跳队列设默认 `maxsize=256`，消除客户端断连引发的任务/连接/内存泄漏。
2. **双档位验证模型（`check:fast` vs `check:infra`）**：
   - `pnpm run check:fast`：秒级本地反馈，跑 `ruff` / `mypy` / `tsc` / 单元 + 集成 + 4 协议 VCR + 属性测试（跳过 `@pytest.mark.infra`）；
   - `pnpm run check:infra`：拉起或连接真实 Redis 与 PostgreSQL（支持环境变量 `TEST_REDIS_URL` / `TEST_POSTGRES_URL` 或自动 Docker Compose），全量跑通真 Lua、真 PG 事务/锁/时区与真 SQL 引擎套件；GitHub Actions CI 在对应子仓默认开启 `services: [redis, postgres]`。

---

## 四、数据模型、事务与锁契约（PostgreSQL 真实引擎规范）

`agent-runtime-sqlalchemy` Schema v1 7 表结构保持不变（无需新建表迁移），新增以下**真 PostgreSQL 事务与并发硬规范**：

```sql
-- 1. BoundSessionProvider 冲突安全范式（严禁在外层 PG 事务内裸捕 IntegrityError 后继续执行）
-- 每次可能触发唯一键冲突的写操作必须显式包裹 SAVEPOINT：
SAVEPOINT sp_upsert_turn;
INSERT INTO agent_conversations (...) VALUES (...);
-- 冲突时仅回滚至 SAVEPOINT，外层宿主事务保持健康可提交：
ROLLBACK TO SAVEPOINT sp_upsert_turn;
-- 或在支持方言上优先使用原生 ON CONFLICT DO NOTHING / DO UPDATE。

-- 2. EmbeddedJsonAuditStore 并发写保护（消除同表共享 JSONB 列丢更新）
SELECT id, evidence
FROM host_message_table
WHERE run_id = :run_id AND role = 'assistant'
FOR UPDATE;
-- 在同一事务内合并 nested_key 并按主键更新：
UPDATE host_message_table SET evidence = :merged_json WHERE id = :pk_id;

-- 3. MessageCodecAdapter（Mode C）多进程 seq 追加防冲突
-- 追加前获取会话行级锁或咨询锁，杜绝多 Worker 同会话 seq 竞态：
SELECT pg_advisory_xact_lock(hashtextextended(:conversation_uid, 0));
```

- **唯一索引与隔离维度**：每张标准表与 Mode A/B/C 映射表的租户/属主过滤必须在 SQL `WHERE` 子句层完成（严禁先 SQL `LIMIT 500` 再内存过滤导致跨租户饿死）。

---

## 五、受控 Breaking Cleanup 契约总表（`1.0.0 -> 1.1.0`，对应 `D29`）

| 影响包 | `1.0.0` 旧接口 / 行为（**1.1.0 移除或调整**） | `1.1.0` 规范新契约 | 所属约束 |
| --- | --- | --- | :---: |
| `agent-runtime` | 4 处历史兼容垫片（`agent_runtime.sqlalchemy` / `agent_runtime.fastapi` / `agent_plugins.eval` / `agent_plugins.hitl_confirm` 草案转发） | 直接从规范包导入：`tidaltolabs.agent_runtime_sqlalchemy`、`tidaltolabs.agent_runtime_fastapi`、`tidaltolabs.agent_eval`、`tidaltolabs.agent_runtime.hitl_store` | `C72` |
| `agent-runtime` | `AgentSessionService` 冗余中间包装壳 | 统一使用 `TurnRunner`（直驱）或 `TurnLifecycleCoordinator`（带 Broker）并直接传入 `create_fastapi_router` | `C72` |
| `agent-protocol` | `evidence_table.scopeCode`/`exportTicket`、`evidence_meta.sqlTrace` 顶层硬字段 | 统一收归对应载荷的 `metadata` 扩展字典 | `C66` |
| `agent-llm` | `LlmRouter` 默认静默注册私有 `SystemOneAdapter` | 改为经 `router.wire_registry.register_decision("systemone", SystemOneAdapter())` 显式挂载 | `C67` |
| `safe-sql` | `SpaceTable(asset_id/asset_code/datasource_code)` 与 `limit_strip.strip_or_preserve_export_limit`（内含中文 BI 意图正则） | 改用纯 SQL `AllowedTableSpec(schema, table, columns, blocked_columns)` 与纯语法 `strip_top_level_limit()`；BI 意图策略迁至 `agent-plugins.excel` | `C68` |
| `agent-core` | `TurnState` 42 字段大平铺、`TurnSpec` 7-flag 子代理开关、`agent_core.egress_guards`、`DEFAULT_BUSINESS_FALLBACK_PROFILE`、184 个扁平顶层导出 | `TurnState` 正交子状态（`usage`/`compaction`/`tools`/`retries`）、`ExecutionProfile`、`PromptCatalog`；中文出口改写与 BI/运维兜底模板迁至 `agent-plugins.egress`；`agent-core` 精简顶层公开导出 | `C69`, `C70` |
| `agent-core` | `ToolRegistry.dispatch` 对 `require_approval` 静默放行；Hook 缺 `failure_policy` | `dispatch` 对未批准 `require_approval` 强制 Fail-Closed 拒绝；7 类 Hook Protocol 全部显式声明 `failure_policy` | `C71` |
| `agent-plugins` | `ExcelExportCapability` 34 参 / `ReportCapability` 29 参构造、3 个空依赖 extras、顶层 `__init__.py` 228 个符号倾倒 | 使用强类型 `ExcelExportConfig` / `ReportPipelineConfig`、按模块路径导入、通过 `entry_points` 发现插件 | `C75` |
| `agent-web-core` | `circuit_breaker` 归约为 `status="completed"`、`selectConversation` 不自动同步 `turnController` 与 `taskBoard` | `circuit_breaker` 归约为 `status="error"` / `phase="failed"`；`ConversationSessionController` 自动联动 `turnController` & `taskBoard` 并暴露 `resumeIfActive()` | `C74` |

---

## 六、关键容错与取消时序契约

```mermaid
sequenceDiagram
    participant Client as "Web Client / AgentClient"
    participant FastAPI as "FastAPI SSE Router"
    participant Broker as "RedisStreamBroker"
    participant Worker as "Worker A (_drive_redis_run)"
    participant FS as "LocalFsArtifactStore"

    Note over Client,Broker: 1. SSE 客户端断连确定性回收 (C72)
    Client--xFastAPI: TCP 断连 (GeneratorExit)
    FastAPI->>Broker: async with aclosing(subscribe_sse) 触发 aclose()
    Broker->>Broker: cancel pump_task & 释放 sub_client & 回收有界 Queue

    Note over Worker,Broker: 2. 跨 Worker 毫秒级取消 (C72)
    Client->>FastAPI: POST /runs/{id}/cancel (Worker B)
    FastAPI->>Broker: SET cancel key + PUBLISH cancel_ch:{id}
    Broker-->>Worker: Pub/Sub 唤醒 -> task.cancel()
    Worker->>Worker: 中断阻塞 LLM/工具 -> 清理锁 -> 发布终态

    Note over Worker,FS: 3. save_file(move=True) 取消安全不双删 (C72)
    Worker->>FS: save_file(src, move=True)
    FS->>FS: 阶段1: transfer_task 原子落盘 target + meta
    Note right of FS: 落盘已提交！此后异常不再回滚 target
    FS->>FS: 阶段2: best-effort 删除 src (suppress 取消竞态)
```

---

## 七、明确不做的事（架构级非目标）

1. **不在 `v1.1.0` 改变 8 仓聚合仓库拓扑**：不合并为单一 Monorepo，亦不在 `v1.1.0` 新增第 9 个 Git 子仓（垂直插件物理独立发仓留至 `v2.0.0` 按 `D32` 条件触发）；
2. **不在 `v1.1.0` 新增新前端 UI 组件包**：保持 `agent-web-core` 零 UI 框架依赖、`agent-web-demo` 仅作私有参考样板；
3. **不在 `v1.1.0` 变更数据库表结构版本号**：维持 Schema v1 7 表结构，专注修复真 PG 事务与锁语义而非无谓表迁移；
4. **不在 `v1.1.0` 引入第三方模型厂商重型 SDK**：`agent-llm` 保持仅 `httpx` + `PyYAML` 的零重型依赖优势。

---

## 八、校准记录

> 本节留待 `M29`–`M33` 编码与 `R02` 复审阶段如发生设计假设校准时按 `eng-architecture` 规范追加，不重写正文。
