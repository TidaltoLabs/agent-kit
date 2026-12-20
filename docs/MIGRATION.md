# TidaltoLabs Agent Kit 接入选型与 `v1.0 -> v1.1` 迁移指南

本指南面向 `agent-kit` **`v1.1.0`** 系列宿主应用提供接入模式选型、连接池/系统提示词关键不变量、**`v1.0.0 -> v1.1.0-rc.3` 完整破坏性变更迁移清单**、**全 24 个多参构造器 `Ports × Config` 新基线对照表**以及端到端实战代码示例。

> **重要策略变化（`D29` & `v1.1.0-rc.2` 新基线）**：
> - 原 `v1.0` 期间保留的 4 处过渡兼容垫片已在 `v1.1.0-rc.1` 彻底移除；
> - `v1.1.0-rc.2` 进一步完成**全 8 仓 24 个 `>= 10` 参公开类构造器的 `Ports × Config` 纯净重构（零旧扁平兼容参数）**，全套件手工 `__init__ >= 10` 参公开构造器从 **24 降至 0**；同时落地两大生产宿主（`huanxi-menagement`、`big-data-project`）实测反馈的 8 项打磨。

---

## 一、高频架构选型速查表

### 1. 运行时接入模式选型

| 接入形态 | 核心依赖包 | 核心入口与端口 | 典型宿主场景 |
| --- | --- | --- | --- |
| **纯核心控制平面**（无 runtime） | `tidaltolabs-agent-protocol`、`tidaltolabs-agent-llm`、`tidaltolabs-agent-core`、`tidaltolabs-agent-plugins` | `AgentRuntimeApp`、`ReconcileLoopKernel`、`TurnSpec`、`TurnState` | 自有全套状态机/事件管线，仅复用 LLM 多协议路由、ReAct 控制平面或 IM/Safety/Gateway/PDF 插件 |
| **无表微内核直驱**（零 ORM / 零 Web 框架） | 在上层基础上增加 `tidaltolabs-agent-runtime` | `TurnRunner` + 3 窄端口：`TurnContextLoader`、`ToolResultPairingPort`、`EmptyReplyFallbackPort` | 飞书/企微/钉钉 IM 事件网关、CLI 工具、Celery/Cron 后台任务，或存量消息表直接对接 C7 配对与空回复兜底 |
| **Web / SSE 完整同构套件** | `tidaltolabs-agent-runtime[sqlalchemy,fastapi,redis]` | `TurnLifecycleCoordinator`（+ `RunStreamBroker`）+ `agent-runtime-sqlalchemy`（模式 A/B/C 或 7 表）+ `agent-runtime-fastapi` | 需要 HTTP `afterSeq` 断点续流、会话防重入锁、独立 AsyncTask/HitlDraft 治理与标准 OpenAPI 路由的 Web 后端 |

### 2. `LlmRouter` 连接池与事件循环选型（`v1.1.0-rc.2` 新签名）

| 宿主运行模型 | 推荐配置 | 原理解析与回收约束 |
| --- | --- | --- |
| **长驻多 Worker / 短生命周期 `asyncio.run()`** | `LlmRouter(cfg, options=RouterOptions(http_client_factory=factory))`（`loop_isolated_clients=False`） | 每次借用都在当前 loop 创建并在退出借用时同 loop 关闭，避免 TCP transport 跨 loop 绑定引发 `ResourceWarning` |
| **自定义客户端工厂 + 常驻事件循环连接池复用** | `LlmRouter(cfg, options=RouterOptions(http_client_factory=factory, loop_isolated_clients=True))` | 通过自定义工厂懒创建并按活跃 loop 池化复用，同时纳入并发 `reload()` 二次校验与原子 `_inflight_counts` 计数 |
| **多线程 / 多长驻事件循环进程** | `LlmRouter(cfg, options=RouterOptions(loop_isolated_clients=True))` + loop 退出前 `await router.aclose_current_loop()` | 每个活跃 loop 复用各自隔离连接池 |
| **单一全局主循环** | `LlmRouter(cfg)` 或 `LlmRouter(cfg, options=RouterOptions(http_client=client))` | 进程关停时统一执行 `await router.aclose()` |

### 3. 系统提示词优先级与扩展顺序

