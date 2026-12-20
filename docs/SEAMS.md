# 跨包接缝契约总表（Seam Contracts）

本文档作为 `TidaltoLabs/agent-kit` 的唯一跨包接缝契约（Seam Contracts）事实参考，集中锁定全部 8 个子仓库之间以及与协同生态 `TidaltoLabs/markdown-kit` 之间的数据流转、接口边界、故障隔离与版本升级不变量。

---

## 一、跨包全景数据流图

```mermaid
flowchart LR
    subgraph L0["L0 基础设施与契约层"]
        Proto["agent-protocol<br/>(Py 1.2.0 + TS 1.2.0)"]
        Llm["agent-llm<br/>(Py 1.2.0)"]
        SafeSql["safe-sql<br/>(Py 1.2.0)"]
    end

    subgraph L1["L1 核心内核与运行时层"]
        Core["agent-core<br/>(ReconcileLoopKernel 1.2.0)"]
        Runtime["agent-runtime<br/>(runtime / fastapi / sqlalchemy 1.2.0)"]
        WebCore["agent-web-core<br/>(@tidaltolabs/agent-client + state 1.2.0)"]
    end

    subgraph L2["L2 插件与生态"]
        Plugins["agent-plugins + agent-eval<br/>(1.2.0)"]
        MdKit["markdown-kit<br/>(morphdoc / echarts / mermaid / stream 0.8.x)"]
    end

    Proto -- "SSE 19帧 / 12态 TurnPhase / Snapshot / Audit" --> Core & Runtime & WebCore
    Llm -- "coerce_llm_message 鸭子兼容（无协议依赖）" -.-> Proto
    Llm -- "LlmRouter / JudgmentSpec / resolve_context_window" --> Core & Plugins
    Core -- "phase_changed + 强类型 AgentContext + DispatchPayloadStore" --> Runtime
    Core -- "Capability / Hook / StateReconciler / TransitionListener" --> Plugins
    Runtime -- "REST / SSE 16端点 + Schema v1 + turnSnapshot" --> WebCore
    MdKit -- "PyPI 校验 & morphdoc PDF" --> Plugins
    SafeSql -. "零强依赖固定查询与 AST 沙箱" .-> Plugins
```

---

## 二、七大核心跨包接缝契约

