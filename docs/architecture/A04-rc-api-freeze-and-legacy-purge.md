---
title: A04 · RC API 预冻结与全生态旧兼容清扫架构规格（v1.0.0-beta.6）
type: architecture
status: active
constraints: C34-C40
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
  - "[[A03-llm-model-adaptation-and-assembly]]"
---

# A04 · RC API 预冻结与全生态旧兼容清扫架构规格（`v1.0.0-beta.6`）

> 本规格冻结 `TidaltoLabs/agent-kit` 进入 `1.0.0-rc.1` 之前最后一个打磨轮次（`v1.0.0-beta.6`）的 API 清洗边界与架构定型约束，对应工程里程碑 `M12`–`M15`。

---

## 一、背景与清扫原则

经过 `beta.1`–`beta.5` 连续 5 个预发布轮次的真 LT 重构与生产验证，系统主骨架已稳固，但在全生态 8 个仓库的深水区仍存在两类影响 `1.0.0` 长期演进的债务：

1. **`0.x -> 1.0` 过渡期兼容垫片与双轨机制**：如 `EvidenceTablePayload.spaceCode`、`metadata.candidates`、`GuardSource` 8 个旧别名、`TaskStatus="pending"`、TS 端局部 `snake_case` 线缆补丁、`sync_packs_and_extra_metadata`、`AgentLoopEngine`、`RedisRawStreamBroker`、`AuditHook` 5 参旧签名、`compaction.py` `dict` 双轨、Schema v1->v2 迁移及多处 `inspect.signature`/`getattr` 探测；
2. **魔法键与跨包私有穿透**：`AgentContext.metadata` / `extras` 中存在 17 个非结构化魔法键（含 2 个死键）、`agent-core` 跨包读 `LlmRouter._slot_overrides`、`agent-runtime` 跨包读 `ToolRegistry._audit_listeners`、`plugins` 与前端直接读取 `_turn_id` / `_is_cancelled` / 强转未在协议声明的字段。

遵循「**切 1.0 就切得干脆果敢，不让 0.x 兼容债务冻结进 1.0 Public API**」的原则，定义架构约束 **`C34`–`C40`**。

---

## 二、新增全局强制约束（`C34`–`C40`）

