---
title: D32 · safe-sql 回归纯 SQL 安全原语与 agent-plugins 分层去抽屉化
type: decision
status: accepted
decision_id: D32
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D32 · `safe-sql` 回归纯 SQL 安全原语与 `agent-plugins` 分层去抽屉化

## 一、背景

`R01` 审计揭示了两处严重的领域倒灌与抽象失控：
1. `safe-sql` 位于 L0，却包含了数仓平台专有数据模型（`SpaceTable.asset_id`/`datasource_code`）与中文 BI 聊天意图正则（`(前\s*\d+|排名|榜首)`）；
2. `agent-plugins` 演变成了缺乏插件发现机制、顶层倾倒 228 个内部符号、含 3 个空依赖 extras、`ExcelExportCapability` 34 参 / `ReportCapability` 29 参、且 `excel` 单模块占 38.4% 并硬编码 Doris/StarRocks 方言的“企业 ChatBI 杂物抽屉”。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 维持原状，仅修复具体 SQL 绕过与 Excel Bug** | 不改动模块结构与构造函数 | 外部开发者一眼就能看出内部业务抽离味，34 参构造与 228 导出长期不可维护 |
| **B. 彻底纯化 `safe-sql` 为纯 SQL 安全原语，并把 `agent-plugins` 切分为清晰的「通用控制面插件 / 垂直交付能力」两层 + 强类型 Config 对象 + `entry_points` 扩展协议** | L0 与 L2 边界彻底干净、消除 34/29 参构造与方言硬编码、形成真正可插拔的开放插件架构 | 既有宿主需按 `1.1.0` 迁移清单升级为 `AllowedTableSpec`、`ExcelExportConfig`/`ReportPipelineConfig` 与子模块导入 |

## 三、决定

采用**选项 B**：
1. `safe-sql` 移除数仓私有字段与 BI 中文意图正则，以纯 SQL 级 `AllowedTableSpec`（`schema`/`table`/`columns`/`blocked_columns`）和纯语法级 `scan_top_level_order_and_limit`/`strip_top_level_limit` 作为唯一 L0 契约，BI 意图策略移至 `agent-plugins`；
2. `agent-plugins` 内部清晰分层为 **通用控制面（`hitl`/`safety`/`gateway`/`scheduler`）** 与 **垂直交付（`excel`/`report`/`pdf`/`im`）**，接入标准 `importlib.metadata.entry_points(group="tidaltolabs.agent_plugins")` 发现契约，以 `ExcelExportConfig`/`ReportPipelineConfig` 取代 34/29 参构造，为 `excel/chunker.py` 抽象 `SqlDialectAdapter`（ANSI/PG/MySQL/StarRocks），删除 3 个空依赖 extras，顶层 `__init__.py` 仅保留少量顶层入口与插件发现 API（砍掉 228 内部符号扁平倾倒）。

## 四、理由

1. “积木式拆分”的前提是每块积木职责单一、接口紧凑；34 个构造参数和 228 个顶层导出是典型的边界失控信号；
2. 剥离 BI 意图正则和 Doris/StarRocks 硬编码后，`safe-sql` 和 `excel/chunker` 才能真正服务 PostgreSQL / MySQL / DuckDB 等通用开发者生态；
3. 结合 `D29`，在 `v1.1.0` 一次性完成清洁切割，比维护两套巨型构造函数更健壮、更易测。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| `from tidaltolabs.agent_plugins import <228个内部符号>` 的扁平导入便利与 34/29 参旧构造 | 下游需按模块路径导入（如 `tidaltolabs.agent_plugins.excel`）并改用 Config 对象构造 |
| `safe-sql` 直接内置中文 Top-N 聊天意图判定 | 需将该意图策略改从 `agent-plugins.excel` 或业务层注入 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 垂直交付包（`excel`/`report`/`pdf`/`im-feishu`）发版节奏与核心控制面明显分化 | 在 `v2.0.0` 将垂直交付能力拆分为独立仓库/独立 PyPI 包，并将 `safe-sql` 移出 `agent-kit` L0 核心矩阵 |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C68` 与 `C75` |
| `docs/milestones/M29-*.md`、`docs/milestones/M32-*.md` | 拆分落地与验收门禁 |
| `docs/MIGRATION.md`、`docs/SEAMS.md` | 补齐 `AllowedTableSpec`、Config 对象与插件导入迁移对照表 |
