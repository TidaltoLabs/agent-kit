# 跨包接缝契约总表（Seam Contracts）

本文档作为 `TidaltoLabs/agent-kit` 的唯一跨包接缝契约（Seam Contracts）事实参考，集中锁定已发布基线（8 子仓 / 12 公开包，`v1.2.0` GA）及 `v1.3.0` 本地候选（新增第 9 独立子仓 `TidaltoLabs/agent-evolve`，升级为 **9 子仓 / 13 公开包：10 PyPI + 3 npm**）之间，以及与协同生态 `TidaltoLabs/markdown-kit` 之间的数据流转、接口边界、故障隔离与版本升级不变量。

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

---

## 四、`v1.3.0` 本地候选跨包接缝契约（Harness Checkpoint 与离线自进化）

> [!NOTE]
> 以下接缝契约已在各子仓本地候选分支（见 [COMPATIBILITY.md](COMPATIBILITY.md)）落地并通过独立复核；公网线上稳定基线仍为 **`v1.2.0` GA**。完整架构约束 `C85`–`C94` 参见 [A12 架构规格](architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md)。

```mermaid
flowchart LR
    Proto["agent-protocol (Py + TS)<br/>runtimeKey / checkpointId / checkpointSha"]
    Llm["agent-llm<br/>EvolveBudgetGuard / blind_judge"]
    Core["agent-core<br/>SurfaceSpec / HarnessCheckpoint<br/>SurfaceValidator / ShadowWriteInterceptor"]
    Rt["agent-runtime (3 包)<br/>CheckpointStore / EvolveRunStore<br/>Pin-on-Ingress / CheckpointArchiver"]
    Web["agent-web-core (2 包)<br/>CheckpointSeriesState / 管理 API 客户端"]
    Plg["agent-plugins + agent-eval<br/>tools_manifest / ThreeSetGate / 五件套"]
    Evo["agent-evolve (第 9 独立仓)<br/>EpochGitWorkspace / RestTraceSource<br/>ExperienceLibrary / EvolveEngine"]

    Proto -- "可选溯源字段 (缺省零 diff)" --> Core & Rt & Web
    Llm -- "预算熔断 / 确定性盲评洗牌" --> Evo & Plg
    Core -- "声明式 Overlay + 风险收紧" --> Rt & Evo
    Core -- "ShadowWriteInterceptor (ToolRiskLevel.READ)" --> Evo
    Rt -. "受鉴权管理 REST + .tar.gz 归档" .-> Web & Evo
    Plg -- "tools_manifest / ThreeSetGate" --> Evo
```

### 4.1 协议可选溯源字段与 `Pin-on-Ingress`（`C85` / `C88`）
- **`agent-protocol`（Py + TS）**：在 `run_started`、`done`、`DecisionTelemetry`（无独立 `TurnTelemetry` 类）、`TurnSnapshot` 与 `TurnAuditRecord` 新增可选可空字符串字段 `runtimeKey`、`checkpointId`、`checkpointSha`（Python 按 `snake_case` + `camelCase` alias 约定，全部默认 `None` / `undefined`）。未传入时 `exclude_none=True` 序列化对全部 `v1.2.0` 黄金夹具字节级零 diff；`TurnFrameAccumulator` 支持构造锁定与 Pin-on-Ingress 补空透传防覆写。
- **`agent-runtime` Pin-on-Ingress**：`TurnRunner` 与 `TurnLifecycleCoordinator` 在抢占 Broker 槽位前完成解析与鉴权（未配置 `checkpoint_resolver` 时 100% 保持 `v1.2.0` 行为）：
  - 非超管携带 `explicitCheckpointId` 或覆盖 `runtimeKey` 立即抛 `CheckpointAccessError`（HTTP **403**，零脏状态）；`strip_reserved_metadata_keys` 强制剥离请求体 `metadata` 中的 6 个 camel/snake 溯源保留键（HTTP 入口返 **422**），并由 `_capture_context` 强制覆盖写入；
  - 入口解析出的 `runtime_key`、`checkpoint_id`、`checkpoint_sha` 焊死至 `RunMeta.metadata`、`run_started`、`done`、`done.telemetry`、`TurnSnapshot` 与 `TurnAuditRecord`；
  - 即使后台并发热切 `active_checkpoint_id`，在途 Turn 及 HITL 暂停恢复（含空正文卡强制持久化 `pinnedCheckpoint`）全程锁定原 `checkpoint_id + sha`；非 fallback 引用缺失抛 `CheckpointNotFoundError`，SHA-256 失配抛 `CheckpointIntegrityError`（HTTP **409**，`code="CHECKPOINT_INTEGRITY_ERROR"`，继承 `RuntimeErrorBase`）；存储故障自动回落 `builtin_fallback`。
- **`agent-web-core`**：`@tidaltolabs/agent-state` 在 `TurnViewState`、`reduceTurnFrame` 与 `hydratePersistedTurn` 按 Pin-on-Ingress 透传三字段（拒收空串/空白并按完整来源对象整体锁定，未传时省略键保持零 diff），新增 `CheckpointSeriesState` 与三线收敛归一化纯函数（严格保留未评分项 `null`，不伪造为 `0`）。`@tidaltolabs/agent-client` 与 `agent-runtime` 统一强类型 **`CanaryRoutingRule`** 契约（`checkpointId`、`percentage?`、`allowUsers?`、`allowRoles?`、`superadminOnly?`）。

### 4.2 `SurfaceSpec`、`HarnessCheckpoint` 与静态校验（`C86` / `C87`）
- **`SurfaceSpec`**（`tidaltolabs.agent_core.checkpoint`）：不可变 `dataclass(frozen=True, kw_only=True)`，声明 `runtime_key`、`always_on_keys`、`always_on_max_chars`、`read_allowlist`、`editable_surface`、`frozen_tools`、`max_risk_ceiling`、`leak_globs`、`skill_trigger_required`；构造期严格拒绝空/非法 `runtime_key`、`..`、绝对路径、`~`、反斜杠、盘符、URI scheme、`editable_surface` 越界与 `FORBIDDEN` 风险上限。
- **`HarnessBundle` / `HarnessCheckpoint`**：纯声明式资产不可变契约，`canonical_json_dumps()` 与 `compute_content_sha256()` 输出键序无关 SHA-256（与 `agent-runtime` `compute_bundle_sha256` 字节级一致）；`from_dict()` / `to_dict()` 递归拒收可执行脚本/Hook 键名、代码注入特征与可执行扩展名；`apply_checkpoint_overlay()` 使用单调收紧包装器，严禁放宽代码层 `AccessPolicy`、`ToolRiskLevel`、`allow_subagent` 与安全预算。
- **`SurfaceValidator`**：检出 `runtime_key` 不匹配、路径逃逸、白名单越界、常驻字符超帽、死权重 Skill、悬空工具/脚本引用、冻结工具禁用、畸形 Hook 配置、权限放宽及 `leak_globs`/敏感标记词命中，汇总返回 `SurfaceValidationReport(ok, issues, stats)`。

### 4.3 `CheckpointStore` / `EvolveRunStore` 与管理路由纵深建议（`C88` / `C94`）
- **无表窄端口**：`tidaltolabs.agent_runtime.checkpoint_ports` 定义 `CheckpointStore`、`CheckpointResolver`、`EvolveRunStore` 协议与 `RuntimeRoutingPolicy`、`EvolveRunRecord`、`PinnedCheckpointRef`；内置零 DB 实现 `StaticDirectoryCheckpointStore`、`InMemoryCheckpointStore`、`InMemoryEvolveRunStore` 与 `CheckpointLeaseCache`（`RLock` + 有界 LRU + `lease_count` 租约计数，支持无锁热切与 `CancelledError` 异常安全归还）。
- **契约自检器**：`tidaltolabs.agent_runtime.testing` 新增 `verify_checkpoint_store_contract()` 与 `verify_evolve_run_store_contract()`。
- **FastAPI 管理路由默认关闭与纵深建议**：`agent-runtime-fastapi` 通过 `include_evolve_admin: bool = False` 默认不挂载任何新路由；开启时强制要求宿主传入 `admin_auth_dependency`，挂载 5 类管理端点（`GET /checkpoints`、`GET /checkpoints/{checkpoint_id}/download`、`POST /checkpoints/{checkpoint_id}/review`、`GET/PUT /routing`、`GET /evolve/runs`）。
  > [!IMPORTANT]
  > **生产宿主安全纵深建议**：当启用 `include_evolve_admin=True` 挂载管理路由时，**务必显式传入受控的 `archive_base_dir` 参数**（将归档读取路径物理限制在授权目录内）。若省略 `archive_base_dir`（默认 `None`），下载路径虽已校验 `validate_checkpoint_id` 并拒绝 symlink，但仍依赖 `CheckpointStore` 返回的归档路径元数据可信度；传入受控 `archive_base_dir` 可与 `Content-Disposition: attachment`、`X-Content-Type-Options: nosniff`、`X-Checkpoint-Sha256` 共同构成完整纵深防御。

