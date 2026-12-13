# 跨包接缝契约总表（Seam Contracts）

本文档作为 `TidaltoLabs/agent-kit` 的唯一跨包接缝契约（Seam Contracts）事实参考，集中锁定全部 8 个子仓库之间以及与协同生态 `TidaltoLabs/markdown-kit` 之间的数据流转、接口边界、故障隔离与版本升级不变量。

---

## 一、跨包全景数据流图

```mermaid
flowchart LR
    subgraph L0["L0 基础设施与契约层"]
        Proto["agent-protocol<br/>(Py 1.0.0b1 + TS 1.0.0-beta.1)"]
        Llm["agent-llm<br/>(Py 1.0.0b1)"]
        SafeSql["safe-sql<br/>(Py 0.1.0)"]
    end

    subgraph L1["L1 核心内核与运行时层"]
        Core["agent-core<br/>(ReconcileLoopKernel 1.0.0b1)"]
        Runtime["agent-runtime<br/>(AgentSessionService 1.0.0b1)"]
        WebCore["agent-web-core<br/>(@tidaltolabs/agent-client + state)"]
    end

    subgraph L2["L2 插件与生态"]
        Plugins["agent-plugins<br/>(8 extras 1.0.0b1)"]
        MdKit["markdown-kit<br/>(echarts / mermaid / morphdoc / stream)"]
    end

    Proto -- "SSE 18帧 / TurnPhase / Snapshot / Audit" --> Core & Runtime & WebCore
    Llm -- "coerce_llm_message 鸭子兼容（无协议依赖）" -.-> Proto
    Llm -- "LlmRouter / JudgmentSpec / CapabilityRegistry" --> Core & Plugins
    Core -- "done.telemetry + 步级回调透传" --> Runtime
    Core -- "Capability / Hook / TransitionListener" --> Plugins
    Runtime -- "REST / SSE 13端点 + turnSnapshot" --> WebCore
    MdKit -- "PyPI 校验 & morphdoc PDF" --> Plugins
    SafeSql -. "零强依赖固定查询与 AST 沙箱" .-> Plugins
```

---

## 二、七大核心跨包接缝契约

### 接缝 1：`agent-protocol` ↔ `agent-core` / `agent-runtime` / `agent-web-core`（事件帧与水平触发状态机轨迹）
- **载体规范**：`SseEventFrame`（18 类 `ALLOWED_EVENTS`，单调正整数 `seq`）与 `TurnSnapshot`（`TurnPhase` 11 态 + `TransitionRecord` 列表）。
- **流向闭环**：
  1. `agent-core` 的 `ReconcileLoopKernel` 使用 `build_sse_frame` 生成强类型帧；由 `ToolSpec.is_hidden_in_ui`（含 `hidden_in_ui`/`is_meta`）及 `StepPresentation.hidden` 填入 `StepStartPayload.hidden` / `is_meta`；`SubagentFrameProjector` 将子代理循环映射为 `SubagentStepPayload`；回合收尾时在 `done.telemetry` 中稳定输出 `phase` 与 `transitions`。
  2. `agent-runtime` 的 `AgentSessionService` 通过 `TurnFrameAccumulator` 聚合帧流，消费 `content_reset` 时自动清空已暂存的 `assistant_chunks`，并在 `_flush_assistant()` 中从 `done.telemetry` 提取 `phase: TurnPhase` 与 `transitions: list[TransitionRecord]` 合并写入持久化 `TurnSnapshot`（存放在助手消息 `metadata["turnSnapshot"]`）。
  3. `agent-web-core` 的 `@tidaltolabs/agent-state` 在 `reduceTurnFrame` 中同步归约 `TurnViewState.phase`（`run_started` 置为 `"ingress"`，`done` 同步 `telemetry.phase`/`telemetry.transitions`）与 `TurnViewState.transitions`；历史刷新时通过 `hydrateTurnState(snapshot)` 无损恢复轨迹与步骤，并提供 `getVisibleSteps(state)` 统一隐藏 `hidden`/`isMeta` 内部探测步骤。
- **变更锁定**：任何新增事件类型、字段名或错误码，必须同步更新 `agent-protocol`（Python + TS）、总仓 `fixtures/protocol-v1/sse-events.json`，并通过 `pnpm run contract`。

---

### 接缝 2：`agent-llm` ↔ `agent-protocol` / `agent-core` / `agent-plugins`（模型路由与单步判断隔离）
- **零上游协议耦合**：`agent-llm` **严禁**导入 `agent-protocol`；外部传入的消息通过 `coerce_llm_message()` 以鸭子类型兼容 `LlmMessage`、字典与 `CanonicalMessage`。
- **上下文窗口自动发现**：`agent-core` 的 `ContextBudgetReconciler` 调用 `router.resolve_capability(slot, is_slot=True)` 从 `ModelCapabilityRegistry` 实时解析真实 `context_window`，再减去静态 `tools_tokens` 偏移后执行 4 档预算裁剪，彻底杜绝静态写死 128K 导致小窗模型 400 溢出。
- **单步判断型语义原语复用（`JudgmentSpec` + `run_judgment`）**：
  - `agent-core`：`ContextGovernance.maybe_compact_history`（摘要压缩）、`SchemaValidateAndRepairHook`（窄范围入参修复）、`ReplyLanguageExitGateHook` 与 `UnfinishedTenseExitGateHook`（出口改写）均通过 `run_judgment` 执行（`build_judgment_messages` 恒产 2 条消息，避免历史对话诱发接话）；
  - `agent-plugins[safety]`：`SemanticSafetyRechecker` 强制使用 `JudgmentSpec(..., failure_policy="fail_closed")`（禁止配置 `fallback`），异常/超时/无输出一律维持拦截。