1. **`TurnSpec.system_prompt_override`**：最高优先级（硬锁定覆盖）。
2. **`ctx.system_prefix_override`（受信任字段）**：次高优先级（`metadata["system_prefix_override"]` 与 `guard_system_prefix_append` 视为保留键，HTTP 入口拒收 422 / 内核剥离，须经 `on_context_created` 直接写入受信任字段 `ctx.system_prefix_override`）。
3. **`ModeSpec.system_prompt`**（含 `resolve_system_prompt(ctx)`）：默认模式基础提示词。
4. **`GuardAllow.system_prefix_append`**：在确定前 3 项基准前缀后，由内核统一执行结构化后置拼接（跨轮复用同一 `AgentContext` 时 `ingress_route` 会在 `run_pre_turn_guards=True` 下自动清理上一轮残留）。

---

## 二、中文宿主 3 处必配清单（语种中性化防静默回退）

自 `v1.1.0-rc.1` 起默认语种切为英文（`en`）+ `UTC`。中文宿主请务必检查以下 **3 处配置**，避免未报错情况下静默注入英文提示词或英文 UTC 时间：

```python
from tidaltolabs.agent_core import AgentRuntimeApp, DefaultZhPromptCatalog
from tidaltolabs.agent_core.hooks import TimeContextSuffixHook
from tidaltolabs.agent_llm.handoff import HandoffPolicy

# 1. 运行时主应用显式挂载中文 PromptCatalog
app = AgentRuntimeApp(llm=router, prompt_catalog=DefaultZhPromptCatalog())

# 2. 时间上下文钩子：v1.1.0-rc.2 起经 app.register_hook(...) 挂载时，
#    若未显式传入 locale，会自动继承 app.prompt_catalog 的语种；
#    仍须显式设置业务时区（默认 UTC）！
app.register_hook(TimeContextSuffixHook(timezone_name="Asia/Shanghai"))
# 若脱离 app 独立构造且需要中文，也可显式传 locale="zh" 或 prompt_catalog=DefaultZhPromptCatalog()

# 3. 多模态降级 / 交接策略（如启用）显式提供中文文案
handoff_policy = HandoffPolicy(
    modality_labels={"image": "图片", "audio": "音频", "file": "文件"},
    unsupported_modality_template="[附件 {label}{extra}：当前模型不支持该模态，已降级]",
    unsupported_modality_extra_template="（{filename}）",
    artifact_ref_fallback_label="未命名产物",
    artifact_ref_template="[产物引用：{label}（{kind}{uid_part}{status_part}）]",
    empty_message_placeholder="（空）",
)
```

---

## 三、`v1.1.0-rc.2` 全 24 个构造器 `Ports × Config` 新基线迁移对照表

> 所有新 Config / Ports / Spec 均使用 `@dataclass(frozen=True, kw_only=True)`，**旧扁平兼容参数已全部移除**（AST 扫描全 8 仓手工 `__init__ >= 10` 参公开构造器：`24 -> 0`）。

### L0 · `agent-llm`（1 个）

| 类名 | 规范模块 | 新基线签名 |
| --- | --- | --- |
| `LlmRouter` | `tidaltolabs.agent_llm` | `LlmRouter(config: LlmKitConfig, *, options: RouterOptions \| None = None)` |

### L1 · `agent-core`（5 个）

| 类名 | 规范模块 | 新基线签名 |
| --- | --- | --- |
| `IntentGuardHook` | `tidaltolabs.agent_core.hooks` | `IntentGuardHook(config: IntentGuardConfig \| None = None, *, llm_fallback=None, conflict_arbitrator=None)` |
| `SchemaValidateAndRepairHook` | `tidaltolabs.agent_core.validation` | `SchemaValidateAndRepairHook(config: SchemaRepairConfig \| None = None, *, should_repair=None, schema_resolver=None, post_repair_validator=None)` |
| `DeclarativePackRouterHook` | `tidaltolabs.agent_core.hooks` | `DeclarativePackRouterHook(pack_questions, *, config: PackRouterConfig \| None = None)` |
| `SubagentRunner` | `tidaltolabs.agent_core.subagent` | `SubagentRunner(registry, compaction=None, pipeline=None, kernel=None, *, config: SubagentRunnerConfig \| None = None)` |
| `McpToolAdapter` | `tidaltolabs.agent_core.tools` | `McpToolAdapter(name, url, *, config: McpAdapterConfig \| None = None)` |

### L1 · `agent-runtime` 3 包（7 个）

