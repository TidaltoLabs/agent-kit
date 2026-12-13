---
title: M06 · L0 基座深度加固与多轮 HITL 自定义输入协议扩展
type: milestone
status: planned
milestone: M06
version_range: 1.0.0-beta.4 / 1.0.0b4
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
---

# M06 · L0 基座深度加固与多轮 HITL 自定义输入协议扩展

## 一、目标

围绕 [A02](../architecture/A02-beta4-hardening-and-multi-round-hitl.md) 约束 `C17`、`C20`、`C21`、`C22`，完成 L0 三仓（`agent-protocol`、`agent-llm`、`safe-sql`）的全部实证 BUG 修复与协议增强：打通可自定义输入的多轮 HITL 协议、消除 `GuardSource` 内部自相矛盾与终态覆写漏洞、修复 `LlmRouter`/`SystemOne`/`run_judgment` 高危缺陷，并根除 `safe-sql` 在 StarRocks 方言下的 5 处误杀。

## 二、非目标（明确不做）

- ❌ 不更改 `agent-llm` 中 `qwen -> reasoning_content` + `reasoning_extract="auto"` 官方优化策略（严禁引入 `"both"` 破坏模型专属提取逻辑）。
- ❌ 不在本里程碑修改 `agent-core` / `agent-runtime` / `agent-web-core`（归属 [M07](M07-l1-lt-and-web-hardening.md)）与 `agent-plugins`（归属 [M08](M08-l2-plugins-safety-and-multi-round-hitl.md)）。
- ❌ 不破坏 `protocol-v1` 既有 19 类 SSE 事件帧的向后兼容性。

## 三、前置调研与独立细化要求

- **前置调研依据**：已基于 `v1.0.0-beta.3` 逐行源码审查完成实证复现（`KIT-01`、`KIT-04`、`KIT-05`、`KIT-06`、`KIT-08`、`KIT-12`）。
- **开工前强制步骤**：动手修改每个子仓前，须再次独立研读目标文件当前实现，细化边界用例与回归单测，确保零遗漏。

## 四、交付物

### 4.1 `agent-protocol`（Py + TS 双端 + 黄金夹具，`1.0.0b4` / `1.0.0-beta.4`）
- [ ] **HITL 防卡死自定义输入扩展（`C17`）**：Py/TS 双端在 `HitlRequestPayload` 增补 `allow_custom_input`（默认 `True`）、`custom_input_label`、`custom_input_placeholder`，在 `HitlFormField` 增补 `allow_custom`（默认 `False`），并同步升级 `fixtures/protocol-v1/sse-events.json` 与 `contract-check.mjs`。
- [ ] **`GuardSource` 兼容归一化（`C20`）**：在 `tasks.py` 新增 `BeforeValidator(normalize_guard_source)`，平滑兼容 `rule_fast_allow`/`fast_path` → `rule`、`d3`/`system1_d3` → `decision_model`、`llm` → `llm_fallback`。
- [ ] **任务与步骤状态对齐（`C20`）**：Py/TS 双端 `TaskStatus` 纳入 `"expired"`；`merge_task_record` 将 `"interrupted"` 纳入终态集合并禁止终态被其他终态覆盖；`SubagentStepPayload.status` 补齐 `"warn"`。
- [ ] **`TurnFrameAccumulator` 状态机修复（`C20`）**：移除 `hitl_request` 抢跑写 `self._phase = "parked_hitl"` 避免被后续 `phase_changed(finalize)` 倒退；与 `service.py` 统一 `finish_reason` 映射；保留非空校验与可选 `enforce_monotonic_seq` 参数。

### 4.2 `agent-llm`（`1.0.0b4`）
- [ ] **`LlmRouter.resolve_capability()` 合并修复（`C21`）**：先查 `_slot_overrides` 再用 `ModelSpec` 的显式 `context_window`/`max_output_tokens`/`compat` 覆盖能力表默认值；`router.ping()` 同步遵循 `override_slot()`。
- [ ] **`OpenAiCompletionsAdapter` 与流式解析加固（`C21`）**：将 `opts.top_k` 移出 Qwen 专属分支；补捕 `httpx.StreamError` 与 `json.JSONDecodeError` 统一转为 `LlmError`；修复 `ToolCallAccumulator` 遇 `index: None` 崩溃；`coerce_llm_message` 兼容读取 OpenAI dict 的 `reasoning_content`；严格维持 `qwen -> reasoning_content` + `reasoning_extract="auto"`。
- [ ] **`SystemOneAdapter` 与降级链修复（`C21`）**：修复 `systemone.py:90` `uncertain = bool(raw.get("uncertain", False)) or (not healthy)` 质检绕过，并补数值解析容错；`DecisionWireAdapter` 与 `ChatStructuredDecisionAdapter` 统一支持 `timeout_sec`。
- [ ] **`run_judgment()` 重试收敛与参数透传（`C21`）**：消除三层重试放大与零间隔热循环，遵循 `model.compat["reasoning_fallback_into_content"]`，支持可选 `chat_options_overrides` / 采样参数透传并清空上轮残留 `rejected`。

### 4.3 `safe-sql`（`1.0.0b4`）
- [ ] **多方言精确隔离（`C22`）**：整行引用拦截仅对 `postgres`/`duckdb` 启用（消除 StarRocks/MySQL 同名列与别名误杀）；PG 美元引号检查跳过单引号字面量或限定 PG 方言（消除 `REGEXP_EXTRACT` 正则误杀）；`default_catalog` 允许 `None` 避免非三段方言强塞 `"lakehouse"`。
- [ ] **查询放行与脱敏收紧（`C22`）**：`selects_star` 放行 `EXISTS (SELECT * ...)`；收紧 `summarize_db_error` 的 IPv6 与 `on '...'` 正则防止误脱敏时间与表名；修正 `template.py` 过时的参数必填提示文案。

## 五、验收门禁与双轮审查记录

- [ ] `G-M06-01`：`agent-protocol`（Py pytest + TS vitest + `pnpm run contract`）、`agent-llm`（pytest + mypy + ruff）、`safe-sql`（pytest + mypy + ruff）全部零错通过，覆盖全部实证复现用例。
- [ ] `G-M06-02`：独立代码审查 → 缺陷修复 → 二次复审确认 **0 阻塞 / 0 遗留**。
