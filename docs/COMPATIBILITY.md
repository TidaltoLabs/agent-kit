# 版本兼容矩阵

最后更新：2026-12-19

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-rc.2` 生产反哺收口与 `markdown-kit@0.8.0` 协同基线）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-rc.2`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0rc2` / `1.0.0-rc.2` | 锁步升版至 `1.0.0-rc.2`（`6a62f61`），保持 19 帧与 12 态契约及 `"sideEffects": false` |
| `agent-llm` | L0 | Python | `1.0.0rc2` | `LlmRouter(http_client_factory=..., loop_isolated_clients=True)` 协同池化、并发 `reload()` 二次校验与提前关闭 `_client_exit_cbs` 退栈清理（`c9c81d3`） |
| `safe-sql` | L0 | Python | `1.0.0rc2` | 锁步升版至 `1.0.0rc2`（`a4ed902`），保持 `py.typed` 与零强依赖独立 L0 基座 |
| `agent-core` | L1 | Python | `1.0.0rc2` | `SubagentRunner(..., loop_config=...)` 完整透传且不被旧独立参数默认值覆写，内部下界 `>=1.0.0rc2,<2.0`（`a2919be`） |
| `agent-runtime` | L1 | Python | `1.0.0rc2`（3 包） | `ToolResultUpsertItem` + 可选批量 `upsert_tool_results`；`sanitize_tool_audit(post_sanitizer=...)`；`ArtifactStore.delete(expected_owner_id=...)`；`AsyncJobManager` 交付/失败/错误格式化钩子；`verify_artifact_store_contract` 与 `assert_tool_result_pairing_port_batch_contract`；`sqlalchemy` 的 `try_encode_owner` Fail-Closed、`post_sanitizer`/`row_enricher`、自增 PK 跳过 `audit_uid`、有界窗口 + tie-breaker 与 `mode_column` 回填（`27986d9`） |
| `agent-web-core` | L1 | Node / TS | `1.0.0-rc.2`（2 包） | `turn-reducer` 同 `runId` 续流保留 `phase`/`transitions` 与 `runStartedExtra`（终态防回退）；`chart` 推进 `streaming`；导出 `ACTIVE_TASK_STATUSES` 且覆写联动轮询；`StartTurnBaseRequest` + `StartTurnRequest` 开放扩展与大小写不敏感请求头覆写（`8be67fa`） |
| `agent-plugins` | L2 | Python | `1.0.0rc2`（2 包） | `im.feishu` `Mapping`/`tuple` 递归净化与 `deliver_final_card_reply` `card_transform`/`neutralize_mentions`；`BoundedTtlCache` 热配置与 `protect_recent` 驱逐；`markdown-kit` 下界对齐 `>=0.8.0,<1.0`；`agent-eval` 两段式/信封解包/富 SSE/高危 `<f>` 拦截 + `reject_formula_elements` + `rels` 路径规范化（`85840f9`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-rc.2`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-rc.2` 与 `@tidaltolabs/markdown-*@^0.8.0` / `table-export@^0.8.0`，`mockFetch.ts` 版本升级至 `1.0.0rc2`（`9eee71b`） |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 420） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0rc2` | 已通过 OIDC 发布 `1.0.0rc2` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0rc2` | 已通过 OIDC 发布 `1.0.0rc2` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0rc2` | 已通过 OIDC 发布 `1.0.0rc2` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0rc2` | 已通过 OIDC 发布 `1.0.0rc2` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0rc2` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0rc2` | 可选 FastAPI 路由子包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0rc2` | SQLAlchemy 三模式适配器与 7 表包（含 `py.typed`，已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0rc2` | 官方 8 大 extras 插件集（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0rc2` | 独立评测子包（已通过 OIDC 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.8.0` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy`（`is_all_zero_option` 扩展 `dataset.source`/`links`/`treat_empty_as_zero`） |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.8.0` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.8.0` | 协同生态 L0 MorphDoc SDK（含 `py.typed`、`http_limits` 与 `verify`） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `rc` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-rc.2` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-rc.2` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-rc.2` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-rc.2` 生产反哺收口与三矩阵验收摘要

1. **连接池、子代理与飞书交付增强**：`LlmRouter` 打通 `http_client_factory` + `loop_isolated_clients=True` 协同池化与并发 `reload()` 二次校验；`SubagentRunner` 完整支持 `loop_config` 透传；`deliver_final_card_reply` 补齐 `neutralize_mentions` 与 `card_transform`；`BoundedTtlCache` 补齐热配置、显式过期清理与 `protect_recent` 压力驱逐。
2. **微内核、存量表与评测加固**：`TurnRunner` 支持可选批量 `upsert_tool_results`；`ArtifactStore.delete` 补齐 `expected_owner_id`；`MappedSqlToolAuditStore` 与 `EmbeddedJsonAuditStore` 补齐 `try_encode_owner` Fail-Closed、`post_sanitizer`/`row_enricher`、自增 PK 跳过 `audit_uid`、有界窗口 + tie-breaker 与 `mode_column` 回填；`agent-eval` 补齐两段式/`verify`/信封解包/高危 `<f>` 公式拦截（默认放行常规 `SUM()`，提供 `reject_formula_elements`）与 `rels` `posixpath.normpath` 规范化。
3. **跨仓协同与后续备注**：`agent-plugins` 已全面对齐 `markdown-kit>=0.8.0,<1.0`；因 `tidaltolabs-markdown-echarts==0.8.0` 的 `is_all_zero_option` 对含字符串+年份数字的混合二维表头返回 `False`，`report/postprocess.py` 暂保留「先调上游、False 再走本地兜底」双保险，计划在 `markdown-kit 0.8.1` 收口。

## 五、兼容垫片（Shims）`1.x` 冻结策略

以下三处重构过渡转发垫片在整个 **`1.x` 主版本周期内保持零报错静默兼容**（最早于 `2.0.0` 移除），接入模式速查表与完整代码片段见 [选型、冻结与迁移指南](MIGRATION.md)：

| 兼容垫片路径（`1.x` 稳定保留） | 推荐规范导入路径 | 说明 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | 需安装 `tidaltolabs-agent-runtime[sqlalchemy]` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | 需安装 `tidaltolabs-agent-plugins[eval]` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `RedisHitlDraftStore` 等） | `tidaltolabs.agent_runtime.hitl_store` | 草案存储已下沉微内核，旧导入零报错兼容 |
