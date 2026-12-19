---
title: D39 · 判别联合类型、不可变契约与安全优先执行序
type: decision
status: accepted
decision_id: D39
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
---

# D39 · 判别联合类型、不可变契约与安全优先执行序

## 一、背景

`R03` RedTeam 2 揭示多项“静态类型看似严格、运行期却无防线”的脆弱契约：
- TS `SseEventFrame` 非判别联合逼出 19 处 `as`；
- 全仓 `0/159` Dataclass 使用 `kw_only=True`，58 个 `frozen=True` 仍暴露裸可变 `dict`/`list`（如 `ModeSpec.model_slots` / `ToolSpec.parameters_schema`）；
- `RECONCILER_ORDER_CUSTOM_DEFAULT=60` 排在安全守卫之后；
- `HitlFormField.metadata` 被 `extra="ignore"` 静默丢弃；
- `contract-check.mjs` 未严格校验 `additionalProperties: false`。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 保持现状靠文档提醒调用方勿原地修改** | 零代码变更 | 并发/跨租户污染与类型断言漏判无法在编译期与校验期拦截 |
| **B. 升级 TS `SseEventFrame` 为 19 联判别联合 + `readonly`，关键 Spec Dataclass 启用 `kw_only=True` 与只读容器，Schema 校 `additionalProperties: false`，调整自定义 Reconciler 默认序不越过安全守卫** | 从类型系统与运行期不变量双重堵死错用 | 少数内部测试或构造点需适配关键字参数与只读容器拷贝 |

## 三、决定

采用 **选项 B**，并在 `M34`（L0 协议与选项对象）与 `M35`（`agent-core` / `agent-web-core`）分级落地，确保对外公开 JSON/wire 语义兼容且不破坏既有合法调用。

## 四、理由

让错误在编译期和边界校验期就地暴露，远胜于生产环境排查跨租户脏状态或隐式 `as` 转换崩盘。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| 位置参数随意传参的便利 | 内部大规格 Dataclass 构造需显式命名参数 |

## 六、推翻条件

若个别公开高频小 DTO 的位置参数已被外部宿主广泛使用且改 `kw_only=True` 收益低，则仅对多字段 Spec / Config / Options 类强制启用 `kw_only=True`。
