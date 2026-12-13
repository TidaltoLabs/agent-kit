# 01 · 跨语言通信与事件协议规范（`agent-protocol`）

> 对应子仓：`TidaltoLabs/agent-protocol`（层级 `L0`）
> 发布包：PyPI `tidaltolabs-agent-protocol`（`tidaltolabs.agent_protocol`） + npm `@tidaltolabs/agent-protocol`
> 黄金契约夹具：`fixtures/protocol-v1/sse-events.json`

## 一、定位与同源约束

`agent-protocol` 定义 Python 服务端与前端（或第三方客户端）之间的**唯一共享数据契约**，确保两端的字段命名、事件语义、错误码、状态机轨迹与解析行为 100% 同源：

- **Python 侧**：Pydantic v2 `ProtocolModel`（配置 `alias_generator=to_camel, populate_by_name=True, extra="forbid"`，实时 SSE 入站帧与消息块严格禁未知字段；内部 snake_case、对外 JSON 统一 camelCase），并对 `TurnSnapshot`/`TurnAuditRecord`/`ToolAuditRecord`/`AsyncTaskRecord`/`HitlRequestPayload` 等落库模型提供 `PersistedProtocolModel(..., extra="ignore")` 以保障灰度回滚前向兼容；同时提供零二次 JSON 编码的 `build_sse_frame` 与 `SseEventFrame.to_sse()`。
- **TypeScript 侧**：零运行时第三方依赖的纯 TypeScript 类型定义与严格 SSE v1 帧解析/校验器（`parseSseFrame` / `formatSseFrame`）。
- **契约门禁**：所有增删字段、事件类型或非帧状态机/快照/审计契约变更，必须同步更新本规格、Python 端、TS 端与 `fixtures/protocol-v1/sse-events.json`，并通过 `pnpm run contract`。

---

## 二、Canonical 消息块模型（跨供应商 / 跨会话统一载体）

为了支撑 `agent-llm` 的跨模型上下文无损切换（Cross-Provider Context Handoff）与持久化回放，消息体不再是单一字符串，而是结构化 `ContentBlock` 联合体：

```python
MessageRole = Literal["system", "user", "assistant", "tool"]

# ContentBlock 联合体
TextBlock:        { "type": "text", "text": str }
ThinkingBlock:    { "type": "thinking", "thinking": str, "signature": str | None }
ToolCallBlock:    { "type": "tool_call", "call_id": str, "name": str, "arguments": dict[str, Any] }
ToolResultBlock:  { "type": "tool_result", "call_id": str, "name": str, "content": str, "is_error": bool }
ImageBlock:       { "type": "image", "url": str | None, "base64": str | None, "mime_type": str }
ArtifactRefBlock: { "type": "artifact_ref", "task_uid": str, "task_type": str, "title": str, "status": str }
```

### CanonicalMessage

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | `str \| None` | 持久化消息 ID（可选） |
| `role` | `MessageRole` | `"system" \| "user" \| "assistant" \| "tool"` |
| `blocks` | `list[ContentBlock]` | 按发射顺序排列的有序内容块 |
| `created_at` | `datetime \| None` | ISO 8601 UTC 时间戳 |
| `metadata` | `dict[str, Any]` | 扩展元数据（如 `turn_directives`、`hitl_selection`、`is_synthetic`、`turnSnapshot`） |

---

## 三、SSE v1 流式事件帧规范

每条事件严格遵循标准 SSE 格式，且 `id:` 与 `data.seq` 保持单调递增（从 `1` 开始），用于断点续流（`GET /runs/{runId}/stream?afterSeq={seq}`）：

```text
id: <seq>
event: <event_type>
data: <json_payload>

```

### 3.1 事件类型白名单（共 19 种）

