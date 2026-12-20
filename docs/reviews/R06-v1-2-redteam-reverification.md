---
title: R06 · v1.2.0-rc.1 终局四路独立只读红队盲审复验报告
type: review
status: completed
review_id: R06
version_target: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[M43-v1-2-redteam-r06-and-rc1-closure]]"
---

# R06 · `v1.2.0-rc.1` 终局四路独立只读红队盲审复验报告

> **审计时间**：2026-12-20
> **基线版本**：`TidaltoLabs/agent-kit v1.2.0-rc.1` 本地全 8 仓冻结提交（未推送远端、未打 Tag）
> **对标基准**：[R05 · `v1.1.0` GA 全景审计报告](R05-v1-1-ga-full-audit.md)（综合总分 **`86 / 100`**，1 P0 + 24 P1）
> **终局结论**：**`PASS（0 P0 / 0 P1）`**，全 8 仓均达到 `>= 93 / 100`，综合总分 **`94 / 100`（`+8` vs `R05`）**。

---

## 一、历次演进与六层评分对照

| 架构层 | 涉及仓库（终局本地 Commit） | `R05` 评分 | `R06` 首轮 | **`R06` 终审** | 较 `R05` |
| --- | --- | :---: | :---: | :---: | :---: |
| **L0 底座** | `agent-protocol` (`f326e3e`: `94`) / `agent-llm` (`0aec5d9`: `83 -> 93`) / `safe-sql` (`30f55f2`: `97`) | `84 / 100` | `91 / 100` | **`95 / 100`** | **`+11`** |
| **L1 控制平面** | `agent-core` (`67fab76`) | `87 / 100` | `90 / 100` | **`95 / 100`** | **`+8`** |
| **L1 运行时 3 包** | `agent-runtime` (`dacd9dc` · 主包 `88 -> 96` / `sqlalchemy` `90 -> 95` / `fastapi` `95 -> 97`) | `86 / 100` | `90 / 100` | **`96 / 100`** | **`+10`** |
| **L1 无头前端** | `agent-web-core` (`6fa3844` · 2 包) | `87 / 100` | `94 / 100` | **`94 / 100`** | **`+7`** |
| **L2 插件与评测** | `agent-plugins` (`bd28ba3` · 2 包) | `84 / 100` | `93 / 100` | **`93 / 100`** | **`+9`** |
| **Demo 与总仓治理** | `agent-web-demo` (`389b2ac`) / `agent-kit` | `86 / 100` | `93 / 100` | **`93 / 100`** | **`+7`** |
| **全套件综合总分** | **全 8 仓 + 总仓**（六层算术均值 `94.33`） | **`86 / 100`** | `91.8` | **`94 / 100`** | **`+8`** |

> 历史趋势：`R01` (`73`) → `R03` (`66`) → `R04` (`~88`) → `R05` (`86`，按更严苛的多语种/集群/并发/跨方言标尺重审) → **`R06` (`94`，0 P0 / 0 P1)**。

---

## 二、`R05` 全部问题（1 P0 + 24 P1）核销结果

- **P0 阻断回归（1/1 彻底根治）**：
  - **`R05-P0-1`**（`agent_eval/async_models.py:254` `action="revise"` 默认算出 `approved=True`）：已改为 `action == "confirm"` 并经独立隔离导入实测通过。
- **簇 A · 架构隔离红线渗漏（1/1 彻底根治）**：
  - `report/__init__.py`、`report/config.py`、`hitl_confirm.py` 与 `excel/__init__.py` 均改为 PEP 562 懒加载 / `TYPE_CHECKING`；裸装 `agent-plugins` + `agent-eval` 导入 19 个非 runtime 模块均实现零 `tidaltolabs.agent_runtime` 与零 `tidaltolabs.safe_sql` 渗漏（`scheduler` 确认为显式依赖 `agent-runtime` 的 extra）。
- **簇 B · 语种/方言横切传播断链（7/7 主体根治）**：
  - `agent-core` `OutputRetryPolicy`/`SubagentRunner`/`working_memory`/`register_hook`/`OutputSanitizerExitGateHook`/`ModeFallbackProfile` 全部闭环；
  - `agent-llm` `RouterOptions.handoff_policy` 贯通 4 个内置 Chat 适配器、`probe.py` 严格校验 `locale`；
  - `safe-sql` `render_literal`/`render_template` 归一化 `pg`/`sr`；
  - `TurnRunnerConfig.paused_sibling_placeholder=None` 自动语种派生、`CardStreamConfig.circuit_breaker_error_text=None` 与 `_i18n.py` 双语字典落地；
  - `excel` 6 大主入口贯通 `sql_profile`（极轻余项 `excel/granularity.py:222` 留作 P2）。
