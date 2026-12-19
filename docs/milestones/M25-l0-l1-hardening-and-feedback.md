---
title: M25 · L0/L1 核心 Bug 修复与双宿主反哺内收
type: milestone
status: completed
milestone: M25
version_range: v1.0.0-beta.9
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
---

# M25 · L0/L1 核心 Bug 修复与双宿主反哺内收（`1.0.0b9` / `1.0.0-beta.9`）

## 一、目标
依据 `C58`–`C60`，修复 `agent-protocol`、`agent-llm`、`safe-sql`、`agent-core` 与 `agent-web-core` 中经双宿主与源码审计定位的实锤 Bug 与跨层断层，并将高复用工程抽象内收至 L0/L1。

## 二、交付清单
- [x] `agent-protocol`：`CanonicalMessage` 持久化 `extra="ignore"`、`protocolVersion`、HITL 暂停占位结构化标记与双端同步夹具
- [x] `agent-llm`：修 `generationConfig` 残留与 `ToolCallAccumulator` 重复 `name` 拼接、剥离日期后缀、对齐流式思考兜底与 `content=None`、`DynamicConfigLlmRouter`、审计钩子与截断翻倍重试、`ephemeral_client`、直接绑定 `ChatClient` 的 `ChatStructuredDecisionAdapter`、`merge_consecutive_user`、Decision/Rerank 重试
- [x] `safe-sql`：按表作用域 `blocked_columns`、安全表函数白名单、`array` 参数、方言布尔渲染
- [x] `agent-core`：闭环思考签名收集与重放、`ToolRegistry` 公开查询、结构化 HITL 暂停占位与 sibling 自动补齐、`GuardAllow.override_history`、`strip_optional_nulls`、`ToolResult.extras`/`ToolShortCircuitOk`、`prefix_cache_safe` + `JsonEnvelopeTruncator`、`DecisionPipeline.register()` 强校验、复用 `agent_protocol.HitlResolution`
- [x] `agent-web-core`：`sse-reader` 心跳看门狗 `idleTimeoutMs` 与延迟绑定 `fetch`、`agent-state` `applyClientError` 及解耦 `AgentClient` 具体类