| 编号 | 约束名称与硬性要求 | 类型 |
| --- | --- | --- |
| **C34** | **零魔法键与强类型运行态上下文**：`AgentContext` 与 `TurnSpec`/`TurnState` 为运行态数据的唯一强类型真源；禁止内核/运行时/插件在 `ctx.metadata` 或 `ctx.extras` 读写 `_is_cancelled`、`_turn_id`、`_active_mode_spec`、`_context_window` 等魔法键；彻底移除 `TurnState.sync_packs_and_extra_metadata()` 双轨同步。 | 工程 |
| **C35** | **零跨包私有属性穿透 & `resolve_context_window` 一等化**：`agent-llm` 的 `ModelSpec.context_window`/`max_output_tokens` 默认为 `None`（消除 `128_000`/`16_384` 魔数），`WindowSource` 含 `"explicit"`，`LlmRouter` 暴露 `resolve_context_window()` 与 `list_slots()`；`ToolRegistry` 暴露 `add_audit_listener(..., key=...)`；严禁 `agent-core`/`agent-runtime` 访问 `_slot_overrides`、`_audit_listeners`、`_cfg`、`_pipeline`。 | 工程 |
| **C36** | **`StateReconciler` 强契约与二趟有界收敛**：`StateReconciler` 协议显式声明 `name: str`、`order: int`、`failure_policy: FailurePolicy` 及标准槽位常量（`10/20/30/40/50/60`）；`ReconcileResult` 移除死字段 `extra_messages` 并新增 `requeue: bool = False`，`_reconcile_all` 在 `max_reconcile_passes = 2` 上限内支持再收敛，消除水平扩展顺序盲区。 | 工程 |
| **C37** | **瞬态控制提示零历史残留**：`TurnState` 维护每步重置的 `ephemeral_tail_messages`；`BudgetNudgeReconciler` 等瞬态控制信号只写入该尾部投影并在 `CallLlmPhaseHandler` 发包瞬间拼接，严禁污染持久化 `state.messages` 或破坏前缀 KV 缓存。 | 工程 |
| **C38** | **分布式异步载荷暂存端口**：抽象异步双方法接口 `DispatchPayloadStore`（`stash` / `pop`），由 `agent-core` 提供带 TTL+锁的 `InMemoryDispatchPayloadStore`，`agent-runtime` 提供基于 Redis `SET EX` + 原子消费的 `RedisDispatchPayloadStore`，替代进程内静态 `OrderedDict`。 | 工程 |
| **C39** | **L0 协议单一 `camelCase` 与无 0.x 别名基线**：`agent-protocol` 确立 SSE v1 线缆严格 `camelCase`；`SnapshotStepRecord` 双端补齐 `toolCallId`/`parentStepId`/`subagentId`/`subagentTitle`；`HitlResolution` 双端沉淀进 `agent-protocol` 并统一显式 `HitlAction`；砍除 `spaceCode`、`metadata.candidates`、`GuardSource` 8 旧别名、`TaskStatus="pending"`、`safe-sql` 默认 `"lakehouse"` 目录与前端旧 `phase` 推导；内核与插件 `telemetry` 统一 `camelCase`。 | 客观 / 工程 |
| **C40** | **RC 冻结级 Public API 表面与唯一运行时栈**：清空全仓 `__all__` 中全部 `_` 私有符号与僵尸类/死导出（移除 `AgentLoopEngine`/`engine.py`、`RedisRawStreamBroker`/`raw_broker.py`、`*Compat` 僵尸 dataclass、`AuditHook`/`set_audit_hook`、`allow_fallback_on_error`、`compaction` 0.x `dict` 双轨、热路径/过渡期 `inspect.signature` 探测）；`agent-runtime` SQLAlchemy Schema 压平为单一 1.0 基线 `v1` 并去除冗余索引 `ix_{prefix}msg_conv_task`；`tool_batch.py` 短路审计补齐 `TextSanitizer` 脱敏。 | 工程 |

---

## 三、架构演进总览

```mermaid
flowchart TB
    subgraph L0["Wave 1 · L0 基座清扫与能力升格 (1.0.0b6)"]
        P["agent-protocol (Py+TS)\n单一 camelCase / SnapshotStepRecord +4 字段\nHitlResolution 统一 / 删 spaceCode·candidates·旧别名"]
        L["agent-llm\nModelSpec 窗口改 None / resolve_context_window()\nlist_slots() / 公开 Routed*Client / 删 *Compat·qwen_vllm·_build_body"]
        S["safe-sql\ncheck_query_static 默认 default_catalog=None"]
    end

    subgraph L1["Wave 2 · L1 LT 收口与运行时去双轨 (1.0.0b6)"]
        C["agent-core\nAgentContext 强类型运行态 / StateReconciler 二趟收敛\nephemeral_tail_messages / DispatchPayloadStore\n删 engine.py·AuditHook·17 魔法键·私有导出"]
        R["agent-runtime\nRedisDispatchPayloadStore / Schema 压平 v1\n删 raw_broker.py·5 处反射·_audit_listeners 穿透\ncamelCase 遥测 / 热路径缓存 xadd"]
        W["agent-web-core\n清 spaceCode·snake_case·旧 phase 推导与强转\n统一 HitlAction / 补导 TaskBoardControllerOptions"]
    end

    subgraph L2["Wave 3 · L2 插件适配与清旧 (1.0.0b6)"]
        PL["agent-plugins\n切强类型 AgentContext / camelCase 遥测\n删 allow_fallback_on_error·旧鸭子回退·4 轨猜键"]
    end

    subgraph W4["Wave 4 · 样板对齐与交叉验收"]
        DM["agent-web-demo + agent-kit\n全 7 剧本标准 phase_changed / HITL 按钮对齐\n全生态隔离共存 + 双轮审查收敛至 0 遗留"]
    end

    P --> C
    L --> C
    P --> R
    C --> R
    P --> W
    L --> PL
    C --> PL
    R --> PL
    P --> DM
    W --> DM
    PL --> W4
```