- **簇 C · 并发取消、超时与分布式集群边界（5/5 根治）**：
  - `tool_batch.py` 并发只读批取消与早退 `_settle_short_circuits` 闭环；
  - `kernel.py` `requeue` 事件去重与 `step_options_resolver` 缓存落地（Step 1 因 `pre_fp=""` 边缘双调留作 P2）；
  - `TurnRunner`/`Coordinator` 三阶段超时、三态审计栅栏与 `timeout_grace_seconds` 收口；
  - `RedisStreamBroker` `use_hash_tag` + 原子 CAS 抢占与 `eval_lua_cached` 代理兼容。
- **簇 D · 持久化、多方言与向后兼容契约缺陷（5/5 根治）**：
  - `session.py` 兼容旧 4 参 `ToolResultPairingPort` 并按项保护部分提交异常不重追加；
  - `ToolResultKind` + `only_if_placeholder` + 多块 `placeholderCallIds` 隔离；
  - `UNKNOWN_DIALECT="unknown"` 消除盲猜 `"postgresql"`；
  - `agent-protocol` 3 处 P1（`events.py` 跨事件串型、`_apply_error` 越界改步态、`TurnUsage` 校验对齐）全清零；
  - `message_codec.py` `rc.3` 2 项 P2 闭合（带 `user_id` 完全对称，空值回填改 `is None`）。
- **簇 E · `agent-llm` 适配器 Bug（2/2 根治）**：
  - `chat_decision.py` 单趟正则安全替换并透传 `ROUTER_CLOSED`；
  - `handoff.py` 3 处丢块/删空消息修复。
- **簇 F · 前端无表态、热路径性能与评测/插件闭环（4/4 根治）**：
  - `conversation-session.ts` 无表模式零 404 且不丢轮次；
  - `seq-store.ts` 热路径去 `JSON.parse` + 跨/同毫秒 tombstone 防复活；
  - `InProcessRuntimeEvalTransport` 补齐 `RichTelemetryBuffer`（`deepcopy`）；
  - `SingleAsyncDispatchPerTurnHook` 实现 `before_tool` 原子占位防并发双穿透。

---

## 三、`R06` 首轮拦截的 7 项 P1 及二轮复审 `PASS` 台账

| 编号 | 仓库 | 问题概要 | 修复 Commit | 二轮复审结论 |
| --- | --- | --- | :---: | :---: |
| **`R06-L0-P1-1`** | `agent-llm` | `RoutedChatClient.stream()` 跨 `yield` 持有 `CURRENT_CALL_ID` Token，致循环体侧调串台与双流交错永久泄漏 | `0aec5d9` | **`PASS`**（双流交错 / 侧调 / 取消实测零泄漏） |
| **`R06-L0-P1-2`** | `agent-llm` | `KeyedRouterPool.get_or_create()` 关池竞态将新建路由器滞留 `_pending_close` 永久泄漏 | `0aec5d9` | **`PASS`**（运行 loop 自动调度清理，无 loop 告警留待回收） |
| **`R06-Core-P1-1`** | `agent-core` | `frozen_prefix_guard` 下 `SubagentRunner`（`preserve_tool_prefix=False`）与共享 `ProgressiveDisclosureHook.before_tool` 口径分裂硬拦截已路由工具 | `67fab76` | **`PASS`**（双语化、动态元工具名、防跨 App 污染均复测通过） |
| **`R06-RT-P1-1`** | `agent-runtime` | `default_upsert_tool_results` 部分提交后异常致整批置 `False` 并重复 `append_messages` | `dacd9dc` | **`PASS`**（按项捕获异常保留已成功 `True` 项） |
| **`R06-RT-P1-2`** | `agent-runtime` | `publish_frame_to_redis` 仍前置拦截 `RedisRegisterScriptClient`，代理客户端静默跳过真 Lua | `dacd9dc` | **`PASS`**（直接走 `eval_lua_cached` 且 `renew` 置 `try` 外防双发） |
| **`R06-RT-P1-3`** | `agent-runtime` | 6 处超时阶段 2 宽限等待（15s）漏挂 `_track_stray_task`（并顺手消除二次 `grace` 等待） | `dacd9dc` | **`PASS`**（含 `_track_stray_task` 去重） |
| **`R06-RT-P1-4`** | `agent-runtime-sqlalchemy` | `ObjectStorageSqlArtifactStore._upsert_metadata` 捕获 `IntegrityError` 未校验 `rowcount == 0` 假成功丢元数据 | `dacd9dc` | **`PASS`**（重抛触发补偿删对象） |