| 类名 | 规范模块 | 新基线签名 |
| --- | --- | --- |
| `TurnRunner` | `tidaltolabs.agent_runtime` | `TurnRunner(*, app, ports: TurnPorts \| None = None, config: TurnRunnerConfig \| None = None)` |
| `TurnLifecycleCoordinator` | `tidaltolabs.agent_runtime` | `TurnLifecycleCoordinator(*, broker, runner=None, app=None, ports: TurnPorts \| None = None, config: TurnRunnerConfig \| None = None)` |
| `RunnerExecutionSession` | `tidaltolabs.agent_runtime.runner.session` | `RunnerExecutionSession(runner, *, identity: SessionIdentity, options: SessionRunOptions)` |
| `RedisStreamBroker` | `tidaltolabs.agent_runtime` | `RedisStreamBroker(connection: RedisBrokerConnection \| None = None, *, config: RedisBrokerConfig \| None = None)` |
| `AsyncJobManager` | `tidaltolabs.agent_runtime` | `AsyncJobManager(task_ledger, artifacts, *, conversations=None, broker=None, config: AsyncJobConfig \| None = None)` |
| `EmbeddedJsonAuditStore` | `tidaltolabs.agent_runtime_sqlalchemy` | `EmbeddedJsonAuditStore(session_provider, spec: EmbeddedAuditTableSpec, *, options: EmbeddedAuditOptions \| None = None)` |
| `MessageCodecAdapter` | `tidaltolabs.agent_runtime_sqlalchemy` | `MessageCodecAdapter(session_provider, spec: MessageCodecTableSpec, codec: MessageRowCodec)` |

### L2 · `agent-plugins` 与 `agent-eval`（11 个）

| 类名 | 规范模块 | 新基线签名 |
| --- | --- | --- |
| `MultiRoundHitlConfirmHook` | `tidaltolabs.agent_plugins.hitl_confirm` | `MultiRoundHitlConfirmHook(config: HitlConfirmConfig \| None = None)`；其中 `HitlConfirmConfig(tool_names=..., task_kind=..., draft_store=..., request_builder=..., policy=HitlPolicyConfig(...), callbacks=HitlCallbacks(...), ui=HitlUiDefaults(...))` 三分层 |
| `StreamingDualSheetWorkbookWriter` | `tidaltolabs.agent_plugins.excel` | `StreamingDualSheetWorkbookWriter(output_path, *, display_headers, raw_headers, write_config: ExcelWriteConfig \| None = None, style_config: WorkbookStyleConfig \| None = None)`（`ExcelWriteConfig`/`WorkbookStyleConfig` 定义于零 `agent-runtime` 依赖的 `excel._write_config`） |
| `PdfRenderClient` | `tidaltolabs.agent_plugins.pdf` | `PdfRenderClient(base_url=None, *, morphdoc_client=None, config: PdfClientConfig \| None = None)`（支持直接注入 `MorphdocClient`，两者同传或全空抛 `ValueError`） |
| `KeyPrefixBucketChunkStrategy` | `tidaltolabs.agent_plugins.excel` | `KeyPrefixBucketChunkStrategy(column, *, config: KeyPrefixChunkConfig \| None = None)` |
| `ThrottledCardStreamSink` | `tidaltolabs.agent_plugins.im` | `ThrottledCardStreamSink(renderer, send_card_fn, patch_card_fn, *, config: CardStreamConfig \| None = None)`（含 `circuit_breaker_error_text`） |
| `DefaultExportSqlCapturePolicy` | `tidaltolabs.agent_plugins.excel` | `@dataclass(frozen=True, kw_only=True)`（关键字字段构造） |
| `ExcelHitlGranularityInspector` | `tidaltolabs.agent_plugins.excel` | `@dataclass(frozen=True, kw_only=True)`（关键字字段构造） |
| `SemanticSafetyRechecker` | `tidaltolabs.agent_plugins.safety` | `@dataclass(frozen=True, kw_only=True)`（关键字字段构造） |
| `ReplyLanguageExitGateHook` | `tidaltolabs.agent_plugins.egress` | `ReplyLanguageExitGateHook(config: ReplyLanguageConfig \| None = None, *, user_text_resolver=None, on_enforced=None)` |
| `RemoteHttpSseEvalTransport` | `tidaltolabs.agent_eval` | `RemoteHttpSseEvalTransport(base_url, *, config: RemoteSseTransportConfig \| None = None)` |
| `RemoteSseEvalRunner` | `tidaltolabs.agent_eval` | `RemoteSseEvalRunner(base_url=None, *, transport=None, transport_config: RemoteSseTransportConfig \| None = None, config: RemoteEvalConfig \| None = None)` |