### 接缝 1：`agent-protocol` ↔ `agent-core` / `agent-runtime` / `agent-web-core`（19 类事件帧与 12 态实时跃迁轨）
- **载体规范**：`SseEventFrame`（19 类 `ALLOWED_EVENTS`，含第 19 类 `phase_changed`，单调正整数 `seq`）与 `TurnSnapshot`（`TurnPhase` 12 态 + `ALLOWED_TRANSITIONS` + `TransitionRecord` 列表）。
- **流向闭环**：
  1. `agent-core` 的 `ReconcileLoopKernel`（唯一内核，已于 `v1.0.0-beta.6` 移除过渡门面 `AgentLoopEngine`，8 个非终态表驱动 `PhaseHandler`）基于 `is_allowed_transition` / `validate_transition` 严格推进 12 态 `TurnPhase` 并实时发射 `phase_changed` 帧（含统一 `finalize -> parked_hitl` 收口、`TurnFinalizeOutcome.terminal_phase_override` 与 `AgentContext.emitted_task_uids` 去重、`ReconcileResult.requeue` 二趟收敛、`ephemeral_tail_messages` 瞬态投影尾注与主/子代理同构）；由 `ToolSpec.is_hidden_in_ui` 填入 `StepStartPayload.hidden`/`is_meta`；`ArtifactResult(file_path, delete_source_after_save)` 支持零双倍内存临时文件流式交付；全部 `telemetry` 与 `done.telemetry` 统一采用 `camelCase`。
  2. `agent-runtime` 已于 `v1.1.0-rc.1`（`D34`）移除冗余壳 `AgentSessionService` 及全部 4 处兼容垫片，收口为 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型，通过 `TurnFrameAccumulator` 聚合实时 `phase_changed` 并在 `_flush_assistant()` 中落盘 12 态 `TurnSnapshot`；`LocalFsArtifactStore.save_file` 采用两阶段提交（提交成功后再 `unlink(src)`）彻底消除取消双删竞态。
  3. `agent-protocol` 在 `1.0.0-beta.6` 彻底移除旧字段与别名后，于 `1.0.0-beta.8` 补齐 Depth=0/1 `SubagentStepPayload` 与 `SnapshotSubagentStepRecord` 的 `stepIndex`/`phase`/`category`/`resultSummary` 四字段同构（禁止 wire `snake_case` 别名），`agent-core` `SubagentFrameProjector` 对 `stepIndex=0` 与起始/结束增量合并提供原生保真；落库模型保留 `PersistedProtocolModel(extra="ignore")`。
  4. `agent-web-core` 的 `@tidaltolabs/agent-state` 严格仅由第 19 类 `phase_changed`（与 `done`/`error` 终态转换）推进 `TurnViewState.phase` 与 `transitions`（直接复用 `@tidaltolabs/agent-protocol` `HitlResolution`/`HitlAction`）；`SubagentStepView` 原生归约、水合/脱水 4 字段，`AuditStepInput` 支持 `pack` 兜底；`hitl-form` 模块统一提供 `createInitialHitlFormValues`、`getHitlRevisionMeta`、`validateHitlFormValues`、`stripProtectedHitlKeys` 与 `buildSafeHitlResolution`；`groupSubagentAuditSteps` 支持多并发子代理归组；`TaskBoardController.bindConversation()` 隔离跨会话实时任务帧；F5 刷新时强制 `afterSeq=0` 回放，`getVisibleSteps(state)` 自动过滤 `hidden`/`isMeta`。
- **变更锁定**：任何新增事件类型、字段名或错误码，必须同步更新 `agent-protocol`（Python + TS，含随包 Golden Fixtures `fixtures/protocol-v1/*.json`）、总仓 `fixtures/protocol-v1/sse-events.json`，并通过 `pnpm run contract`（当前 **73/73** 用例及双端常量/往返/严格 Schema 全通）。

---

### 接缝 2：`agent-llm` ↔ `agent-protocol` / `agent-core` / `agent-plugins`（模型路由与单步判断隔离）
- **零上游协议耦合**：`agent-llm` **严禁**导入 `agent-protocol`；外部传入的消息通过 `coerce_llm_message()` 以鸭子类型兼容 `LlmMessage`、字典与 `CanonicalMessage`。
- **上下文窗口公开查询**：`agent-llm` 在 `ModelSpec` 移除 `128_000`/`16_384` 默认魔数并对 `LlmRouter` 暴露 `resolve_context_window(slot)` 与 `list_slots()`；`agent-core` 的 `ContextBudgetReconciler` 通过公开 `router.resolve_context_window(slot)` 获取窗口（禁止穿透读取私有 `_slot_overrides`），减去 `tools_tokens` 偏移后执行 4 档预算裁剪。
- **单步判断型语义原语复用（`JudgmentSpec` + `run_judgment`）**：
  - `agent-core`：`ContextGovernance.maybe_compact_history`（摘要压缩）、`SchemaValidateAndRepairHook`（窄范围入参修复）、`ReplyLanguageExitGateHook` 与 `UnfinishedTenseExitGateHook`（出口改写）均通过 `run_judgment` 执行（`build_judgment_messages` 恒产 2 条消息，避免历史对话诱发接话）；
  - `agent-plugins[safety]`：`SemanticSafetyRechecker` 强制使用 `JudgmentSpec(..., failure_policy="fail_closed")`（禁止配置 `fallback`），异常/超时/无输出一律维持拦截。
- **流式异常不变量**：`LlmRouter.stream()` 在未吐出首个分片前按 `RetryPolicy` 重试或切降级模型；一旦向调用方吐出首个 chunk 绝不静默重连重拼，直接上抛。

---

