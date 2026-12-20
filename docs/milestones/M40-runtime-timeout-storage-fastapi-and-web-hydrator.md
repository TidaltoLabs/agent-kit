---
title: M40 · Runtime 双层超时/存储/FastAPI 解耦与前端统一 Hydrator
type: milestone
status: completed
milestone: M40
version_range: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[M38-l0-interceptor-pool-safesql-profile-fixtures]]"
  - "[[M39-core-profile-result-kind-facades-testing-cli]]"
---

# M40 · Runtime 双层超时/存储/FastAPI 解耦与前端统一 Hydrator

> **依赖**：`M40b`（`agent-web-core`）依赖 `M38`；`M40a`（`agent-runtime` 3 包）依赖 `M38` 与 `M39`。

## 一、交付目标
1. **`agent-runtime`（3 包，`M40a`）**：
   - `ToolResultUpsertItem` 结构化标记 + `only_if_placeholder` + `TurnRunnerConfig.paused_sibling_placeholder=None` 自动语种派生；`session.py:125` 构造期探测并优雅回退 `default_upsert_tool_results`；扩展 `verify_tool_result_pairing_contract(..., check_placeholder_protection=True)`；
   - `TurnRunnerConfig.timeout_grace_seconds=15.0` 三阶段双层超时治理（显式 `_flush_task`、stray 追踪、原子审计栅栏、`next_task.done()` 守卫）；
   - `RedisBrokerConfig.use_hash_tag=False`（防 Cluster `CROSSSLOT`）+ 显式 `run_id` Lua 原子抢占；
   - 拆薄 `artifacts.py`（`O2`）与清理 `.locks/` 泄漏；新增 `InMemoryTurnPorts` / `InMemoryToolResultPairingPort` / `InMemoryEmptyReplyFallbackPort` / `InMemoryObjectStorageBackend`；
   - `executor_dialect_name` 去 `"postgresql"` 盲回退改安全哨兵 `"unknown"` + 显式 `dialect` 覆盖；新增零云 SDK 依赖 `ObjectStorageSqlArtifactStore`；修 `_conversation_pairing.py` 真结果保护与 `message_codec.py` `rc.3` 2 项 P2；
   - 抽取 `AgentRuntimeHandlers` 拆薄 `router.py`，扩展 `create_fastapi_router`（`auth_dependency` / `response_wrapper` / 7 个 `include_*` 开关）；修 `_current_user` 异常边界与 `Content-Length: 0`。
2. **`agent-web-core`（2 包，`M40b`）**：
   - 新增 `persisted-hydrate.ts`（`hydratePersistedTurn` / `normalizePersistedTurnSnapshot` / `PersistedNormalizeOptions`）与 `DeepMutable` / `cloneMutable` / `toMutableChartOption` / `toMutableEvidenceTable`；
   - 修复无表模式 `finishStreamWithoutDetail` 丢轮次与 `selectConversation`/`resumeIfActive` 漏 404；修复 `seq-store.ts` 热路径每帧 `JSON.parse`；补 `maxBufferBytes`、`maxTotalReconnects`、`applyAsyncTaskCreated` 与文案覆盖。

## 二、验收门禁
- 3 个 Python 包 + 2 个 npm 包全绿；`ObjectStorageSqlArtifactStore` 过官方契约；Wave 2 只读审查 `0 P0 / 0 P1` 后本地提交并打包产物。