### 4.4 `ShadowWriteInterceptor` 与探针写副作用硬熔断（`C90`）
- 位于 `tidaltolabs.agent_core.checkpoint.shadow`（并在 `agent_core.hooks` 与顶层重导出），实现为 `BeforeToolHook(order=0, failure_policy="fail_closed")`。
- 严格校验 `spec is not None and type(spec.risk_level) is ToolRiskLevel and spec.risk_level is ToolRiskLevel.READ` 才放行（注：实际枚举值为 **`ToolRiskLevel.READ`**，并非 `READ_ONLY`；完整枚举为 `READ` / `SAFE_WRITE` / `APPROVAL_REQUIRED` / `FORBIDDEN`）。
- 其余非只读、未知风险或伪造 `"read"` 工具一律返回确定性模拟 `ToolShortCircuitOk` 并记录脱敏 `ShadowCallRecord`，拦截率 100%。

### 4.5 `CheckpointArchiver` 固定 6 项确定性 `.tar.gz` 与防 TarSlip（`C92`）
- `agent-runtime` 与 `agent-evolve` 共用一致的确定性打包与验包规范（`agent-evolve` 核心保持零 `agent-runtime` 硬依赖，内置兼容实现）。
- 归档包固定包含 6 项：`manifest.json`、`surface/`、`patches/`、`eval_report.json`、`EVIDENCE.md`、`checksums.sha256`。
- 打包与解包全量拦截 `..`、绝对路径、反斜杠、盘符、NUL 字节、symlink/hardlink/特殊设备文件、可执行键名/扩展名，并校验体积/成员上限与全包 SHA-256 指纹，彻底杜绝 TarSlip 路径穿越。

### 4.6 `ThreeSetGate`、`agent-eval` 五件套与 `tools_manifest`（`C87` / `C89` / `C93`）
- **`ThreeSetGate`**（`tidaltolabs.agent_eval`）：同步校验诊断集 `diag`（提升或达标）、全量黄金回归集 `regression`（零退化，默认容差 `0.0`）与隐藏留出集 `holdout`（不低于基线并校验样本量下限防小样本噪声），输出结构化 `ThreeSetGateVerdict`（含 `overfit_suspected`）。
- **评测配套原语**：`runmark`（双指纹原子标记 `checkpoint_sha256` + `case_inputs_sha256` + `contract_version`）、`judge.py`（固化 `None != 0`、`graded=False` 不入均值分母不入缓存）、`BlindComparator`（`sha1(case_id|seed)` 确定性双射洗牌与反序双评 `flip_detected`）、`LeakageTripwire`（敏感标记词拦截与脱敏偏移摘要，支持 `ignore_fields` 精确放行）、`CanonicalTrajectoryRenderer`（硬断言 `obs_trunc >= 10_000`，默认 `50_000`）。
- **`tools_manifest`**（`tidaltolabs.agent_plugins.tools_manifest`）：零 `agent_runtime`、零 `agent_evolve` 依赖，通过鸭子协议从 `ToolRegistry` 或 `AgentRuntimeApp` 原子导出确定性精简 `tools_manifest.json`（工具名、描述、参数 Schema、`riskLevel` 摘要）。

### 4.7 `EpochGitWorkspace`、`ExperienceLibrary` 与 `RestTraceSource`（`C91` / `C93` / `C94`）
- **`EpochGitWorkspace`**（`tidaltolabs.agent_evolve`）：锚定 `app_version` + `app_base_commit`；检测到发版换代时先将旧工作 Git 归档至 `archives/<runtime_key>/<old_epoch>/`，再初始化 **0 历史 Initial Commit**（`git rev-list --count HEAD == 1`）；收敛通过后原子提交 Checkpoint Commit + `ckpt/<id>` Tag，可选附带经 `git apply --check` 校验的 `.patch`。
- **`ExperienceLibrary`**：独立持久化于 `persistent/<runtime_key>/library/<domain>/`，换代字节级零丢失；支持四态因果归因（`helped` / `hurt` / `no_observed_effect` / `confounded`）与 `NO_ENTRY`，以及 `record_human_review()` 将审批/驳回批注回流并重建轻量 `INDEX.md`。
- **`RestTraceSource`**：通过受 Bearer / HMAC 鉴权的只读分页 REST API 拉取脱敏 `TraceCase`，内置游标断点续拉、429 退避重试与入站 `LeakageTripwire` 清洗；绝不直连生产主库。
- **预算与隔离边界**：`EvolveBudgetGuard`（`agent-llm`）以 `threading.Lock` 锁存 `max_tokens` / `max_usd` / `max_calls` 三维硬上限，超限抛 `BudgetExceededError(retryable=False)`；`tidaltolabs-agent-evolve` 归属第 9 独立子仓（PEP 420，零 `sqlalchemy` / `fastapi` / `agent-runtime` 硬依赖），最小生产包顶层导入零加载 `agent_evolve` 与 `agent_eval`。

---

## 五、`v1.3.0-rc.2` 本地候选新增与演进接缝（真实宿主联审校准）

> [!NOTE]
> 以下接缝基于 `v1.3.0-rc.2` 本地候选（已通过 [R09 第二轮红队盲审](reviews/R09-v1-3-rc2-redteam-audit.md) `PASS · P0=0, P1=0`，尚未 push / 打 tag）补充，在完全保留 `v1.3.0-rc.1` 兼容性前提下，闭环双真实宿主接入诉求。

### 5.1 归档存储窄端口与对象存储无状态适配（`checkpoint_archive_storage`）
- 新增窄端口 `CheckpointArchiveStorage`（`tidaltolabs.agent_runtime.checkpoint_archive_storage`），内置双实现：
  - `LocalFsCheckpointArchiveStorage`：本地受控目录归档读写，强制校验父目录非符号链接（先查 `is_symlink()` 再终止）与路径边界；
  - `ObjectStorageCheckpointArchiveAdapter`：基于对象存储实现无状态归档读写，拦截越界 `prefix`/空 `bucket`/路径穿越，并在流式读取时执行 SHA-256 校验（失配返 HTTP **409**）。
- `CheckpointArchiver` 与 `/inspection` 预览防泄密扫描统一为大小写不敏感，覆盖 `EVIDENCE.md`、`manifest.json`、`eval_report.json`、无归档回落分支及 `surfaceDiff`；`create_fastapi_router` 支持透传 `leak_markers` 并自动注入 `verdict_markers`。

### 5.2 独立管理端与 Worker 内部端双路由解耦（`evolve_routers`）
- **`create_evolve_admin_router`**（零 `TurnLifecycleCoordinator` 依赖，默认 `prefix=""`，强制 `admin_auth_dependency`，`EvolveAdminHandlers`）：暴露 10 个管理端点：`GET /checkpoints`、`GET /checkpoints/{checkpoint_id}`、`GET /checkpoints/{checkpoint_id}/inspection`、`GET /checkpoints/{checkpoint_id}/download`、`POST /checkpoints/{checkpoint_id}/review`、`GET /routing`、`PUT /routing`、`GET /evolve/runs`、`POST /evolve/runs`、`POST /evolve/runs/{evolve_run_id}/cancel`。
- **`create_evolve_worker_router`**（默认 `prefix="/internal/evolve"`，强制独立 `worker_auth_dependency`，与 admin token 交叉返回 **403**，`EvolveWorkerHandlers`）：
  - `POST /internal/evolve/runs`（`ingest_run_event`）：接收 `WorkerRunEventBody`，保留 `overfit_suspected`、`eval_summary` 并通过 `AliasChoices("eventTimestamp","event_timestamp","timestamp")` 解析时间锚点；终态（含 `cancelled`）完全不可变并幂等返回既有记录，跨运行时/租户归属冲突返 **409**；
  - `POST /internal/evolve/checkpoints`（`register_checkpoint`）：支持 JSON `archiveBase64` 与 multipart 上传（预检限长 **413**、SHA 失配 **409**、无载荷 `archive_uri` 校验 **403**）；
  - `GET /internal/evolve/reviews`（`list_reviews`）：`page_size=200` 全量分页遍历 + UTC `datetime` `since` 过滤，避免新 `draft` 淹没旧审阅回执。