---

## 四、`v1.1.0-rc.2` 双宿主反馈打磨项迁移说明

### 1. `SystemOneAdapter` 显式注册（`agent-llm`）
`systemone` 维持默认不注册，但 `tidaltolabs.agent_llm.adapters` 已重新导出 `SystemOneAdapter` 与 `register_systemone_adapter`（零额外三方依赖）：

```python
from tidaltolabs.agent_llm import LlmRouter, RouterOptions, WireApiRegistry
from tidaltolabs.agent_llm.adapters import SystemOneAdapter, register_systemone_adapter

# 方式 A：一行注册到现有 WireApiRegistry 或 LlmRouter
register_systemone_adapter(router)

# 方式 B：显式克隆并注册（推荐隔离多租户配置）
registry = WireApiRegistry().clone()
registry.register_decision("systemone", SystemOneAdapter())
router = LlmRouter(cfg, options=RouterOptions(wire_registry=registry))
```

### 2. `ModelCapabilityRegistry` 日期后缀剥离边界与显式开关（`agent-llm`）
- 默认 `strip_version_suffix=True` 会自动剥离日期后缀（包含 4 位 **`-MMDD`** 规则 `-(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])$`，例如 `deepseek-v4-flash-0901` 命中 `deepseek-v4-flash`）。
- 若宿主表征测试要求严格区分“已登记精确行 vs 未登记快照名”，请显式关闭：
  ```python
  from tidaltolabs.agent_llm import ModelCapabilityRegistry
  caps = ModelCapabilityRegistry(strip_version_suffix=False)
  ```
  `with_overrides` / `with_override_file` / `from_file` 均已透传该参数。

### 3. `HitlResolution` 对称校验（`agent-protocol`）
`tidaltolabs.agent_protocol.HitlResolution` 已补齐与 `agent_runtime_fastapi.HitlResolutionBody` 完全对称的 `@model_validator(mode="after")`，自建 FastAPI 路由直接复用协议层模型时同样会拒绝矛盾载荷（如 `action="revise"` 且 `approved=True`）。

### 4. 前端 `EvidenceTablePayload<TMeta>` / `EvidenceTableView<TMeta>` 泛型
`@tidaltolabs/agent-protocol`（`EvidenceTablePayload<TMeta>` / `EvidenceMetaPayload<TMeta>`）与 `@tidaltolabs/agent-state`（`EvidenceTableView<TMeta>` / `normalizeEvidenceTableView<TMeta>`）均已支持可选泛型参数 `TMeta extends Record<string, unknown> = Record<string, unknown>`，消除下游读取 `metadata` 时的重复类型收窄。

### 5. `safe-sql` `unresolved_tables` 与 `extract_referenced_tables`
- `QueryStaticResult` 新增 `unresolved_tables: list[str]`：AST 解析成功后即使触发 `TABLE_NOT_ALLOWED` 或 `AMBIGUOUS`，也会保留未命中表列表与已解析引用表，便于数据中台映射回资产 ID / 数据源。
- 新增顶层轻量只读入口 `extract_referenced_tables(sql_template, *, dialect="starrocks", default_catalog=None) -> tuple[str, ...]`（`dialect` 原生支持 `"pg"` / `"sr"` 等简称别名）。

### 6. 存量扁平任务表兼容开关与契约测试配对（`agent-runtime`）
开启 `MappedSqlTaskLedgerStore(..., allow_legacy_task_uid_artifact_fallback=True)` 的存量宿主，请使用配对开关验证官方契约套件：

```python
from tidaltolabs.agent_runtime.testing import verify_task_ledger_contract

await verify_task_ledger_contract(ledger, owner_id="u1", check_artifact_uid=False)
```

### 7. `ThrottledCardStreamSink` 与 `circuit_breaker` 终态对齐（`agent-plugins.im`）
`on_frame()` 收到 `done(finish_reason="circuit_breaker")` 且尚未存在 `_error_text` 时，会自动切入失败/熔断态渲染（优先使用 `payload.reason_detail`，缺省回退 `CardStreamConfig.circuit_breaker_error_text`），不再把熔断终态误渲染为正常完成态。

