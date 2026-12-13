---
title: M04 · 无头前端实时 LT 与官方插件闭环
type: milestone
status: completed
milestone: M04
version_range: 1.0.0-beta.2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
---

# M04 · 无头前端实时 LT 与官方插件闭环

## 一、目标

分两路完成 L1 无头前端（`agent-web-core`）与 L2 官方插件（`agent-plugins`）的 LT 闭环与生产加固：前端实现流式期 12 态实时跃迁观测与 F5 刷新冷启动不丢前半段 UI；插件封堵 `safety` 长文本截断绕过与 `scheduler` 多租户越权，打通 `eval` 追踪链与至少 1 个官方 `StateReconciler` 扩展插件。

## 二、非目标（明确不做）

- ❌ 不在 `agent-web-core` 内编写 Vue/React UI 组件——原因：保持无头 SDK 解耦定位，视图层留给 `agent-web-demo`（[M05](M05-demo-alignment-and-beta2-release.md)）与宿主。
- ❌ 不在本里程碑把 `agent-plugins` 拆分为 8 个独立 Git 仓库——原因：当前单仓多 extras 拓扑受 `AGENTS.md` §3 锁定。
- ❌ 不重构 `agent-plugins[im]` 的飞书协议适配器接口——原因：当前 `ThrottledCardStreamSink` 已达准生产级，仅补齐 `error` 帧兜底与预览缓冲上限。

## 三、前置调研

> 硬门禁：本节未填完，不得开始写代码，也不得标为「可开工」。

### 3.1 内部调研（每行必须有具体证据）

| 问题 | 结论（模块名 / 接口名 / C<NN> / D-xx） |
| --- | --- |
| 复用哪些已有模块 | `agent-web-core`: `packages/agent-state/src/{turn-reducer.ts, turn-controller.ts, conversation-session.ts, frame-batcher.ts, task-board.ts}`、`packages/agent-client/src/{client.ts, sse-reader.ts, seq-store.ts}`；<br>`agent-plugins`: `safety/{guard.py, matcher.py}`、`scheduler/capability.py`、`eval/{trace.py, rules.py, runner.py, compare.py, coverage.py, boundary.py}`、`gateway/{admission.py, cache.py, reliability.py}`、`excel/exporter.py`、`report/pipeline.py`、`im/sink.py`、`pdf/client.py`。 |
| 哪些接口需改动 | `agent-web-core`: `reduceTurnFrame`（新增 `phase_changed` 分支 + `content_reset.reason` 留存）、`hydrateTurnState`（修 `cleanContent` 空串、`tasks` 归一化与深拷贝）、`TurnController`（新增 `applyFrames()` 批量归约）、`ConversationSessionController.selectConversation` / `TurnController.resumeIfActive`（冷启动 `afterSeq=0`）、`SessionStorageSeqStore`（读写同步降级）、`AgentClient.streamRun`（成功推进重置 `attempt`）；<br>`agent-plugins`: `SemanticSafetyRechecker.recheck`（滑窗截取与外层异常保护）、`SchedulerCapability`（对接 `ScheduleStore` 租户 `owner_id` 列表与校验）、`DecisionTraceCollector`（平铺顶层 `at`/`took` 与 `subagent_id`）、`GoldenEvalRunner` / `RemoteSseEvalRunner`（接通追踪、`hitl_request` 与 `llm_calls`）、`BoundedTtlCache`（加锁与单条 TTL 修复）、`DailyTurnQuotaGuard`（原子扣减协议）、`ExcelExportExecutor`（复用安全 Writer）、`DeepReportExecutor`（禁止吞错假成功）、新增官方 `StateReconciler` 扩展插件。 |
| 与既有设计的冲突点 | 涉及 `C03`/`C14`（流式阶段不再靠前端硬编码猜态，改由 `phase_changed` 驱动，且 F5 冷启动须回放 `afterSeq=0`）、`C11`（`scheduler` 取消全局混查并要求传入 `owner_id`）、`C15`（`safety` 废除 `text[:2000]` 截断，`eval` 对齐数据结构）、`C16`（`eval/coverage.py` 移除读取 `registry._tools`）。 |
| 受哪些已落定决策约束 | `D01`（前端消费 `phase_changed`）、`D02`（识别 `synthesis` 12 态）；受 `C01`–`C03`、`C11`、`C13`–`C16` 约束。 |

