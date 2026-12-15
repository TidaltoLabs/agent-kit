---
title: M21 · L1 运行时懒解析与属主取消、子代理视图同构
type: milestone
status: completed
milestone: M21
version_range: 1.0.0b8 / 1.0.0-beta.8
updated: 2026-12-15
related:
  - "[[ROADMAP]]"
  - "[[A06-runtime-broker-chunker-isomorphism-and-lockstep]]"
---

# M21 · L1 运行时懒解析与属主取消、子代理视图同构（`1.0.0b8` / `1.0.0-beta.8`）

## 一、目标

依据 [A06](../architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md) `C49`、`C50` 与 `D20`，完成 L1 三仓核心加固：`agent-core` 在 `_SubagentEventProjector` 实时透传子代理步骤 4 字段；`agent-runtime` 彻底解决 `RedisStreamBroker` 构造期急切求值与永久锁死 `_using_fallback` 缺陷，补齐 `RunMeta.metadata` 通用透传、`ttl_provider` 动态支持及 `RunAccessError(403)` 属主级 `cancel_run`；`agent-web-core` 在 `@tidaltolabs/agent-state` 实现 `SubagentStepView` 全链路归约、水合/脱水与 `AuditStepInput.pack` 兜底。

## 二、非目标

- ❌ 严禁在 `RunMeta` 硬编码 `mode` / `user_message` 等业务字段（统一放入 `RunMeta.metadata`）；
- ❌ 严禁将隔离联调期临时 `file:` 依赖或本地 wheel 锁状态提交进仓库 `pyproject.toml`/`package.json`/`uv.lock`/`pnpm-lock.yaml`。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-core/src/tidaltolabs/agent_core/subagent.py`（`_SubagentEventProjector`）；`agent-runtime/src/tidaltolabs/agent_runtime/{broker,service,fastapi,errors,__init__}.py`（参考 `agent-plugins` `RedisHitlDraftStore._resolve_client`）；`agent-web-core/packages/agent-state/src/{turn-reducer,audit-steps}.ts` |
| 哪些接口需增删调整 | 1. `agent-core`：`_SubagentEventProjector` 在 `step_start`/`step_end` 向 `subagent_step` 写入 `stepIndex`/`phase`/`category`/`resultSummary`；<br>2. `agent-runtime`：新增 `RunAccessError(403)`；`RunMeta.metadata`；`RunStreamBroker`/`InMemoryRunBroker`/`RedisStreamBroker` 扩展 `start_run(..., metadata=...)` 与 `cancel_run(..., user_id=...)`；`RedisStreamBroker` 增 `ttl_provider`/`active_ttl_provider` 与动态 `_resolve_client()`/`_resolve_sub_client()`；<br>3. `agent-web-core`：`SubagentStepView` 补 4 字段并在 `reduceTurnFrame`/`hydrateTurnState`/`dehydrateTurnState`/`toSubagentStepRecord` 全链路透传，`AuditStepInput` 增可选 `pack`。 |
| 冲突点与强约束 | 未传入任何 Redis 配置且 `auto_fallback=True` 时 `is_using_fallback` 必须保持 `True`（保护 `test_broker.py` 既有行为）；传入 `redis_provider` 时无论初始返回 `None` 与否均不得锁死降级态；`ttl_provider` 动态计算须有 `max(1, ...)` 保护。 |
| 受哪些决策约束 | `C49`、`C50`、`C54`、`D20`、`D22`。 |

## 四、交付物

- [x] `repos/agent-core`（`1.0.0b8`）：`subagent.py` 实时透传、单测、`CHANGELOG.md` 与 wheel；
- [x] `repos/agent-runtime`（`1.0.0b8`）：`RunAccessError`、懒解析与防锁死 `RedisStreamBroker`、`RunMeta.metadata`、`ttl_provider`、`cancel_run(user_id)`、单测、`CHANGELOG.md` 与 wheel；
- [x] `repos/agent-web-core`（`1.0.0-beta.8`）：`agent-client` & `agent-state` 升级、`SubagentStepView` & `audit-steps` 增强、单测、`CHANGELOG.md` 与 tarball。

## 五、数据模型变更

- `RunMeta`（Pydantic）新增 `metadata: dict[str, Any] = Field(default_factory=dict)`，Redis Hash 以 JSON 字符串持久化 `metadata`，兼容历史无该字段及损坏 JSON 的 Hash。
- `SubagentStepView`（TS）新增可选 `stepIndex`/`phase`/`category`/`resultSummary`；`AuditStepInput` 新增可选 `pack`。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| Core 子代理单测 | 子代理 `step_start`/`step_end` 投影 `subagent_step` 四字段及强校验通过 | `agent-core/tests/` |
| Runtime Broker & API 单测 | 导入期 `provider=lambda: None` 懒激活、瞬时断线恢复不锁死、async provider、`metadata` Hash 往返与旧 Hash 兼容、`ttl_provider` 动态过期、`cancel_run(user_id=...)` 403/404/200 | `agent-runtime/tests/` |
| 前端无头状态单测 | `subagent_step` 四字段归约、水合/脱水往返、`AuditStepInput.pack` 兜底 | `agent-web-core/packages/agent-state/tests/` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-core (ruff/mypy/pytest>=85%) 使用本地 M20 wheels 验证全绿
[x] agent-runtime (ruff/mypy/pytest>=85%) 使用本地 M20+agent-core wheels 验证全绿
[x] agent-web-core (typecheck/vitest/build) 使用本地 agent-protocol tarball 验证全绿
[x] Wave 2 独立审查 -> 修复 -> 复审达成 0 遗留，本地提交完成
```

## 八、风险与未决

- 扩展 `RunStreamBroker` Protocol 方法参数须同时核查 `agent-plugins` 中是否存在自定义 Broker Mock（会在 Wave 3 隔离测试中同步验证）。

## 九、验收记录

- `2026-12-15`：`agent-core`（`384eeb2`，`59 passed` / `91.48%`）、`agent-runtime`（`e6aae40`，`41 passed` / `85.90%`）、`agent-web-core`（`8f427c1`，`35 passed` / `90.19%`）全部通过 Wave 2 独立审查（`64cb20cf`）及 P2 修复后复审（PASS，0 本地遗留）并完成本地提交与包构建；待正式发版链路按 `L0 -> L1 -> L2` 同步锁定上游下界并刷新锁文件。
