---
title: A08 · 运行时四维正交微内核（TurnRunner / Coordinator）、SA 脚手架边界与双宿主全栈闭环规格（v1.0.0-beta.10）
type: architecture
status: active
constraints: C61-C65
updated: 2026-12-17
related:
  - "[[ROADMAP]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
---

# A08 · 运行时四维正交微内核与双宿主全栈闭环规格（`v1.0.0-beta.10` / `markdown-kit v0.7.1`）

> 本规格基于 `huanxi-menagement` 与 `big-data-project` 对 `agent-kit@1.0.0b9` 与 `markdown-kit@0.7.0` 的真实源码反查与消费审计，确立 `agent-runtime` 从“HTTP SSE 绑定式协调器”向“四维正交微内核”的演进边界，并集中关闭双宿主暴露出的真实缺陷、私有属性穿透与抽象分裂。

---

## 一、双宿主实证复盘

1. **微内核必须摆脱传输形态绑架**：`v1.0.0-beta.9` 拆出了 SQLAlchemy 与 FastAPI，但 `TurnLifecycleCoordinator` 仍强绑 `RunStreamBroker`、后台 Task 与强制 `CanonicalMessage` 往返，同时未下沉 C7 HITL 兄弟占位补齐 / 恢复原地覆写与步数耗尽空正文兜底过滤，导致 `huanxi-menagement` 等 IM 事件驱动宿主切换 ROI 过低。
2. **静态配置映射不是万能 ORM**：`agent-runtime-sqlalchemy` 适配器在真实存量 PG 表上暴露了 4 个硬伤：`EmbeddedJsonAuditStore` 同 `run_id` 多行误覆写、aware UTC 在 `TIMESTAMP WITHOUT TIME ZONE` 上抛 `DataError`、缺规范化外键 `ParentJoinSpec`、缺 `TaskLedger` 时间戳/`owner_id` 校验与 `CompositeAuditStore`。必须在修好这 4 个硬伤的同时明确其“80% 脚手架”定位。
3. **跨生态与插件收口断点**：`agent-plugins` 在 `im`/`safety`/`gateway` 仍有私有属性穿透缺口；`agent-plugins[pdf]` 与 `morphdoc-py` 并行两套客户端；`markdown-themes` 存在 `.md-theme-write` 跨主题泄漏、Preflight 重复写入及缺纯 ESM 主题入口；`markdown-stream` 存在 `parseInlineTokens` XSS/括号截断、`createChatStreamParser` 双倍解析；`table-export` 缺 Markdown 剥离；`markdown-echarts-py` 缺生产级智能双轴推图策略。

---

## 二、四维正交架构图

```mermaid
flowchart TB
    subgraph Axis1["维度 1 · 纯执行微内核（agent-runtime / runner.py）"]
        Loader["TurnContextLoader 协议<br/>load_turn(TurnLoadRequest) -> PreparedTurn"]
        Runner["TurnRunner（零 Broker / 零 DB / 零 HTTP）<br/>• 取消传播 / TTFT / 审计归集 / 异步任务<br/>• C7 HITL 兄弟占位补齐 & 恢复原地覆写<br/>• 空正文兜底（过滤 tool_calls 中间行）"]
        Mapper["EventToFrameMapper<br/>agent-core 事件 -> SseEventFrame"]
    end

    subgraph Axis2["维度 2 · Web/SSE 异步流传输层（coordinator.py）"]
        Coord["TurnLifecycleCoordinator<br/>组合 TurnRunner + RunStreamBroker<br/>• 并发锁 / afterSeq 断点续流"]
    end

    subgraph Axis3["维度 3 · 80% 持久化脚手架（agent-runtime-sqlalchemy）"]
        Adapters["修复后的三模式适配器 + CompositeAuditStore<br/>• 列 timezone 自动探测 + ParentJoinSpec<br/>• EmbeddedJsonAuditStore 主键与 base_where 保护"]
    end

    subgraph Axis4["维度 4 · Web 路由层（agent-runtime-fastapi）"]
        Router["create_fastapi_router<br/>按注入端口动态挂载 REST/SSE 端点"]
    end

    IMHost["IM / CLI / 定时宿主"] -->|"直驱零 Broker"| Runner
    IMHost --> Loader
    WebHost["Web / SSE 宿主"] --> Coord
    Coord --> Runner
    WebHost --> Adapters
    WebHost -.-> Router
```

