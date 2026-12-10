# 01 · 跨语言通信与事件协议规范（`agent-protocol`）

> 对应子仓：`TidaltoLabs/agent-protocol`（层级 `L0`）
> 发布包：PyPI `tidaltolabs-agent-protocol`（`tidaltolabs.agent_protocol`） + npm `@tidaltolabs/agent-protocol`
> 黄金契约夹具：`fixtures/protocol-v1/sse-events.json`

## 一、定位与同源约束

`agent-protocol` 定义 Python 服务端与前端（或第三方客户端）之间的**唯一共享数据契约**，确保两端的字段命名、事件语义、错误码与解析行为 100% 同源：

- **Python 侧**：Pydantic v2 `BaseModel`（配置 `alias_generator=to_camel, populate_by_name=True`，内部 snake_case、对外 JSON 统一 camelCase），支持导出标准 JSON Schema。
- **TypeScript 侧**：零运行时第三方依赖的纯 TypeScript 类型定义与严格 SSE v1 帧解析/校验器（`parseSseFrame`）。
- **契约门禁**：所有增删字段或事件类型必须先更新本规格与 `fixtures/protocol-v1/sse-events.json`，并通过 `pnpm run contract` 双端比对。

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
| `metadata` | `dict[str, Any]` | 扩展元数据（如 `turn_directives`、`hitl_selection`、`is_synthetic`） |

---

## 三、SSE v1 流式事件帧规范

每条事件严格遵循标准 SSE 格式，且 `id:` 与 `data.seq` 保持单调递增（从 `1` 开始），用于断点续流（`GET /runs/{runId}/stream?afterSeq={seq}`）：

```text
id: <seq>
event: <event_type>
data: <json_payload>

```

### 3.1 事件类型白名单（共 13 种）

| `event` | 关键 `data` 字段（camelCase） | 语义与前端归约规则 |
| --- | --- | --- |
| `run_started` | `seq`, `runId`, `conversationUid`, `mode`, `resumedFromSeq?` | 标记本轮执行启动或从某序号恢复 |
| `thinking_delta` | `seq`, `delta`, `stepId?` | 深度思考增量流（可折叠思考面板） |
| `content_delta` | `seq`, `delta` | 最终回答正文增量流（内嵌 `[[chart:<id>]]` 占位符） |
| `step_start` | `seq`, `stepId`, `toolName`, `title`, `stage?` | 主 Loop 发起一次工具调用或前置阶段开始 |
| `step_end` | `seq`, `stepId`, `status` (`ok`/`error`/`cached`/`blocked`), `latencyMs`, `summary?`, `errorCode?` | 对应 `stepId` 完成；`TurnViewModel` 据此更新步骤状态与耗时 |
| `subagent_step` | `seq`, `parentStepId`, `subagentId`, `subagentTitle`, `stepId`, `status`, `title`, `summary?` | 深度=1 子代理嵌套步骤透传事件，挂接在 `parentStepId` 卡片下 |
| `chart` | `seq`, `chartId`, `chartType`, `title`, `option`, `diagramCode?` | 可视化图表/流程图载荷；正文通过 `[[chart:<chartId>]]` 引用 |
| `evidence_table` | `seq`, `tableId`, `title`, `columns`, `rows`, `totalRows`, `truncated`, `exportTicket?` | 结构化明细证据表格；支持全量后台导出票据绑定 |
| `hitl_request` | `seq`, `requestId`, `kind` (`clarification` / `approval` / `form`), `prompt`, `options`, `metadata?` | 人机协同暂停卡（消歧选择或高风险工具执行前审批） |
| `async_task_created` | `seq`, `taskUid`, `taskType`, `title`, `status`, `summaryPayload?` | 后台异步长任务创建（如深度报告、全量导出、定时任务构建），单轮同类型自动去重 |
| `async_task_updated` | `seq`, `taskUid`, `status`, `stage?`, `progressPct?`, `artifact?`, `errorMessage?` | 异步任务阶段进度更新或终态通知 |
| `done` | `seq`, `finishReason` (`stop`/`max_steps`/`cancelled`/`hitl_paused`/`refused`), `usage`, `telemetry?` | 回合结束终态帧，包含 Token 与缓存命中统计及决策遥测 |
| `error` | `seq`, `errorCode`, `message`, `retryable` | 回合异常终态帧（结构化错误码 + 可重试标记） |

### 3.2 非法帧拦截规则（黄金测试锁定）

双端 `parse_sse_frame` / `parseSseFrame` 对以下异常必须抛出同源错误码：
- `UNKNOWN_EVENT_TYPE`：事件名不在上述 13 种白名单内；
- `MISSING_SEQ`：`data` 中缺失正整数 `seq`；
- `INVALID_JSON_PAYLOAD`：`data` 为空、语法损坏或非 JSON 对象。

---

## 四、通用状态、用量与遥测模型

### 4.1 `TurnUsage`（Token 与缓存计量）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `prompt_tokens` (`promptTokens`) | `int` | 输入总 Token |
| `completion_tokens` (`completionTokens`) | `int` | 输出总 Token |
| `total_tokens` (`totalTokens`) | `int` | 合计 Token |
| `cached_tokens` (`cachedTokens`) | `int` | 前缀缓存命中的 Token 数（未上报时默认 `0`） |
| `cache_hit_pct` (`cacheHitPct`) | `float \| None` | 命中率百分比（供监控与评测计算） |

### 4.2 `AsyncTaskRecord` & `ArtifactRef`（异步交付通用账本）

```python
TaskStatus = Literal["queued", "running", "succeeded", "failed", "cancelled", "interrupted"]

# ArtifactRef
{
  "artifact_uid": str,
  "filename": str,
  "mime_type": str,
  "size_bytes": int,
  "storage_key": str,
  "expires_at": datetime | None,   # None 表示长期保留
  "download_url": str | None
}
```

### 4.3 `DecisionTelemetry`（System 0 / System 1 遥测契约）

记录单轮控制平面与决策层行为，供线上观测与 `agent-plugins[eval]` 探针统一采集：
- `system1_ready: bool`、`guard_source: Literal["rule", "decision_model", "llm_fallback", "fail_open"]`
- `guard_latency_ms: int`、`fast_lane_route: str | None`
- `subagent_routing_mode: str | None`、`routed_packs: list[str]`
- `compacted_layers: list[str]`、`breaker_tripped_scopes: list[str]`

### 4.4 `ChartPlaceholder`（图文一致性锚点）

正文中所有图表占位符统一为 `[[chart:<chartId>]]`（正则 `\[\[chart:([A-Za-z0-9_-]+)\]\]`）。`PreExitGate` 与前端渲染器均依据 `chart` 事件集合核对完整性，自动剔除无对应载荷的悬空占位符。
