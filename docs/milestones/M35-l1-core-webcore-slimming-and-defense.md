---
title: M35 · L1 核心防劫持/Thinking 签名/不可变容器与 WebCore 瘦身
type: milestone
status: completed
milestone: M35
version_range: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[M34-l0-contracts-and-god-file-split]]"
---

# M35 · L1 核心防劫持/Thinking 签名/不可变容器与 WebCore 瘦身

> **依赖**：`M34` 本地验收通过。**并行批次**：`方案 B · Wave 2`（`agent-core` 与 `agent-web-core` 并行）。

---

## 一、目标

在 `agent-core` 与 `agent-web-core` 中根治 `P0-A/B/C/D/E` 在 L1 层的全部断链，落地 `PromptCatalog` 去镜像化、Spec `kw_only=True` 与只读容器、`seq-store.ts`（~150 LOC）重写、`client.ts`/`turn-reducer.ts` 模块化拆分与控制器韧性修复。

---

## 二、非目标

- ❌ 不提前改动 `agent-runtime`/`agent-plugins`/`agent-web-demo`（归 `M36`）；
- ❌ 不变更 `1.1.0rc1` / `1.1.0-rc.1` 版本号，不 push/发包。

---

## 三、前置调研

- `agent-core`：`prompts.py`（723 LOC，307 行零运行价值 `Protocol` 镜像）、`loop_steps.py`（漏接 thinking 签名/reasoning_tokens）、`egress.py`（`circuit_breaker` 落 `completed`）、`subagent/runner.py`（缺 `aclosing` 与保留键防穿透）、`pipeline.py:286`（漏合并 `result_summary`）、`RECONCILER_ORDER_CUSTOM_DEFAULT=60` 越权排在安全守卫后、`WorkingMemory` vs `ToolResultBudget` 冲突、重复 `tool_call_id`、`CONTEXT_LENGTH_EXCEEDED` 自愈、可变 `TurnState` 与裸可变容器。
- `agent-web-core`：`seq-store.ts`（897 LOC 伪事务）、`client.ts`（1,043 LOC）、`turn-reducer.ts`（842 LOC）、`hitl-form.ts:381-382` 与 `turn-controller.ts:171-174`（`revise` 默认 `approved: true`）、脱敏键集合错位、14 个 REST 方法缺 `AbortSignal`、`cancelActiveRun` 孤儿 Run、`TaskBoardController.bindConversation` 永久杀轮询、`resumeIfActive`、`batchFrames` 旧状态与 TS `readonly`。

---

## 四、拆分设计

- **`M35a` (`repos/agent-core`)**：透传/保留 `thinking_signature`/`thinking_blocks`/`thought_signatures`/`source_model`/`source_api`/`reasoning_tokens`；`circuit_breaker` 终态统一；防保留键覆写系统前缀；`PromptCatalog` 改单一 frozen dataclass；关键 Spec `kw_only=True` + 冻结容器；并发工具隔离副本；修正 Reconciler 默认序与预算协作；修 `result_summary` 合并、重复 `tool_call_id`、`CONTEXT_LENGTH_EXCEEDED` 自愈与 `subagent/runner.py` `aclosing`；收敛超长参数构造。
- **`M35b` (`repos/agent-web-core`)**：`action="revise"/"cancel"` 严禁默认 `approved: true`；对齐脱敏键并保留 `toolName`/`draftId`/`roundNum`；重写 `seq-store.ts` 为单 key 原子 JSON（~150 LOC）并防双 Tab 竞争；拆分 `client.ts` 与 `turn-reducer.ts`（对齐判别联合，消 `as`）；补 `AbortSignal`、修 `cancelActiveRun`/`TaskBoardController`/`resumeIfActive`/`batchFrames` 与状态 `readonly`。

---

## 五、执行步骤

1. 隔离消费 `M34` 本地 wheel/tarball；
2. 并行执行 `M35a` / `M35b`（含仓内额外低价值代码扫描清理）；
3. 独立只读审查 → 全量修复 → 重打 L1 产物 → 全新独立只读复审 `PASS`；
4. 本地提交 2 子仓 + 总仓文档。

---

## 六、测试矩阵

- `agent-core`：`ruff` / `mypy src tests` / `pytest`（覆盖率 ≥ 85%）；
- `agent-web-core`：`build` / `typecheck` / `test`（覆盖率 ≥ 85%）。

---

## 七、验收门禁

- 零 `as` 泛滥、关键 Spec 不可变、L1 层 `P0-A~E` 回归全绿、独立只读复审 `PASS`。

---

## 八、风险与回滚

- 注意 `agent-web-core` 与 `agent-protocol` 判别联合升级严格对齐；每仓独立提交可精确回退。

---

## 九、进度与变更记录

- `2026-12-19`：待 `M34` 收口后开工。
- `2026-12-19`：**本地验收收口（最终只读复审 `PASS`）**：
  - `agent-core` (`ccdf44f`)：`ruff`/`mypy` 0 错（61 文件）、`118 passed / 91%+`；`prompts.py` 723→413、`compaction.py` 744→477、`hooks/builtins.py` 663→511、`tool_batch.py` 659→635、`state.py` 389→340；`FrozenDict`/`FrozenList` 兼顾不可变与 `json.dumps`/`deepcopy`/`asdict`/`jsonschema.validate`；`merge_iso_context` 三方合并防环；窗口就近配对；多前导 `system` + `ephemeral_tail_messages` 单次自愈。
  - `agent-web-core` (`a4469c5`)：`build`/`typecheck` 0 错、`8 文件 65 passed`（Stmts `91.71%` / Lines `93.96%`）；`seq-store.ts` 897→471、`client.ts` 1,043→413、`turn-reducer.ts` 842→440、`conversation-session.ts` 844→597；闭合 `revise` 422、`argumentsHash` 剥离与受信审批闭环、19 联判别联合 + `mergeCitations` + 终态迟到 `done` 保护、`pendingCancelEpochs` 集合与 `directStream` 取消清理。
  - 3 个 L1 产物（`agent_core` wheel + `agent-client`/`agent-state` tarball，`1.1.0rc1`/`1.1.0-rc.1`）已重打至 `/tmp/agent-kit-1.1rc1-dist/` 并通过隔离校验；临时 overrides 已还原。
  - 非阻塞备忘：`tool_batch_types.py:87` 可顺手加 `not isinstance(t_val, FrozenDict)` 防护。