### 接缝 3：`agent-core` ↔ `agent-runtime`（无状态内核驱动与四维正交微内核边界）
- **控制反转与四维正交微内核（`A08`）**：`agent-core` 零依赖 Web 框架与数据库驱动，仅提供 `AgentRuntimeApp.run_turn(...)` 异步生成器接口；`agent-runtime` 拆分直驱纯执行核 `TurnRunner`（`run_turn`/`stream_turn`/`prepare_turn`/`stream_prepared_turn` -> `TurnRunOutcome`），可通过可插拔窄端口 `TurnContextLoader`、`ToolResultPairingPort`（HITL 暂停 `repair_paused_siblings` 与恢复原地覆写 `upsert_tool_result`）、`EmptyReplyFallbackPort`（严格排除取消）与 `FrameConsumer` 在 IM 网关等无 Broker/无 DB 宿主中运行；`TurnLifecycleCoordinator` 组合 `TurnRunner + RunStreamBroker` 保持全向后兼容。
- **REST/SSE、Broker 与 SQLAlchemy 同构适配器边界**：`agent-runtime` 通过 `EventToFrameMapper` 与 `RunStreamBroker.subscribe_frames()` 统一承接 `agent-core` 帧，并通过 `tidaltolabs-agent-runtime-fastapi` 暴露标准化 REST/SSE 路由；`RedisStreamBroker` 支持构造期 `redis_provider`/`sub_redis_provider` 懒解析、`RunMeta.metadata` JSON 持久化、动态 `ttl_provider` 及 `cancel_run(run_id, *, user_id=...)` 属主校验；`tidaltolabs-agent-runtime-sqlalchemy` 提供三模式自有表适配器（`EmbeddedJsonAuditStore` 的 `base_where`/按主键更新/`by_alias`/`before_write_json`、列时区自适应 naive/aware UTC、外键父子表 `ParentJoinSpec` fail-closed 隔离、`MappedSqlTaskLedgerStore` 生命周期时间戳与属主校验、以及 `CompositeAuditStore`）。

---

### 接缝 4：`agent-core` ↔ `agent-plugins`（水平触发挂载点与内核纯洁性）
- **插件挂载契约**：
  - `Capability.install(app)`：批量注册 `ToolSpec`、`Hook` 与 `AsyncExecutionHandler`（如 `ReportCapability`、`PdfCapability`、`ExcelExportCapability`、`SchedulerCapability`、`SafetyCapability`）；
  - `StateReconciler` 扩展：`GatewayQuotaReconciler(order=5, failure_policy="fail_closed")` 在每步模型调用前完成幂等配额检查与超限 `429` 拦截或窗口预算降级；
  - `PreTurnGuardHook`：`TwoStageSafetyGuardHook`（`order=5`，默认 `fail_closed`，`AhoCorasickMatcher.scan_spans()` + 滑窗语义复核防长前缀绕过）；
  - `TurnRouterHook`：`SlashCommandRouterHook`（未命中命令返回 `RouteContinue`）、`ReportFastRouteHook`（`ReportCapability` 默认 `enable_fast_route=False`）；
  - `TransitionListener`：`DecisionTraceCollector` 通过 `app.add_transition_listener(collector)` 自动采样 `phase_transition`（含 `subagent_id` 隔离）并在内部折叠、打点 `branch()` 与 `to_trace_view()`，无缝衔接 `eval` 覆盖率门禁。
- **防泄漏守卫**：宿主工程可用 `agent-plugins[eval]` 提供的 `KernelBoundaryGuard` 执行 CI AST 扫描（含常量、`+` 拼接、静态 f-string 与顶层旁表），保证内核/编排目录零业务工具名字面量泄漏。

---