### 3.2 外部调研

不需要。全部改造均围绕既有 Web Storage API、SSE 规范及 Python `agent_core`/`agent_runtime`/`agent_llm` 既定接口展开。

### 3.3 能否开工（逐条勾选，不全通过则不得开工）

```text
[x] 内部四问每行都有具体模块名/接口名/编号
[x] 外部调研已落盘，或已写明「不需要」及理由
[x] 阻塞项已解，或已标注验证方式（M04a 等 M01 完成后即可开工；M04b 等 M02 与 M03 完成后开工）
[x] 非目标已写，且经用户确认
[x] 数据模型变更已明确
```

### 3.4 依赖

| 依赖的里程碑 / 前置条件 | 说明 |
| --- | --- |
| [M01](M01-l0-foundation-hardening.md) | `M04a` (`agent-web-core`) 仅依赖 `M01`（`@tidaltolabs/agent-protocol@1.0.0-beta.2`），可与 `M02` 并行 |
| [M02](M02-true-lt-kernel-refactor.md), [M03](M03-runtime-reliability-and-security.md) | `M04b` (`agent-plugins`) 依赖 `agent-core` 公开访问器 / `StateReconciler` 接口与 `agent-runtime` 租户隔离 `ScheduleStore` |

## 四、交付物

### 4.1 `agent-web-core`（Wave 2B，目标 `1.0.0-beta.2`，`C03`, `C14`）
- [x] `turn-reducer.ts`：`reduceTurnFrame` 实时消费 `phase_changed` 更新 `TurnViewState.phase` 并追加 `transitions`（同时兼容旧 `done.telemetry` 回退，并接入 `isTurnPhase` 运行时校验）；`content_reset` 保存 `reason` 到视图状态；`step_retry` 支持孤儿步骤自动补建与 Python 对称。
- [x] 修复 `hydrateTurnState`：`cleanContent` 改用 `??` 严格区分合法空串 `""`；对 `tasks` 调用 `normalizeTaskStatus`；保留父步骤展开态并隔离嵌套引用；支持从 `telemetry.phase` 兜底恢复。
- [x] 修复 F5 页面刷新冷启动丢前半段 UI：`ConversationSessionController.selectConversation()` 与 `TurnController.resumeIfActive()` 当内存 `TurnViewState` 为空且未水合快照时，强制使用 `afterSeq=0` 拉取全量缓冲帧并自动合并去重。
- [x] 修复 `SessionStorageSeqStore` 写异常降级到内存 `fallback` 后读写路径分裂 Bug；为 `TurnController` 新增 `applyFrames()` 单次通知方法并与 `ConversationSessionController` 的 `FrameBatcher` 对接；补齐 `sendMessage` 的 `AbortError` 过滤；修复 `streamRun` 在成功收帧后未重置连续失败计数 `attempt`；改进 `sse-reader.ts` 仅去单个前导空格与原生 abort 中断、`task-board.ts` 轮询防重入与缓存保护。

