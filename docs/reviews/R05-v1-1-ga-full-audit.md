---
title: R05 · v1.1.0 GA 上帝视角四路红队全景审计报告
type: review
status: completed
review_id: R05
version_target: v1.1.0
updated: 2026-12-20
related:
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[R04-v1-1-redteam-reverification]]"
  - "[[A11-v1-2-dx-and-hardening]]"
---

# R05 · `v1.1.0` GA 上帝视角四路红队全景审计报告

> **审计时间**：2026-12-20
> **基线版本**：`TidaltoLabs/agent-kit@v1.1.0` GA（全 8 仓锁步 `1.1.0`，9 PyPI + 3 npm）
> **输入来源**：4 路只读红队审计（约 5.7 万行生产源码全量盘点）+ 双宿主（`huanxi-menagement` 与 `big-data-project`）真实上线复盘反馈。

---

## 一、历次演进与分层健康度评分

| 架构层 | 涉及仓库 | `R05` 评分 | 核心亮点与扣分点 |
| --- | --- | :---: | --- |
| **L0 底座** | `agent-protocol` / `agent-llm` / `safe-sql` | **`84 / 100`** | `safe-sql` 达 `mypy --strict` 标杆；扣分在 `pg` 布尔渲染漏归一、`HandoffPolicy` 发包断链、`chat_decision` `format` 崩及属性测试缺口 |
| **L1 控制平面** | `agent-core` | **`87 / 100`** | 12 态表驱动内核与并发隔离达一线水准；扣分在 `OutputRetryPolicy` 漏传 `prompt_catalog`、并发取消吞已完成兄弟与 `O4` 属性测试缺失 |
| **L1 运行时 3 包** | `agent-runtime` / `sqlalchemy` / `fastapi` | **`86 / 100`** | 无表微内核 + SQLAlchemy 三模式适配极扎实；扣分在 Redis Cluster `CROSSSLOT`、`session.py:125` 兼容回归、无宽限期超时与 `dialect` 盲猜 PG |
| **L1 无头前端** | `agent-web-core` | **`87 / 100`** | 401 单飞、SSE 续流与不可变归约成熟；扣分在无表模式丢轮次与 404、`seq-store` 热路径每帧 `JSON.parse` 与历史水合摩擦 |
| **L2 插件与评测** | `agent-plugins` / `agent-eval` | **`84 / 100`** | `Ports × Config` 收敛扎实；扣分在 `agent-eval` `revise` 撞校验 **P0**、`report` 子包 `agent-runtime` 顶层渗漏、语种/方言硬编码 |
| **Demo 与总仓治理** | `agent-web-demo` / `agent-kit` | **`86 / 100`** | 锁步发版与真 Redis/PG E2E 成熟；扣分在 [SEAMS.md](../SEAMS.md) 滞后、`O6` 缺 PR Checklist 模板、Demo 缺 `seqStore.dispose()` |
| **全套件综合总分** | **全 8 仓 + 总仓** | **`86 / 100`** | 对标 `R01` (`73`) → `R03` (`66`) → `R04` (`~88`)；在极限并发/Cluster/跨方言/多语种一致标尺下实查 **1 项 P0 + 24 项 P1** |

---

## 二、实查问题清单（1 项 P0 + 6 大簇 24 项 P1）

### 2.1 P0 阻断回归（1 项）

| 编号 | 精确位置 | 根因与影响 | 修复归属 |
| --- | --- | --- | --- |
| **R05-P0-1** | `agent-plugins/packages/agent-eval/src/tidaltolabs/agent_eval/async_models.py:254` | 仍写 `approved = ... else (action != "cancel")`，漏同步 `v1.1.0-rc.2` 引入的 `HitlResolution` 对称校验（`agent-protocol/python/.../tasks.py:173-174`）：`action="revise"` 未手写 `approved=False` 时算出 `approved=True` 并抛 `ValidationError`。须改为 `action == "confirm"`。 | `M41` |

### 2.2 P1 真实缺陷与架构红线簇（24 项）

1. **簇 A · 架构隔离红线渗漏（1 项，`M41`）**
   - `agent-plugins/src/tidaltolabs/agent_plugins/report/__init__.py:16-29`、`report/config.py:13`、`hitl_confirm.py:65` 顶层急切导入 `agent-runtime`，裸装 `agent-plugins` 导入 `report.postprocess`/`report.executor` 报 `ModuleNotFoundError`。