### 接缝 5：`agent-runtime` ↔ `agent-web-core`（断点续流与会话协议对齐）
- **前后端接口对齐**：`@tidaltolabs/agent-client` 的全套方法（`startTurn`、`streamTurnDirect`/`streamDirect`、会话 CRUD、`/active-run`、`streamRun(?afterSeq=)`、`cancelRun`、`listTasks`/`cancelTask`、`getArtifactUrl`/`downloadArtifact`、`getCapabilities`、`listTurnAudits`/`listToolAudits`）与 `tidaltolabs.agent_runtime_fastapi`（`agent_runtime_fastapi/router.py`）的 16 个 REST/SSE 路由逐字段对称；`router.py` `_raise_http_for_domain_error` 输出 `detail={"code", "message"}` + `X-Error-Code` 响应头并由 `AgentClient` 原生透传结构化业务错误码，`downloadArtifact()` 支持自定义 Bearer 头与 401 刷新重试。
- **断网与重启自愈**：`AgentClient` 本地 `seqStore` 记录已处理最新 `seq`，重连自动带 `?afterSeq=` 从 `RedisStreamBroker` / `InMemoryRunBroker` 无缝续传不重不漏。

---

### 接缝 6：`safe-sql` ↔ 业务宿主与插件工具（固定查询与隐式投影安全边界）
- `safe-sql`（全仓锁步版本）处于 L0 独立零强依赖位置，不依赖 `agent-protocol`/`agent-llm`/`agent-core`；提供 `SafeSqlProfile` 与 `AllowedTableSpec[TMeta]`，导出 `StaticCheckErrorCode` / `HiddenColumnSkipReason`；`check_query_static(..., default_catalog: str | None = None)` 不硬编码 `"lakehouse"`；导出 `limit_strip` 模块（`TopLevelLimitScan`、`scan_top_level_order_and_limit()`、`strip_top_level_limit()`、`strip_trailing_sql_comments()`），与 `agent-plugins[excel]` `prepare_export_sql` 统一协作。
- 业务宿主的数据查询工具或独立 MCP 服务在执行固定查询前，统一通过 `validate_params_schema` → `validate_template` → `render_template`（词法态扫描 + 严格转义）产出确定性字面量 SQL；启用 `[ast]` 时通过 `check_query_static` 执行 `sqlglot` AST 递归沙箱校验（拦截子查询/CTE/UNION/`INTO OUTFILE` 中的非白名单表与敏感列，并改写三段反引号全限定 `EXPLAIN`）；并通过 `extract_select_physical_columns` / `inject_hidden_select_columns` 与 `excel/chunker.py`（零外部依赖原位 `PlainSelect` 改写、原表 `GROUP BY` 探测、`ChainedChunkStrategy` 与 `ChunkExecutionStats`）安全协作。

---

### 接缝 7：`TidaltoLabs/agent-kit` ↔ `TidaltoLabs/markdown-kit`（能力正交与预览导出边界）
- **零重复造轮子原则**：图表围栏、结构图校验、流式 Markdown 渲染与分页 PDF 排版完全由 `TidaltoLabs/markdown-kit@0.8.1` 公开包承接：
  - `agent-plugins[report]` 消费 PyPI `tidaltolabs-markdown-echarts>=0.8.1,<1.0`（含通用可配置 `TableChartPolicy`、`is_all_zero_option` 与图表指纹去重）与 `tidaltolabs-markdown-mermaid>=0.8.1,<1.0`；
  - `agent-plugins[pdf]` 收口为薄桥接，底层全量委托 PyPI `tidaltolabs-morphdoc>=0.8.1,<1.0`（构造级默认预设、`build_render_payload()`、`loop_isolated_client`、连接池/TLS 透传、404 能力协商与 `supports_async_jobs()`）；
  - `agent-web-demo` 消费 npm `@tidaltolabs/markdown-stream@^0.8.1`、`@tidaltolabs/markdown-mermaid@^0.8.1` 与 `@tidaltolabs/table-export@^0.8.1`（`stripMarkdown` / 空表短路）。

---

## 三、跨版本演进与兼容性窗口

