---
title: D34 · agent-runtime 两层正交收口、显式窄端口与全链路防泄漏
type: decision
status: accepted
decision_id: D34
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D34 · `agent-runtime` 两层正交收口、显式窄端口与全链路防泄漏

## 一、背景

`R01` 审计发现 `agent-runtime` 在 `A08` 拆出 `TurnRunner` 后，历史上遗留了 `TurnRunner -> TurnLifecycleCoordinator -> AgentSessionService -> FastAPI Router` **4 层重叠包装**，引发一系列真实缺陷：
- `AgentSessionService` 残留 4 个死字段、丢弃了 `TurnRunner` 10 余个高阶参数、与 `Coordinator` 重复执行 `check_mode_access`；
- `TurnRunner` 与 `Coordinator` 的 `persist_empty_deliverable_assistant` 默认值分裂、`history_limit` setter 不生效、`prepare_turn` 超时一边返回结果一边抛异常；
- 4 处 `__getattr__` 垫片削弱静态类型，窄端口存在 `getattr` 隐式探测（`upsert_tool_results`、`get_conversation`）。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 保留 `AgentSessionService` 与 4 处 `__getattr__` 垫片，手工同步参数转发** | 旧 `AgentSessionService` 调用方零改动 | 永远维持 4 层漂移温床与重复鉴权，且新增功能必须修改 4 个类 |
| **B. 砍除 `AgentSessionService` 冗余壳与 4 处垫片，确立 `TurnRunner` + `TurnLifecycleCoordinator` 清晰两层正交模型，显式声明全部窄端口方法** | 彻底消除 4 层转发漂移、唯一默认值与超时语义、100% 严格静态类型可验证 | 使用 `AgentSessionService` 的旧 Web 宿主需直接装配 `TurnLifecycleCoordinator` + 显式端口传入 `create_fastapi_router` |

## 三、决定

采用**选项 B**：
1. 在 `v1.1.0` 移除冗余包装壳 `AgentSessionService` 以及全部 4 处历史兼容垫片（`agent_runtime.sqlalchemy`、`agent_runtime.fastapi`、`agent_plugins.eval`、`agent_plugins.hitl_confirm` 转发）；
2. 确立清晰的两层运行模型：**`TurnRunner`**（零 Broker/零 DB 直驱执行核，唯一默认配置与不变量事实源）与 **`TurnLifecycleCoordinator`**（薄组合 `TurnRunner + RunStreamBroker`），`create_fastapi_router` 直接接收 `TurnLifecycleCoordinator` 与显式窄端口；
3. 消除全部 `getattr` 隐式端口探测，`ToolResultPairingPort` / `TurnHistoryPort` 显式声明方法与属主校验参数（终结无表模式跨用户越权）。

## 四、理由

1. 历史演进叠加的中间壳层是运行时默认值分裂与权限绕过的头号根源；
2. 结合 `D29`，在 `1.1.0` 一次性收口为两层结构后，新增能力只需在唯一事实源修改，大幅降低维护和审计成本；
3. 窄端口全显式声明后，`mypy --strict` 能在编译期拦截全部宿主实现缺口。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| `AgentSessionService` 一键大杂烩构造壳与旧子模块导入别名 | Web 宿主需改用 `TurnLifecycleCoordinator` + `create_fastapi_router(coordinator=..., ...)` 并切换规范包导入路径 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 社区高频反馈需要零配置快速脚手架启动标准 7 表 Web 服务 | 提供独立的纯工厂函数 `build_default_web_runtime(...)`（返回具名组件束，不再做吞参数/改语义的中间代理类） |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C72` 与 `C73` |
| `docs/milestones/M31-runtime-webcore-resilience.md` | 列为 Wave 2C 核心交付物与权限/泄漏/PG 事务门禁 |
| `docs/MIGRATION.md`、`docs/SEAMS.md` | 更新接缝 3/5 与 `AgentSessionService` -> `TurnLifecycleCoordinator` 迁移对照 |
