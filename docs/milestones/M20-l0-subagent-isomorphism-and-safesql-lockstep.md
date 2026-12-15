---
title: M20 · L0 子代理步骤同构、SQL 引号占位符公开与全仓锁步对齐
type: milestone
status: completed
milestone: M20
version_range: 1.0.0b8 / 1.0.0-beta.8
updated: 2026-12-15
related:
  - "[[ROADMAP]]"
  - "[[A06-runtime-broker-chunker-isomorphism-and-lockstep]]"
---

# M20 · L0 子代理步骤同构、SQL 引号占位符公开与全仓锁步对齐（`1.0.0b8` / `1.0.0-beta.8`）

## 一、目标

依据 [A06](../architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md) `C50`、`C53`、`C54`，完成 L0 三仓升级与锁步对齐：打通 `agent-protocol`（Py+TS）`SubagentStepPayload` 与 `SnapshotSubagentStepRecord` 的 `stepIndex`/`phase`/`category`/`resultSummary` 主从同构契约并更新总仓黄金夹具；在 `safe-sql` 公开无下划线 `find_quoted_placeholders()`（拒绝导出 `_NO_EXAMPLE`）；同步推进 `agent-llm` 至 `1.0.0b8` 并清理历史 `Unreleased` 变更记录。

## 二、非目标

- ❌ 本里程碑**不提前修改下游依赖下界为未发布的 `1.0.0b8`**，亦**不推送远端 Tag / 不发布包**；
- ❌ 严禁在 `safe-sql.__all__` 导出任何 `_` 开头私有符号。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-protocol/{python/src/tidaltolabs/agent_protocol,ts/src}/{events,snapshot}.{py,ts}`；`agent-kit/fixtures/protocol-v1/sse-events.json`；`safe-sql/src/tidaltolabs/safe_sql/{template,__init__}.py`；`agent-llm/{pyproject.toml,CHANGELOG.md}` |
| 哪些接口需增删调整 | 1. `agent-protocol` Py/TS：`SubagentStepPayload` & `SnapshotSubagentStepRecord` 新增 4 个可选字段；`TurnFrameAccumulator` 增量合并不互覆；<br>2. `safe-sql`：`_quoted_placeholders` 升格为公开导出 `find_quoted_placeholders`（保留内部兼容别名不入 `__all__`）；<br>3. `agent-llm`：升版 `1.0.0b8` 锁步并清理 `CHANGELOG.md`。 |
| 冲突点与强约束 | 协议校验继续严禁 `snake_case` wire 键（`step_index`/`result_summary`）；黄金夹具须同时覆盖 `step_start.category`/`step_end.resultSummary` 与 `subagent_step` 四字段。 |
| 受哪些决策约束 | `C50`、`C53`、`C54`、`D22`。 |

## 四、交付物

- [x] `repos/agent-protocol`（Py `1.0.0b8` + TS `1.0.0-beta.8`）：`SubagentStepPayload`、`SnapshotSubagentStepRecord`、`TurnFrameAccumulator`、测试与 `CHANGELOG.md`，并构建 wheel/tarball；
- [x] `repos/safe-sql`（`1.0.0b8`）：`find_quoted_placeholders` 公开导出、单测与 `CHANGELOG.md`，并构建 wheel；
- [x] `repos/agent-llm`（`1.0.0b8`）：锁步升版与 `CHANGELOG.md` 规范化，并构建 wheel；
- [x] 总仓 `fixtures/protocol-v1/sse-events.json` 增补标准用例并通过 `node scripts/contract-check.mjs`。

## 五、数据模型变更

- `SubagentStepPayload` 与 `SnapshotSubagentStepRecord`（Py/TS）新增 4 个向后兼容的可选字段：`stepIndex` / `phase` / `category` / `resultSummary`。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 协议双端单测 | `subagent_step` 四字段合法解析、拒收 `snake_case` 键与 `TurnFrameAccumulator` start/end 增量保留 | `agent-protocol/{python,ts}/tests/` |
| SQL 模板单测 | `find_quoted_placeholders` 覆盖单/双/反引号、反斜杠与双写引号转义，断言 `__all__` 零 `_` 符号 | `safe-sql/tests/` |
| 跨端黄金契约 | 总仓 `sse-events.json` 与 `node scripts/contract-check.mjs` | `agent-kit/fixtures/protocol-v1/` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-protocol Py (ruff/mypy/pytest>=85%) & TS (vitest/build) 全绿
[x] safe-sql & agent-llm ruff/mypy/pytest>=85% 全绿
[x] agent-kit contract-check.mjs 全绿
[x] Wave 1 独立审查 -> 修复 -> 复审达成 0 遗留，本地提交完成
```

## 八、风险与未决

- 无结构性风险；后续正式发版时须等待 `agent-protocol` / `safe-sql` / `agent-llm` PyPI 与 npm CDN 可见后再推 Wave 2 Tag。

## 九、验收记录

- **Python**：`agent-protocol`（22 passed，94.88%）、`safe-sql`（24 passed，92.42%）、`agent-llm`（49 passed，88.99%），三仓 `ruff`、`mypy`、`pytest>=85%` 全绿，wheel 已生成至 `/tmp/agent-kit-b8-dist/`。
- **TypeScript & 契约**：`agent-protocol/ts` `typecheck` + `17/17` 单测 + `build` 全绿并打好 tarball；总仓 `node scripts/contract-check.mjs` 54/54 条黄金夹具全部一致。
- **审查与本地提交**：`research` 审查员 `8f9be0cb` 审查 PASS（0 P0 / 0 P1 / 0 P2，顺手补齐 TS 负向边界用例），L0 三仓均已本地 commit（未 push、未打 tag）。
