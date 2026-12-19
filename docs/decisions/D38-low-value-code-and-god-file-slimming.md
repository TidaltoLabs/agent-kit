---
title: D38 · 低价值代码清零、上帝文件拆分与 SQL 词法单一源策略
type: decision
status: accepted
decision_id: D38
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
---

# D38 · 低价值代码清零、上帝文件拆分与 SQL 词法单一源策略

## 一、背景

`R03` RedTeam 1 量化发现全仓仍存在多处高维护成本的低价值代码与超千行上帝文件：`htmlSanitizer.ts`（854 LOC，含 577 行 CSS 词法器且已有 iframe `sandbox=""`）、`seq-store.ts`（897 LOC 伪事务）、SQL 词法在 4 模块 9 处重复造轮子、`agent-llm/router.py`（1,521 LOC）、`assembly.py`（1,127 LOC 架空 `WireApiRegistry`）、`safe-sql/ast_guard.py`（1,512 LOC）、`agent-core/prompts.py`（307 行零运行价值镜像 Protocol）、`client.ts`（1,043 LOC）、`turn-reducer.ts`（842 LOC）及 44 个 `>10` 参函数。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 仅修 bug，保留既有大文件与重复实现** | 改动行数少 | 技术债持续累积，修改一处漏三处，重复轮子滋生安全绕过 |
| **B. 在各里程碑内同步拆分上帝文件、删除死代码/空壳类、将 SQL 词法统一收归 `safe-sql/lexer.py` 并收敛超参构造** | 显著提升可读性、可测性与边界纯洁度 | 需要同步维护薄兼容重导出并刷新单元测试路径 |

## 三、决定

采用 **选项 B**，明确三条工程红线：
1. L0 业务核心模块原则上控制在 **`< 600–650 LOC`**，按单一职责拆分并通过包入口维持公开 API 清晰稳定；
2. **`safe-sql/lexer.py`**（`iter_sql_tokens`）成为 SQL 词法唯一事实源，`safe-sql` 与 `agent-plugins` 禁止再写平行引号/注释扫描器；
3. 各里程碑开工前先做仓内死函数、空壳子类、手写克隆与多余样板排查，一并纳入清理范围。

## 四、理由

小而正交的模块与唯一词法源是防止未来再出现“改了 A 漏了 B”跨层缺陷的根本措施。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| 最小 diff 补丁式修复 | 需承受一轮受控的内部模块拆分与全量回归验证 |

## 六、推翻条件

若拆分导致公共导入路径破坏且无法通过包顶层重导出保持等价语义，则保留原公开导入门面并将拆分仅限内部子模块。
