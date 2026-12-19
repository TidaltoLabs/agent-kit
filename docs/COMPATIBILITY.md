# 版本兼容矩阵

最后更新：2026-12-19

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-rc.3` 生产反哺收口与 `markdown-kit@0.8.1` 协同基线）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-rc.3`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0rc3` / `1.0.0-rc.3` | 锁步升版至 `1.0.0-rc.3`（`4a41746`），保持 19 帧与 12 态契约及 `"sideEffects": false` |
| `agent-llm` | L0 | Python | `1.0.0rc3` | 加固 `LlmRouter` 覆盖已关闭 `existing` 客户端与跨线程 `_schedule_loop_close` ACM 退出回收（`_bg_close_tasks` 强引用与 `coro.close()`），收紧 `httpx>=0.27,<1.0`（`bcd1b1a`） |
| `safe-sql` | L0 | Python | `1.0.0rc3` | 锁步升版至 `1.0.0rc3`（`f92b926`），保持 `py.typed` 与零强依赖独立 L0 基座 |
| `agent-core` | L1 | Python | `1.0.0rc3` | `ToolBatchExecutor` 批内 `tool_results` 聚合单次落库，新增 `except asyncio.CancelledError` 经 `asyncio.shield` 保护前序已完成结果不丢写，收紧 `httpx>=0.27,<1.0` 与内部下界 `>=1.0.0rc3,<2.0`（`cd991a2`） |
| `agent-runtime` | L1 | Python | `1.0.0rc3`（3 包） | `AsyncJobManager` 在 `complete_task` 成功后隔离交付卡片异常及停机 `CancelledError`（禁止覆盖 `succeeded` 终态）；`sqlalchemy` 将自增主键跳过判定细化为单列非外键整型自增（优先于 `id_codec`）并新增 `max_scan_rows=5000` 截断上限与告警；收紧 `httpx>=0.27,<1.0`（`0e6c924`） |
| `agent-web-core` | L1 | Node / TS | `1.0.0-rc.3`（2 包） | `agent-client` 抽取 O(n) `mergeHeadersCaseInsensitive` 助手保留键名原始大小写并消除撞键；`agent-state` 扩展 `ChartArtifactView` 元字段并在 `normalizeChartArtifactView`/`dehydrateTurnState` 对称拒绝 `null` 与数组（`3fcc1cb`） |
| `agent-plugins` | L2 | Python | `1.0.0rc3`（2 包） | `BoundedTtlCache` 新增 `sliding_ttl` 与 `evict_under_pressure(..., include_expired, threshold_ratio)`；`markdown-kit` 下界对齐 `>=0.8.1,<1.0`；`agent-eval` 提取模块级 `_validate_path_template` 严拒格式说明符/转换标记并对齐 4 类路径模板与运行期 `.format()`；收紧 `httpx>=0.27,<1.0`（`2389991`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-rc.3`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-rc.3` 与全部 `markdown-kit` 依赖 `^0.8.1`（含 `table-export`），`mockFetch.ts` 版本升级至 `1.0.0rc3`（`a83b711`） |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0rc3` | 已通过 OIDC 发布 `1.0.0rc3` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0rc3` | 已通过 OIDC 发布 `1.0.0rc3` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0rc3` | 已通过 OIDC 发布 `1.0.0rc3` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0rc3` | 已通过 OIDC 发布 `1.0.0rc3` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0rc3` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0rc3` | 可选 FastAPI 路由子包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0rc3` | SQLAlchemy 三模式适配器与 7 表包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0rc3` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0rc3` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.8.1` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（混合年份表头、`sourceHeader`/`dimensions`/单对象 `series`/`has_data_container`） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.8.1` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.8.1` | 协同生态 L0 MorphDoc SDK（含 `py.typed`、`httpx>=0.27,<1.0`） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `rc` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-rc.3` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-rc.3` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-rc.3` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-rc.3` 生产反哺收口与三矩阵验收摘要

1. **连接池、批量落库与交付隔离**：`LlmRouter` 补齐替换已关闭 `existing` 客户端与跨线程关闭时的 ACM 退栈与 Task 强引用保护；`ToolBatchExecutor` 批内 `tool_results` 单次聚合落库并护住 `CancelledError` 取消前序结果；`AsyncJobManager` 在 `complete_task` 成功后彻底隔离交付卡片异常及停机取消竞态。
2. **存量表、缓存、评测与前端 SDK**：`MappedSqlToolAuditStore` 细化单列非外键整型自增主键判定（优先跳过 `id_codec`）与 `max_scan_rows` 截断上限告警；`BoundedTtlCache` 新增 `sliding_ttl` 与 `evict_under_pressure(..., include_expired, threshold_ratio)`；`agent-eval` 提取模块级 `_validate_path_template` 严拒格式说明符/转换标记并完全对齐 4 模板运行期 `.format()`；`agent-web-core` 统一 O(n) `mergeHeadersCaseInsensitive` 并扩展对称守卫的 `ChartArtifactView` 元字段。
3. **依赖边界与三矩阵隔离实测**：全 7 个含 `httpx` 的 Python `pyproject.toml` 统一收紧 `httpx>=0.27,<1.0`，`agent-plugins` 与 `agent-web-demo` 全量对齐 `markdown-kit@0.8.1`；`/tmp` 干净 `uv` 三套矩阵全绿——矩阵 1（最小生产，16 dists、`httpx==0.29.0`）、矩阵 2（无表微内核，17 dists、`httpx==0.29.0`、并行 2 工具单次批量 `upsert_tool_results` + `AsyncJobManager` 交付卡取消隔离 + `LlmRouter` ACM 退栈）、矩阵 3（全量，33 dists、9 个 `agent-kit` 包 `1.0.0rc3` + `py.typed` + PEP 420 `tidaltolabs.__file__ is None` + 3 个 `markdown-kit` 包 `0.8.1` + `httpx==0.29.0`）。

## 五、兼容垫片（Shims）`1.x` 冻结策略

以下三处重构过渡转发垫片在整个 **`1.x` 主版本周期内保持零报错静默兼容**（最早于 `2.0.0` 移除），接入模式速查表与完整代码片段见 [选型、冻结与迁移指南](MIGRATION.md)：

| 兼容垫片路径（`1.x` 稳定保留） | 推荐规范导入路径 | 说明 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | 需安装 `tidaltolabs-agent-runtime[sqlalchemy]` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | 需安装 `tidaltolabs-agent-plugins[eval]` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `RedisHitlDraftStore` 等） | `tidaltolabs.agent_runtime.hitl_store` | 草案存储已下沉微内核，旧导入零报错兼容 |
