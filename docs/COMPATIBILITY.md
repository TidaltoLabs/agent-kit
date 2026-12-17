# 版本兼容矩阵

最后更新：2026-12-17

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 `v1.0.0-beta.10` 四维正交微内核 `A08`、存量表同构适配器 P0 闭环、双宿主反哺公开契约与 `markdown-kit@0.7.1` 收口）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库收口矩阵（`v1.0.0-beta.10` / `M28`）

| 子仓库 | 层级 | 运行时 | 当前版本 | 主要收口内容 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b10` / `1.0.0-beta.10` | 随 `v1.0.0-beta.10` 全生态严格锁步升版 |
| `agent-llm` | L0 | Python | `1.0.0b10` | `RoutedChatClient.stream(disable_retry=...)`、`decide_via_chat_client`、可选 `client`/`provider`、`http_client_factory` 与多循环并发隔离 `loop_isolated_clients` |
| `safe-sql` | L0 | Python | `1.0.0b10` | 新增 `limit_strip` 词法扫描、`scan_top_level_order_and_limit()` 与 `strip_or_preserve_export_limit()` |
| `agent-core` | L1 | Python | `1.0.0b10` | 依赖下界对齐 `>=1.0.0b10`，全仓锁步升版 |
| `agent-runtime` | L1 | Python | `1.0.0b10`（3 包） | `A08` 四维正交无表微内核拆分出直驱 `TurnRunner` / `EventToFrameMapper` / 窄端口（`TurnContextLoader` / `ToolResultPairingPort` / `EmptyReplyFallbackPort` / `FrameConsumer`）；`sqlalchemy` 修复多行覆写、UTC 时区探测、新增 `ParentJoinSpec` 与 `CompositeAuditStore` |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.10`（2 包） | `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 对齐 `@tidaltolabs/agent-protocol@1.0.0-beta.10` |
| `agent-plugins` | L2 | Python | `1.0.0b10`（2 包） | 补齐 `im` / `safety` / `gateway` 公开契约，[pdf] 收口为 `morphdoc>=0.7.1,<1.0` 薄桥接，[excel] 接入 `safe-sql` `limit_strip`，`agent-eval` 新增 `ChartPlaceholderValidator` 与指标汇总，全下界对齐 `>=1.0.0b10` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.10`（`private`） | 对齐 `@tidaltolabs/agent-*@^1.0.0-beta.10` 与 `markdown-kit@^0.7.1` |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包 + 协同 `markdown-kit` 3 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本（PEP 440） | 说明 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b10` | 已通过 OIDC 发布 `1.0.0b10` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b10` | 已通过 OIDC 发布 `1.0.0b10` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b10` | 已通过 OIDC 发布 `1.0.0b10` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b10` | 已通过 OIDC 发布 `1.0.0b10` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b10` | 四维正交无表微内核主包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.0.0b10` | 可选 FastAPI 路由子包（已通过 OIDC 发布） |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.0.0b10` | SQLAlchemy 三模式适配器与 7 表包（已通过 OIDC 发布） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b10` | 官方 8 大 extras 插件集（随 `v1.0.0-beta.10` 发布） |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.0.0b10` | 独立评测子包（随 `v1.0.0-beta.10` 发布） |
| `markdown-kit/markdown-echarts-py` | `tidaltolabs-markdown-echarts` | `tidaltolabs.markdown_echarts` | `0.7.1` | 协同生态 L0 图表校验与自动推图策略 `TableChartPolicy` |
| `markdown-kit/markdown-mermaid-py` | `tidaltolabs-markdown-mermaid` | `tidaltolabs.markdown_mermaid` | `0.7.1` | 协同生态 L0 Mermaid 清洗与保护工具包 |
| `markdown-kit/morphdoc-py` | `tidaltolabs-morphdoc` | `tidaltolabs.morphdoc` | `0.7.1` | 协同生态 L0 MorphDoc SDK（构造预设、多循环并发隔离与能力探测） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 版本 | `latest` 稳定版本 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.10` | `0.5.1` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.10` | `0.5.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.10` | `0.5.0` |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、`v1.0.0-beta.10`（`M28` / `A08`）核心升级摘要

1. **`agent-runtime` 四维正交无表微内核（`A08`）**：拆分零 Broker / 零 DB 直驱执行核 `TurnRunner`，`TurnLifecycleCoordinator` 退化为 `TurnRunner + RunStreamBroker` 组合壳；新增 `TurnContextLoader`、`ToolResultPairingPort`（HITL C7 兄弟占位补齐与恢复原地覆写）、`EmptyReplyFallbackPort` 与 `EventToFrameMapper` / `subscribe_frames()`，支持 IM 常驻网关与 HTTP SSE 双宿主无摩擦接入。
2. **`agent-runtime-sqlalchemy` 存量表 P0 四项闭环**：根治 `EmbeddedJsonAuditStore` 同 `run_id` 多行误覆写（`base_where` + 主键更新 + `by_alias` + `before_write_json`），增加列时区自适应 naive/aware UTC、外键父子表 `ParentJoinSpec`（含 fail-closed 租户隔离）与 `CompositeAuditStore` 门面。
3. **双宿主反哺闭环与单源架构收口**：清零 `im`/`safety`/`gateway`/`agent-llm` 私有穿透与重放幂等缺口；`agent-plugins[pdf]` 删除重复模型改为薄桥接 `tidaltolabs-morphdoc>=0.7.1,<1.0`；`[excel]` 下沉词法 `LIMIT` 剥离至 `tidaltolabs-safe-sql>=1.0.0b10`；`agent-eval` 收编图表占位校验与汇总报表；`agent-web-demo` 同步消费 `@tidaltolabs/markdown-{mermaid,stream}@^0.7.1` 与 `@tidaltolabs/table-export@^0.7.1`。
