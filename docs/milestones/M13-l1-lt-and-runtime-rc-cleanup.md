---
title: M13 · L1 核心内核、运行时与无头前端 RC 预冻结收口
type: milestone
status: active
milestone: M13
version_range: 1.0.0b6 / 1.0.0-beta.6
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A04-rc-api-freeze-and-legacy-purge]]"
---

# M13 · L1 核心内核、运行时与无头前端 RC 预冻结收口（`1.0.0b6` / `1.0.0-beta.6`）

## 一、目标

围绕 [A04](../architecture/A04-rc-api-freeze-and-legacy-purge.md) `C34`–`C40`，对 `agent-core`、`agent-runtime` 与 `agent-web-core` 开展 1.0 RC 前深度打磨：彻底清除 17 个魔法键、`sync_packs_and_extra_metadata`、`AgentLoopEngine`、`RedisRawStreamBroker` 与 Schema v1->v2 过渡代码，落地强类型 `AgentContext`、`StateReconciler` 二趟收敛、`ephemeral_tail_messages`、`DispatchPayloadStore` 及无旧推导前端归约。

## 二、非目标

- ❌ 不改写 `agent-plugins` 与 `agent-web-demo`（分别由 `M14`、`M15` 承接）；
- ❌ 下游 `pyproject.toml` / `package.json` 不硬写未发布上游版本下界，使用本地隔离产物目录验证；暂不推送、不打 tag。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-core` `context.py`/`kernel.py`/`phases.py`/`app.py`/`tools.py`/`tool_batch.py`/`hooks.py`/`subagent.py`/`compaction.py`/`validation.py`；`agent-runtime` `service.py`/`broker.py`/`async_runner.py`/`fastapi.py`/`scheduler.py`/`sqlalchemy/*`；`agent-web-core` `turn-reducer.ts`/`turn-controller.ts`/`client.ts` |
| 哪些接口需增删调整 | 1. `agent-core`：升格 `AgentContext` 强类型字段；删 `engine.py`/`AgentLoopEngine`、`AuditHook`/`set_audit_hook`、`ReconcileResult.extra_messages`、`compaction_helped_last`、`pick_repaired_tool_call`、`compaction` 0.x `dict` 双轨、全部 `_` `__all__` 符号；新增 `StateReconciler` `name`/`failure_policy`/槽位常量 + `requeue`（2 趟）、`ephemeral_tail_messages`、`DispatchPayloadStore` + `InMemoryDispatchPayloadStore`、`ToolRegistry.add_audit_listener(..., key=...)`、`ModeSpec.description` 与 `allow_subagent`/`context_window_budget` 闭环、短路审计 `TextSanitizer` 脱敏、`camelCase` 遥测。<br>2. `agent-runtime`：删 `raw_broker.py`、5 处反射探测、`ix_{prefix}msg_conv_task`、`_apply_v2_migration`（压平 Schema `v1`）、`row.get`；新增 `RedisDispatchPayloadStore`、`RunStreamBroker.subscribe_sse`、缓存 `xadd` 签名、`AsyncJobManager` 复用 `BackgroundTaskPool`、异步任务注入 `is_cancelled_fn`。<br>3. `agent-web-core`：删 `spaceCode`/`snake_case`/旧 `phase` 推导与强转；复用 `agent-protocol` `HitlResolution` + 显式 `HitlAction`；补导 `TaskBoardControllerOptions`。 |
| 冲突点与强约束 | 同步调整测试替身实现完整 1.0 Protocol；严格遵循 `AGENTS.md` §3/§4.3 本地隔离验测。 |
| 受哪些决策约束 | 全部 5 项取舍 `1A 2A 3B 4A 5A` 与 `D10`–`D14`。 |

## 四、交付物

- [x] `repos/agent-core`（`1.0.0b6`）：完成 17 项核心重构、清旧及安全修补，隔离通过 M12 L0 wheel 验证并产出自身 wheel；
- [x] `repos/agent-runtime`（`1.0.0b6`）：完成 `RedisDispatchPayloadStore`、Schema 压平、删 `raw_broker.py` 与反射垫片，全绿通过并产出 wheel；
- [x] `repos/agent-web-core`（`1.0.0-beta.6`）：完成 TS 归约器与 HITL 控制器收口，隔离消费新版 `@tidaltolabs/agent-protocol` tarball 全绿并产出 tarball。

## 五、数据模型变更

- `agent-runtime` SQLAlchemy DDL 定格为单一 1.0 基线 `AGENT_SCHEMA_LATEST_VERSION = 1`（直接包含 `owner_id`、`worker_id`、`phase`、`transitions_json`、`transition_count`、`uq_{prefix}msg_conv_task`，移除冗余普通索引 `ix_{prefix}msg_conv_task`）。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 | 强类型 `AgentContext` 字段；`requeue=True` 2 趟上限保护；`ephemeral_tail_messages` 步间重置；`InMemoryDispatchPayloadStore` TTL/并发；`TextSanitizer` 短路脱敏；`ModeSpec.allow_subagent=False` 拦截 | `agent-core/tests/` |
| 集成测试 | `AgentRuntimeApp` + `RedisDispatchPayloadStore` 原子 `stash`/`pop`；Schema v1 建表与索引核验；`agent-web-core` 无旧字段归约与显式 `HitlAction` | `agent-runtime/tests/`、`agent-web-core/tests/` |
| E2E & 故障注入 | 主从隔离 + `requeue` 自定义工具包扩容；Broker 心跳与断流；并发消费防重复 `pop` | 三仓测试套件 |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-core / agent-runtime 各自 ruff / mypy / pytest --cov --cov-fail-under=85 全绿（搭配本地 L0/L1 b6 wheel）
[x] agent-web-core 通过 build / typecheck / test（搭配本地 protocol b6 tarball）
[x] 三仓版本号、CHANGELOG（Unreleased）与 uv.lock 对齐 b6
```

## 八、风险与未决

- 删除 `AgentLoopEngine`、`raw_broker.py`、`ctx.metadata` 魔法键需同步更新测试与下游 `agent-plugins`（由 `M14` 承接）。

## 九、验收记录

> 状态：`🧪 编码与隔离验证已全绿（待交叉复审与统一发版）`

- **`agent-core` (`1.0.0b6`)**：搭配本地隔离 L0 `1.0.0b6` wheel 运行 `ruff check . && mypy src tests && pytest --cov=tidaltolabs.agent_core --cov-fail-under=85 -q` -> **54 passed，覆盖率 90.84%**；已构建 `tidaltolabs_agent_core-1.0.0b6-py3-none-any.whl`。
- **`agent-runtime` (`1.0.0b6`)**：搭配本地隔离 L0+L1 `1.0.0b6` wheel 运行 `ruff check . && mypy src tests && pytest --cov=tidaltolabs.agent_runtime --cov-fail-under=85 -q` -> **36 passed，覆盖率 86.96%**；已构建 `tidaltolabs_agent_runtime-1.0.0b6-py3-none-any.whl`。
- **`agent-web-core` (`1.0.0-beta.6`)**：在本地隔离工作区挂载新版 `@tidaltolabs/agent-protocol@1.0.0-beta.6` tarball 后运行 `pnpm install --no-frozen-lockfile && pnpm run build && pnpm run typecheck && pnpm test` -> **5 files, 28 tests passed**；已打包 `tidaltolabs-agent-client-1.0.0-beta.6.tgz` 与 `tidaltolabs-agent-state-1.0.0-beta.6.tgz`。
