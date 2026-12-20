---
title: M38 · L0 拦截器、路由池、SafeSqlProfile 与随包 Golden Fixtures
type: milestone
status: completed
milestone: M38
version_range: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
---

# M38 · L0 拦截器、路由池、`SafeSqlProfile` 与随包 Golden Fixtures

> **并行批次**：`v1.2 · Wave 1`（`agent-protocol`、`agent-llm`、`safe-sql` 三仓并行）。

## 一、交付目标
1. **`agent-protocol`**：新增统一 `ToolResultKind` / `ToolResultBlock.result_kind`（默认 `None` 零 diff）；随包分发 Golden Fixtures（`sse-events.json`、`canonical-messages.json`、`turn-snapshots.json`）与 Python `load_golden_fixtures()` / TS `"./fixtures/*"` 导出；修复 `events.py:109` 串型混入、`snapshot.py:500-520` `_apply_error` 越界改步态、`tasks.py:75-83` `TurnUsage` 校验分裂；扩展 Py/TS 属性测试。
2. **`agent-llm`**：新增 `LlmCallInterceptor`（挂接 `RouterOptions`，单次 attempt 层切入，含 `parent_call_id`）与 `KeyedRouterPool`（LRU + `lease_count` 安全回收）；贯通 `RouterOptions.handoff_policy` 至 4 个 Chat Adapter 并增 `HandoffPolicy.for_locale`；修复 `probe.py` 非法 `locale`、`chat_decision.py` 安全占位与 `ROUTER_CLOSED`、`handoff.py` 3 处丢块；补 `RoutedEmbeddingClient.embed(..., disable_retry=False)` 与 `JudgmentSpec` 可配文案；新增 `hypothesis` 属性测试。
3. **`safe-sql`**：`AllowedTableSpec[TMeta]` / `QueryStaticResult[TMeta]` 泛型化（`compare=False, hash=False`，去 `slots=True` 兼容 Py3.10）；新增 `SafeSqlProfile`（不触发 `sqlglot` 导入）；导出 `StaticCheckErrorCode` / `STATIC_CHECK_ERROR_CODES` / `HiddenColumnSkipReason` 及 `StaticCheckIssue.details`；修复 `render_literal`/`render_template` `pg`/`sr` 别名归一化；补齐 `iter_sql_tokens` 无损拼接属性测试。

## 二、验收门禁
- 3 仓单测、`ruff`、`mypy`（`safe-sql` 保持 `--strict` 与零运行时硬依赖）、TS `verify` 全绿；
- 打包 3 个 wheel + 1 个 tgz 至 `/tmp/agent-kit-1.2rc1-dist/`；
- 波次只读审查 `0 P0 / 0 P1` 后本地提交。
