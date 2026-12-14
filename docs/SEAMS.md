# 跨包接缝契约总表（Seam Contracts）

本文档作为 `TidaltoLabs/agent-kit` 的唯一跨包接缝契约（Seam Contracts）事实参考，集中锁定全部 8 个子仓库之间以及与协同生态 `TidaltoLabs/markdown-kit` 之间的数据流转、接口边界、故障隔离与版本升级不变量。

---

## 一、跨包全景数据流图

```mermaid
flowchart LR
    subgraph L0["L0 基础设施与契约层"]
        Proto["agent-protocol<br/>(Py 1.0.0b6 + TS 1.0.0-beta.6)"]
        Llm["agent-llm<br/>(Py 1.0.0b6)"]
        SafeSql["safe-sql<br/>(Py 1.0.0b7)"]
    end

    subgraph L1["L1 核心内核与运行时层"]
        Core["agent-core<br/>(ReconcileLoopKernel 1.0.0b7)"]
        Runtime["agent-runtime<br/>(AgentSessionService 1.0.0b7)"]
        WebCore["agent-web-core<br/>(@tidaltolabs/agent-client + state 1.0.0-beta.7)"]
    end

    subgraph L2["L2 插件与生态"]
        Plugins["agent-plugins<br/>(8 extras 1.0.0b7)"]
        MdKit["markdown-kit<br/>(morphdoc 0.1.1 / echarts / mermaid / stream)"]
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
  2. `agent-runtime` 的 `AgentSessionService` 通过 `TurnFrameAccumulator` 聚合实时 `phase_changed`（已移除 `raw_broker.py` 与 `snake_case` 兜底，SQLAlchemy DDL 压平为单一 1.0 基线 `AGENT_SCHEMA_LATEST_VERSION = 1`），并在 `_flush_assistant()` 中落盘 12 态 `TurnSnapshot`；`LocalFsArtifactStore.save_file` 提供 `asyncio.shield` 线程收敛、失败孤儿回滚清理与源临时文件原子移除，同步将 `phase`、`transition_count` 与 `camelCase` 审计字段写入 `TurnAuditRecord`。
  3. `agent-protocol` 在 `1.0.0-beta.6` 彻底移除 `spaceCode`/`spaceName`/`tables`、`promote_hitl_fields`、8 个旧 `GuardSource` 别名、`TaskStatus="pending"` 与 TS `snake_case` wire shim；双端补齐 `SnapshotStepRecord` 4 字段、`HitlResolution`、`ProtocolErrorCode` 与对称 `StrictInt`/`StrictBool` / JS 整数与布尔强校验；落库模型保留 `PersistedProtocolModel(extra="ignore")`。
  4. `agent-web-core` 的 `@tidaltolabs/agent-state` 严格仅由第 19 类 `phase_changed`（与 `done`/`error` 终态转换）推进 `TurnViewState.phase` 与 `transitions`（直接复用并重导出 `@tidaltolabs/agent-protocol` `HitlResolution`/`HitlAction` 及 `TaskBoardControllerOptions`）；`hitl-form` 模块统一提供 `createInitialHitlFormValues`、`getHitlRevisionMeta`（兼容 `roundNum` 与 `agent-plugins` 下发的 `round`）、`validateHitlFormValues`、`stripProtectedHitlKeys` 与 `buildSafeHitlResolution`；`groupSubagentAuditSteps` 支持多并发子代理归组；`TaskBoardController.bindConversation()` 隔离跨会话实时任务帧；F5 刷新时强制 `afterSeq=0` 回放，`getVisibleSteps(state)` 自动过滤 `hidden`/`isMeta`。
- **变更锁定**：任何新增事件类型、字段名或错误码，必须同步更新 `agent-protocol`（Python + TS）、总仓 `fixtures/protocol-v1/sse-events.json`，并通过 `pnpm run contract`（当前 50/50 用例及双端常量/往返全通）。

---

### 接缝 2：`agent-llm` ↔ `agent-protocol` / `agent-core` / `agent-plugins`（模型路由与单步判断隔离）
- **零上游协议耦合**：`agent-llm` **严禁**导入 `agent-protocol`；外部传入的消息通过 `coerce_llm_message()` 以鸭子类型兼容 `LlmMessage`、字典与 `CanonicalMessage`。
- **上下文窗口公开查询**：`agent-llm` 在 `ModelSpec` 移除 `128_000`/`16_384` 默认魔数并对 `LlmRouter` 暴露 `resolve_context_window(slot)` 与 `list_slots()`；`agent-core` 的 `ContextBudgetReconciler` 通过公开 `router.resolve_context_window(slot)` 获取窗口（禁止穿透读取私有 `_slot_overrides`），减去 `tools_tokens` 偏移后执行 4 档预算裁剪。
- **单步判断型语义原语复用（`JudgmentSpec` + `run_judgment`）**：
  - `agent-core`：`ContextGovernance.maybe_compact_history`（摘要压缩）、`SchemaValidateAndRepairHook`（窄范围入参修复）、`ReplyLanguageExitGateHook` 与 `UnfinishedTenseExitGateHook`（出口改写）均通过 `run_judgment` 执行（`build_judgment_messages` 恒产 2 条消息，避免历史对话诱发接话）；
  - `agent-plugins[safety]`：`SemanticSafetyRechecker` 强制使用 `JudgmentSpec(..., failure_policy="fail_closed")`（禁止配置 `fallback`），异常/超时/无输出一律维持拦截。
- **流式异常不变量**：`LlmRouter.stream()` 在未吐出首个分片前按 `RetryPolicy` 重试或切降级模型；一旦向调用方吐出首个 chunk 绝不静默重连重拼，直接上抛。

---

### 接缝 3：`agent-core` ↔ `agent-runtime`（无状态内核驱动与有状态持久化边界）
- **控制反转边界**：`agent-core` 零依赖 Web 框架与数据库驱动，仅提供 `AgentRuntimeApp.run_turn(...)` 异步生成器接口；`agent-runtime` 通过强类型 `AgentContext`（`is_cancelled_fn` 注入 `await ctx.is_cancelled()`、`DispatchPayloadStore`/`RedisDispatchPayloadStore`、`ToolRegistry.add_audit_listener(..., key=...)`）、`before_step` 与 `on_step_persisted` 与内核协作。
- **REST/SSE 与审计边界**：`agent-runtime` 通过 `fastapi.create_fastapi_router` 暴露标准化 REST/SSE 端点（`HitlResolutionBody` 兼容 `selectedOptionIds` 与可空 `approved`/`action`），并通过 `AuditStore`（及 SQLAlchemy 压平后单一 `v1` 8 表模型）沉淀脱敏后的 `TurnAuditRecord` 与 `ToolAuditRecord`。`agent-core.HitlResolution` dataclass 在 Python 内核层保持轻量化（默认 `approved=True`），HTTP 入站由 `agent-runtime` Pydantic 校验层承接向 `agent-protocol.HitlResolution` 语义投影。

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
- **前后端接口对齐**：`@tidaltolabs/agent-client` 的全套方法（`startTurn`、`streamTurnDirect`/`streamDirect`、会话 CRUD、`/active-run`、`streamRun(?afterSeq=)`、`cancelRun`、`listTasks`/`cancelTask`、`getArtifactUrl`/`downloadArtifact`、`getCapabilities`、`listTurnAudits`/`listToolAudits`）与 `tidaltolabs.agent_runtime.fastapi` 的 16 个 REST/SSE 路由逐字段对称；`fastapi.py` `_raise_http_for_domain_error` 输出 `detail={"code", "message"}` + `X-Error-Code` 响应头并由 `AgentClient` 原生透传结构化业务错误码，`downloadArtifact()` 支持自定义 Bearer 头与 401 刷新重试。
- **断网与重启自愈**：`AgentClient` 本地 `seqStore` 记录已处理最新 `seq`，重连自动带 `?afterSeq=` 从 `RedisStreamBroker` / `InMemoryRunBroker` 无缝续传不重不漏。

---

### 接缝 6：`safe-sql` ↔ 业务宿主与插件工具（固定查询与隐式投影安全边界）
- `safe-sql`（`1.0.0b7`，与全仓统一发布线上）处于 L0 独立零强依赖位置，不依赖 `agent-protocol`/`agent-llm`/`agent-core`；`check_query_static(..., default_catalog: str | None = None)` 不硬编码 `"lakehouse"`。
- 业务宿主的数据查询工具或独立 MCP 服务在执行固定查询前，统一通过 `validate_params_schema` → `validate_template` → `render_template`（词法态扫描 + 严格转义）产出确定性字面量 SQL；启用 `[ast]` 时通过 `check_query_static` 执行 `sqlglot` AST 递归沙箱校验（拦截子查询/CTE/UNION/`INTO OUTFILE` 中的非白名单表与敏感列，并改写三段反引号全限定 `EXPLAIN`）；并通过 `extract_select_physical_columns` / `inject_hidden_select_columns` 与 `excel/chunker.py` 提供方言级只读投影安全注入（防 `JOIN`/`ORDER BY` 聚合越权与重复注入）。

---

### 接缝 7：`TidaltoLabs/agent-kit` ↔ `TidaltoLabs/markdown-kit`（能力正交与预览导出边界）
- **零重复造轮子原则**：图表围栏、结构图校验、流式 Markdown 渲染与分页 PDF 排版完全由 `TidaltoLabs/markdown-kit` 公开包承接：
  - `agent-plugins[report]` 消费 PyPI `tidaltolabs-markdown-echarts` 与 `tidaltolabs-markdown-mermaid`，配合 `report/postprocess.py` 严格 CommonMark 围栏清洗、全零 `dataset.source` 剔除与 0-LLM 大纲修订；
  - `agent-plugins[pdf]` 底层委托 PyPI `tidaltolabs-morphdoc`（`>=0.1.0`，推荐 `0.1.1` 内置 `strip_loopback_assets=True` 剥离 `/renderer/assets/` 环回资源），并按 `D15` 优先级 `locked_theme > request.theme > default_theme > "formal-report"` 对接 `morphdoc-server`；
  - `agent-web-demo` 消费 npm `@tidaltolabs/markdown-stream`、`@tidaltolabs/markdown-mermaid` 与 `@tidaltolabs/table-export`，并示范纯 Vue 3 `ReportReaderDrawer.vue` 对接 `/tasks/:id/report/{preview,paged-preview,pdf}` 与 `/tasks/:id/artifact/download` 端点。

---

## 三、跨版本演进与兼容性窗口

- **当前线上发布基线 `v1.0.0-beta.7`（`M16`–`M19`，关联 `morphdoc-py v0.1.1`）**：在保留 `b6` 线上契约稳定性的前提下，完成流式零双倍内存落盘、`safe-sql` 投影原语、`RedisHitlDraftStore`（`D16 fail_open=False`）、`excel/chunker.py` + `spool_to_disk=True`（`D17`）、`D18` 防污染策略、`report/postprocess.py`、`D15` 主题优先级、多轮异步评测引擎与 Demo 在线阅读器升级，已完成跨层依赖升齐（`agent-core/agent-runtime>=1.0.0b7`、`morphdoc>=0.1.1`、`@tidaltolabs/agent-*{^1.0.0-beta.7}`）与 PyPI / npm OIDC 拓扑发布，并通过 9 包公网隔离共存与 PEP 740 Provenance（HTTP 200）验收；npm `latest` 保留 `0.5.x`，`agent-protocol`/`agent-llm` 维持 `1.0.0b6`/`1.0.0-beta.6`（详细迁移对比见 [COMPATIBILITY.md](COMPATIBILITY.md)）。
- **转正 `v1.0.0` 条件**：完成 `v1.0.0-beta.7` 及后续 RC 拓扑发版与下游业务联调验证稳定后，统一按拓扑顺序推送正式 `v1.0.0` Tag 并切换 npm `latest`。