### 8. `v1.1.0-rc.3` 双宿主复验修复要点
- **`agent-core` `tool_batch.py`（P1）**：`ToolPauseHitl` 暂停分支排除触发暂停的 `tc.id` 本身，仅对真正未执行的兄弟工具补齐 `hitl_paused_skip_reason`；单工具暂停不再抢先落库伪造 `tool_results`，确保 `TurnRunner` 的 `repair_paused_siblings` 与审批恢复真实结果写回契约完全一致。
- **`agent-core` `phases/loop_steps.py`（P2-1）**：流式 `done` 分支改用 `getattr(chunk, "model", None)` / `getattr(chunk, "api", None)` 防御，兼容极简鸭子类型 `Chunk`。
- **`agent-runtime-sqlalchemy` `MessageCodecAdapter`（P1）**：完整落地 `ParentJoinSpec` 外键子表读写路径（拓扑 A：无字符串 `conversation_uid` 列、仅含整型 FK 列时，统一解析 `conversation_uid -> parent_pk` 并自动 `setdefault` 回填外键与可选属主列；拓扑 B 同步修复父表查无会话时静默放行漏洞为 Fail-Closed）。
- **`@tidaltolabs/agent-state`（P2）**：根入口 `index.ts` 补齐导出 `normalizeEvidenceTableView` 与 `normalizeChartArtifactView`。
- **`agent-llm` `probe.py`（P2-2）**：`build_window_probe_messages` 与 `probe_context_window` 新增可选参数 `locale: Literal["en", "zh"] = "en"`（默认 `"en"` 保持中性，传 `"zh"` 生成中文双口令提示词）。

---

## 五、`v1.0.0 -> v1.1.0` 四处已移除垫片与各层破坏性变更摘要

### 5.1 四处已移除兼容垫片替换表