2. **簇 B · 语种/方言横切传播断链（7 项，`M38`/`M39`/`M40`/`M41`）**
   - `agent-core` `OutputRetryPolicy` 漏传 `prompt_catalog`（`state.py:208`、`app.py:176-180`、`subagent/runner.py:255-269`）；
   - `agent-core` `SubagentRunner`/`child_ctx.working_memory`、`register_hook`、`OutputSanitizerExitGateHook`（缺参数）与 `ModeFallbackProfile`（静态绑英文）漏传播；
   - `agent-llm` `HandoffPolicy` 真实发包链路断链（仅通干跑 `assemble_chat_request`）；
   - `agent-llm` `probe.py:52-91` 非法 `locale` 静默回退英文（`rc.3` 遗留）；
   - `safe-sql` `template.py:141-144` `render_literal`/`render_template` 漏归一化 `dialect="pg"`；
   - `TurnRunnerConfig.paused_sibling_placeholder`、`CardStreamConfig.circuit_breaker_error_text` 与插件层多处反向中文硬编码；
   - `excel` 6 处入口缺少顶层 `dialect`/`sql_profile`。
3. **簇 C · 并发取消、超时与分布式集群边界（5 项，`M39`/`M40`）**
   - `agent-core/tool_batch.py:481-513` 并发只读批取消吞已完成兄弟并产生同 `step_id` 矛盾双审计；
   - `agent-core/tool_batch.py:391-428` `BeforeToolHook` 命中 `ToolPauseHitl`/取消时误将前序短路兄弟标为 `blocked`；
   - `agent-core/phases/loop_steps.py:53-81` + `kernel.py:206-232` 配置 `step_options_resolver` 时同一步重复调用 2 次且 `requeue` 缺事件去重；
   - `agent-runtime` `TurnRunner`/`Coordinator` 超时取消无宽限期上限且 `session.py:575` 裸 `asyncio.shield` 易生孤儿任务；
   - `RedisStreamBroker` 多 Key Lua 无 `{hash_tag}`（Cluster 必 `CROSSSLOT`），且显式 `run_id` 抢占非原子。
4. **簇 D · 持久化、多方言与向后兼容契约缺陷（5 项，`M38`/`M40`）**
   - `agent-runtime/runner/session.py:125` 无探测直调 `pairing.upsert_tool_results`，破坏 `1.0.x` 自定义适配器并在异常后重复 `append_messages`；
   - `ToolResultPairingPort` 未区分占位行与真实结果行，存在误覆写风险；
   - `agent-runtime-sqlalchemy` `executor_dialect_name` 探测失败盲回退 `"postgresql"`（`session.py:88,196,261`，波及 11 处调用点）；
   - `agent-protocol` 3 处裂缝：`events.py:109` 跨事件 `BaseModel` 混入 `extra`；`snapshot.py:500-520` `_apply_error` 在非 `failed` 终态误改步态并锁死 `done`；`tasks.py:75-83` `TurnUsage` 与 `$defs.DoneUsage` 校验分裂；
   - `message_codec.py` 遗留 2 项 `rc.3` P2（拓扑 A/B 父会话不存在读行为微不对称；`setdefault` 遇显式 `None` 不回填）。
5. **簇 E · `agent-llm` 适配器 Bug（2 项，`M38`）**
   - `chat_decision.py:75-84,194-195` `prompt_template.format` 遇 `{}` 炸 `KeyError` 且吞 `ROUTER_CLOSED`；
   - `handoff.py:361,395,521` `flatten_text_content_list=True` 丢多模态块、`to_openai_responses_input` 丢 `audio`/非 user 媒体、`to_anthropic_messages` 删空 user 消息。
6. **簇 F · 前端无表态、热路径性能与评测/插件闭环（4 项，`M40`/`M41`）**
   - `conversation-session.ts:238,344,435` 无表模式丢已完成轮次且 `selectConversation`/`resumeIfActive` 未守卫 `conversationsEnabled` 漏 404；
   - `seq-store.ts:500-510` 每帧同步 `JSON.parse` 抵消 250ms 节流；
   - `agent-eval/async_runner.py:134-138` `InProcessRuntimeEvalTransport` 漏挂 `RichTelemetryBuffer`；
   - `agent-plugins/report/hooks.py:58-105` `SingleReportPerTurnGateHook` 缺 `before_tool` 防重派发。

---

## 三、`ROADMAP.md` 待办观察池（`O2`–`O6`）核查

- **O2**：`artifacts.py`（675）、`HitlPromptCard.vue`（672）、`conversation-session.ts`（672）、`scheduler.py`（657）；`v1.2.0` 顺势拆薄 `router.py`（629）、`artifacts.py`（675）与 `prompts.py`（413，升包消循环导入）。
- **O3**：Playwright 浏览器级 Demo E2E 仍零配置，继续保留为可选夜间 CI。
- **O4**：实际已覆盖 5/8 仓（`agent-protocol` 已有但仅测 1/19 事件）；真缺口为 `agent-core`、`agent-llm`、`agent-runtime` 及 `agent-protocol` 其余 18 帧，`M38`–`M39` 重点补齐。
- **O6**：缺 PR Checklist 模板，`M42` 在总仓与 4 个高接缝子仓落地 `.github/PULL_REQUEST_TEMPLATE.md`。
