---
title: M34 · L0 协议判别联合、LLM/SQL 上帝文件拆分与词法下沉
type: milestone
status: completed
milestone: M34
version_range: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[D37-redteam-b-cross-repo-p0-closure]]"
  - "[[D38-low-value-code-and-god-file-slimming]]"
  - "[[D39-contract-discriminated-union-and-immutability]]"
---

# M34 · L0 协议判别联合、`agent-llm`/`safe-sql` 上帝文件拆分与词法下沉

> **依赖**：`M33` 本地就绪态 + `R03` 审计报告。**并行批次**：`方案 B · Wave 1`（`M34a`/`M34b`/`M34c` 三仓并行）。

---

## 一、目标

在 L0 基座（`agent-protocol`、`agent-llm`、`safe-sql`）完成判别联合类型、不可变契约、`circuit_breaker` 终态与 `reasoningTokens`/`HitlFormField.metadata` 协议同步、上帝文件拆分、死代码与低价值样板清零，以及 **`safe-sql/lexer.py`** 统一 SQL 词法下沉，并同步增强总仓 `contract-check.mjs` 的 `additionalProperties: false` 严格校验。

---

## 二、非目标

- ❌ 不改动 L1/L2 子仓源码（归 `M35`/`M36`）；
- ❌ 不变更 `1.1.0rc1` / `1.1.0-rc.1` 版本号，不执行 `git push`/发包。

---

## 三、前置调研

| 维度 | 实证现状 |
| --- | --- |
| **超长文件盘点** | `agent-protocol`: `ts/src/events.ts` (758)、`snapshot.py` (708)、`events.py` (623)；`agent-llm`: `router.py` (1,521)、`assembly.py` (1,127)、`capabilities.py` (711)、`types.py` (630)；`safe-sql`: `ast_guard.py` (1,512)、`limit_strip.py` (487) |
| **关键缺陷** | TS `SseEventFrame` 非判别联合（19 处 `as`）；`HitlFormField.metadata` 被剥；`reasoningTokens` 缺失；`circuit_breaker` 落 `completed`/`done`；`evidence_meta.citations`/`step_start` 归约分叉；`_should_use_slot` 死函数；4 家 `_assemble_*` 硬编码架空 `WireApiRegistry`；SQL 词法 5 处重复造轮子；375 行隐藏列注入器 0 内部调用 |
| **约束依据** | `C02`、`C06`、`C10`、`C79`、`C80`、`C82`、`C83` |

---

## 四、拆分设计

- **`M34a` (`repos/agent-protocol`)**：TS `SseEventFrame` 19 联判别联合 + `SseEventPayloadMap` + `readonly`；Schema/Py/TS 同步支持 `HitlFormField.metadata` 与 `reasoningTokens`；`snapshot.py` `circuit_breaker` 统一 `phase="failed"` / `status="error"`；统一 `evidence_meta.citations` 去重追加与 `step_start` 重复帧保留策略；拆分 `ts/src/events.ts` 等超长文件均 `< 600 LOC`；同步升级总仓 `scripts/contract-check.mjs` 校验 `additionalProperties: false` 与新夹具。
- **`M34b` (`repos/agent-llm`)**：拆 `router.py` (1,521) → `pool.py` + `routed_clients.py` + `RouterOptions` + 删 `_should_use_slot` + 合并 6 处查表；拆 `assembly.py` (1,127) → 4 家 `_assemble_*` 下沉回各 adapter 恢复 `WireApiRegistry` 真扩展性 + 合并双遍 thinking 清洗 + `handoff.py:163` 改 `dataclasses.replace` + 收敛 `RequestTransformRegistry` 透传；大规格 Dataclass 评估 `kw_only=True` 与共享 dict 冻结；补网关怪癖 VCR（空 `choices: []`、重复 `tool_call_id`、流中断）；全 `src/` `< 650 LOC`。
- **`M34c` (`repos/safe-sql`)**：新建 `lexer.py` 统一 `iter_sql_tokens(sql, *, dialect="ansi")`，重写 `limit_strip.py`（消 3 遍循环）与 `template.py`（消 2 遍引号扫描）；拆 `ast_guard.py` (1,512) → `forbidden_functions.py`（含 MySQL 系统变量限制）+ `column_scope.py`（合重复函数 + 重复别名静态 fail-closed）+ `projection_rewrite.py`（合浅 DFS）+ `ast_guard.py`；保持 `dependencies = []`；实跑真 PG 16 / SQLite3 / DuckDB / Hypothesis；全 `src/` `< 600 LOC`。

---

## 五、执行步骤

1. 并行执行 `M34a` / `M34b` / `M34c`（含开工前本仓额外低价值代码/死函数排查）；
2. 增强 `scripts/contract-check.mjs` 严格校验 `additionalProperties: false`；
3. 重打 L0 3 wheel + 1 tarball 至 `/tmp/agent-kit-1.1rc1-dist/`；
4. 独立只读审查 → 全量修复 P0/P1/高价值 P2 → 重打产物 → 全新独立只读复审 `PASS`；
5. 本地提交 3 子仓 + 总仓 `M34` 文档更新。

---

## 六、测试矩阵

- `agent-protocol`: `ruff` / `mypy` / `pytest` / `ts` `build`+`typecheck`+`test` / `contract-check.mjs`；
- `agent-llm`: `ruff` / `mypy` / `pytest`（含新增网关怪癖 VCR）；
- `safe-sql`: `ruff` / `mypy` / `pytest`（含 SQLite3/DuckDB/Hypothesis）+ 真 PG 16 `infra` 测试。

---

## 七、验收门禁

- 三仓公开导出零破坏、全 `src/` 核心模块达行数目标；
- 独立只读复审 **`PASS`**（0 未修 P0/P1）；
- L0 3 wheel + 1 tarball 重打完成且 `contract-check.mjs` 100% 通过。

---

## 八、风险与回滚

- **风险**：拆文件导致内部导入或循环依赖问题 → 通过 `ruff`、`mypy`、`pytest` 与全新虚拟环境导入校验拦截；
- **回滚**：每仓独立本地提交，未 push 远端，可随时精确回退。

---

## 九、进度与变更记录

- `2026-12-19`：立项开工（方案 B · Wave 1）。
- `2026-12-19`：**本地验收收口（最终只读复审 `PASS`）**：
  - `agent-protocol` (`463dc31`)：Py `39 passed / 96.02%`、TS `7 文件 33 passed`、`ruff`/`mypy`/`tsc` 0 错；`events.py` 257、`snapshot.py` 548、`ts/src/events.ts` 243。
  - `agent-llm` (`050e3ff`)：`98 passed / 90.53%`、`ruff`/`mypy` 0 错；`router.py` 647、`assembly.py` 479、`capabilities.py` 529。
  - `safe-sql` (`3d39891`)：`not infra` `62 passed / 93.34%`、真 PG 16 `5 passed`、`ruff`/`mypy` 0 错；`ast_guard.py` 422、`lexer.py` 333、`limit_strip.py` 217。
  - 总仓 `contract-check.mjs`：`73/73` 黄金夹具 + 5 项严格 Schema / 归约语义自检全绿。
  - 4 个 L0 产物（3 wheel + 1 tarball，`1.1.0rc1`/`1.1.0-rc.1`）已重打至 `/tmp/agent-kit-1.1rc1-dist/` 并通过隔离 venv 共存校验。
