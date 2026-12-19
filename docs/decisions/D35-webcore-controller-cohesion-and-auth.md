---
title: D35 · agent-web-core 控制器自动联动、受鉴权通用请求与 streamRun 强边界容错
type: decision
status: accepted
decision_id: D35
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D35 · `agent-web-core` 控制器自动联动、受鉴权通用请求与 `streamRun` 强边界容错

## 一、背景

`R01` 对 `agent-web-core` 与 `agent-web-demo` 的联动审计暴露了真实下游 DX 痛点与严重韧性缺陷：
- `AgentClient.streamRun` 将业务 `onFrame` 异常误判为网络断连，又因 `cursor` 提前推进而重置 `attempt=0` 引发无限重连；401 刷新缺代际号；`seqStore` 每 Token 同步写 `sessionStorage` 且无界增长；
- `ConversationSessionController.selectConversation()` 水合 `turns` 却不同步自身的 `turnController` 与 `taskBoard`，迫使 Demo 写出 350 行胶水（手工 `dehydrate->hydrate`、5 处手工 `bindConversation()`、绕过 `session` 调 `turnController.resumeIfActive`）；
- `AgentClient` 未暴露受鉴权/401 单飞刷新保护的通用请求接口，迫使 Demo 的 `ReportReaderDrawer` 裸调 `globalThis.fetch`（接真实带 Bearer 后端必 401）。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 仅修 `streamRun` 等单点 Bug，维持现有控制器松散手动联动** | 无需调整控制器状态同步流 | 每个接入的前端产品都要复制 Demo 里那 350 行易错的胶水代码 |
| **B. 强化 `ConversationSessionController` 为唯一会话协调根（自动联动 `turnController`/`taskBoard` + 暴露 `resumeIfActive`）、在 `AgentClient` 暴露 `request`/`requestBlob`，并同步清零全部状态归约与重连 Bug** | 消除下游 40%+ 胶水代码与鉴权断层，真正体现无头 SDK 价值 | 调整 `selectConversation` 与 `circuit_breaker` 归约行为，需同步升级 `agent-web-demo` 与单测 |

## 三、决定

采用**选项 B**：
1. `AgentClient` 严格隔离用户 `onFrame` 业务异常与网络断流异常，引入指数退避上限（`maxBackoffMs`）+ 抖动（jitter）、401 单飞刷新 `refreshEpoch`、`seqStore` 节流写入与 LRU/TTL 淘汰、支持 HTTP 204，并公开受鉴权保护的通用 `request()` / `requestBlob()` 方法；
2. `ConversationSessionController` 自动联动 `turnController`（切换历史会话自动同步活跃轮次视图）与 `taskBoard`（会话切换自动 `bindConversation`），并暴露 `resumeIfActive()`；
3. `@tidaltolabs/agent-state` 修复并发子代理 `(subagentId, stepId)` 联合键、`hydrateTurnState` 保留真实 `lastSeq`、`circuit_breaker` 对齐后端失败终态、`TaskBoardController` 幽灵任务回收与 `dispose()`、`hitl-form` `maxRevisions === 0` 与 `/g` 正则污染。

## 四、理由

1. 自家 Demo 就是 SDK 最真实的第一个用户；若 Demo 都需要绕开 SDK 写大量胶水和裸 `fetch`，说明无头契约存在真实缺口；
2. 前后端 `circuit_breaker` 终态分裂与 `streamRun` 无限重连属于高危线上故障，必须在 `1.1.0` 一次性根治。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| `selectConversation` 不触碰 `turnController` 的旧隐式行为 | 依赖旧行为手工倒腾 `dehydrate -> hydrate` 的调用方可大幅删减代码，极少数刻意隔离的 UI 需自行持有独立 `TurnController` |
| `circuit_breaker` 归约为 `status="completed"` 的旧错误映射 | 消费方需按 `status="error"` / `phase="failed"` 展示熔断态（与后端一致） |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 出现需要多会话并排分屏同时流式输出的复杂工作台 | 保持 `ConversationSessionController` 单活会话默认体验，并新增 `MultiSessionWorkspaceController` 组合多个会话实例 |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C74` |
| `docs/milestones/M31-runtime-webcore-resilience.md`、`docs/milestones/M32-plugins-layering-and-demo.md` | 落地客户端/状态机重构与 Demo 瘦身标杆化 |
| `docs/MIGRATION.md` | 补充前端 `1.0 -> 1.1` 迁移与胶水删除指南 |