- **审阅与检视契约**：
  - `CheckpointStatus` 扩展为 7 态（新增 `approved`）；`POST /review` 默认 `approve -> approved`，`reject` 必填非空 `reason`，未过门禁（含顶层 `gatePassed`/`gate_passed` 及嵌套 `gate_verdict.passed`/`gateVerdict.passed`）直接 `approve` 返 **409** `CHECKPOINT_GATE_FAILED`（强制覆盖需 `forceOverride=True` + 非空 `reason`）；
  - `PUT /routing` 强制校验 `activeCheckpointId` 及全部 `canaryRules[*].checkpointId` 均属于 `approved`/`canary`/`active`（否则 **409** `CHECKPOINT_NOT_ROUTABLE`）；
  - `GET /checkpoints/{id}` 返回嵌套 `CheckpointDetailResponse { record, archiveAvailable, archiveSha256?, surfaceFileCount, patchCount }`；`GET /checkpoints/{id}/inspection` 返回 `CheckpointInspectionResponse`（`patches: { path, content, size?, truncated? }[]`、`surfaceFiles: { path, content, size }[]`、`surfaceDiff: { hasParent, added, removed, changed, unifiedDiff } | null`、`manifest`/`evalReport` 计入 `maxBytes` 预算）。

### 5.3 SQLAlchemy 参考表与自适应适配器（`agent-runtime-sqlalchemy`）
- `checkpoint_tables.py` 采用独立 `MetaData` 定义 3 张可选参考表：`agent_harness_checkpoint`、`agent_runtime_routing_policy`、`agent_evolve_run`（含 `overfit_suspected` 与 `eval_summary_json` 列）。
- 新增 `MappedSqlCheckpointStore` / `MappedSqlEvolveRunStore`（支持 `TableMappingSpec` 列映射、`runtime_key=None` 与 `app_version` 下推、`count_checkpoints`/`count_runs`；`set_routing` 使用 `begin_nested()` + `IntegrityError` 并发重读回退）及默认表薄封装 `SqlAlchemyCheckpointStore` / `SqlAlchemyEvolveRunStore`。

### 5.4 `ShadowWriteInterceptor` 仅收紧扩展、离线录播回放与参数边界
- `ShadowWriteInterceptor` 新增仅收紧参数 `deny_tools` 与 `deny_predicate`（硬锁 `order=0`、`failure_policy="fail_closed"`，异常/非法返回一律拦截，绝不放宽非 `ToolRiskLevel.READ` 工具）。
- 新增 `checkpoint/replay.py`：`ToolReplayEntry`、`ToolReplayFixture`（支持轨迹/JSON 加载、`ignore_keys` 摘要、同参 FIFO 与可选 `matcher`）与 `ToolRecordReplayInterceptor`（硬锁 `order=1`、`fail_closed`，支持 `fail_closed`/`shadow_stub`/`passthrough` 未命中策略）。
- `SurfaceSpec` 新增 `hook_param_bounds` 与 `check_hook_param_bounds`（拒 `bool`/`NaN`/`Inf`/逆序区间），`bundle.py` 新增纯函数 `resolve_prompt_slot`。

### 5.5 固定 Pin 校验、`AsyncTaskRecord` 溯源与全链路 `tenant_scope`
- 新增公开模块 `tidaltolabs.agent_runtime.checkpoint_pinning`，`CheckpointResolver` / `DefaultCheckpointResolver` 实现 `verify_pinned_checkpoint`；`CanaryRoutingRule` 扩展 `allow_attributes`（TS `allowAttributes`），`default_is_superadmin` 识别 `super_admin`。
- `agent-protocol`（Py + TS）为 `AsyncTaskRecord` 新增可选可空溯源三字段 `runtimeKey`、`checkpointId`、`checkpointSha`（缺省省略字节级零 diff），`merge_task_record` / `mergeTaskRecord` 同步实现 Pin-on-Ingress 防覆写与终态冻结。
- `agent-evolve` 新增 `validate_tenant_scope` 贯穿 `TraceCase`、`RestTraceSourceConfig`、`FileTraceCursorStore`（symlink 校验 + `mkstemp` 原子写）、`EpochGitWorkspace`、`EvolveConfig` 与 `EvolveWorker`（`global` 兼容既有路径，非 `global` 隔离于 `tenants/<scope>/`）；`validate_internal_base_url` 拦非规范 IPv4 字面量，`forbidden_keys` 归一化拦截 camelCase/kebab-case 敏感键；`RestStageReporter` 双写 `timestamp`/`event_timestamp` 并限流读取 16 MiB，`RestCheckpointPublisher` 兼容 `data` 信封解包。

### 5.6 独立前端管理客户端（`@tidaltolabs/agent-client` / `@tidaltolabs/agent-state`）
- 新增轻量 `CheckpointAdminClient`（11 个管理方法）与 `parseContentDispositionFilename`，支持 `unwrapResponse` 适配企业统一信封（由 `AgentClient` 复用时不重复解包）；`CheckpointDetailResponse`、`CheckpointInspectionResponse`、`TriggerEvolveRunRequest`（`reason?`/`options?`）与 `CancelEvolveRunResponse`（`message?`）与后端 1:1 对齐。
- `checkpoint-series` 新增 `tenantScope` 过滤、`triggerSource` 透传与 `detectOverfitSuspected` 纯函数（默认阈值 `0.15`，严格保留未评项 `null` 不转 `0`；`agent-web-demo` `DEFAULT_OVERFIT_GAP_THRESHOLD` 已同步对齐为 `0.15`）。

### 5.7 `v1.3.0` GA 前修瑕增量契约（`feat/v1.3-ga-polish`，本地分支未升版/未 push）

> [!NOTE]
> 以下接缝增量已在 4 个子仓本地分支 `feat/v1.3-ga-polish` 完成验证并提交（`agent-core @ 10bbcd7`、`agent-web-core @ a546956`、`agent-runtime @ 33009f1`、`agent-evolve @ ac44a1d`），全部新增方法与参数均默认可选、向后兼容 `v1.3.0-rc.2`。

- **分页头透出与响应信封单次解包（`agent-web-core` / `agent-runtime-fastapi`）**：
  - `agent-runtime-fastapi` `evolve_routers.py` 新增 `_attach_pagination_headers`，`list_checkpoints_endpoint` 与 `list_evolve_runs_endpoint` 在 `response_wrapper` 返回 `Response`/`JSONResponse` 时保留 `X-Total-Count` 与 `X-Has-More`。
  - `@tidaltolabs/agent-client` 新增并导出 `CheckpointPageResult<T>` 与 `EvolveRunListResult`（`CheckpointListResult` 继承自 `CheckpointPageResult<CheckpointRecord>`）；`CheckpointAdminClient` 与 `AgentClient` 新增 `listCheckpointsPage` / `listEvolveRunsPage`（大小写无关解析 `X-Total-Count`/`X-Has-More`，空体/204 返回 `items: []`，非数组抛 `INVALID_PAGE_RESPONSE`）；既有 `listCheckpoints()`/`listEvolveRuns()` 保持返回裸数组不变。`AgentClient` 向内部 `CheckpointAdminClient` 透传 `options.unwrapResponse`（统一单次解包，避免 `*Page` 漏解包且不重复解包）。
  - `EvolveRunRecord` 显式补充 `overfitSuspected?: boolean | null` 与 `evalSummary?: CheckpointEvalSummary | null`；`CheckpointConvergencePoint` 补充 `overfitSuspected?: boolean | null`，`normalizeCheckpointConvergencePoint` 按 `camelCase` 优先、`acceptSnakeCase` 兼容 `overfit_suspected`（仅保留布尔值，否则返回 `null`）。
- **检视 `surfaceDiff` 全声明式段覆盖与模块瘦身（`agent-runtime-fastapi`）**：
  - 抽离 `_evolve_inspection_helpers.py`（`evolve_admin_handlers.py` 降至 `675 LOC` 并 re-export 既有符号）；`_extract_bundle_surface_map` 保留原 4 段前缀不变，扩展覆盖 `guardrails`、`skills`、`lexicon_overlay`/`lexiconOverlay`、`hook_configs`/`hookConfigs`、`safety_budgets`/`safetyBudgets`、`policy_overrides`/`policyOverrides`（空集合与 `None` 跳过，非空列表按 `key` 序列化，继续受 `max_bytes` 截断与大小写不敏感 `leak_markers` 扫描约束）。
