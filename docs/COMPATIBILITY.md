# 版本兼容矩阵

最后更新：2026-12-19

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0` 正式版 GA 与 `markdown-kit@0.8.1` 协同基线）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0` 正式版 GA）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0` | 正式版 GA（tag `983da7d`，文档校准 `9cb79e7`），冻结 SSE v1 19 帧与 LT 12 态公开契约及 `"sideEffects": false` |
| `agent-llm` | L0 | Python | `1.0.0` | 正式版 GA（tag `75c319f`，文档校准 `4c5e1e5`），保留 `LlmRouter` 协同池化、`aclose_current_loop()`、跨线程 ACM 退栈与 `httpx>=0.27,<1.0` |
| `safe-sql` | L0 | Python | `1.0.0` | 正式版 GA（tag `4c7be8e`，文档校准 `b082a61`），保持 `py.typed` 与零强依赖独立 L0 基座 |
| `agent-core` | L1 | Python | `1.0.0` | 正式版 GA（tag `f0d1916`，文档校准 `276e517`），内部依赖下界 `>=1.0.0,<2.0`，保留 `ToolBatchExecutor` 批量落库与 `CancelledError` shield 护栏 |
| `agent-runtime` | L1 | Python | `1.0.0`（3 包） | 正式版 GA（tag `9a43d9c`，文档校准 `2280408`），保留交付卡取消隔离、单列非外键自增主键判定与 `max_scan_rows=5000` 截断告警；修复 Python 3.10 `asyncio.TimeoutError` 测试兼容 |
| `agent-web-core` | L1 | Node / TS | `1.0.0`（2 包） | 正式版 GA（tag `32d6d6b`，文档校准 `a093fa3`），内部依赖 `^1.0.0` 与 `"sideEffects": false`，保留 `mergeHeadersCaseInsensitive` 与 `ChartArtifactView` 对称守卫 |
| `agent-plugins` | L2 | Python | `1.0.0`（2 包） | 正式版 GA（tag `90794bc`，文档/解包卫生校准 `41df50e`），内部依赖 `>=1.0.0,<2.0`、`markdown-kit>=0.8.1,<1.0`；`RemoteSseEvalRunner` 与 `RemoteHttpSseEvalTransport` 共享 `_validate_path_template`（`main` 已补齐 `{{literal}}` 对称解包） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0`（`private`） | 正式版 GA（tag `a2f26b0`，文档校准 `46b2cec`），对齐 `@tidaltolabs/agent-*@^1.0.0` 与全部 `markdown-kit` 依赖 `^0.8.1`，`mockFetch.ts` 版本升级至 `1.0.0` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0` | 已通过 OIDC 发布正式版 `1.0.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0` | 已通过 OIDC 发布正式版 `1.0.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0` | 已通过 OIDC 发布正式版 `1.0.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0` | 已通过 OIDC 发布正式版 `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0` | 可选 FastAPI 路由子包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0` | SQLAlchemy 三模式适配器与 7 表包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.8.1` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（混合年份表头、`sourceHeader`/`dimensions`/单对象 `series`/`has_data_container`） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.8.1` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.8.1` | 协同生态 L0 MorphDoc SDK（含 `py.typed`、`httpx>=0.27,<1.0`） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `latest` 正式版本 | 历史预发布通道 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0` | `rc: 1.0.0-rc.3` / `beta: 1.0.0-beta.12` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0` | `rc: 1.0.0-rc.3` / `beta: 1.0.0-beta.12` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0` | `rc: 1.0.0-rc.3` / `beta: 1.0.0-beta.12` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0` GA 验收与纯稳定版三矩阵实测摘要

1. **三方宿主签字**：`huanxi-menagement`、`big-data-project` 与 `MorphDoc` 已完成 `v1.0.0-rc.3` / `0.8.1` 全量验收并签字确认 Go for `v1.0.0`（`markdown-kit@0.8.1` 与 `morphdoc-server@0.8.1` 同步正式封板）。
2. **GA 卫生收口**：`RemoteSseEvalRunner` 与 `RemoteHttpSseEvalTransport` 共享 `_validate_path_template` 完成对称构造期路径模板校验；修复 `agent-eval` 测试 PEP 701 嵌套引号 f-string 与 `agent-runtime` 测试 `asyncio.TimeoutError` 兼容性，`agent-runtime` 与 `agent-plugins` `CI main`（Python 3.10/3.11/3.12）全部绿灯通过。
3. **纯稳定版三矩阵隔离实测（不带 `--prerelease` 开关）**：
   - **矩阵 1（最小生产）**：16 dists、`httpx==0.29.0`、PEP 420 干净、零重扩展、`BoundedTtlCache(sliding_ttl=True)` 通过；
   - **矩阵 2（无表微内核）**：17 dists、`httpx==0.29.0`、零 `sqlalchemy`/`fastapi`，并行 2 工具单次批量 `upsert_tool_results`、`AsyncJobManager` 交付卡取消隔离与 `LlmRouter` ACM 退栈通过；
   - **矩阵 3（全量）**：33 dists，9 个 `agent-kit` 包 `1.0.0` + `py.typed` + PEP 420 `tidaltolabs.__file__ is None` + 3 个 `markdown-kit` 包 `0.8.1` + `httpx==0.29.0` + `redis==8.2.1`（零预发布泄漏），`RemoteSseEvalRunner`/`RemoteHttpSseEvalTransport` 模板拒绝与 `MappedSqlToolAuditStore` 单列自增主键/`max_scan_rows=2` 全部通过。

## 五、兼容垫片（Shims）`1.x` 冻结策略

以下四处重构过渡转发垫片在整个 **`1.x` 主版本周期内保持零报错静默兼容**（最早于 `2.0.0` 移除），接入模式速查表与完整代码片段见 [选型、冻结与迁移指南](MIGRATION.md)：

| 兼容垫片路径（`1.x` 稳定保留） | 推荐规范导入路径 | 说明 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | 需安装 `tidaltolabs-agent-runtime[sqlalchemy]` |
| `tidaltolabs.agent_runtime.fastapi` | `tidaltolabs.agent_runtime_fastapi` | 需安装 `tidaltolabs-agent-runtime[fastapi]` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | 需安装 `tidaltolabs-agent-plugins[eval]` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `RedisHitlDraftStore` 等） | `tidaltolabs.agent_runtime.hitl_store` | 草案存储已下沉微内核，旧导入零报错兼容 |
