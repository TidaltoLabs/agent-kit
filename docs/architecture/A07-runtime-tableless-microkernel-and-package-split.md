---
title: A07 · 运行时无表微内核、单仓多包拆分与双宿主反哺内收规格（v1.0.0-beta.9）
type: architecture
status: active
constraints: C55-C60
updated: 2026-12-17
related:
  - "[[ROADMAP]]"
  - "[[A06-runtime-broker-chunker-isomorphism-and-lockstep]]"
---

# A07 · 运行时无表微内核、单仓多包拆分与双宿主反哺内收规格（`v1.0.0-beta.9`）

> 本规格确立 `TidaltoLabs/agent-kit` `v1.0.0-beta.9`（及前置协同基座 `TidaltoLabs/markdown-kit` `v0.7.0`）的核心架构演进：将 `agent-runtime` 拆解为「无表微内核 + 持久化同构适配 + 可选 FastAPI 路由」单仓 3 包，将 `agent-eval` 从 `agent-plugins` 剥离为单仓 2 包，全面内收两大生产宿主（`huanxi-menagement` 与 `big-data-project`）暴露出的跨层缺口、性能缺陷与工程高频抽象。

---

## 一、核心动机（双宿主实证）

1. **全托管 7 表 ORM 在成熟宿主 0% 落地**：`huanxi-menagement` 将 `agent-runtime` 列为幽灵依赖，`big-data-project` 弃用全部 7 张 `agent_*` 表并重写 989 行端口适配器——因为宿主已有业务主键（UUID/BigInteger）、软删除/软翻转裁剪、群聊无属主与单账本 JSONB 设计。
2. **超级插件仓耦合过重**：`agent-plugins`（15,322 行）顶层硬依赖 `agent-runtime` 且捆绑 4,188 行离线评测框架 `eval/`，又内嵌本属运行时的分布式 `HitlDraftStore`（Redis Lua）。
3. **跨层断层与私有穿透**：`agent-core` 主循环丢失 `agent-llm` 思考签名；`huanxi` 被迫访问 8 处私有属性；`big-data` 被迫对 SSE 帧做三重编解码、用 `WeakMap` 投影 `TurnViewState` 并手工自增错误帧 `seq`；`agent-web-demo` 自身未跑通 `markdown-kit` 真实可视化渲染。

---

## 二、新增全局强制约束（`C55`–`C60`）

