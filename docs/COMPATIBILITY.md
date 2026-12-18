# 版本兼容矩阵

最后更新：2026-12-18

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-rc.1` 冻结收口与 `markdown-kit@0.7.4` 稳定基线）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-rc.1`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0rc1` / `1.0.0-rc.1` | 补齐 `"sideEffects": false`、`publint` / `attw` 门禁通过与 RC1 全生态锁步升版 |
| `agent-llm` | L0 | Python | `1.0.0rc1` | 保持 `py.typed` 与 `>=1.0.0rc1,<2.0` 主版本上界约束，冻结公开 API |
| `safe-sql` | L0 | Python | `1.0.0rc1` | 保持 `py.typed` 与零强依赖独立 L0 基座 |
| `agent-core` | L1 | Python | `1.0.0rc1` | 内部依赖收紧至 `>=1.0.0rc1,<2.0`，冻结 `AgentRuntimeApp(llm=None)` 与 `GuardAllow.system_prefix_append` 等 1.x API |
| `agent-runtime` | L1 | Python | `1.0.0rc1`（3 包） | `TurnRunOutcome.timed_out` + `TURN_TIMEOUT` 审计与总 deadline；`TurnLifecycleCoordinator.start_turn(timeout_seconds=...)`；`testing.py` 补齐窄端口契约套件；3 包均含 `py.typed` 与 `<2.0` 上界 |
| `agent-web-core` | L1 | Node / TS | `1.0.0-rc.1`（2 包） | 补齐 `"sideEffects": false`、`@tidaltolabs/agent-client` / `@tidaltolabs/agent-state` 依赖统一收口与 `publint` / `attw` 门禁通过 |
| `agent-plugins` | L2 | Python | `1.0.0rc1`（2 包） | PEP 562 缺 extra 统一友好 `ImportError` 指引；`1.x` 兼容垫片 docstring 定稿；内部下界收紧至 `>=1.0.0rc1,<2.0`（保持 `markdown-kit>=0.7.3,<1.0`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-rc.1`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-rc.1` 与 `@tidaltolabs/markdown-*@^0.7.4`，`mockFetch.ts` 能力版本升级至 `1.0.0rc1` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0rc1` | 已通过 OIDC 发布 `1.0.0rc1` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0rc1` | 已通过 OIDC 发布 `1.0.0rc1` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0rc1` | 已通过 OIDC 发布 `1.0.0rc1` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0rc1` | 已通过 OIDC 发布 `1.0.0rc1` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0rc1` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0rc1` | 可选 FastAPI 路由子包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0rc1` | SQLAlchemy 三模式适配器与 7 表包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0rc1` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0rc1` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.7.4` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（含 `max_series` 优先级边界文档） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.7.4` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.7.4` | 协同生态 L0 MorphDoc SDK（补齐 `py.typed`，支持 `http_limits` 与 `verify`） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `rc` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-rc.1` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-rc.1` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-rc.1` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-rc.1` API 冻结与工程收口摘要

1. **运行态超时可观测与窄端口契约套件**：`TurnRunOutcome` 新增 `timed_out: bool = False`，`timeout_seconds` 按统一总 deadline 覆盖 `prepare_turn` + 执行流并审计 `"TURN_TIMEOUT"`；`TurnLifecycleCoordinator.start_turn()` 对齐 `timeout_seconds` 与 `AgentContext` 注解；`tidaltolabs.agent_runtime.testing` 补齐 `assert_turn_context_loader_contract`、`assert_tool_result_pairing_port_contract`、`assert_empty_reply_fallback_port_contract`。
2. **包边界、Tree-shaking 与 PEP 561 完备**：Python 全 9 包统一内部分发约束 `>=1.0.0rc1,<2.0` 且全部打包 `py.typed`（PEP 420 `tidaltolabs.__file__ is None`）；`agent-plugins` PEP 562 `__getattr__` 对缺失可选 extra 抛出带安装命令的友好 `ImportError`；npm 全 3 包声明 `"sideEffects": false` 并通过 `publint` / `attw`。
3. **跨仓协同与文档冻结**：全生态与 `TidaltoLabs/markdown-kit@0.7.4` 协同验证闭环（`agent-plugins` 保持 `>=0.7.3,<1.0`）；[选型、冻结与迁移指南](MIGRATION.md) 固化接入模式、`LlmRouter` 连接池与系统提示词优先级速查表、`1.x` 兼容垫片策略与存量库实战示例。

## 五、兼容垫片（Shims）`1.x` 冻结策略

以下三处重构过渡转发垫片在整个 **`1.x` 主版本周期内保持零报错静默兼容**（最早于 `2.0.0` 移除），接入模式速查表与完整代码片段见 [选型、冻结与迁移指南](MIGRATION.md)：

| 兼容垫片路径（`1.x` 稳定保留） | 推荐规范导入路径 | 说明 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | 需安装 `tidaltolabs-agent-runtime[sqlalchemy]` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | 需安装 `tidaltolabs-agent-plugins[eval]` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `RedisHitlDraftStore` 等） | `tidaltolabs.agent_runtime.hitl_store` | 草案存储已下沉微内核，旧导入零报错兼容 |