- **审阅显示名服务端提取与旧路由对齐（`agent-runtime` / `agent-runtime-fastapi`）**：
  - `create_evolve_admin_router` 与 `create_fastapi_router` 新增可选 `admin_display_name_extractor`；`EvolveAdminHandlers.review_checkpoint` 优先采用服务端提取的 `admin_display_name` 写入 `reviewed_by_name`，缺失时回退 `body.reviewed_by_name`。
  - 旧 `handlers.py::list_checkpoints` 通过 `inspect.signature` 探测并下推 `app_version`（无形参老 Store 兜底内存过滤）；`runner/_checkpoint_helper.py::_verify_pinned_ref` 优先复用 `resolver.verify_pinned_checkpoint(ref)`（零 `getattr`），缺失时回退 `store.get`。
- **细粒度鉴权、风险上限与影子谓词收紧（`agent-core` / `agent-runtime`）**：
  - `ShadowWriteInterceptor` `deny_predicate` 仅返回 `None` 放行；空串/纯空白一律 Fail-Closed 拦截并记录 `denied_by_policy:predicate`。
  - `infer_mode_risk_ceiling` 通过零 `getattr` 的 `try/except AttributeError` 识别自定义 `ToolRiskPolicy.risk_ceiling`（仅 `type(ceiling) is ToolRiskLevel` 返回，其余返 `None`）。
  - `agent-core` 的 `_NarrowedAccessPolicy`/`_apply_access_overlay`/`apply_checkpoint_overlay` 与 `agent-runtime` 的 `DefaultCheckpointResolver` 均新增可选 `role_extractor`（归一化非空 `frozenset`；默认分别沿用 `RoleBasedAccessPolicy._extract_roles` 与 `extract_user_roles`）；`default_is_superadmin` 补齐裸 `Mapping` 顶层与对象形态自身/`principal` 对称检查。
- **流式归档前置限长（`agent-runtime`）**：
  - `CheckpointArchiveStorage`、`LocalFsCheckpointArchiveStorage`、`ObjectStorageCheckpointArchiveAdapter` 的 `open_archive_stream` 统一新增可选 `max_bytes: int | None = None`（校验 `>= 0`，前置超限立即抛 `CheckpointArchiveError`）；`resolve_archive_bytes_and_verify` 透传 `max_bytes` 并以 `inspect.signature` 兼容无该形参的自定义实现。
- **UTC 游标与 Multipart 归档上传（`agent-evolve`）**：
  - `RestReviewFeedbackSyncer.sync` 在双方时间戳皆可解析时按 UTC aware `datetime` 比较游标（Python 3.10 兼容 `Z`/`z`/偏移量与无时区默认 UTC），否则回退原字符串比较；`next_cursor` 仍保留原始 `reviewed_at`。
  - `RestCheckpointPublisher.register_checkpoint` 新增可选 `upload_mode: Literal["base64", "multipart"] = "base64"`（非法值抛 `ValueError`）；`multipart` 模式下剔除 `payload.archiveBase64`，仅传 `payload` 时仍保持 `multipart/form-data`，并基于 `req.read()` 精确请求体字节计算 HMAC/Bearer 鉴权头、保留含 boundary 的 `Content-Type`。

---

## 六、`v1.3.1` 生产调优与 R10 复审加固接缝（`feat/v1.3.1`，待锁步发版）

> [!NOTE]
> 以下接缝已在 6 个改动子仓本地分支 `feat/v1.3.1` 落地并通过 [R10 三轮独立红队盲审](reviews/R10-v1-3-1-redteam-audit.md)（**`PASS · P0=0, P1=0, P2=0`**），全部新增能力均保持可选默认兼容且**零 DDL 变更**；待波次锁步发版后切换为正式发布基线。

### 6.1 评测诊断字段与裁决标记词清洗（`agent-eval`）
- **`EvalSetSummary`**（`tidaltolabs.agent_eval.three_set_gate`）：新增可选诊断字段 `failure_breakdown: Mapping[str, int] | None = None`、`sample_notes: tuple[Mapping[str, Any], ...] = ()` 及序列化方法 `to_dict()`（构造期严格校验分类计数为非负整数、`sample_notes[i]['passed']` 为布尔值或 `None`）。
- **`sanitize_verdict_markers`**（`tidaltolabs.agent_eval.leakage`）：清洗动态文本中的裁决敏感词（覆盖 snake/kebab/camel/Pascal/大小写/引号/JSON 键 18 种形态、防词内误杀如 `unrubricated`、合并重叠区间），若 `replacement` 自身命中敏感词则直接抛 `ValueError`。

### 6.2 演进终态摘要同构与代表候选选取（`agent-evolve`）
- **`EvolveResult.best_candidate_eval`**：无论 `KEEP_BASE` 或 `PROMOTE_CANDIDATE` 均保留当轮按 `(holdout, diag, regression)` 通过率选出的最佳候选 `ThreeSetEvaluation | None`（无已评估候选时为 `None`）。
- **`eval_summary` 统一结构**：`KEEP_BASE` 与 `PROMOTE_CANDIDATE` 均统一产出包含 `baseline`、`best_candidate`、`outcomes`、`token_breakdown` 的 `eval_summary`（`KEEP_BASE` 顶层三集得分维持基线）；`build_archive_payloads()` 与 `summarize_proposal_outcome()` 使用 `(*DEFAULT_VERDICT_MARKERS, *extra_verdict_markers)` 清洗 `rationale`、`gate_verdict.reasons`、`failure_breakdown`、`sample_notes`、`validation_errors`、`eval_report.json` 与 `EVIDENCE.md`，且 `failure_breakdown` 清洗后键碰撞采用累加合并防丢计数。

### 6.3 预算预检、幂等防双计与 4 Token 细项透传（`agent-llm` ↔ `agent-runtime-fastapi`）
- **`EvolveBudgetGuard`**（`tidaltolabs.agent_llm.evolve_budget`）：
  - 新增只读预检 `assert_within_budget() -> BudgetSnapshot`（到达上限或已熔断立即抛 `BudgetExceededError`，不突变累计计数、不锁存 `exceeded_dimension`）；
  - `record(..., charge_id: str | None = None)` 使用 `threading.Lock` 保护原子累加与幂等去重（空白 `charge_id` 不误去重，熔断态重放仍抛 `BudgetExceededError`）；
  - `BudgetSnapshot` 与累加逻辑贯通 4 项 Token 细项：`prompt_tokens`、`completion_tokens`、`cached_tokens`、`reasoning_tokens`。
- **`WorkerRunEventBody` 与零 DDL 单调合并**（`tidaltolabs.agent_runtime_fastapi`）：
  - `WorkerRunEventBody` 新增 4 项可选非负整数 Token 细项字段，`@field_validator(..., mode="before")` 显式拒绝 `bool`（返 HTTP **422**）；
  - 复用既有 `agent_evolve_run.eval_summary_json`（**零 DDL 变更**）；`_merge_token_breakdown` 以既有摘要为基底保留合并（局部更新不再抹除 `baseline` 或已有 `token_breakdown`），同时识别 `token_breakdown` 与 `tokenBreakdown` 双键并执行单调 `max` 合并后统一收口为 `token_breakdown`（移除 `tokenBreakdown` 别名，无有效细项时不强加空键）。

### 6.4 提案并发控制、共享诊断与 OpenAI 兼容客户端（`agent-evolve`）
- **`EvolveConfig.proposal_concurrency: int = 2`**：校验 `>= 1` 且拒 `bool`；设为 `1` 时严格按 `INV -> DOM` 串行执行并直接传播异常，`>= 2` 时经 `asyncio.Semaphore` 并发执行。
- **推理与编辑原语**（由 `tidaltolabs.agent_evolve` 导出）：
  - `SharedDiagnosisProposalGenerator`：跨 `INV`/`DOM` 共享单次诊断挂账（首轮诊断抛错不缓存异常、无死锁）；
  - `strip_think_blocks` / `extract_json_object` / `apply_surgical_prompt_edits`：线性抗 ReDoS 剥离 `<think>` 块、精确提取 JSON 对象（拒数组）与外科式局部提示词补丁应用；
  - `OpenAiCompatEvolveClient`：`timeout_sec` 强制 `math.isfinite` 且 `> 0`；请求强制 `follow_redirects=False` + `assert_same_origin(base_origin, resp.url)` 阻断跨域 302；流式断流/超时或 HTTP `504` 降档重试时，通过 `_StreamAttemptError` 捕获局部 `usage`（含无换行残帧刷新），按 `f"{charge_id}:attempt{attempt_idx}"` 独立入账；`BudgetExceededError` 立即中断重试并上抛。