| `event` | 关键 `data` 字段（camelCase） | 语义与前端归约规则 |
| --- | --- | --- |
| `run_started` | `seq`, `runId`, `conversationUid`, `mode`, `resumedFromSeq?` | 标记本轮执行启动或从某序号恢复（`TurnViewState.phase` 置为 `"ingress"`） |
| `thinking_delta` | `seq`, `delta`, `stepId?`, `elapsedMs?`, `done?` | 深度思考增量流（可折叠思考面板与耗时展示） |
| `content_delta` | `seq`, `delta` | 最终回答正文增量流（支持 `[[chart:<id>]]` 与 `[[artifact:<type>:<id>]]`） |
| `content_reset` | `seq`, `reason?` | 独白回滚或出口改写时清空已累积流式正文缓冲区 |
| `context_compacted` | `seq`, `beforeTokens`, `afterTokens`, `keptMessages?` | 长对话高水位微压缩或摘要压缩结果通知 |
| `step_start` | `seq`, `stepId`, `toolName`, `title`, `stage?`, `stepIndex?`, `phase?`, `category?`, `toolCallId?`, `argsSummary?`, `parentStepId?`, `subagentId?`, `subagentTitle?`, `hidden?`, `isMeta?` | 主内核或子代理发起工具调用/前置阶段（`hidden`/`isMeta` 供 `getVisibleSteps()` 隐藏内部探测步） |
| `step_retry` | `seq`, `stepId`, `attempt`, `maxAttempts`, `reasonCode`, `reasonText?`, `fixHint?` | 工具/SQL 护栏自愈重试过程通知 |
| `step_end` | `seq`, `stepId`, `status` (`ok`/`error`/`cached`/`blocked`/`warn`), `latencyMs`, `summary?`, `errorCode?`, `ok?`, `toolCallId?`, `resultSummary?`, `masked?`, `parentStepId?`, `subagentId?`, `subagentTitle?` | 对应 `stepId` 完成；`TurnViewState` 据此更新步骤状态、脱敏标记与耗时 |
| `subagent_step` | `seq`, `parentStepId`, `subagentId`, `subagentTitle`, `stepId`, `status` (`running`/`ok`/`error`/`cached`/`blocked`), `title`, `summary?`, `toolName?`, `latencyMs?`, `ok?`, `errorCode?`, `argsSummary?` | 同构子代理嵌套步骤透传事件，挂接在 `parentStepId` 卡片下 |
| `chart` | `seq`, `chartId`, `chartType`, `title`, `option`, `diagramCode?` | 可视化图表/流程图载荷；正文通过 `[[chart:<chartId>]]` 引用 |
| `custom_artifact` | `seq`, `artifactId`, `artifactType`, `title`, `mode` (`replace`/`merge`/`append`), `data`, `schemaVersion?`, `metadata?` | 开放自定义交付物（Canvas/Diff/自定义卡片），支持实时增量归约 |
| `evidence_table` | `seq`, `tableId`, `title`, `columns`, `rows`, `totalRows`, `truncated?`, `exportTicket?`, `scopeCode?`, `scopeName?`, `maskedColumns?` | 结构化明细证据表格；解析时自动兼容将旧别名 `spaceCode`/`spaceName` 归一为 `scopeCode`/`scopeName` |
| `evidence_meta` | `seq`, `citations`, `sqlTrace?`, `metadata?` | 引用溯源列表与 SQL 执行轨迹元数据 |
| `hitl_request` | `seq`, `requestId`, `kind` (`clarification`/`disambiguation`/`approval`/`form`), `prompt`, `entityType?`, `options`, `multiSelect?`, `fields?`, `initialValues?`, `submitLabel?`, `metadata?` | 人机协同暂停卡（自动将遗留 `metadata.candidates`/`entityType` 升格为顶层标准字段） |
| `async_task_created` | `seq`, `taskUid`, `taskType`, `title`, `status`, `summaryPayload?` | 后台异步长任务创建，单轮同类型自动去重 |
| `async_task_updated` | `seq`, `taskUid`, `status`, `stage?`, `progressPct?`, `artifact?`, `errorMessage?` | 异步任务阶段进度更新或终态通知 |
| `phase_changed` | `seq`, `fromPhase`, `toPhase`, `step`, `reason?`, `isSubagent?`, `subagentId?`, `timestampMs?`, `metadata?` | 第 19 类事件：真 LT 状态机实时阶段跃迁事件（供前端与评测追踪实时感知 12 态迁移） |
| `done` | `seq`, `finishReason` (`stop`/`max_steps`/`cancelled`/`hitl_paused`/`refused`/`disambiguation_required`/`circuit_breaker`), `reasonDetail?`, `usage`, `telemetry?`, `totalMs?`, `totalSteps?`, `auditId?` | 回合结束终态帧；`telemetry` 同步保留状态机终态 `phase` 与 `transitions` 列表供历史兜底 |
| `error` | `seq`, `errorCode`, `message`, `retryable` | 回合异常终态帧（结构化错误码 + 可重试标记） |

### 3.2 非法帧拦截规则（黄金测试锁定）

双端 `parse_sse_frame` / `parseSseFrame` 对以下异常必须抛出同源错误码（`ProtocolValidationError`）：
- `UNKNOWN_EVENT_TYPE`：事件名不在上述 19 种白名单内；
- `MISSING_SEQ`：`data` 中缺失正整数 `seq`；
- `INVALID_JSON_PAYLOAD`：`data` 为空、语法损坏、非 JSON 对象，或 19 类事件必填字段/枚举校验不通过。