---

## 三、新增全局强制约束（`C61`–`C65`）

| 编号 | 约束名称与硬性要求 | 类型 |
| --- | --- | --- |
| **C61** | **执行微内核与流传输层正交解耦**：`tidaltolabs.agent_runtime` 必须提供零 `RunStreamBroker`、零数据库、零 Web 框架依赖的直驱执行核 `TurnRunner`（`run_turn` / `stream_turn` -> `TurnRunOutcome`）与 `EventToFrameMapper`；`TurnLifecycleCoordinator` 通过组合 `TurnRunner + RunStreamBroker` 承接并发锁与 `afterSeq` 断点续流（`RunStreamBroker.subscribe_frames()` 输出强类型帧），并保持既有公开 API 100% 向后兼容。 | 架构 / 解耦 |
| **C62** | **宿主可插拔装载与协议不变量窄端口**：新增 `TurnContextLoader`（支持透传 `TurnLoadRequest` 返回 `PreparedTurn`，默认提供 `CanonicalHistoryLoader`）、`ToolResultPairingPort`（HITL 暂停自动补齐同批兄弟占位、`upsert_tool_result` 恢复原地覆写）与 `EmptyReplyFallbackPort`（排除带 `tool_calls` 中间行查询最后纯文本回复）。 | 架构 / 协议 |
| **C63** | **`agent-runtime-sqlalchemy` 存量表安全性与边界克制**：`EmbeddedJsonAuditStore` 必须支持 `base_where` + 主键回写 + `by_alias` + `before_write_json` + `parent_join`，严禁同 `run_id` 多行误覆写；全系列适配器必须按目标列 `timezone` 自动探测并适配 naive / aware UTC；支持声明式 `ParentJoinSpec`、`MappedSqlTaskLedgerStore` 生命周期时间戳与方法级 `owner_id` 校验，并提供 `CompositeAuditStore` 门面。 | 持久化 / 安全 |
| **C64** | **L0/L2 公开契约清零私有穿透与单源委托**：`agent-plugins` 公开 `ThrottledCardStreamSink` / `FeishuProcessCardRenderer` 只读快照与显示开关、`SemanticSafetyRechecker.extract_window_batches`、`InFlightRegistry` / `MonotonicWatermarkStore`（兼容 `Hashable` key）运行时配置与快照、`DailyTurnQuotaGuard(preserve_first_over_on_replay=...)`；`agent-plugins[pdf]` 彻底委托 `morphdoc-py>=0.7.1` 并删除重复客户端实现；`agent-llm` 补齐 `stream(disable_retry=...)`、可选 `client` 决策与多 event loop 连接池隔离；`safe-sql` 统一顶层 `LIMIT` 剥离；`agent-eval` 内收指标统计、报告渲染与图表占位符校验。 | 工程 / 反哺 |
| **C65** | **`markdown-kit v0.7.1` 跨主题零污染、安全链接与智能渲染闭环**：`markdown-themes` 统一 `#write` 作用域消除 `.md-theme-write` 污染、Preflight 单例化置顶并导出纯 ESM 主题模块（`./themes/<id>`）及收编 `formal-feasibility` 连续阅读样式；`markdown-stream` 修复 `parseInlineTokens` 协议白名单 XSS 与括号平衡、重构 `createChatStreamParser` 为单趟缓存解析并与默认围栏对齐、新增 `computeNoWrapColumns`；`table-export` 支持 `stripMarkdown` 与空表保护；`morphdoc-py` 收拢预设构造与 `build_render_payload`；`markdown-echarts-py` 内收可配置 `TableChartPolicy`。 | 安全 / 前端协同 |
