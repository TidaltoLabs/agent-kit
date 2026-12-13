# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。

## 一、子仓库基线指针

> 当前处于 **L0/L1 核心积木底座与 L2 官方插件能力全面升级完成（`agent-protocol` 升 `v0.5.0`、`agent-llm` 升 `v0.3.0`、`agent-core` 升 `v0.7.0`、`agent-plugins` 升 `v0.6.0`；`agent-runtime` / `agent-web-core` 保持 `v0.4.0`，`agent-web-demo` 保持 `v0.3.0`，`safe-sql` 保持 `v0.1.0`）**。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定提交 | 标签 / 描述 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | 已发版（`v0.5.0`） | `2923250b3a1649a8d93f29310c5989babcf70a55` | `v0.5.0` | 新增 `StepStartPayload.hidden` 与 `is_meta` / `isMeta` 终端展示契约、第 18 类开放事件 `custom_artifact`、动态表单 `HitlFormField` 与轮次/工具双审计记录 |
| `agent-llm` | L0 | Python | 已发版（`v0.3.0`） | `5d02626350dedd4fb2d60a09cc6f8c26b026c5c4` | `v0.3.0` | 对标 `pi-ai` 通用对接底座：新增 `ModelCapabilityRegistry` 声明式能力表、家族思考参数投影与 `strip_thinking_keys`、`audio`/`file` 多模态块、`prepare_handoff_messages` 跨模型无损切换及 `LlmRouter` 运行时选型/切槽 API |
| `safe-sql` | L0 | Python | 已发版（`v0.1.0`） | `2f246e9eefa52b683a7c03053f0c1490f0abf035` | `v0.1.0` | 多方言只读 SQL AST 守卫、自愈提示与标识符安全引用零业务状态库 |
| `agent-core` | L1 | Python | 已发版（`v0.7.0`） | `10f8d19de5814d9a6288f9c5ea4134a2403d0b44` | `v0.7.0` | 渐进式 Pack 披露（`initial_packs`/`refresh_tools` + KV 锁）、`before_step`/`on_step_persisted`、协议级 `ensure_tool_call_pairing` 与安全超窗裁剪、`DeclarativePackRouterHook`、`ToolSpec` 展示契约、不可信文本围栏（`sanitizer`）、入参 `SchemaValidateAndRepairHook` 及中文语种/完成态出口守卫 |
| `agent-runtime` | L1 | Python | 已发版（`v0.4.0`） | `7b1fcbd18369e63e77bf3fc0d53e1b769be8cb72` | `v0.4.0` | `AuditStore` / `InMemoryAuditStore`、可选 `sqlalchemy` 7 张标准化套表（独立版本账本 + `make_alembic_include_object` 零冲突守卫）、`turnSnapshot` 落库与全套 FastAPI 端点 |
| `agent-web-core` | L1 | Node / TS | 已发版（`v0.4.0`） | `cfede836747a03a34c6cc988770275be7149a238` | `v0.4.0` | `streamTurnDirect`、会话 CRUD、`/audits/*` 客户端、不可变引用缓存控制器（原生兼容 React 18/19 `useSyncExternalStore`）、`ConversationSessionController` |
| `agent-plugins` | L2 | Python | 已发版（`v0.6.0`） | `df999e3d7715966790f2355c4524b018ef90fcfa` | `v0.6.0` | 新增 `[im]` 过程卡片流式投影（飞书 Schema 2.0 净化与无损分页）、`[gateway]` 幂等日配额/并发闸/去抖批处理/心跳占用，及增强 `[eval]` 规则引擎/LLM 评审/配对对比/覆盖门禁，对齐 `protocol>=0.5.0`、`llm>=0.3.0`、`core>=0.7.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | 已就绪（`v0.3.0`） | `23b7d8e8f861f74e1af1d22feb6afd38f5989f9c` | `v0.3.0 (private)` | 不发包的跨框架搭积木参考工程：演示 `custom_artifact`、动态表单 HITL、`TurnSnapshot` 历史水合、双审计看板与 React `useSyncExternalStore` 示例 |

## 二、公开与规划 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前版本 | 状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `0.5.0` | `v0.5.0` 已发布 PyPI（OIDC） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `0.3.0` | `v0.3.0` 已发布 PyPI（OIDC） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `0.1.0` | `v0.1.0` 已发布 PyPI（OIDC） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `0.7.0` | `v0.7.0` 已发布 PyPI（OIDC） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `0.4.0` | `v0.4.0` 已发布 PyPI（OIDC） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `0.6.0` | `v0.6.0` 已发布 PyPI（OIDC） |

## 三、公开与规划 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前版本 | 状态 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `0.5.0` | `v0.5.0` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-client` | `0.4.0` | `v0.4.0` 已发布 npm（OIDC） |
| `agent-web-core` | `@tidaltolabs/agent-state` | `0.4.0` | `v0.4.0` 已发布 npm（OIDC） |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐说明

- Python 侧 `agent-protocol@0.5.0`、`agent-llm@0.3.0`、`agent-core@0.7.0`、`agent-plugins@0.6.0`、`agent-runtime@0.4.0`、`safe-sql@0.1.0` 已全部通过公共 PyPI OIDC 溯源发布并完成单测与无强依赖冒烟校验；其中 `agent-core@0.7.0` 与 `agent-plugins@0.6.0` 均已锁定对齐 `tidaltolabs-agent-protocol>=0.5.0` 与 `tidaltolabs-agent-llm>=0.3.0`（`agent-plugins` 同步对齐 `tidaltolabs-agent-core>=0.7.0`）。
- Node 侧 `@tidaltolabs/agent-protocol@0.5.0` 已通过 npm OIDC 发布，并与 `@tidaltolabs/agent-{client,state}@0.4.0`、`TidaltoLabs/markdown-kit`（含 `@tidaltolabs/markdown-stream@0.2.0` 等全系列 npm OIDC 包）及 `morphdoc-server@0.5.0` 保持正交兼容。