> 另同步收口了 `R06` 检出的高价值顺手 P2：`agent-llm` 非流式 `BaseException` / 死代码 / `router_resolver` 透传 `ROUTER_CLOSED` / `stream` 提前退出 `aclose`；`agent-core` `expand_tool_access` 兼容 `route_initial_packs` / 双语尾注与拦截 / `after_tool` `hitl_request_id` / `increment_llm_calls=True` / `DisambiguationRouterHook` 回加 `usage` / 单一 `is_placeholder_tool_message`；`agent-runtime` 多块 `placeholderCallIds` 隔离 / 无 `audits` 软超时保留 outcome / `purge_expired` 防续期误删 / `handlers=` 排斥端口入参 / 删死字段 `self._dialect` / 文档同步。

---

## 四、特别核查定性：`hydratePersistedTurn` ↔ `StreamingMarkdownView.vue`

- **定性结论**：**`P2`（建议增强 / 文档提示），非 `P1` 缺陷或断链**。
- **依据**：`agent-protocol` 已将 BI 专有字段移入自由字典 `metadata`，SDK 严禁硬编码感知 BI 键名；`agent-web-core` 单测已固化默认保留原 `snake_case` 扩展键名；Demo `mockFetch.ts` 标准链路全量输出 `camelCase`。已在 [MIGRATION.md](../MIGRATION.md) 补齐默认行为提示，后续如有多宿主诉求可在 `PersistedNormalizeOptions` 增加通用可选 `camelizeLegacyMetadataKeys?: boolean`（默认 `false`）。

---

## 五、保留的非阻断 `P2` 观察池（不阻塞 `v1.2.0-rc.1` 发版，留待 `rc.2` / `v1.2.1`）

1. **`agent-protocol`**：外部自定义 `BaseModel` 绕过 wire `snake_case` 校验微差、`TurnUsage` vs `$defs.DoneUsage` `extra` 策略微差、残缺流序（无后续 `done`）边界。
2. **`agent-llm`**：`_track_bg_task` 3 行未调用薄包装、`keyed_pool` 命中键顺带关旧路由器、`handoff.py` 非 `R05` 点名边缘跳过。
3. **`safe-sql`**：`StaticCheckIssue.details` 未封装只读 `MappingProxyType`。
4. **`agent-core`**：`step_options_resolver` Step 1 因 `pre_fp=""` 边缘双调、`compat_check`/`migrate` 纯标准库 `-m` 启动受阻与 `AC001`–`AC004` 边界误/漏报、`O4` Hypothesis 随机序列增补并发批/`WorkingMemoryToolHook`/`append_only_schema`、非继承鸭子类型 `PromptCatalog` 提示。
5. **`agent-runtime`**：`ObjectStorageSqlArtifactStore` 并发同键 `existed_before` TOCTOU 与缺 `_bg_tasks` `drain`/`shutdown` 钩子、`coordinator.py` 终态后仍置 `_timed_out=True`、`message_codec.py` `user_id=None` 下拓扑 A/B 微差。
6. **`agent-web-core`**：`conversation-session.ts` 达 `779 LOC`（越过 `O2` `750 LOC` 观察阈值，列为自然拆分候选）、`sse-reader.ts` 单 `\n` 超大 chunk 解码边界、`deepClone(Error)` 子类原型保留、`PersistedNormalizeOptions` 可选通用 `camelizeLegacyMetadataKeys`。
7. **`agent-plugins`**：`dispatch.py` 早退路径 `order` 约定、`excel/granularity.py` 缺 `sql_profile`、`report/hooks.py` `promise_phrases` 默认中文、`im/delivery.py` 并发同 `task_uid` 无 per-task 锁与 `_remember_view` 写入顺序、`release.yml:57` 可顺手追加 `safe_sql` 断言。
8. **`agent-web-demo`**：`useAgentWorkbench.ts` `resumeIfActive` 同步 `await capabilitiesPromise`；`CHANGELOG.md` 保留历史 `/tmp/` 文本说明（`src/`/`tests/` 零残留）。
9. **发版前锁步 Gate**：推送 `v1.2.0-rc.1` 远端 Tag 前，按拓扑将各仓跨仓外部依赖下界从暂留的 `>=1.1.0,<2.0` / `^1.1.0` 统一刷齐至 `>=1.2.0rc1,<2.0` / `^1.2.0-rc.1` 并刷新锁文件。
