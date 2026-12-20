---
title: M39 · agent-core 横切 Profile、结构化占位、聚合门面、测试双打与迁移 CLI
type: milestone
status: completed
milestone: M39
version_range: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[M38-l0-interceptor-pool-safesql-profile-fixtures]]"
---

# M39 · `agent-core` 横切 Profile、结构化占位、聚合门面、测试双打与迁移 CLI

> **依赖**：`M38`。**并行批次**：`v1.2 · Wave 2A`（与 `M40b` 并行）。

## 一、交付目标
1. `ToolResult.result_kind` + 只读 `is_placeholder` + `make_tool_msg` 元数据契约 + `LoopConfig.emit_hitl_waiting_placeholder=False`（决策 `D41`）；`ensure_tool_call_pairing` 标 `pairing_repaired` 且择真清旧；修复 `tool_batch.py` 并发取消（P1-2）、HITL/取消前已短路兄弟覆写（P1-3）、`step_options_resolver` 重复调用与 `requeue` 事件去重（P1-5）、`TurnFinalizeHook` `failed` `finish_reason` 对齐与 Tier 2 摘要 `usage`。
2. `prompts.py` 升为 `prompts/` 子包（留 `prompts_zh.py` 兼容垫片消除循环导入），导出 `LocaleProfile` / `AgentKitProfile` / `SupportsPromptCatalogBinding`；`AgentRuntimeApp` 支持 `profile=` 并修复 `OutputRetryPolicy` / 子代理 `working_memory` / 内置 Hook / `ModeFallbackProfile` 漏传播（P1-1 / P1-4）。
3. 新增 `loop.py`、`guards.py` 语义聚合门面并增强 `memory.py`（顶层 `__all__ <= 75`）；新增零依赖 `agent_core.testing`（`ScriptedLlmRouter` / `FakeChatClient` / `FakeDecisionClient`）；新增纯标准库 `compat_check.py` / `migrate.py` + `migration_map.json`。
4. 落地 `ToolVisibilityReconciler` 三档 `disclosure_mode`（含 `frozen_prefix_guard`）与零词表协议骨架 `DisambiguationRouterHook`（决策 `D46`）。
5. 补齐 `O4` 状态机 `12×12=144` 全跃迁穷举与随机序列 6 大全局不变量 `hypothesis` 属性测试。

## 二、验收门禁
- `pytest` + `ruff` + `mypy` 全绿；零重依赖；打包 wheel 至 `/tmp/agent-kit-1.2rc1-dist/`。
