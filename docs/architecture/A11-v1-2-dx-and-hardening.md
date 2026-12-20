---
title: A11 · v1.2.0 架构纯化、横切 Profile、结构化占位与 DX 规格
type: architecture
status: active
arch_id: A11
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[M38-l0-interceptor-pool-safesql-profile-fixtures]]"
  - "[[M39-core-profile-result-kind-facades-testing-cli]]"
  - "[[M40-runtime-timeout-storage-fastapi-and-web-hydrator]]"
  - "[[M41-plugins-isolation-i18n-dispatch-and-eval-fixtures]]"
  - "[[M42-demo-seams-ci-mirror-and-pr-checklist]]"
  - "[[M43-v1-2-redteam-r06-and-rc1-closure]]"
---

# A11 · `v1.2.0` 架构纯化、横切 Profile、结构化占位与 DX 规格

本规格融合 [R05 全景审计报告](../reviews/R05-v1-1-ga-full-audit.md) 与两大真实生产宿主（`huanxi-menagement`、`big-data-project`）的 14 项 `v1.2.0` 演进需求，在严守 **`1.x` 向后兼容、极简生产依赖与 PEP 420 零遮蔽** 前提下，确立 `D41`–`D46` 六项核心决策及跨仓技术契约。

---

## 一、已拍板核心决策（`D41`–`D46`）

| 编号 | 决策项 | 拍板决定 |
| --- | --- | --- |
| **D41** | **HITL `ToolPauseHitl` 占位默认行为** | 全面引入结构化 `ToolResultKind`（`executed`/`hitl_waiting`/`hitl_sibling_skipped`/`cancelled`/`aborted`/`pairing_repaired`）；`BeforeToolHook.ToolPauseHitl` 对暂停工具 `tc.id` 自身默认保持 `v1.1.0-rc.3` 行为（由 `TurnRunner`/`pairing_port` 写 `hitl_waiting` 占位），并在 `LoopConfig` 提供 `emit_hitl_waiting_placeholder: bool = False` 供纯内核宿主按需开启（100% 兼容既有单测）。 |
| **D42** | **`agent-llm` 拦截器与有界多配置路由池** | 在 `RouterOptions` 新增 `interceptors`、`interceptor_error_policy="log"`、`handoff_policy`，于单次发包 attempt 层切入（零拦截器走快路径，`chat-structured-decision` 用 `ContextVar` 传 `parent_call_id`）；新增 `KeyedRouterPool`（`RLock` + 有界 LRU + `lease_count` 租约安全回收 + `aclose_current_loop()`/`aclose()`）。 |
| **D43** | **横切配置收敛（`LocaleProfile` × `SafeSqlProfile` × `AgentKitProfile`）** | `safe-sql` 提供 `SafeSqlProfile`（不触发 `import sqlglot`）；`agent-core` 将 `prompts.py` 升为 `prompts/` 子包并导出 `LocaleProfile`、`AgentKitProfile` 与 `SupportsPromptCatalogBinding`，`AgentRuntimeApp` 向下自动传播至 `OutputRetryPolicy`、子代理 `working_memory`、内置 Hook 与动态回落 `ModeFallbackProfile`；`TurnRunnerConfig` / `CardStreamConfig` / `agent-plugins` 支持随语种切换，显式参数最高优先。 |
| **D44** | **`safe-sql` 泛型透传与运行时存储/HTTP 解耦** | `AllowedTableSpec[TMeta]` / `QueryStaticResult[TMeta]` 增 `meta: TMeta \| None = field(default=None, compare=False, hash=False)`（去掉 `slots=True` 兼容 Python 3.10+）并导出 `StaticCheckErrorCode`；`executor_dialect_name` 探测失败改走安全通用哨兵 `"unknown"` + 显式 `dialect` 优先；新增零云 SDK 硬依赖 `ObjectStorageSqlArtifactStore`；`agent-runtime-fastapi` 抽离 `AgentRuntimeHandlers` 并扩展 `auth_dependency`/`response_wrapper`/7 个 `include_*` 开关。 |
| **D45** | **前端统一历史 Hydrator、随包 Golden Fixtures 与测试双打/迁移 CLI** | `@tidaltolabs/agent-state` 新增 `hydratePersistedTurn` / `normalizePersistedTurnSnapshot` 与 `cloneMutable` / `toMutableChartOption`；`agent-protocol` 随包分发 Golden Fixtures 供 Py/TS/`agent-eval` 共享；新增零依赖 `agent_core.testing`、`agent_runtime.testing.InMemoryTurnPorts` 与纯标准库 `compat_check` CLI + `migration_map.json`。 |
| **D46** | **P2-7 三类编排 Hook 全量纳入与发版节奏** | ① `agent-core` `ToolVisibilityReconciler`/`ProgressiveDisclosureHook` 增 `disclosure_mode` 三档（含 `frozen_prefix_guard`）；② `agent-core/hooks/routing.py` 新增零词表纯协议骨架 `DisambiguationRouterHook`；③ `agent-plugins` 拆分 `SingleAsyncDispatchPerTurnHook`（`dispatch`）与 `AsyncTaskDeliveryCardBridge`（`im`），全部零 `agent-runtime` 依赖；连同 `R05` 1 P0 + 24 P1 一揽子推进 `M38`–`M43`，统一先发 `v1.2.0-rc.1`。 |