### 6.5 样本池、确定性切分、回填保护与敏感键库（`agent-evolve`）
- **`TracePoolStore`**（`trace_pool.py`）：`mkstemp` + `os.replace` 原子写、逐级祖先目录 symlink 拦截（仅豁免 macOS 系统顶层 `/var`/`/tmp`/`/etc`）与高信号淘汰。
- **`split_three_sets`**：跨轮确定性且两两互斥的三集（`diag`/`regression`/`holdout`）切分，与输入顺序无关。
- **`collect_with_backfill`**：冷启动历史回填阶段传 `persist_cursor=False`，保护 `FileTraceCursorStore` 增量游标不被旧游标回退覆盖。
- **`ExperienceLibrary` 自愈防自锁**（`library.py`）：`rebuild_index()` 对 `INDEX.md` 全部插值字段统一 `_clean()` 并原子写；在 `sanitize_verdict_markers=True` 时逐行原子重写自愈 `entries.jsonl`、`human_reviews.jsonl` 与 `no_entry_log.jsonl`；`_load_checkpoint_domain_index()` 跳过 symlink 与非法目录名，仅信任通过校验的 `domain_dir.name`（`record_human_review()` 遇非法缓存域安全回落 `"general"`）。
- **敏感轨迹键常量**（`trace_source.py`）：导出 `DEFAULT_SENSITIVE_TRACE_KEYS`（已增补 `client_secret`、`private_key`、`x_api_key`、`set_cookie`、`id_token`、`auth_token`、`session_id`、`dsn`、`raw_token`）与 `SQL_BI_FORBIDDEN_TRACE_KEYS`（默认 `forbidden_keys=()` 零破坏）。

### 6.6 轨迹转离线回放夹具构建器（`agent-core` ↔ `agent-evolve`）
- **`TraceToReplayFixtureBuilder`**：规范定义与导出于 `tidaltolabs.agent_core.checkpoint`（`replay_builder.py`），并由 `tidaltolabs.agent_evolve` 顶层再导出（保持 `agent-evolve` 无额外硬依赖）。
- 区分 `allowed_tools=None`（不限制）与 `allowed_tools=[]`（录 0 条）；递归脱敏覆盖 JSON 字符串内嵌对象/数组（`{`/`[` 开头）并规范回写；防护 1200 层深嵌套与循环引用（`max_depth=32` + 活动栈 `seen`，返回 `"[DEPTH_LIMITED]"` / `"[CIRCULAR]"` 且放行共享 DAG）；`_truncate_output` 保证截断后长度严格 `<= max_output_chars`。

### 6.7 前端强类型与零 DDL `reasoningTokens` 回落（`agent-web-core`）
- **`@tidaltolabs/agent-client`**（`checkpoint-types.ts`）：新增导出 `EvalSampleNote`、`EvalSetSummaryView`、`EvolveOutcomeSummary`、`EvolveTokenBreakdown`；在 `CheckpointEvalSummary` 显式补齐 `tool_error_rate`、`avg_steps`、`tokensUsed`/`tokens_used`、`costUsd`/`cost_usd`、`gateVerdict`/`gate_verdict` 及可选 `baseline`/`bestCandidate`/`best_candidate`/`outcomes`/`tokenBreakdown`。
- **`@tidaltolabs/agent-state`**（`checkpoint-series.ts`）：`normalizeCheckpointConvergencePoint` 支持零 DDL `reasoningTokens` 回落读取——顶层 `reasoningTokens`/`reasoning_tokens` 优先（`0` 与非法值不穿透回落）；仅在顶层缺失或为 `null`/`undefined` 时，按 `acceptSnakeCase` 兼容回落读取 `evalSummary.token_breakdown.reasoning_tokens`（含 `eval_summary`/`tokenBreakdown`/`reasoningTokens` 变体），继续执行非负整数严格校验。

---

## 七、`v1.3.2` 生产反馈修复与 R11 复审加固接缝（✅ 已随 `v1.3.2` GA 正式发布）

> [!NOTE]
> 以下改动已在 4 个改动子仓合入 `main` 并经 [R11 四轮独立红队盲审](reviews/R11-v1-3-2-redteam-audit.md) 取得 **`PASS · P0=0, P1=0, P2=1`**（仅 1 项存量非阻塞 CPython `linecol()` 备注），已随全 9 仓 / 13 包 **`v1.3.2` GA** 锁步正式发布；全部新增字段/参数均为可选默认兼容且**零新依赖、零 DDL 变更**。

### 7.1 抗 `<think>` 截断与线性抗 DoS JSON 提取（`agent-evolve`）
- **`strip_think_blocks(text, *, drop_unclosed=True)`**（`proposal_helpers.py`）：采用无回溯 `_THINK_START_RE` + 线性 `_find_think_tag`（跳过属性引号内 `>` 与 `</think>`，支持 `<think/>` 零宽透传、排除 `<think-box>` 误匹配）；`drop_unclosed=False` 时仅剥离成对闭合 `<think>...</think>`。
- **`extract_json_object(text)`**：原始整体 JSON 快路径 + 感知 `<think>` 嵌套/未闭合、CommonMark 非 JSON 围栏跳过（含反引号长度配对与 info string 反引号拦截）及 JSON 字符串转义的统一线性扫描器；以单遍 `_build_brace_match_map` 与 `poison_positions` + `bisect_right` 消除未闭合 `{` 与嵌套非法对象 `raw_decode` 的 `O(n²)` 退化；全部 `json.loads`/`raw_decode` 调用捕获 `RecursionError` 并转为受控 `ValueError`。

### 7.2 推理流式元数据与 `service_tier`（`agent-evolve`）
- **`OpenAiCompatConfig.service_tier: str | None = None`**（`llm_helpers.py`）：非空时校验并 `.strip()` 注入请求体，缺省不发送。
- **`OpenAiCompatResponse`**：新增 `reasoning_content: str = ""`、`finish_reason: str | None = None` 及只读属性 `is_length_truncated -> bool`（`finish_reason == "length"`）；`_handle_sse_line` 使用 `_extract_delta_text` 同步聚合 `str`/`list` 片段且不被尾部空 `choices`/`finish_reason=null` 覆写；`_stream_once` 补齐 `Content-Type: application/json` 非流式容错路径（同样严守 `max_response_bytes` 分块字节上限）。

### 7.3 离线录播遥测全链路透传与白名单防泄漏（`agent-core` ↔ `agent-evolve` ↔ `agent-web-core`）
- **`ToolRecordReplayInterceptor.stats_dict()`**（`agent_core.checkpoint.replay`）：返回只读副本字典 `{ "hits", "misses", "missed_tools" }`（严守 `agent-core` 顶层 `__all__ == 80`）。
- **`ProbeResult.replay_stats`**（`agent_evolve.target`）：新增可选字段并在 `__post_init__` 执行递归不可变冻结（嵌套 `Mapping` → `MappingProxyType`、`list`/`tuple` → `tuple`，深度上限 16 与循环引用拦截）。
- **门控回填与白名单清洗**（`engine.py` / `_summary_helpers.py`）：仅当 `replay_passed` 为真（目标 `run_probe` 接受 `replay_interceptor` 形参）且宿主未自填 `probe.replay_stats` 时回填 `stats_dict()` + `fixture_entries`；`sanitize_replay_stats` 执行严格键白名单（拒绝 `bool` 当数值、`hit_rate ∈ [0.0, 1.0]` 防 `OverflowError`、`on_miss ∈ {"fail_closed", "shadow_stub", "passthrough"}`、`fixture_sha256` 严格 64 位 hex 转小写、工具列表边过滤边限 50 条、占位符截断不劈断、Markdown 清洗 `\r`/`\n`/反引号，一切未知敏感键直接丢弃）；缺省无 `replay_stats` 时不写入该键保持 `v1.3.1` 零 diff；有则写入 `eval_summary`/`eval_report.json` 并在 `EVIDENCE.md` 追加 `## 离线录播回放统计` 小节。
- **`@tidaltolabs/agent-client`**（`checkpoint-types.ts` / `index.ts`）：根导出 `EvolveReplayStats`（双命名风格全可选），在 `EvolveOutcomeSummary` 与 `CheckpointEvalSummary` 补齐 `replayStats`/`replay_stats`，并在 `CheckpointEvalSummary` 补齐 `candidate` 字段对齐 `eval_report.json`。