- **流式异常不变量**：`LlmRouter.stream()` 在未吐出首个分片前按 `RetryPolicy` 重试或切降级模型；一旦向调用方吐出首个 chunk 绝不静默重连重拼，直接上抛。

---

### 接缝 3：`agent-core` ↔ `agent-runtime`（无状态内核驱动与有状态持久化边界）
- **控制反转边界**：`agent-core` 零依赖 Web 框架与数据库驱动，仅提供 `AgentRuntimeApp.run_turn(...)` 异步生成器接口；`agent-runtime` 不侵入内核步间逻辑，仅通过参数透传与帧消费协作：
  - `AgentSessionService.start_turn()` 接收并向下透传 `is_cancelled`（自动与 `RunStreamBroker.is_cancelled` 联合判定）、`before_step`（步间插话注入）与 `on_step_persisted`（步级持久化落盘回调，确保 HITL/工具执行前已落库 `assistant(tool_calls)`）。
- **REST/SSE 与审计边界**：`agent-runtime` 通过 `fastapi.create_fastapi_router` 暴露 13 个标准化 REST/SSE 端点对齐 `@tidaltolabs/agent-client`；通过 `AuditStore`（及 SQLAlchemy 独立 7 表迁移）沉淀脱敏后的 `TurnAuditRecord` 与 `ToolAuditRecord`。

---

### 接缝 4：`agent-core` ↔ `agent-plugins`（水平触发挂载点与内核纯洁性）
- **插件挂载契约**：
  - `Capability.install(app)`：批量注册 `ToolSpec`、`Hook` 与 `AsyncExecutionHandler`（如 `ReportCapability`、`PdfCapability`、`ExcelExportCapability`、`SchedulerCapability`、`SafetyCapability`）；
  - `PreTurnGuardHook`：`TwoStageSafetyGuardHook`（`order=5`，默认 `fail_closed`）；
  - `TurnRouterHook`：`SlashCommandRouterHook`（未命中命令返回 `RouteContinue`）、`ReportFastRouteHook`；
  - `TransitionListener`：`DecisionTraceCollector` 通过 `app.add_transition_listener(collector)` 自动采样 `phase_transition` 并在内部进行相邻相同事件折叠与 `branch(run_id, at, took)` 打点，无缝衔接 `eval` 覆盖率门禁。
- **防泄漏守卫**：宿主工程可用 `agent-plugins[eval]` 提供的 `KernelBoundaryGuard` 执行 CI AST 扫描，保证内核/编排目录绝不出现硬编码业务工具名字面量。

---

### 接缝 5：`agent-runtime` ↔ `agent-web-core`（断点续流与会话协议对齐）
- **13 端点严格对齐**：`@tidaltolabs/agent-client` 的全套方法（`startTurn`、`streamTurnDirect`/`streamDirect`、会话 CRUD、`/active-run`、`streamRun(?afterSeq=)`、`cancelRun`、`listTasks`/`cancelTask`、`getArtifactUrl`、`getCapabilities`、`listTurnAudits`/`listToolAudits`）与 `tidaltolabs.agent_runtime.fastapi` 路由逐字段对称。
- **断网与重启自愈**：`AgentClient` 本地 `seqStore` 记录已处理最新 `seq`，重连自动带 `?afterSeq=` 从 `RedisStreamBroker` / `InMemoryRunBroker` 无缝续传不重不漏。

---

### 接缝 6：`safe-sql` ↔ 业务宿主与插件工具（固定查询安全边界）
- `safe-sql`（`v0.1.0`）处于 L0 独立零强依赖位置，不依赖 `agent-protocol`/`agent-llm`/`agent-core`。
- 业务宿主的数据查询工具或独立 MCP 服务在执行固定查询前，统一通过 `validate_params_schema` → `validate_template` → `render_template` 产出确定性字面量 SQL；启用 `[ast]` 时通过 `check_query_static` 执行 `sqlglot` AST 校验、屏蔽敏感列并自动改写三段反引号全限定 `EXPLAIN` 语句。

---

### 接缝 7：`TidaltoLabs/agent-kit` ↔ `TidaltoLabs/markdown-kit`（能力正交边界）
- **零重复造轮子原则**：图表围栏、结构图校验、流式 Markdown 渲染与分页 PDF 排版完全由 `TidaltoLabs/markdown-kit` 公开包承接：
  - `agent-plugins[report]` 消费 PyPI `tidaltolabs-markdown-echarts` 与 `tidaltolabs-markdown-mermaid`；
  - `agent-plugins[pdf]` 底层委托 PyPI `tidaltolabs-morphdoc` 并对接 `TidaltoLabs/morphdoc-server` HTTP 服务契约（替代早期的 `paging-pdf` 直连假设）；
  - `agent-web-demo` 消费 npm `@tidaltolabs/markdown-stream`、`@tidaltolabs/markdown-mermaid` 与 `@tidaltolabs/table-export`。

---

## 三、跨版本演进与兼容性窗口

- **当前 `v1.0.0-beta.1`（PyPI `1.0.0b1` / npm `beta` tag）**：6 个 `agent-*` 核心仓已同步切换至该契约基线，npm `latest` 安全保留 `0.5.x` 稳定线，`safe-sql` 维持 `0.1.0`，`agent-web-demo` 当前锚定 `0.4.0` 参考基线（REST/SSE 路由向前兼容）。
- **转正 `v1.0.0` 条件**：下游业务系统完成 `beta.1` 联调验证并移除遗留兼容垫片后，统一按拓扑顺序推送正式 `v1.0.0` Tag，将 npm `latest` 切正并收敛 `agent-web-demo` 锁文件。