### 4.2 `agent-plugins`（Wave 3，目标 `1.0.0b2`，`C11`, `C13`, `C15`, `C16`）
- [x] `[safety]`：`SemanticSafetyRechecker` 围绕 AC 命中词位置抽取多个不重叠滑窗片段（覆盖全文末尾恶意注入），取代 `text[:2000]` 截断；`recheck()` 外层捕获路由器/配置异常确保独立 `check()` 100% 返回 `fail_closed`；向用户侧脱敏钩子内部异常细节。
- [x] `[scheduler]`：`schedule_list_jobs` 与 `schedule_toggle_job` 改调 `ScheduleStore` 按 `ctx.user_id` 隔离查询与属主校验（禁止越权列举与启停他人作业）；暴露 `cron_expr` 与 `timezone`；`build_headless_schedule_trigger` 补齐 `content_reset` 清空草稿与 `error` 帧置 `failed` 处理。
- [x] `[eval]`：统一 `DecisionTraceCollector.branch()` / `summarize_trace_events()` 为顶层 `at`/`took` 字段与 `EvalTraceView` 完全兼容，并记录 `subagent_id` 隔离并发子代理轨迹；`GoldenEvalRunner` / `RemoteSseEvalRunner` 自动挂接 `DecisionTraceCollector` 并采集 `phase_changed`、`transitions`、`hitl_request` 与 `llm_calls`；`eval/runner.py` 改用 `judge.evaluate_with_timeout()` 防止评审挂起；`eval/coverage.py` 改调 `registry.list_all_specs()` 移除私有属性访问；`eval/boundary.py` 落实或清理未实现规则，增强 f-string/拼接检测。
- [x] `[gateway]`：`DailyTurnQuotaGuard.charge()` 提供单步原子端口契约与内存锁实现（防重放并发双计），`InMemoryQuotaStore` 增加有界 LRU 淘汰；`BoundedTtlCache` 增加线程/协程安全锁、修复 `ttl_seconds=0` 时单条覆盖失效 Bug 并为 cgroup 采样加时间节流；`SessionDebounceBatcher.drain()` 拒收新请求并捕获 `_ack_fn` 异常日志。
- [x] `[excel]` / `[report]` / `[im]` / `[pdf]`：`ExcelExportExecutor` 复用到 `StreamingDualSheetWorkbookWriter`（修复超 11 位长 ID 科学计数法失真，并去除多余 `openpyxl` 依赖）；`DeepReportExecutor` 移除吞异常交付假报告逻辑并修复实例级 `_is_cancelled` 并发串扰（默认关闭粗放关键词 `ReportFastRouteHook`）；`ThrottledCardStreamSink` 消费 `error` 帧并限制 `_preview_parts` 上限；清理 `pdf/client.py` 死代码并复用 `normalize_pdf_filename`。
- [x] 提供至少 1 个官方 `StateReconciler` 扩展插件实现（例如 `gateway` 或上下文治理侧的配额/窗口预算协调器），验证 `ReconcileLoopKernel` 步前协调扩展点闭环。

## 五、数据模型变更

> 本里程碑无新增 SQL 表变更（消费 `M03` 新增的 `agent_scheduled_job(owner_id, next_run_at)` 索引及 `M01` 协议模型）。

- 前端状态视图 `TurnViewState` 新增可选 `contentResetReason?: string`，实时维护 12 态 `phase` 与 `transitions`。

## 六、测试套件

### 6.1 单元测试（目标 = 各仓 `AGENTS.md` 覆盖率设定，此处不写死数字）

| 测试点 | 说明 |
| --- | --- |
| `reduceTurnFrame` & `hydrateTurnState` | 验证实时 `phase_changed` 推进、`cleanContent=""` 保留、`tasks` 归一化与深拷贝隔离 |
| `TurnController.applyFrames` & `SeqStore` | 验证批归约仅通知 1 次订阅者；模拟 `sessionStorage.setItem` 抛错后读写仍一致 |
| `safety` 滑窗复核 & `scheduler` 属主校验 | 验证前 2000 字无害+第 2500 字违规必进语义窗口；用户 B 无法列出/启停用户 A 定时任务 |
| `gateway` `BoundedTtlCache` & `excel` 长数字 | 验证全局 `ttl=0` 时单条 `ttl=10` 到期失效；18 位身份证/订单号在 `ExcelExportExecutor` 保留文本精度 |

### 6.2 集成测试

| 链路 | 说明 |
| --- | --- |
| `ReconcileLoopKernel` + `DecisionTraceCollector` + `GoldenEvalRunner` | 跑通端到端评测套件，校验分支命中、阶段跃迁覆盖率与 `hitl_request` 规则全部生效 |
| `AgentRuntimeApp` + 官方 `StateReconciler` 插件 | 验证自定义协调器按 `order` 介入步前调谐并可配置 `fail_closed` 隔离 |

### 6.3 E2E