### 7.4 哨兵防切碎截断与网络隐私键预设（`agent-core` / `agent-evolve`）
- **`TraceToReplayFixtureBuilder._truncate_output`**（`agent_core.checkpoint.replay_builder`）：新增 `_rollback_cut_for_markers`，在截断位置落入 `self._redaction_placeholder`、`[DEPTH_LIMITED]` 或 `[CIRCULAR]` 内部时回退至最早哨兵起始位置，确保永不切碎哨兵且严格满足 `len(out) <= max_output_chars`。
- **`NETWORK_PRIVACY_TRACE_KEYS`**（`agent_evolve.trace_source` / `__init__.py`）：新增导出 `("ip", "client_ip", "remote_addr", "x_forwarded_for", "user_agent")`，不修改既有 `DEFAULT_SENSITIVE_TRACE_KEYS` 与 `SQL_BI_FORBIDDEN_TRACE_KEYS`。

---

## 八、`v1.4.0` Harness² 框架化内收、存储无关窄端口与方案 1 A 刀接缝（✅ 已随 `v1.4.0` GA 正式发布）

> [!NOTE]
> 以下接缝已在 6 个改动子仓合入 `main` 并经 [R12 四轮独立红队盲审](reviews/R12-v1-4-0-redteam-audit.md)（全票 **`PASS · P0=0, P1=0`**）后随全 9 仓 / 13 包 **`v1.4.0` GA** 锁步正式发布，全部新增能力均保持零新三方依赖、`1.x` 兼容且不强制指定任何存储形态。

### 8.1 只读回放桩与夹具克隆隔离（`agent-core`）
- **`tidaltolabs.agent_core.checkpoint.readonly_stub`**（**不改顶层 `__all__ == 80`**）：导出 `ReadonlyStubInvocationError(RuntimeError)`（保存 `tool_name`）与 `build_readonly_stub_registry(tool_names, *, descriptions=None) -> ToolRegistry`（固定 `ToolRiskLevel.READ`，handler 零 I/O 且触达即抛错）。
- **`ToolReplayFixture.clone()`**：共享深度冻结的 `_raw_args`（`freeze_json_value`）与不可变条目，分配全新空 `_consumed: set[int]`，杜绝 `INV`/`DOM` 双维 FIFO 串扰与外部输入突变。

### 8.2 对象存储协议上移、归档流化、领域服务下沉与 `EvolveStateStore`（`agent-runtime` 3 包）
- **A 刀 #4（协议单一源）**：`ObjectStorageBackend`、`StreamingObjectStorageBackend` 及 5 个公共键/体积校验函数上移至 `tidaltolabs.agent_runtime.artifacts.protocol` 并由主包导出；`agent-runtime-sqlalchemy/adapters/artifact.py` 同源重导出；`ObjectStorageCheckpointArchiveAdapter` 消除 `_try_method` 反射探测。
- **A 刀 #1（纯内存/流式归档）**：`CheckpointArchiver` 新增 `pack_bytes`、`verify_bytes`、`verify_stream`（基于 `_StrictGzipStream` 校验单成员 gzip CRC32/ISIZE/EOF、无尾随垃圾与 tar EOF 后非零走私，拦截深度 `> 64` 嵌套与 UTF-8 `> 1024B` 或控制字符路径）；`ArchivePackResult.archive_path` 改型 `Path | None`。
- **A 刀 #3（领域控制下沉主包 + 消除旧 `handlers.py` 分叉）**：主包新增零 Web/ORM 依赖、零 `getattr` 的 `CheckpointInspector`（单遍解压、`read_archive_text_entries` 补全路径/链接/体积校验）、`CheckpointAdminService` 与 `EvolveWorkerService`（归档键纳入 `tenant_scope`：`{rk}/{ts}/{cid}.tar.gz`）；FastAPI `evolve_admin_handlers.py`、`evolve_worker_handlers.py` 与旧 `handlers.py` 全量薄委托，消除 `/tmp` 临时文件与审批/路由安全分叉。
- **`EvolveStateStore` 窄端口与可选 REST/SQL 第 4 表**：主包导出 `EvolveStateStore`、`EvolveStateObject`、`VALID_STATE_NAMESPACES`（5 个）、严格 CAS 解析（`parse_strict_if_match` / `parse_if_none_match` / `parse_strict_expected_etag`）、`InMemoryEvolveStateStore`、`ObjectStorageEvolveStateAdapter`（始终重算 `computed_etag`）；FastAPI `create_evolve_worker_router` 新增可选 `evolve_state_store`（默认 `None` 不挂载 fail-closed），挂载时提供 `GET/PUT/DELETE /internal/evolve/state/{namespace}`（强 HMAC、命名空间/标识符校验 422、体积上限默认 4MiB/硬顶 16MiB 返 413、字节级+JSON Unicode 转义防泄密 422、严格 `If-Match`/`If-None-Match` 412、原子 `require_exists` 与 `put_state_with_status`）；SQLAlchemy 新增独立可选第 4 表 `build_evolve_state_table`（`agent_evolve_state`）与 `SqlAlchemyEvolveStateStore` / `MappedSqlEvolveStateStore`。

### 8.3 `RunMarkStore` 存储无关化（`agent-eval`）
- **`runmark.py` + `_runmark_io.py`**：导出 `@runtime_checkable class RunMarkStore(Protocol)`、`FileRunMarkStore`（逐段校验全部祖先软链、POSIX `O_DIRECTORY | O_NOFOLLOW` `dir_fd` 锚定原子写、兼容 macOS `ENOTDIR -> ELOOP`、目录读取返 `None`）、`InMemoryRunMarkStore`（深拷贝隔离零磁盘 IO）、`try_resume_from_store` / `persist_runmark_to_store`；`GoldenEvalRunner`、`RemoteEvalConfig`、`RemoteSseEvalRunner`、`AsyncMultiTurnEvalRunner` 均新增可选 `runmark_store`（优先于 `runmark_path`）。

### 8.4 存储无关两层窄端口、7 大高内聚内收与 CLI（`agent-evolve`）
- **第一层领域窄端口（`_maybe_await` 兼容同步/异步）**：`TraceCursorStore`、`TracePoolPort`、`TraceSourcePort`、`ExperienceLibraryPort`（含 `render_index_markdown()`）、`ReviewSyncStatePort`、`CheckpointPublisher`、`ReviewFeedbackSyncer`、`ArchiveStorePort`、`EvidenceReader`（`EvidenceSnapshot` / `DirectoryEvidenceReader`）、`EpochStatePort`、`EpochWorkspacePort`（`InMemoryEpochWorkspace` / `EpochGitWorkspace`）。`EvolveEngine` 瘦身至 `729 LOC` 且不再直读本地 `INDEX.md` 或穿透 `workspace.*_dir`。
- **第二层通用 KV+CAS 与平权适配器（`state_store.py`）**：`EvolveStateStore`、`InMemoryEvolveStateStore`、`FileEvolveStateStore`、`RestEvolveStateStore`（`follow_redirects=False` + 同源校验 + `DELETE` 对齐）、`ObjectStorageEvolveStateStore`（鸭子工厂）、5 个零落盘内存桥接适配器（遇 412 并集去重重试 `<= 3` 次，`epoch_meta` 冲突直抛；`StateStoreExperienceLibrary` 默认清洗评判标记词防自锁）及 `copy_evolve_state`。
- **高内聚底座与装配模块**：`env_config.py`（禁键零值回显 + 拒绝 `nan/inf`）、`llm_router.py`（面向 `EvolveLlmClient` Protocol、`OpenAiCompatEvolveClient` + `AgentLlmRouterEvolveAdapter`、400 单次剥离/429 退避/504 降档并保留 `partial_usage`、`probe` 0 成本、轮次/指纹 `charge_id` 防漏计与防双计）、`probe_runner.py`（`OfflineReplayProbeRunner` / `BaseOfflineEvolveTarget`）、`evaluator.py`（3 条内置硬规则短路、中性包装、`on_judge_error="ungraded"` 严守 `None != 0`）、`surgical_proposer.py`（`replace_blocks` 同步触发校验 + 边界正则）、`app.py`（`HostEvolveAdapter`、`EvolveWorkerApp` 默认 `multipart`、`run_evolve_worker_cli` 退出码 `0/1/2/3/4`）。
- **防泄密与解析加固**：`_scan_helpers.py` 严格 `O(n)` `str.find("\\u")` 扫描（拦截 BOM + 多层 JSON `\u` 转义、8 轮未收敛 fail-closed）；`_json_scan_helpers.py` + `_json_fence_index.py` 单遍 `O(n)` 状态机与线段树索引；`_archive_gzip.py` 校验单成员 gzip 与 64KB 零输出块上限；全 `src/` 单文件 `< 800 LOC`，无 `uv.lock`，零反向依赖。