---

## 四、通用状态、快照、审计与占位符契约

### 4.1 水平触发状态机契约（`TurnPhase` & `TransitionRecord`）

```python
TurnPhase = Literal[
    "ingress",
    "route",
    "reconcile",
    "call_llm",
    "act_tools",
    "exit_gate",
    "synthesis",
    "parked_hitl",
    "finalize",
    "done",
    "failed",
    "cancelled",
]

# 状态跃迁显式白名单（ALLOWED_TRANSITIONS）与运行时校验：
# is_allowed_transition / isAllowedTransition、validate_transition / validateTransition、is_turn_phase / isTurnPhase

class TransitionRecord(ProtocolModel):
    from_phase: TurnPhase
    to_phase: TurnPhase
    step: int = 0
    reason: str = ""
    timestamp_ms: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

### 4.2 流式与历史回放同构快照（`TurnSnapshot` & `TurnFrameAccumulator`）

- **`TurnSnapshot`**（`status`: `"idle" | "streaming" | "awaiting_hitl" | "completed" | "cancelled" | "refused" | "error"`）：聚合单轮完整状态，包含 `thinking_text`、`content`、`clean_content`、`steps: list[SnapshotStepRecord]`（含 `hidden`/`is_meta`/`retries`/`subagent_steps`）、`charts`、`custom_artifacts: list[CustomArtifactRecord]`、`evidence_tables`、`citations`、`sql_trace`、`pending_hitl`、`tasks`、`usage`、`telemetry`、`phase: TurnPhase | None` 与 `transitions: list[TransitionRecord]`。
- **`TurnFrameAccumulator`**：Python 端有状态帧聚合器，输入任意 `SseEventFrame` 流即可无损构建 `TurnSnapshot`，供 `agent-runtime` 落盘与 `@tidaltolabs/agent-state` 的 `hydrateTurnState()` 执行双向同构还原。

### 4.3 `TurnUsage`、`AsyncTaskRecord` 与双审计模型

- **`TurnUsage`**：`promptTokens`、`completionTokens`、`totalTokens`、`cachedTokens`、`cacheHitPct?`。
- **`AsyncTaskRecord` & `ArtifactRef`**：`TaskStatus`（`"queued" | "running" | "succeeded" | "failed" | "cancelled" | "interrupted"`），提供 `normalize_task_status` / `normalizeTaskStatus`（将遗留 `pending` 归一为 `queued`）与 `merge_task_record` / `mergeTaskRecord`（终态防回退与有序增量合并）。
- **双审计契约**：
  - `TurnAuditRecord`（`TurnAuditStatus`: `"succeeded" | "failed" | "cancelled" | "hitl_paused" | "refused"`）：记录单轮总耗时、TTFT、Token、模型槽位、System 1 护栏耗时与裁决、熔断域及状态机终态 `phase`/`transitionCount` 等；
  - `ToolAuditRecord`（`ToolAuditStatus`: `"ok" | "warn" | "error" | "cached" | "blocked"`）：记录工具包名、风险等级、`masked` 脱敏标记、重试次数及脱敏入参/结果摘要。

### 4.4 `DecisionTelemetry`（System 0 / System 1 / 状态机遥测契约）

记录单轮控制平面与决策层行为，供线上观测、`agent-runtime` 快照与 `agent-plugins[eval]` 探针统一采集：
- `system1_ready: bool`、`guard_source: Literal["rule", "decision_model", "llm_fallback", "fail_open"]`
- `guard_latency_ms: int`、`fast_lane_route: str | None`
- `subagent_routing_mode: str | None`、`routed_packs: list[str]`
- `compacted_layers: list[str]`、`breaker_tripped_scopes: list[str]`
- 水平触发状态机扩展字段：`phase: TurnPhase` 与 `transitions: list[TransitionRecord]`。

### 4.5 内联占位符契约（`ChartPlaceholder` & `ArtifactPlaceholder`）

- 图表占位符：`[[chart:<chartId>]]`（正则 `\[\[chart:([A-Za-z0-9_-]+)\]\]`），由 `extract_chart_placeholders` / `strip_dangling_chart_placeholders`（TS 对称 camelCase）核对并清理悬空占位符。
- 自定义交付物占位符：`[[artifact:<artifactType>:<artifactId>]]`（`ArtifactPlaceholder`），由 `extract_artifact_placeholders` / `strip_dangling_artifact_placeholders`（TS：`extractArtifactPlaceholders` / `stripDanglingArtifactPlaceholders`）解析与清理。