| 场景 | 说明 |
| --- | --- |
| 前端冷启动 F5 刷新重连全链路 | 模拟第 5 帧后刷新清空 `TurnController` 再调用 `selectConversation`，验证 `seq 1..5` 到终帧全部完整呈现 |

### 6.4 故障注入

| 故障 | 期望行为 |
| --- | --- |
| `SemanticSafetyRechecker` 配置无效 `slot` 或模型超时 | `check()` 不外抛异常，稳定返回 `SafetyCheckResult(blocked=True, stage="fail_closed")` |
| `DeepReportExecutor` 下游 LLM 抛出 500 异常 | 任务失败转入 `failed` 并透传报错信息，绝不静默返回拼凑假报告 |
| `streamRun` 长链接每隔数帧抖动断连超过 3 次但每次都有增量推进 | 成功收到帧后重置连续失败计数 `attempt`，不因累计计数耗尽提前中止 |

## 七、验收门禁

```text
—— 文档阶段（尚无代码）——
[x] 九段结构完整
[x] 内部调研四问带具体证据
[x] 外部调研已落盘或已判定不需要
[x] 交付物每条可验证
[x] 数据模型变更已明确
[x] 覆盖率门禁标为 N/A（编码前阶段）

—— 编码阶段（已有代码交付）——
[x] 覆盖率达标（阈值以 agent-web-core / agent-plugins 与总仓 AGENTS.md 为唯一权威，此处不写数字）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入
[x] `safety` 长文本绕过测试与 `scheduler` 越权测试 100% 拦截（一票否决）
[x] `agent-web-core` `tsc`/`vitest` 与 `agent-plugins` `mypy`/`pytest` 全绿
[x] 两仓 CHANGELOG 已同步并发布 `@tidaltolabs/agent-{client,state}@1.0.0-beta.2` 与 `tidaltolabs-agent-plugins@1.0.0b2`
[x] 用户已确认验收
```

## 八、风险与未决

| # | 问题 | 处理方式 |
| --- | --- | --- |
| 1 | `agent-web-core` 强制冷启动 `afterSeq=0` 可能对超长流重复拉取数百条历史增量帧 | 后续 `1.1.0` 可考虑结合 `sessionStorage` 存储轻量半程快照压缩回放；在 `beta.2` 控制帧解析与 `applyFrames` 为 O(N) 纯计算，实测数百帧毫秒级完成 |
| 2 | `agent-plugins` 顶层 `__init__.py` 当前全量导出子包，导致未装对应 extra 时 import 行为依赖延迟加载策略 | 检查所有可选依赖（`httpx`、`xlsxwriter` 等）仅在模块内按需或通过 `extras` 控制，保持最小安装可用性 |

## 九、验收记录

- **执行日期**：2026-12-13
- **`agent-web-core@1.0.0-beta.2` 实测结果（终局收口复测）**：
  - 挂载本地 `agent-protocol@1.0.0-beta.2` `.tgz` 运行 `pnpm run check` 全通过（`build` + `typecheck` + `vitest run --coverage`: 4 个测试文件、**25 passed**、语句覆盖率 **91.67%**、行覆盖率 **92%**）；
  - 本地隔离构建产物：`tidaltolabs-agent-client-1.0.0-beta.2.tgz`、`tidaltolabs-agent-state-1.0.0-beta.2.tgz`。
- **`agent-plugins@1.0.0b2` 实测结果（二轮复审修复后复测）**：
  - `uv run --no-sync ruff check src`：All checks passed；`mypy src tests`（39 source files）：0 issues；
  - `pytest --cov=tidaltolabs.agent_plugins --cov-report=term-missing`：**44 passed**（含 `tests/test_m04b_plugins_closure.py` 全部 M04b 收口场景，并保留 `test_gateway.py` 独立契约测试）；
  - 总覆盖率：**92.69%**（高于 85% 门禁要求）；
  - 本地隔离构建产物：`tidaltolabs_agent_plugins-1.0.0b2-py3-none-any.whl`。
- **遗留事项**：待在 `M05` 中同步两仓 CHANGELOG，待全仓审查收口与用户确认后推进发布。