| 编号 | 约束名称与硬性要求 | 类型 |
| --- | --- | --- |
| **C55** | **无表微内核与细粒度微端口契约**：`tidaltolabs-agent-runtime` 保持零数据库 ORM、零 Web 框架强依赖；仅依赖 `TurnHistoryPort` + `RunStreamBroker` + 可选 `AuditSink` 即可通过 `TurnLifecycleCoordinator` 完整运行，`AgentSessionService` 退为全端口门面。`HitlDraftStore`/`RedisHitlDraftStore` 下沉至 `agent-runtime`；`BackgroundTaskPool` 支持 `CredentialProvider` 凭据续签钩子；提供 `testing` 契约合规自检套件 `verify_*_contract`。 | 架构 / 解耦 |
| **C56** | **单仓多发行包与持久化/Web 契合边界**：`repos/agent-runtime` 同仓产出 `tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-sqlalchemy`、`tidaltolabs-agent-runtime-fastapi`（3 包统一 `1.0.0b9`）；`repos/agent-plugins` 同仓产出 `tidaltolabs-agent-plugins` 与 `tidaltolabs-agent-eval`（2 包统一 `1.0.0b9`），且 `agent-plugins` 解除对 `agent-runtime` 的顶层硬依赖（按需移入 `[scheduler]`/`[report]`/`[excel]` extras）。全部包遵循 PEP 420 原生命名空间包且共存无遮蔽。 | 架构 / 发布 |
| **C57** | **存量自有表三模式同构适配与可裁剪规范套表**：`agent-runtime-sqlalchemy` 通过 `SessionProvider` 反转事务所有权，支持模式 A（`TableMappingSpec` 声明式单表映射）、模式 B（`EmbeddedJsonAuditStore` JSONB 内嵌映射）与模式 C（`MessageCodecAdapter` 异构投影编解码）；`build_agent_tables(include=...)` 支持全 7 表或按表子集建表，且默认套表复用模式 A 映射底座。 | 持久化 / 同构 |
| **C58** | **L0 契约保真与 `agent-llm` / `safe-sql` 工程加固**：`CanonicalMessage` 落库兼容 `extra="ignore"`；`agent-core` `CallLlmPhaseHandler` 必须收集并重放 `thinking_signature` / `thought_signatures` 与来源模型；`agent-llm` 修复 `generationConfig` 残留与 `ToolCallAccumulator` 重复 `name` 拼接、剥离日期后缀避免 32K 窗口退化、对齐流式 `reasoning_fallback_into_content`、提供 `DynamicConfigLlmRouter` / 调用审计 / 截断翻倍重试 / `ephemeral_client`；`safe-sql` 实现表作用域列校验、数组参数与方言布尔渲染。 | 正确性 / 安全 |
| **C59** | **L1–L2 控制平面与插件反哺契约**：`ToolRegistry` 公开 `__len__`/`tool_names`/`list_specs`；HITL 暂停占位改用结构化元数据且内核自动补全 sibling `tool_calls`；`GuardAllow` 支持 `override_history`/`truncate_history`；`SchemaValidateAndRepairHook` 支持 `strip_optional_nulls=True`；`ToolResult` 支持 `extras` 与 `ToolShortCircuitOk`；`ContextGovernance` 提供 `prefix_cache_safe` 与 `JsonEnvelopeTruncator`；`DecisionPipeline.register()` 未匹配 Hook 协议立即抛 `TypeError`；`safety` 默认扫描 `hitl_resolution` 全文本并公开 `extract_window_batches()`；`im`/`gateway` 公开状态属性、泛型 `MonotonicWatermarkStore[K, V]` 与 `preserve_first_over_on_replay`。 | 工程 / 安全性 |
| **C60** | **前端强健性与 `markdown-kit@0.7.0` 跨生态真闭环**：`agent-client` 增加 SSE 心跳看门狗 `idleTimeoutMs` 与延迟绑定 `globalThis.fetch`；`agent-state` 解耦 `AgentClient` 具体类并新增 `applyClientError(state, err)`；`agent-plugins[pdf]` 复用下沉后的 `morphdoc-py>=0.7.0` 并合并报告围栏状态机（含 `mmd`）；`agent-web-demo` 升级消费 `@tidaltolabs/markdown-stream/chat`、`markdown-echarts`、`markdown-mermaid`、`markdown-themes`、`table-export`，完成端到端真实富媒体渲染。 | 前后端协同 |

---

## 三、已落定架构决策（`D23`–`D27`）

| 编号 | 决策事项 | 拍板决定 | 承担的代价与约束 |
| --- | --- | --- | --- |
| **D23** | 拆分后包的仓库组织形式 | 沿用现有子仓库，采用 **`uv` workspace 单仓多发行包**（`packages/*`），不新增 Git 子模块 | 升级总仓 `version-matrix.mjs`/`check.mjs` 与子仓 CI/Release workflow 支持多包构建与共存校验；新发行包需配置 PyPI OIDC |
| **D24** | `agent-runtime` 无表微内核边界 | 拆出独立 `tidaltolabs-agent-runtime-sqlalchemy` 与 `tidaltolabs-agent-runtime-fastapi`，主包仅留微端口、`Coordinator`、Broker、`TaskPool`、`HitlDraftStore`、`Scheduler` 与契约测试库 | 既有直连 `tidaltolabs.agent_runtime.sqlalchemy/fastapi` 的消费方需安装对应子包（主包按需保留薄兼容引导） |
| **D25** | `agent-eval` 剥离策略 | 从 `agent-plugins` 独立为 `tidaltolabs-agent-eval`（同仓 `packages/agent-eval`），零 `agent-runtime` 强依赖 | 宿主生产镜像不再误带 4,188 行评测代码；CI/评测脚本改引 `tidaltolabs-agent-eval` |
| **D26** | `HitlDraftStore` 与 `MorphdocClient` 策略归属 | `HitlDraftStore`/`RedisHitlDraftStore` 下沉至 `agent-runtime`；`locked_theme`/深合并下沉至 `morphdoc-py` | `agent-plugins` 保留薄兼容导入，删除重复 300+ 行镜像壳与直写 Redis Lua 脚本 |
| **D27** | 跨生态 `markdown-kit` 版本对齐 | 直接对齐 `markdown-kit v0.7.0`（主题包 17→2 合并、分页包 4+1 合 1、Mermaid 4 归 1、`/chat` 中层组合导出） | `agent-plugins` 声明 `>=0.7.0,<1.0`，`agent-web-demo` 升级至 `@tidaltolabs/*@^0.7.0` |