---

## 二、跨层依赖与零渗漏拓扑

```mermaid
flowchart TB
    subgraph L0["L0 零业务耦合基座"]
        P["agent-protocol<br/>ToolResultBlock.result_kind<br/>随包 Golden Fixtures"]
        L["agent-llm<br/>LlmCallInterceptor + KeyedRouterPool<br/>HandoffPolicy.for_locale"]
        S["safe-sql<br/>AllowedTableSpec&lt;TMeta&gt;<br/>SafeSqlProfile + StaticCheckErrorCode"]
    end

    subgraph L1["L1 控制平面 · 无表运行时 · 无头前端"]
        C["agent-core<br/>LocaleProfile + AgentKitProfile<br/>SupportsPromptCatalogBinding<br/>语义门面 + testing + compat_check"]
        R["agent-runtime (3 包)<br/>ToolResultUpsertItem.result_kind<br/>timeout_grace_seconds + InMemoryTurnPorts<br/>ObjectStorageSqlArtifactStore + AgentRuntimeHandlers"]
        W["agent-web-core<br/>hydratePersistedTurn + cloneMutable"]
    end

    subgraph L2["L2 官方能力插件与独立评测"]
        PL["agent-plugins<br/>双语 _i18n + Excel SafeSqlProfile<br/>SingleAsyncDispatchPerTurnHook + AsyncTaskDeliveryCardBridge<br/>report 零 agent-runtime 渗漏"]
        EV["agent-eval<br/>共享 Golden Fixtures + evidence.py<br/>revise P0 与进程内富遥测修复"]
    end

    P --> C & R & W & EV
    L --> C & PL & EV
    S -.->|"仅 [excel] extra / 协议鸭子识别"| PL
    C --> R & PL & EV
    R -.->|"仅 [report/excel/scheduler] 懒导入"| PL
```

---

## 三、HITL 结构化占位与恢复覆写时序

```mermaid
sequenceDiagram
    participant K as "agent-core (ToolBatchExecutor)"
    participant S as "agent-runtime (RunnerExecutionSession)"
    participant P as "ToolResultPairingPort"
    participant C as "agent-core (ensure_tool_call_pairing)"

    Note over K,P: "第 1 轮：同批 [c0(已执行), c1(触发 HITL 暂停), c2(未执行兄弟)]"
    K->>S: "persist(c0, result_kind='executed')"
    S->>P: "upsert_tool_results([c0(executed)])"
    K->>S: "persist(c2, result_kind='hitl_sibling_skipped', is_placeholder=True)"
    S->>P: "写入占位标记 c1(hitl_waiting) 与 c2(hitl_sibling_skipped)"

    Note over K,P: "第 2 轮：审批通过恢复执行 c1"
    S->>P: "upsert_tool_results([c1(executed, only_if_placeholder=True)])"
    P-->>S: "库内 c1 为占位态 -> 原地覆写并清标记 -> 返回 True"
    S->>P: "异常重放 c0(only_if_placeholder=True)"
    P-->>S: "库内 c0 为真实结果 -> 拒绝覆写原内容 -> 返回 True"
    C->>C: "读取历史：同 call_id 既有占位又有真结果 -> 择真清旧"
```

---

## 四、通用约束与验证门禁

1. **向后兼容**：严禁删除任何 `v1.1.0` 公开符号、模块路径或参数；`ToolResultBlock.result_kind=None` 时 `exclude_none=True` 字节级零 diff。
2. **依赖红线**：最小生产 5 包零 `sqlalchemy`/`fastapi`/`agent-eval`/`safe-sql` 硬依赖；`agent-plugins` 全部非 runtime 子包导入零加载 `tidaltolabs.agent_runtime`；`tidaltolabs.__file__ is None`。
3. **测试门禁**：每仓单测 + 类型检查 + `lint` + 属性测试（`O4`），跨仓 `version-matrix --strict` + `contract-check` + `test:e2e` + `test:e2e:infra`（真 Redis 7 + 真 PG 16）。