### 8.5 前端 5 大纯函数解析器与跨环境传输加固（`agent-web-core` / `agent-web-demo`）
- **`@tidaltolabs/agent-state`**：`evolve-diagnostics.ts` 导出 `parseEvolveTokenBreakdown`、`parseEvolveReplayStats`、`parseEvalReportDiagnostics`、`parseEvolveRunDiagnostics`、`flattenThreeSetDiagnostics`（严守 `C102`：`null` 保真、严格十进制/非负安全整数、防原型污染、`trim()` 撞键累加、IEEE 754 `1e-9` 容差、显式 `null` 不穿透、`bestCandidate -> best_candidate -> candidate` 跳过空对象）；`checkpoint-series.ts` 下沉 `detectOverfitWarnings`、`formatShortSha`、`toNullableNonNegativeFinite`、`isOverfitGapReached`。
- **`@tidaltolabs/agent-client`**：`EvolveAdminTransport` 支持框架无关 `EvolveAdminRawResponse`（兼原生 `Response`、纯 JS RFC 3629 UTF-8 兜底解码、`304`/空体 `200`）；`resolveFetch().bind(globalThis)`；`mergeHeadersCaseInsensitive` 防原型污染 + 跨 realm `Headers`；`appendQuery` `#fragment` 还原与无 `URLSearchParams` 回退；`SessionStorageSeqStore` 构造期 `try/catch` + 配额失败 tombstone 防复活。
- **`agent-web-demo`**：`src/types/checkpoint.ts` 从 `741` 行精简至 `253` 行，直接接入 `CheckpointAdminClient`（示范非 WHATWG `mockCheckpointTransport`）与 5 个新解析器；`htmlSanitizer.ts` 补齐原始 `attr.name`/`tagName` ASCII 白名单、`attributionsrc` 与 `<style>` 外带 URL 清洗。

---

## 九、`v1.4.1` 缺陷收口与跨包接缝校准（✅ 已正式发布 GA）

### 9.1 跨包同名异常解耦说明：`EvolveStateConflictError`
- 由于 `agent-evolve` 严守零 `agent-runtime` 硬依赖原则，`EvolveStateConflictError` 在以下两个包中**各自独立定义**（鸭子兼容，`status_code == 412`、`code == "STATE_ETAG_CONFLICT"`）：
  - `tidaltolabs.agent_runtime.evolve_state_ports.EvolveStateConflictError`
  - `tidaltolabs.agent_evolve.state_store.EvolveStateConflictError`
- 在同时安装两包的集成测试或宿主代码中，**禁止跨包混用 `except`**（例如用 `agent_runtime` 的类去捕获 `agent_evolve` 抛出的实例）；应显式按所属包导入，或同时捕获两类。

### 9.2 `v1.4.1` 新增 / 校准接缝
- **严格 `None != 0` 门禁链路**（`agent-eval` ↔ `agent-evolve` ↔ `agent-runtime` ↔ `agent-web-core`）：
  - `EvalSetSummary.pass_rate: float | None`（仅 `sample_size == 0` 或 `passed_count is None` 允许 `None`）；`GateStatus` 增 `"reject_ungraded"`，`ThreeSetGateVerdict.deltas` 允许 `None` 且 `to_markdown()` 渲染 `"N/A"`；
  - `OfflineThreeSetEvaluator.evaluate_set` 在空集或 `graded_count == 0` 时严格产出 `pass_rate=None`；`pick_best_candidate_eval` 与 `_select_representative_verdict` 对 `None` 安全排序不抛 `TypeError`；`EvolveWorkerService.ingest_run_event` 与 `EvolveRunRecord` 严守 `None` 不伪造 `0.0`。
- **Worker 完成耗时语义**（`agent-runtime`）：`WORKER_COMPLETION_EVOLVE_STAGES = TERMINAL_EVOLVE_STAGES | {"awaiting_review"}`；进入 `awaiting_review` 即落 `finished_at`，后续人工审阅跃迁至 `promoted`/`rejected`/`cancelled` 时保留原值不被覆盖；`TERMINAL_EVOLVE_STAGES` 维持不变。
- **OpenAI 兼容 URL 归一化与槽位采样参数**（`agent-evolve`）：`normalize_openai_compat_url(base_url, endpoint_path)` 在 `httpx.URL` 规范化前阻断原始 `..` 与 `//`，自动对 `.../v1` + `/v1/...` 去重，并向外部注入带子路径 `httpx.AsyncClient` 传入归一化绝对 URL；`StrongLlmSlotConfig` / `ProbeLlmSlotConfig` 支持槽位/角色级 `max_tokens` 与 `temperature`/`top_p`（`EvolveLlmRouter.complete` 增可选 `top_p` 且不覆盖 `extra_body["top_p"]`）；`load_evolve_env_config` 与 `app._build_default_llm_router` 解析并透传全部 `*_MAX_TOKENS` 及 `EVOLVE_PROBE_TEMPERATURE`/`EVOLVE_PROBE_TOP_P`（仅向 `ProbeLlmSlotConfig` 透传温度/`top_p`，环境变量未对 `StrongLlmSlotConfig` 设对应覆盖）。
- **状态解码错误防护与游标批写**（`agent-evolve`）：新增 `EvolveStateDecodeError(EvolveStateError)`（`STATE_PAYLOAD_DECODE_ERROR` / HTTP `502`）；`RestEvolveStateStore.get_state()` 拒收 `text/html`/`application/problem+json` 及缺预期键的错误信封；`StateStoreTracePoolStore._decode_jsonl()` 对坏 JSON、非对象或疑似错误信封抛出明确 `EvolveStateDecodeError`；`RestTraceSourceConfig.cursor_commit_every_pages`（默认 `1`）支持批量提交游标并在 `finally` 落盘最后成功页。
- **前端契约收紧与确定性诊断综述纯数据**（`@tidaltolabs/agent-state`）：`parseEvolveReplayStats` 校验 `hitRate ∈ [0, 1]` 且全空/全非法返回 `null`；`flattenThreeSetDiagnostics(diag, { includeZeroCounts })` 默认过滤零计数；`formatShortSha(sha, length = 8, fallback = "unknown")`；新增 `buildEvolveNarrativeFacts(diag, options?)`（零 UI 文案硬编码）。

---

## 十、`v1.5.0` G1–G4 与 B 刀 P0/P1 跨包接缝契约（✅ 已正式发布 GA）

### 10.1 Epoch Guard 发版世代熔断守卫（`agent-runtime` 3 包 ↔ `agent-web-core`）
- **核心纯函数**：`tidaltolabs.agent_runtime.is_checkpoint_epoch_compatible(record, *, current_app_base_commit=None, current_app_version=None) -> bool | None`（未配返 `None`；单配比对对应字段且空串 Fail-Closed 判 `False`；双配须同时匹配）。
- **运行时入口**：`DefaultCheckpointResolver` 支持 `current_app_base_commit` / `current_app_version` / `epoch_mismatch_policy`（`"fallback" | "allow" | "error"`）/ `allow_cross_epoch_explicit=False`；`PinnedCheckpointRef` 新增 `fallback_reason` 与 `stale_epoch_checkpoint_id`（`to_metadata_dict()` 维持原 3 键 `dict[str, str]` 零 diff）；命中过期 `canary` 直接熔断 `builtin_fallback` 不退回未校验 `active`；`verify_pinned_checkpoint(..., check_epoch=False)` 默认不误杀滚动发版在途 HITL。
- **管理面与前端**：`CheckpointRecord` / `CheckpointDetailResponse` / `RuntimeRoutingPolicy` 新增非持久化可选 `epochCompatible` / `staleEpoch`；`PUT /routing`（`UpdateRoutingBody` 增 `forceOverride`/`reason`）跨世代默认返 HTTP `409` `CHECKPOINT_STALE_EPOCH`，`forceOverride=True` 缺 `reason` 返 `422`。
- **`CheckpointResolver` 公开接口**：补齐 `is_superadmin(ctx) -> bool` 与 `lease(runtime_key, checkpoint_id, *, tenant_scope="global")` 消除跨模块私有探测。