| 已移除旧路径（`v1.1.0` 起报 `ImportError`） | 规范新导入路径 | 所属包 |
| --- | --- | --- |
| `tidaltolabs.agent_runtime.sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `tidaltolabs-agent-runtime-sqlalchemy` |
| `tidaltolabs.agent_runtime.fastapi` | `tidaltolabs.agent_runtime_fastapi` | `tidaltolabs-agent-runtime-fastapi` |
| `tidaltolabs.agent_plugins.eval` | `tidaltolabs.agent_eval` | `tidaltolabs-agent-eval` |
| `tidaltolabs.agent_plugins.hitl_confirm`（`HitlDraft` / `HitlDraftStore` / `InMemoryHitlDraftStore` / `RedisHitlDraftStore`） | `tidaltolabs.agent_runtime.hitl_store` | `tidaltolabs-agent-runtime` |

### 5.2 按层级要点汇总

- **L0 · `agent-protocol`**：BI 私有字段（`scopeCode`/`scopeName`/`exportTicket`/`sqlTrace`）收敛至 `metadata`；严校 `NaN`/`Infinity`/无效公历日期/Unix 时间戳；19 联判别联合 + `readonly`；`HitlResolution` 对称校验。
- **L0 · `agent-llm`**：模型目录外置 JSON；`SystemOneAdapter` 插件化并可在 `adapters` 显式再导出；`ModelCapabilityRegistry` 支持 `strip_version_suffix`；`LlmRouter(cfg, options=RouterOptions(...))`。
- **L0 · `safe-sql`**：移除 `SpaceTable` 与中文 BI 正则，统一使用 `AllowedTableSpec`；下沉零依赖 `lexer.py`（支持 `"pg"`/`"sr"`）；新增 `unresolved_tables` 与 `extract_referenced_tables`。
- **L1 · `agent-core`**：`TurnState` 由 42 字段收敛至 25 字段；`ExecutionProfile` 取代子代理 7-flag；顶层 `__all__` 由 184 符号收敛至 **75 个核心符号**（完整对照见第六节）；新增 `PromptCatalog` 并迁出 `egress` 至 `agent-plugins`；5 个多参构造器收敛为 Config。
- **L1 · `agent-runtime`（3 包）**：移除 `AgentSessionService`，确立 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型；`TurnHistoryPort` 显式新增 `*, user_id`；`MappedSqlTaskLedgerStore` 缺 `artifact_uid` 默认 Fail-Closed；`BoundSessionProvider` 默认 `begin_nested()` SAVEPOINT；7 个构造器收敛为 `Ports × Config` / `Spec`。
- **L1 · `agent-web-core`（2 包）**：`EvidenceTableView<TMeta>` 泛型支持；`circuit_breaker` 归约为 `status: "error", phase: "failed"`；`getHitlRevisionMeta` 默认 `maxRevisions=3`；新增 401 单飞刷新 `request`/`requestJson`/`requestBlob`。
- **L2 · `agent-plugins`（2 包）**：顶层 `__all__` 收敛至 19 符号（PEP 562 惰性加载）；移除 3 个空 extras；接入 `entry_points` 发现；11 个构造器收敛为 Config/Spec；`excel/_write_config.py`/`excel/workbook.py`/`im`/`agent_eval` 严格保持零 `agent-runtime` 依赖。

---

## 六、`agent_core` 移出顶层符号 → 规范子模块速查表（共 118 项，按字母排序）

> 以下对照表由脚本自动比对 `agent-core` `v1.0.0..HEAD` 顶层 `__all__` 生成。存量宿主升级时可直接按符号批量替换导入路径。

| 符号（原 `tidaltolabs.agent_core.*`） | `v1.1.0` 规范子模块 |
| --- | --- |
| `AccessPolicy` | `tidaltolabs.agent_core.policy` |
| `AllowAllAccessPolicy` | `tidaltolabs.agent_core.policy` |
| `AnyDecisionHook` | `tidaltolabs.agent_core.hooks` |
| `BeforeStepCallback` | `tidaltolabs.agent_core.kernel` |
| `BeforeToolVerdict` | `tidaltolabs.agent_core.hooks` |
| `BudgetAccount` | `tidaltolabs.agent_core.compaction` |
| `BudgetNudgeBuilder` | `tidaltolabs.agent_core.kernel` |
| `BudgetNudgeReconciler` | `tidaltolabs.agent_core.kernel` |
| `BudgetTier` | `tidaltolabs.agent_core.compaction` |
| `CircuitBreakerDecision` | `tidaltolabs.agent_core.memory` |
| `CompactionOutcome` | `tidaltolabs.agent_core.compaction` |
| `ConflictArbitratorFn` | `tidaltolabs.agent_core.hooks` |
| `ContextBudgetReconciler` | `tidaltolabs.agent_core.kernel` |
| `DEFAULT_BUSINESS_FALLBACK_PROFILE` | `tidaltolabs.agent_plugins.egress` |
| `DEFAULT_LANGUAGE_FALLBACK_REPLY` | `tidaltolabs.agent_plugins.egress` |
| `DEFAULT_MISSING_TOOL_RESULT_PLACEHOLDER` | 已移除（请改用 `TurnRunnerConfig.paused_sibling_placeholder`） |
| `DEFAULT_NON_SECRET_KEYS` | `tidaltolabs.agent_core.sanitizer` |
| `DEFAULT_SANITIZER_RULES` | `tidaltolabs.agent_core.sanitizer` |
| `DEFAULT_SENSITIVE_KEY_EXACT` | `tidaltolabs.agent_core.sanitizer` |
| `DEFAULT_SENSITIVE_KEY_SUBSTRINGS` | `tidaltolabs.agent_core.sanitizer` |
| `DEFAULT_TECHNICAL_FALLBACK_PROFILE` | `tidaltolabs.agent_plugins.egress` |
| `DeclarativePackRouterHook` | `tidaltolabs.agent_core.hooks` |
| `DisclosureDelta` | `tidaltolabs.agent_core.tools` |
| `DraftInspection` | `tidaltolabs.agent_core.output_guard` |
| `EventSink` | `tidaltolabs.agent_core.context` |
| `ExitVerdict` | `tidaltolabs.agent_core.hooks` |
| `ExternalMessageReconciler` | `tidaltolabs.agent_core.kernel` |
| `GuardFallbackFn` | `tidaltolabs.agent_core.hooks` |
| `GuardVerdict` | `tidaltolabs.agent_core.hooks` |
| `HttpApiEndpoint` | `tidaltolabs.agent_core.tools` |
| `HttpApiToolAdapter` | `tidaltolabs.agent_core.tools` |
| `IntentGuardHook` | `tidaltolabs.agent_core.hooks` |
| `LanguageEnforcedCallback` | `tidaltolabs.agent_plugins.egress` |
| `LocalToolAdapter` | `tidaltolabs.agent_core.tools` |
| `MIN_COMPACT_GAIN_RATIO` | `tidaltolabs.agent_core.compaction` |
| `McpToolAdapter` | `tidaltolabs.agent_core.tools` |
| `MicroCompactedCallback` | `tidaltolabs.agent_core.kernel` |
| `ModeFallbackProfile` | `tidaltolabs.agent_core.output_guard` |
| `OnStepPersistedCallback` | `tidaltolabs.agent_core.kernel` |
| `OutputRetryPolicy` | `tidaltolabs.agent_core.output_guard` |
| `OutputSanitizerExitGateHook` | `tidaltolabs.agent_core.hooks` |
| `OutputSurfaceGuard` | `tidaltolabs.agent_core.output_guard` |
| `PackRouterCallback` | `tidaltolabs.agent_core.hooks` |
| `PackRouterHitlResolver` | `tidaltolabs.agent_core.hooks` |
| `PackRouterStateBuilder` | `tidaltolabs.agent_core.hooks` |
| `PolymorphicSubtaskDispatcher` | `tidaltolabs.agent_core.subagent` |
| `PostRepairValidatorFn` | `tidaltolabs.agent_core.validation` |
| `ProgressiveDisclosureHook` | `tidaltolabs.agent_core.disclosure` |
| `ProtocolPairingReconciler` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_BUDGET_NUDGE` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_CONTEXT_BUDGET` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_CUSTOM_DEFAULT` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_EXTERNAL_MESSAGES` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_PROTOCOL_PAIRING` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_THINKING_POLICY` | `tidaltolabs.agent_core.kernel` |
| `RECONCILER_ORDER_TOOL_VISIBILITY` | `tidaltolabs.agent_core.kernel` |
| `ReconcileResult` | `tidaltolabs.agent_core.kernel` |
| `ReplyLanguageExitGateHook` | `tidaltolabs.agent_plugins.egress` |
| `RiskVerdict` | `tidaltolabs.agent_core.policy` |
| `RouteVerdict` | `tidaltolabs.agent_core.hooks` |
| `RunStartedExtraBuilder` | `tidaltolabs.agent_core.kernel` |
| `SanitizerRule` | `tidaltolabs.agent_core.sanitizer` |
| `SchemaResolverFn` | `tidaltolabs.agent_core.validation` |
| `SchemaValidateAndRepairHook` | `tidaltolabs.agent_core.validation` |
| `ShouldRepairFn` | `tidaltolabs.agent_core.validation` |
| `StandardRiskPolicy` | `tidaltolabs.agent_core.policy` |
| `StepLlmDirective` | `tidaltolabs.agent_core.kernel` |
| `StepOptionsContext` | `tidaltolabs.agent_core.kernel` |
| `StepOptionsResolver` | `tidaltolabs.agent_core.kernel` |
| `StepPresentation` | `tidaltolabs.agent_core.kernel` |
| `StepPresentationResolver` | `tidaltolabs.agent_core.kernel` |
| `StructuredFallbackBuilder` | `tidaltolabs.agent_core.output_guard` |
| `SubagentEventCallback` | `tidaltolabs.agent_core.subagent` |
| `SubagentFrameProjector` | `tidaltolabs.agent_core.subagent` |
| `SubtaskCustomHandler` | `tidaltolabs.agent_core.subagent` |
| `TIGHTENED_KEEP_TOOL_ROUNDS` | `tidaltolabs.agent_core.compaction` |
| `ThinkingDowngradePolicy` | `tidaltolabs.agent_core.kernel` |
| `ThinkingPolicyReconciler` | `tidaltolabs.agent_core.kernel` |
| `TimeContextSuffixHook` | `tidaltolabs.agent_core.hooks` |
| `ToolAuditListener` | `tidaltolabs.agent_core.tools` |
| `ToolBatchExecutor` | `tidaltolabs.agent_core.tool_batch` |
| `ToolBatchOutcome` | `tidaltolabs.agent_core.tool_batch` |
| `ToolDisclosureEffect` | `tidaltolabs.agent_core.tools` |
| `ToolExecutionError` | `tidaltolabs.agent_core.errors` |
| `ToolGraph` | `tidaltolabs.agent_core.tool_graph` |
| `ToolHandler` | `tidaltolabs.agent_core.tools` |
| `ToolResultBudgetHook` | `tidaltolabs.agent_core.disclosure` |
| `ToolRiskPolicy` | `tidaltolabs.agent_core.policy` |
| `ToolVisibilityReconciler` | `tidaltolabs.agent_core.kernel` |
| `TransitionListener` | `tidaltolabs.agent_core.kernel` |
| `UNFINISHED_OPENING` | `tidaltolabs.agent_plugins.egress` |
| `UnfinishedTenseExitGateHook` | `tidaltolabs.agent_plugins.egress` |
| `UserTextResolverFn` | `tidaltolabs.agent_plugins.egress` |
| `annotate_tool_parameters` | `tidaltolabs.agent_core.tool_graph` |
| `apply_active_window_pruning` | `tidaltolabs.agent_core.compaction` |
| `build_tool_graph` | `tidaltolabs.agent_core.tool_graph` |
| `call_signature` | `tidaltolabs.agent_core.memory` |
| `canonical_args_key` | `tidaltolabs.agent_core.memory` |
| `compaction_helped` | `tidaltolabs.agent_core.compaction` |
| `compose_tool_observation` | `tidaltolabs.agent_core.kernel` |
| `contains_word_boundary_hint` | `tidaltolabs.agent_core.hooks` |
| `create_expand_tools_spec` | `tidaltolabs.agent_core.disclosure` |
| `create_search_tools_spec` | `tidaltolabs.agent_core.disclosure` |
| `decide_budget_tier` | `tidaltolabs.agent_core.compaction` |
| `ensure_tool_call_pairing` | `tidaltolabs.agent_core.compaction` |
| `estimate_messages_tokens` | `tidaltolabs.agent_core.compaction` |
| `estimate_text_tokens` | `tidaltolabs.agent_core.compaction` |
| `estimate_tools_tokens` | `tidaltolabs.agent_core.compaction` |
| `fenced_block` | `tidaltolabs.agent_core.sanitizer` |
| `is_english_dominant` | `tidaltolabs.agent_plugins.egress` |
| `language_ratio` | `tidaltolabs.agent_plugins.egress` |
| `looks_unfinished` | `tidaltolabs.agent_plugins.egress` |
| `micro_compact_messages` | `tidaltolabs.agent_core.compaction` |
| `normalize_tool_args` | `tidaltolabs.agent_core.kernel` |
| `rank_tools` | `tidaltolabs.agent_core.tool_graph` |
| `sanitize_untrusted_line` | `tidaltolabs.agent_core.sanitizer` |
| `strip_tag_characters` | `tidaltolabs.agent_core.sanitizer` |
| `validate_tool_arguments` | `tidaltolabs.agent_core.validation` |

---

## 七、生产实战代码示例（`v1.1.0-rc.2` 规范）

### 存量 PostgreSQL 自有表三模式接入 + `EmbeddedAuditTableSpec` / `EmbeddedAuditOptions`

```python
from tidaltolabs.agent_runtime_sqlalchemy import (
    CompositeAuditStore,
    EmbeddedAuditOptions,
    EmbeddedAuditTableSpec,
    EmbeddedJsonAuditStore,
    MappedSqlConversationStore,
    MappedSqlToolAuditStore,
    ParentJoinSpec,
    TableMappingSpec,
)

