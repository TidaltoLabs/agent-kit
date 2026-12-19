---
title: D30 · agent-protocol 单一 JSON Schema 事实源与去 isEmptyDefault 遮蔽
type: decision
status: accepted
decision_id: D30
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D30 · `agent-protocol` 单一 JSON Schema 事实源与去 `isEmptyDefault` 遮蔽

## 一、背景

`R01` 实证显示，当前 `agent-protocol` 在 Python（Pydantic 534 行）、TypeScript（手写 965 行）与总仓 `scripts/contract-check.mjs`（手写 224 行）存在**三套互不同源的校验器**，已出现 5 处实证漂移（`NaN`/`Infinity`、`2026-02-30`、`options[].metadata: null`、默认值输出不对称、同终态重放覆写进度），且 `contract-check.mjs:371-398` 的 `isEmptyDefault` 主动抹平了双端默认值输出差异；同时 L0 线缆协议硬编码了数仓私有字段（`exportTicket`/`scopeCode`/`sqlTrace`）。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 继续三份手写校验器，逐条修补 5 处已知漂移** | 短期改动量最小 | 每次协议演进仍需三处人肉同步，必然再次漂移 |
| **B. 在 `agent-protocol` 内确立单一 JSON Schema / 规范清单事实源，校验脚本直接消费协议产物并移除 `isEmptyDefault`，L0 BI 私有字段下沉 `metadata`** | 从根源消除三套校验器漂移，线缆输出 Py/TS 字节级语义等价，L0 回归通用 Agent 协议 | 需调整 `agent-protocol` 构建脚本、TS/Py 同步校验与 `contract-check.mjs`，使用 BI 顶层字段的宿主需改读 `metadata` |

## 三、决定

采用**选项 B**：建立 `schema/protocol-v1.schema.json` 作为 `agent-protocol` 单一契约事实源（供 Py/TS 双端校验、常量一致性核验与总仓 `contract-check.mjs` 消费），删除 `contract-check.mjs` 中重复手写的校验器与 `isEmptyDefault` 豁免；同时将 `evidence_table`/`evidence_meta` 中的垂直 BI 私有属性统一收敛至 `metadata` 扩展位。

## 四、理由

1. 跨语言协议若无单一事实源，任何人工纪律最终都会败给迭代速度；
2. 线缆序列化输出在 Python 与 TypeScript 之间必须严格对称（含默认值、严格日历日期、禁 `NaN`），否则灰度与回放必然埋雷；
3. 将数仓私有字段移入 `metadata` 后，保留 19 类 SSE 事件结构稳定，同时让通用 Coding/Workflow/Research Agent 消费 L0 时零冗余业务字段污染。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| 保留 `evidence_table.scopeCode`/`exportTicket` 与 `evidence_meta.sqlTrace` 作为 L0 顶层硬字段 | 既有 BI 宿主与 Demo 需切换从 `payload.metadata` 读取对应属性 |
| `contract-check.mjs` 容忍一端省略 `false/[]/{}` 的宽松比对 | 需补齐 TS 与 Python 双端缺省值规范化对齐，短期增加部分单测调整 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 未来新增第 3 种强类型语言 SDK（如 Go/Rust）且手写/校验维护成本再度上升 | 升级为从单一 JSON Schema 自动代码生成全部多语言类型与校验器 |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C66` |
| `docs/milestones/M29-l0-schema-llm-sql-purify.md` | 列为 Wave 1 核心交付物与属性测试验收门禁 |
| `docs/SEAMS.md`、`docs/MIGRATION.md` | 更新接缝 1 契约与 `metadata` 迁移说明 |