### 10.2 `eval_report.json` / `eval_summary` 顶层 6 指标对齐与前端字段级合并（`agent-evolve` ↔ `@tidaltolabs/agent-state`）
- **产出端**：新增 `compute_always_on_prompt_chars(bundle, surface_spec=None)`；`build_unified_eval_summary` 与 `build_archive_payloads` 统一写入顶层 `diag_score` / `regression_score` / `holdout_score` / `tool_error_rate` / `avg_steps` / `prompt_chars`（未评严格 `None`）。
- **消费端**：`EvolveDiagnosticsParseOptions` 新增 `fallbackSummary` 与 `surfaceFiles`（保留 `parseEvalReportDiagnostics(raw, options?)` 签名零破坏），并导出便捷函数 `mergeEvalReportDiagnostics(evalReport, fallbackSummary?, options?)`；`EvolveNarrativeFacts` 新增 `durationMs: number | null`。

### 10.3 `AgentTransportPort`、`ThinkingEncoderRegistry`、`BudgetLedgerStore` 与 `JobDispatcherPort`
- **`@tidaltolabs/agent-client`**：新增 `AgentTransportPort`、`FetchAgentTransport`、`createCustomTransport`、`withUnauthorizedSingleFlight`；`AgentClient` 与 `CheckpointAdminClient` 可共享同一 `AgentTransportPort`；`SeqCheckpointStore` 支持异步 `T | Promise<T>`；`@tidaltolabs/agent-state` 控制器改用 `TurnClientPort` / `ConversationSessionClientPort` / `TaskBoardClientPort` 并透传 `frameBatcherOptions`。
- **`agent-llm`**：新增 `ThinkingEncoder` / `ThinkingEncoderRegistry`（预注册 12 策略）、`BudgetLedgerStore` / `InMemoryBudgetLedgerStore`（`EvolveBudgetGuard(..., ledger_store=...)`）、`parse_config_dict(..., preset_registry=...)`、适配器 `ping` 钩子、`pool.py` `AsyncHttpClientLike`。
- **`agent-runtime`**：新增 `JobDispatcherPort`（`InProcessAsyncJobDispatcher`、`WebhookJobDispatcher` 同源防 SSRF/DNS 固定/禁重定向、`CallableJobDispatcher`），`create_evolve_admin_router(..., job_dispatcher=...)` 自动对接触发/取消端点（`job_dispatcher` 模式下 `POST /evolve/runs` 返回 `JobDispatchRef.to_payload()`，即 `{ evolveRunId, jobId, status, backend, message, metadata }`，前端以 `TriggerEvolveRunResponse` 兼容）；顶层补导出 `WORKER_COMPLETION_EVOLVE_STAGES`；`CompositeAuditStore` 与 C7 纯规则（`runner/_pairing_rules.py`）上移主包，SA 包保持重导出；`ObjectStorageSqlArtifactStore` 因紧耦合 SQL 事务保持在 SA 包内。
- **`agent-eval`**：新增 `HasThreeSetSummaries` 与 `ThreeSetGate.evaluate_three_sets(baseline, candidate)`。

---

## 十一、`v1.5.1` 流取消加固与 B 刀 P2 窄端口契约（✅ 已正式发布 GA）

### 11.1 `@tidaltolabs/agent-client` 流取消幂等安全与 `getHeaders` DX
- **传输响应取消安全**（`FetchAgentTransport` / `createCustomTransport`，内部 `wrapFetchResponse` 实现）：新增 `safeCancelReadableBody`，对 `body.cancel` 做 `typeof === "function"` 守卫并捕获同步/异步异常，配合一次性 `cancelled` 标志确保幂等单次取消（杜绝缺失 `body.cancel` 抛出 `TypeError` 掩盖 `SseStreamInterruptedError`）；当响应同时提供 `body` 与独立 `raw.cancel()` 时，运行中仅取消 `reader`（预取消分支调用 `resp.cancel()`）。
- **`SseStreamRunner.consumeSseResponse` / `readSseStream`**：区分原生 `resp.body`（由 `readSseStream` 内部 `sourceCancelled` 一次性守卫唯一负责 `reader.cancel()`）与纯 `AsyncIterable`（单次调用 `asyncIter.return()` / `resp.cancel()`），根治双次 cancel 并隔离同步抛错、保证 `reader.releaseLock()`。
- **`getHeaders` 类型**：`UnauthorizedMiddlewareOptions` / `AgentClientOptions`（及内部 `AgentHttpTransportOptions`）放宽为 `Record<string, string | undefined> | Promise<Record<string, string | undefined>>`，内部合并逻辑自动跳过 `undefined` 值键（**注意：跳过 `undefined` 不会删除既有同名头**）并保留原型污染防护。

### 11.2 `safe-sql` 方言注册表与单趟 AST 守卫钩子
- **`dialects.py`（零顶层 `sqlglot` 依赖）**：不可变 `DialectSpec` / `DialectLexFlags` 与线程安全 `DialectRegistry`（内置 17 个方言，导出只读 `DEFAULT_DIALECT_REGISTRY` 与可写 `build_default_dialect_registry()`），收敛 `lexer.py` / `template.py` / `_ast_utils.py` / `ast_guard.py` 4 处分散方言表；`explain_prefix` 采用严格 ASCII 白名单正则（仅允许 `EXPLAIN` / `EXPLAIN ANALYZE` / `EXPLAIN VERBOSE` / `EXPLAIN QUERY PLAN` / `EXPLAIN FORMAT=<IDENT>` 等安全形态，禁 `#`、分号、注释与非 ASCII 空白/控制符）。
- **稳定错误码扩展**：`StaticCheckErrorCode` / `STATIC_CHECK_ERROR_CODES` 新增 `CUSTOM_GUARD_VIOLATION`、`FORBIDDEN_SCHEMA`、`UNSUPPORTED_DIALECT`（共 25 个）。
- **单趟 AST 扩展**：新增 `SqlAstGuardContext` 与 `SqlAstGuardHook(Protocol)`；`check_query_static` 与 `SafeSqlProfile` 支持透传 `dialect_registry`、`extra_forbidden_function_prefixes`、`forbidden_schemas`、`custom_guards`、`strict_dialect`（钩子异常 Fail-Closed，非标准错误码归并至 `CUSTOM_GUARD_VIOLATION` 并保留 `details["guard_code"]`）。

### 11.3 `agent-plugins` 与 `agent-eval` 四组 `@runtime_checkable` 窄端口
- **`pdf`**：`PdfRendererPort`、`SimplePdfRenderRequest`（模块文件 `pdf/ports.py` 本体零 `morphdoc`/`httpx` 依赖；经包根 `pdf/__init__.py` 导入时仍会随 `client.py` 加载 `httpx`）与 `InMemoryPdfRenderer`；`PdfExportExecutor` / `PdfCapability` / `DeepReportExecutor` / `ReportExecutionConfig.pdf_client` 面向端口编程。
- **`safety`**：`LexicalSafetyMatcher`（对齐 `scan_spans`）、`SemanticSafetyRecheckerPort`（含可选 `context` 与 `router=None`）、`InMemoryLexicalMatcher` 与 `StubSemanticSafetyRechecker`；默认复核器 `ctx=None` 保持既有 `stage="lexical"` 直拦，自定义外部复核器支持无 `ctx` 复核且不吞 `CancelledError`。
- **`excel`**：`ExportArtifactMeta`、`TabularExportWriter`（`write_row`/`write_rows`/`finalize`/`abort`）与 `InMemoryTabularExportWriter`（零 `agent-runtime` 顶层导入）；`StreamingDualSheetWorkbookWriter` 支持 `BinaryIO`、`write_row` 与 `finalize`（兼容 `close`）；`ExcelExportExecutor` 开放可选 `writer_factory`。
- **`agent-eval`**：`SingleTurnEvalOutcome`、`SingleTurnEvalTransport`、`RemoteSseSingleTurnTransport`、`InMemorySingleTurnEvalTransport`、`ReplyJudgeProtocol`（对齐 `evaluate_with_timeout(..., eval_model=None)`）与 `StubReplyJudge`；`RemoteSseEvalRunner` 与 `GoldenEvalRunner` 面向窄端口并保持 `1.x` 参数与零 `agent-runtime` 硬依赖兼容。