conv_join = ParentJoinSpec(
    parent_table=t_ai_conversation,
    fk_column="conversation_id",
    parent_pk_column="id",
    conversation_uid_column="conversation_uid",
    user_id_column="user_id",
    owner_codec=int,
)

conv_store = MappedSqlConversationStore(
    session_factory,
    TableMappingSpec(
        table=t_ai_conversation,
        columns={
            "conversation_uid": "conversation_uid",
            "user_id": "user_id",
            "mode": "mode",
            "title": "title",
            "rolling_summary": "rolling_summary",
            "created_at": "created_at",
            "updated_at": "updated_at",
        },
        owner_codec=int,
    ),
)

turn_audit_store = EmbeddedJsonAuditStore(
    session_factory,
    EmbeddedAuditTableSpec(
        table=t_ai_message,
        json_column="evidence",
        nested_key="turn_audit",
        run_id_column="run_id",
        conversation_uid_column=None,
        user_id_column=None,
        created_at_column="created_at",
        primary_key_column="id",
        base_where=[t_ai_message.c.role == "assistant"],
        parent_join=conv_join,
    ),
    options=EmbeddedAuditOptions(
        by_alias=False,
        owner_codec=int,
    ),
)

tool_audit_store = MappedSqlToolAuditStore(
    session_factory,
    TableMappingSpec(
        table=t_ai_tool_audit,
        columns={"conversation_id": "conversation_id", "run_id": "run_id", "ok": "ok", "error_code": "error_code"},
        parent_join=conv_join,
        owner_codec=int,
    ),
)
audit_store = CompositeAuditStore(turn_store=turn_audit_store, tool_store=tool_audit_store)
```