- **当前正式稳定基线 `v1.2.0` GA（协同 `markdown-kit@0.8.x`）**：基于 `v1.1.0` GA 正式版、[R05 全景审计](reviews/R05-v1-1-ga-full-audit.md) / [A11 架构规格](architecture/A11-v1-2-dx-and-hardening.md) 与 [R07 终局深度自审](reviews/R07-v1-2-ga-pre-release-audit.md)（**`PASS · 0 P0 / 0 P1`**），经两大真实业务宿主（`huanxi-menagement`、`big-data-project`）基于 `v1.2.0-rc.3` 签字确认后，全 8 仓已零业务逻辑差异锁步切正至 **`1.2.0`**（严格遵守 `1.x` 向后兼容、零重型硬依赖渗漏与 PEP 420 共存；详情见 [COMPATIBILITY.md](COMPATIBILITY.md) 与 [MIGRATION.md](MIGRATION.md)）。
- **受控 Breaking Cleanup 历史（`D29`）**：原 `v1.0` 的 4 处兼容垫片已于 `v1.1.0` 移除；自 `v1.2.0` 起恢复严格 `1.x` 向后兼容与 `N → N+1` 弃用窗口。
- **`v1.2.0` 新增核心接缝契约**：
  - 统一 `ToolResultKind`（`executed`/`hitl_waiting`/`hitl_sibling_skipped`/`cancelled`/`aborted`/`pairing_repaired`）贯穿 `agent-protocol`、`agent-core` 与 `agent-runtime`；`ToolResultUpsertItem.only_if_placeholder=True` 保障占位态可覆写、真实结果不误覆写；
  - `agent-protocol` 随包分发 Golden Fixtures（Python `load_golden_fixtures()` + TS `"./fixtures/*"`），供 `agent-eval` 等零硬路径共享验证；
  - `agent-core` 导出 `LocaleProfile`/`AgentKitProfile`/`SupportsPromptCatalogBinding`、`safe-sql` 导出 `SafeSqlProfile`/`AllowedTableSpec[TMeta]`，`agent-plugins` 非 runtime 子包严格零 `agent-runtime` 渗漏；
  - `@tidaltolabs/agent-state` 提供 `hydratePersistedTurn` 与 `cloneMutable` 统一流式 SSE 态与历史落库态。
- **单一 Schema 契约与真跨仓 E2E 门禁**：`agent-protocol` 以 `schema/protocol-v1.schema.json`（`v1.1.0`）为唯一事实源，总仓 `pnpm run contract` **73/73** 夹具 + 严格 Schema/归约自检 + 双向往返全通；新增 `pnpm run check:infra`（真 Redis 7 + 真 PostgreSQL 16 容器门禁）与 **`pnpm run test:e2e`**（**12/12** 零 `mockFetch` 真跨仓端到端测试，`scripts/check.mjs --e2e`）。
- **方案 B（`M34`–`M37` / `R04`）关键接缝加固**：
  - `StartTurnBody`/`CreateConversationBody`/`UpdateConversationBody` 拒绝保留键（HTTP 422），`ctx.system_prefix_override` 走受信任字段；
  - `GET /tasks/{task_uid}/artifact/download` 与 `GET /artifacts/{artifact_uid}` 双挂载，SSE 缺运行返 **404**、Redis 裁剪/空流缺口返 **410**，`RedisStreamBroker` 默认 `auto_fallback=False`（Fail-Closed）；
  - 会话消息查询支持 `beforeSeq`/`afterSeq`/`limit`（默认最新页倒序取回反转 `ASC`），无表模式 `features.conversations: false` 且控制器全方法（含 `selectConversation` 与 `resumeIfActive`）守卫零 `/conversations/` 404 请求；
  - `KeyPrefixBucketChunkStrategy` 默认走 collation 安全 `SUBSTR`，无二进制 `COLLATE` 方言（MySQL/StarRocks/Doris）即使显式 `range` 亦强制回退；
  - `ChartArtifactView` 对齐 `markdown-echarts-py`（`height: string | number | null`、`aspectRatio: number | string | null`、`echartsTheme`），`to_protocol_chart()` 完整保留并提升 Mermaid `option.code -> diagramCode`。
