# TidaltoLabs Agent Kit 接入选型与迁移指南（`v1.5.0 -> v1.5.1` / `v1.4.1 -> v1.5.0` / `v1.4.0 -> v1.4.1` / `v1.3.2 -> v1.4.0` / `v1.3.1 -> v1.3.2` / `v1.3 -> v1.3.1` / `v1.3-rc.1 -> rc.2` / `v1.2 -> v1.3` / `v1.1 -> v1.2` / `v1.0 -> v1.1`）

本指南面向 `agent-kit` 系列宿主应用提供 **`v1.5.0 -> v1.5.1` 零破坏流取消加固、方言注册表与 B 刀 P2 窄端口接入指引**（已正式发布 GA）、**`v1.4.1 -> v1.5.0` 零破坏升级、Epoch Guard 热更安全闸与 B 刀 P0/P1 接入指引**（已正式发布 GA）、**`v1.4.0 -> v1.4.1` 零破坏缺陷收口与 FastAPI 集成避坑说明**（已正式发布 GA）、**`v1.3.2 -> v1.4.0` 零破坏框架化内收与行为收紧说明**（已正式发布 GA）、**`v1.3.1 -> v1.3.2` 零破坏升级说明**（已正式发布 GA）、**`v1.3.0 -> v1.3.1` 零破坏升级说明**、**`v1.3.0-rc.1 -> v1.3.0-rc.2` 升级说明**、**`v1.2.0 -> v1.3.0` 零破坏增量接入指南**、**`v1.1 -> v1.2` 零破坏演进指引**、静态兼容性检查 CLI 用法，并完整保留 **`v1.0.0 -> v1.1.0` 历史破坏性变更迁移清单**与**全 24 个多参构造器 `Ports × Config` 新基线对照表**。

---

## 零-I、`v1.5.0 -> v1.5.1` 升级与 B 刀 P2 窄端口接入指引（✅ 已正式发布 GA）

> [!NOTE]
> **零破坏、零新依赖与零强制 DDL 声明**：`v1.5.1` 修复了 `v1.5.0` 宿主接入实测的流取消与 `getHeaders` TS DX 微瑕，并完整收口 B 刀 P2（`safe-sql` `DialectSpec`/`DialectRegistry` + `SqlAstGuardHook`，`agent-plugins` `pdf`/`safety`/`excel` 与 `agent-eval` 四组窄端口）。详见 [SEAMS.md §十一](SEAMS.md)。

### 1. `@tidaltolabs/agent-client` 流取消幂等安全与 `getHeaders` 类型 DX
- 缺失 `body.cancel` 的精简 `ReadableStream` mock 或旧环境 polyfill 不再触发 `TypeError: resp.body?.cancel is not a function` 掩盖 `SseStreamInterruptedError`；原生 `resp.body` 与纯 `AsyncIterable` 两条路径均保证单次幂等取消并隔离同步/异步抛错。
- `getHeaders` 现接受返回 `Record<string, string | undefined>`，可移除严格 TS 下空对象 `{}` 的显式返回类型标注；内部合并自动跳过 `undefined` 值键（不会删除已有同名头）。

### 2. `tidaltolabs-safe-sql` 方言注册表与单趟 AST 守卫
- 从 `tidaltolabs.safe_sql` 导出 `DialectSpec`、`DialectRegistry`、`DEFAULT_DIALECT_REGISTRY`（只读不可变）、`build_default_dialect_registry()`、`SqlAstGuardContext` 与 `SqlAstGuardHook`。
- 局部定制方言时请使用 `reg = build_default_dialect_registry()` 再调用 `reg.register(spec)`，切勿向全局 `DEFAULT_DIALECT_REGISTRY` 写入（会抛 `TypeError`）。
- `SafeSqlProfile(...)` 与 `check_query_static(...)` 均新增可选参数：`dialect_registry`、`extra_forbidden_function_prefixes`、`forbidden_schemas`、`custom_guards`、`strict_dialect`（默认 `False` 兼容旧透传，`True` 时未知方言报 `UNSUPPORTED_DIALECT`）。

### 3. `tidaltolabs-agent-plugins` 与 `tidaltolabs-agent-eval` 四组窄端口
- **`pdf`**：`PdfRendererPort`、`SimplePdfRenderRequest`、`InMemoryPdfRenderer`（`PdfExportExecutor`/`DeepReportExecutor` 无需 `morphdoc` 即可基于内存桩测试）。
- **`safety`**：`LexicalSafetyMatcher`、`SemanticSafetyRecheckerPort`、`InMemoryLexicalMatcher`、`StubSemanticSafetyRechecker`（自定义外部复核器现支持 `ctx=None` 触发并接收 `context`；默认 `SemanticSafetyRechecker` 在 `ctx=None` 时仍维持既有 `stage="lexical"` 直拦）。
- **`excel`**：`ExportArtifactMeta`、`TabularExportWriter`、`InMemoryTabularExportWriter`；`StreamingDualSheetWorkbookWriter` 新增 `write_row(row)` 与 `finalize(...) -> ExportArtifactMeta`（兼容 `close(...)`），`ExcelExportExecutor` 增可选 `writer_factory`。
- **`agent-eval`**：`SingleTurnEvalOutcome`、`SingleTurnEvalTransport`、`RemoteSseSingleTurnTransport`、`InMemorySingleTurnEvalTransport`、`ReplyJudgeProtocol`、`StubReplyJudge`。

---

## 零-H、`v1.4.1 -> v1.5.0` 升级与 B 刀 P0/P1 接入指引（✅ 已正式发布 GA）

> [!NOTE]
> **零破坏、零新依赖与零强制 DDL 声明**：`v1.5.0` 合并了 `v1.4.1` 实机验收回传的 **G1–G4** 与既定 **`v1.5.0` B 刀 P0/P1**，完整兼容 `v1.4.1` 全部 API 与数据库表结构；B 刀 P2（`safe-sql` `DialectSpec` 与 `agent-plugins` 窄端口）顺延至 `v1.5.1`。详见 [SEAMS.md §十](SEAMS.md)。

### 1. [G1 · P0] 开启发版世代熔断守卫（Epoch Guard，开放超管灰测前置条件）

- **运行时入口**：向 `DefaultCheckpointResolver(...)` 传入当前运行镜像的 `current_app_base_commit` 与/或 `current_app_version`（默认 `epoch_mismatch_policy="fallback"`，`allow_cross_epoch_explicit=False`）。
  - 一旦路由中的 `active` 或 `canary`（或超管 `explicit_id`）与当前 Serving 世代不一致，直接熔断回落 `builtin_fallback`，并在 `PinnedCheckpointRef` 中暴露 `fallback_reason="epoch_mismatch"` 与 `stale_epoch_checkpoint_id`。
- **管理后台**：向 `create_evolve_admin_router(...)` / `CheckpointAdminService(...)` 传入相同的 `current_app_base_commit` / `current_app_version`。
  - `GET /checkpoints`、`GET /checkpoints/{id}` 与 `GET /routing` 自动计算并返回非持久化字段 `epochCompatible` / `staleEpoch`；
  - `PUT /routing` 默认拦截跨世代激活（HTTP **409** `CHECKPOINT_STALE_EPOCH`），仅在显式 `forceOverride: true` 且附非空 `reason` 时放行（缺 `reason` 返 **422**）。

### 2. [B 刀 P0] 前端统一迁移至 `AgentTransportPort`（瘦身 300+ 行传输层胶水）

- 从 `@tidaltolabs/agent-client` 引入 `createCustomTransport` 与 `withUnauthorizedSingleFlight` 封装宿主自有 Axios / 小程序 / Electron IPC 单例（支持 `arraybuffer`、响应头大小写归一化、并发 401 单飞刷新重放与 `refreshEpoch` 防二次刷新）。
- 将同一个 `AgentTransportPort` 实例同时传入 `new AgentClient({ transport })` 与 `new CheckpointAdminClient({ transport })`（旧 `fetchImpl` 与旧 `EvolveAdminTransport` 100% 保留兼容）。**注意：401 单飞刷新须二选一**——若已用 `withUnauthorizedSingleFlight` 包装 `transport`，请将动态 `getHeaders` 传给中间件（仅在 401 重放前再次调用）并勿同时向 `AgentClient` 传 `onUnauthorized`，避免叠用导致双层刷新。
- `SeqCheckpointStore` 现支持异步 `T | Promise<T>` 返回值（可无缝接入 IndexedDB / 小程序 Storage）。
- `@tidaltolabs/agent-state` 控制器已解耦为最小结构接口 `TurnClientPort` / `ConversationSessionClientPort` / `TaskBoardClientPort`，并透传 `frameBatcherOptions`。

### 3. [G2 / G3 / G4] 评测指标对齐、便捷导出与 3 级槽位继承

- **`eval_report.json` & `eval_summary`**：`v1.5.0` 起统一在顶层写入 `diag_score` / `regression_score` / `holdout_score` / `tool_error_rate` / `avg_steps` / `prompt_chars`（按 `always_on_keys` 计算；未评严格 `None`）。
- **前端兼容历史归档**：改用 `mergeEvalReportDiagnostics(evalReport, evalSummary, { surfaceFiles })`（或 `parseEvalReportDiagnostics(evalReport, { fallbackSummary: evalSummary, surfaceFiles })`）完成字段级互补合并，保留既有 2 参签名不变。
- **`buildEvolveNarrativeFacts`**：新增只读 `durationMs: number | null`（基于 `startedAt`/`finishedAt` 计算非负毫秒差；若下游存在严格 `toEqual` 快照断言须同步包含 `durationMs`）。
- **Python 人体工学**：`from tidaltolabs.agent_runtime import WORKER_COMPLETION_EVOLVE_STAGES, CompositeAuditStore, JobDispatcherPort, InProcessAsyncJobDispatcher, WebhookJobDispatcher, CallableJobDispatcher, is_checkpoint_epoch_compatible`；`ThreeSetGate.evaluate_three_sets(baseline, candidate)`；`StrongLlmSlotConfig.for_role(role)` 中 `max_tokens` 按 `override -> role_max -> parent` 三级继承，`temperature`/`top_p` 按 `override -> self` 两级继承。

### 4. [B 刀 P1] 可插拔账本、思考编码器与任务派发器

- **`agent-llm`**：`EvolveBudgetGuard(..., ledger_store=shared_store)` 支持共享可插拔 `BudgetLedgerStore`（默认有界 `InMemoryBudgetLedgerStore`）；`register_thinking_encoder(name, encoder)` 支持扩展自定义思考参数策略；`parse_config_dict(..., preset_registry=...)` 支持注入自定义预设表。
- **`agent-runtime`**：`create_evolve_admin_router(..., job_dispatcher=...)` 支持标准 `JobDispatcherPort`（内置 `InProcessAsyncJobDispatcher`、`WebhookJobDispatcher`、`CallableJobDispatcher`，显式 `trigger_evolve_run`/`cancel_evolve_run` 回调仍优先）。

---

## 零-G、`v1.4.0 -> v1.4.1` 缺陷收口与集成避坑说明（✅ 已正式发布 GA）

> [!NOTE]
> **零破坏、零新依赖与零 DDL 声明**：`v1.4.1` 针对 `big-data-project` 生产实机接入 `v1.4.0` 反馈的 6 项通用细节缺口（F1–F6）与 2 项 CI 稳定性问题进行收口，完整兼容 `v1.4.0` 全部接口与数据库表结构。详见 [SEAMS.md §九](SEAMS.md)。

### 1. 宿主可直接移除的薄胶水与新行为要点

| 领域 | 改动 / 新增入口 | 收益与升级说明 |
| --- | --- | --- |
| **前端诊断解析收紧（F1）** | `@tidaltolabs/agent-state`：`parseEvolveReplayStats`、`flattenThreeSetDiagnostics(diag, options?)`、`formatShortSha(sha, length = 8, fallback = "unknown")` | `hitRate` 越界（如 `1.5`、`-0.2`）归为 `null`；全空 `{}` 或全非法对象返回 `null`（部分有效仍返回对象且未传字段保真为 `null`）；`flattenThreeSetDiagnostics` 默认过滤 `count <= 0`（可通过 `{ includeZeroCounts: true }` 保留）；`formatShortSha` 支持自定义空值占位（如 `"-"`） |
| **严守 `None != 0`（F2）** | `agent-eval`：`EvalSetSummary.pass_rate: float \| None`、`GateStatus = "reject_ungraded"`；`agent-evolve`：`OfflineThreeSetEvaluator`、`_summary_helpers.py` | `on_judge_error="ungraded"` 且 `graded_count == 0` 或空集时，`pass_rate` 严格为 `None`（不再伪造 `0.0`），`ThreeSetGate` Fail-Closed 返回 `reject_ungraded` 且 `deltas` 保持 `None`（`to_markdown()` 渲染 `"N/A"`） |
| **槽位级采样参数与 `/v1` 去重（F3）** | `agent-evolve`：`normalize_openai_compat_url`、`StrongLlmSlotConfig` / `ProbeLlmSlotConfig`（`max_tokens`/`temperature`/`top_p` 及角色级 `*_max_tokens`）、`load_evolve_env_config` | 原生解析 `EVOLVE_{STRONG_LLM,DIAGNOSER,PROPOSER,JUDGE,PROBE}_MAX_TOKENS`、`EVOLVE_PROBE_TEMPERATURE`、`EVOLVE_PROBE_TOP_P`；`base_url` 带 `/v1` 后缀时自动去重避免 `/v1/v1/chat/completions`，宿主可删除自研 `split_openai_endpoint` |
| **错误信封辨识与游标批写（F4）** | `agent-evolve`：`EvolveStateDecodeError`、`RestTraceSourceConfig.cursor_commit_every_pages: int = 1` | 服务端误把 `404` 降级为 HTTP `200` JSON 错误信封时抛出清晰 `EvolveStateDecodeError`（不再误报 `case_id 不能为空`）；冷回填期间可按页批量提交游标（`finally` 保证最后成功页落盘） |
| **`awaiting_review` 耗时可观测（F5）** | `agent-runtime`：`WORKER_COMPLETION_EVOLVE_STAGES`、`EvolveWorkerService.ingest_run_event` | Worker 完成进入 `awaiting_review` 即记录 `finished_at`；后续人工审阅跃迁至 `promoted`/`rejected`/`cancelled` 时保留原 Worker `finished_at`（不被多天后审阅时间覆盖），零 DDL |
| **确定性诊断综述纯数据（F6）** | `@tidaltolabs/agent-state`：`buildEvolveNarrativeFacts(diag, options?)` | 零 LLM、零 UI 文案硬编码输出结构化结论分类、三集 Δ、Top N 失分码、录播安全态与推理 Token 占比警示，供宿主薄渲染本地化综述 |

### 2. 关键集成避坑：FastAPI 全局 `HTTPException` 处理器劫持（必读）

> [!WARNING]
> **`agent-runtime-fastapi` 业务错误响应体为 `dict`（而非 `str`）**：`agent-runtime-fastapi` 抛出 `HTTPException(status_code=..., detail={"code": "...", "message": "..."})`。若宿主的全局 `HTTPException` 异常处理器直接将 `exc.detail` 赋给要求 `message: str` 的响应模型（如 Pydantic `Result(code=..., message=exc.detail)`），会在处理 `404`/`412` 时触发 `ValidationError`（**它是 `ValueError` 的子类**）；若宿主同时注册了将 `ValueError` 转为业务 HTTP `200` 的全局处理器，最终会把 `404`/`412` 劫持成 **HTTP `200` 错误信封**，进而破坏 `RestEvolveStateStore` 的 `404 -> None` 与 `412 -> EvolveStateConflictError` 契约。

推荐宿主全局 `HTTPException` 处理器参考写法：

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        code = exc.detail.get("code", exc.status_code)
        message = str(exc.detail.get("message") or "")
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": code, "message": message, "data": None},
            headers=getattr(exc, "headers", None),
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": str(exc.detail), "data": None},
        headers=getattr(exc, "headers", None),
    )
```

---

## 零-F、`v1.3.2 -> v1.4.0` 框架化内收与存储无关化升级说明（✅ 已正式发布 GA）

> [!NOTE]
> **1.x 兼容与存储无关声明**：`v1.4.0` 完整保留 `v1.3.x` 全部低层原语（`EvolveEngine`、`EvolveWorker`、`RestTraceSource`、`OpenAiCompatEvolveClient`、`FileTraceCursorStore`、`TracePoolStore`、`ExperienceLibrary` 等），零新增三方运行依赖，**不强制指定任何存储形态**（PVC、本地盘、REST 代理、SQL 第 4 表、对象存储、内存均属消费方平权可选）。完整接缝见 [SEAMS.md §八](SEAMS.md)，审计报告见 [R12 报告](reviews/R12-v1-4-0-redteam-audit.md)。

### 1. 宿主可大幅删除的胶水与推荐接入点（`~3,300+ -> <= 500 LOC`）

| 领域 | 新增推荐入口 | 可替换掉的宿主自研胶水 |
| --- | --- | --- |
| **双槽位 LLM 与凭据隔离** | `agent_evolve`：`EvolveLlmRouter`、`StrongLlmSlotConfig`、`ProbeLlmSlotConfig`、`assert_no_forbidden_env`、`load_evolve_env_config`、`AgentLlmRouterEvolveAdapter` | 多角色模型配置、USD 计价、400 剥离/429 退避/504 降档、环境变量黑名单检查 |
| **只读回放桩与防串扰** | `agent_core.checkpoint`：`build_readonly_stub_registry`、`ReadonlyStubInvocationError`、`ToolReplayFixture.clone()`；`agent_evolve`：`OfflineReplayProbeRunner`、`BaseOfflineEvolveTarget` | 空 `ToolRegistry()` 导致 `hits=0` 陷阱、手工克隆 FIFO 防 `INV`/`DOM` 串扰 |
| **三集离线评估与提案** | `agent_evolve`：`OfflineThreeSetEvaluator`、`HardRule`、`LlmSurgicalProposalGenerator`、`EvolveWorkerApp`、`run_evolve_worker_cli` | 并发探针、空/截断硬规则、中性 Judge 管道、手术式提示词编辑、CLI 与退出码 `0/1/2/3/4`（详见 [minimal_host_evolve_adapter.py](../examples/minimal_host_evolve_adapter.py)，190 行） |
| **存储无关两层窄端口** | `agent_evolve`：`EvolveStateStore`（`InMemory`/`File`/`Rest`/`ObjectStorage`）+ 5 个零落盘内存桥接 + `copy_evolve_state`；`agent_runtime`：可选 `GET/PUT/DELETE /internal/evolve/state/{namespace}` + `SqlAlchemyEvolveStateStore` / `ObjectStorageEvolveStateAdapter`；`agent_eval`：`RunMarkStore`（`File`/`InMemory`） | 强绑 PVC / `emptyDir` 落盘镜像 / 手写 REST 状态同步与 412 并集重试 |
| **归档纯内存/流化与领域服务下沉** | `CheckpointArchiver.pack_bytes` / `verify_bytes` / `verify_stream`；`agent_runtime`：`CheckpointInspector`、`CheckpointAdminService`、`EvolveWorkerService`、`ObjectStorageBackend` 上移主包 | FastAPI `/tmp` 临时文件落盘、非 FastAPI 宿主重复实现审批门禁/检视/单调状态机 |
| **前端诊断解析与框架无关传输** | `@tidaltolabs/agent-state`：5 个纯函数解析器 + `detectOverfitWarnings` + `formatShortSha`；`@tidaltolabs/agent-client`：`EvolveAdminRawResponse` | 500–950 行手写 `camel`/`snake` 诊断解析胶水、Axios 单例伪造 WHATWG `Response` |

### 2. 需留意的安全与语义收紧

1. **旧 `AgentRuntimeHandlers.download_checkpoint_archive` Fail-Closed**：当宿主未挂载 `archive_storage` 且未传 `archive_base_dir` 时，不再裸读本地磁盘路径，统一返回 HTTP **404**（`ARCHIVE_STORAGE_DISABLED`）；`review_checkpoint` 与 `update_routing` 已统一委托 `CheckpointAdminService`（默认 `approve -> approved`，门禁失败必检 `forceOverride + reason`，禁激活 `draft`/`rejected`）。
2. **严格 RFC 9110 条件写（`If-Match` / `If-None-Match`）**：`expected_etag` / `If-Match` 传入空串、纯空白、空引号 `""` 或 `W/` 弱 ETag 时一律 fail-closed 返回 **412**（仅字面 `None` 表示无条件写/删）。
3. **归档键纳入 `tenant_scope`**：`EvolveWorkerService.register_checkpoint` 新写入归档键变更为 `{runtime_key}/{tenant_scope}/{checkpoint_id}.tar.gz`（存量已入库记录仍按其已保存 `archive_uri` 读取）。
4. **`EvolveWorkerApp` 小样本池禁止跨集回退**：当 `split.diag` 为空时直接返回 `status="skipped"`（`diag_split_empty`），不再回退使用 `pool_cases` 污染 `holdout`/`regression`。
5. **`toNullableNonNegativeInt` 与 `toNullableFiniteScore` 收紧**：前端解析器现拒收进制字符串（`0x`/`0b`/`0o`）、科学计数法与小数计数（如 `0.4`、`"42.6"`、`128.6` 均返回 `null`，防静默归 `0`）；负分 `diag`/`regression`/`holdout` 统一归一为 `null`；顶层显式 `null` 不再穿透回落嵌套 `evalSummary`。
6. **`EvolveStateStore` 泄密与 `CheckpointArchiver` 校验收紧**：非法 UTF-8 字节、UTF-8 BOM + 多层 JSON `\u` 转义、8 轮未收敛转义序列、单成员 gzip 尾随垃圾/多成员拼接均 fail-closed 拒收。
7. **`ControlPlaneClientConfig.default_upload_mode`**：低层默认保持 `"base64"`（`1.x` 零破坏）；高层 `EvolveWorkerApp` 默认 `"multipart"`。

---

## 零-E、`v1.3.1 -> v1.3.2` 零破坏升级说明（✅ 已正式发布 GA）

> [!NOTE]
> **零破坏、零新依赖与零 DDL 声明**：`v1.3.2` 针对生产类 K8s 宿主 `v1.3.1` 实机烟测暴露的 1 项 P0 与 3 项 P1 完成修复与增强，全部新增字段、参数与常量均为**可选且默认向后兼容** `v1.3.1` GA；详细接缝见 [SEAMS.md §七](SEAMS.md)，审计证据见 [R11 报告](reviews/R11-v1-3-2-redteam-audit.md)。

### 1. 直接受益与可选接入点

| 改动项 | 涉及包 / 入口 | 宿主升级收益 |
| --- | --- | --- |
| **P0-1 `<think>` 字面量防截断 & 线性抗 DoS** | `agent-evolve`：`extract_json_object` / `strip_think_blocks(..., drop_unclosed=True)` | 宿主可移除自行包一层 `json.loads` 的兼容胶水；合法顶层/围栏 JSON 内含 `<think>` 字面量不再被腰斩，且消除 ReDoS 与 `RecursionError` 穿透 |
| **P1-1 推理流式元数据与 `service_tier`** | `agent-evolve`：`OpenAiCompatConfig.service_tier`、`OpenAiCompatResponse.reasoning_content` / `finish_reason` / `is_length_truncated` | 可直接区分真 `empty_reply` 与 `max_tokens` 耗尽截断；支持非流式 `application/json` 容错与 `service_tier` 透传 |
| **P1-2 离线录播遥测全链路透传** | `agent-core` `stats_dict()`、`agent-evolve` `ProbeResult.replay_stats` / `EVIDENCE.md`、`@tidaltolabs/agent-client` `EvolveReplayStats` | 无需自写日志解析即可从 `eval_summary`、`eval_report.json` 与 `EVIDENCE.md` 证明 `real_handler_calls == 0`；严格白名单结构性杜绝工具参数/返回值泄漏 |
| **P1-3 哨兵防切碎与网络隐私键预设** | `agent-core` `TraceToReplayFixtureBuilder`、`agent-evolve` `NETWORK_PRIVACY_TRACE_KEYS`、`@tidaltolabs/agent-client` `CheckpointEvalSummary.candidate` | 截断不再切碎 `[REDACTED]` / `[DEPTH_LIMITED]` / `[CIRCULAR]`；可按需并集组合 `NETWORK_PRIVACY_TRACE_KEYS`；TS 类型补齐 `candidate` 对齐归档报告 |

### 2. 需留意的安全边界收紧

- `ProbeResult.replay_stats` 现执行递归不可变冻结（嵌套 `dict`/`list` 转为 `MappingProxyType`/`tuple`，深度上限 16 且拒循环引用），外部代码不应再原地修改已传入的 `replay_stats`。
- `sanitize_replay_stats` 对 `hit_rate` 强制 `[0.0, 1.0]`（防 `10**400` 溢出）、对 `on_miss` 强制 `{"fail_closed", "shadow_stub", "passthrough"}`、对 `fixture_sha256` 强制 64 位十六进制并转小写、对其余未知键直接丢弃。
- `EvolveEngine` 仅在目标 `run_probe` 实际接受 `replay_interceptor` 形参时才自动回填 `replay_stats`（避免对老宿主产生全 0 伪统计）。

---

## 零-D、`v1.3.0 -> v1.3.1` 零破坏升级说明（R10 三轮盲审 PASS，待锁步发版）

> [!NOTE]
> **零破坏与零 DDL 声明**：`v1.3.1` 全部新增字段、参数与工具函数均为**可选且默认向后兼容** `v1.3.0` GA；**零数据库 DDL 变更**（Token 4 细项与评估摘要统一承载于既有 `agent_evolve_run.eval_summary_json` 列）。详细接缝契约见 [SEAMS.md §六](SEAMS.md)，审计证据见 [R10 报告](reviews/R10-v1-3-1-redteam-audit.md)。

### 1. 推荐接入点（全部可选）

| 能力领域 | 推荐新入口 / 参数 | 接入收益 |
| --- | --- | --- |
| **预算只读预检与幂等记账** | `EvolveBudgetGuard.assert_within_budget()`、`record(..., charge_id=...)` | 调用 LLM 前零副作用预检超限；并发/重试场景按 `charge_id` 幂等防双计，并自动累计 `prompt`/`completion`/`cached`/`reasoning` 4 项 Token |
| **串行提案与共享诊断** | `EvolveConfig(proposal_concurrency=1)`、`SharedDiagnosisProposalGenerator` | 规避网关限流或便于复现时按 `INV -> DOM` 严格串行；单次共享诊断节省重复 Token 开销 |
| **OpenAI 兼容推理客户端** | `OpenAiCompatEvolveClient`、`strip_think_blocks`、`extract_json_object`、`apply_surgical_prompt_edits` | 内建 `<think>` 剥离、抗 ReDoS JSON 提取、504 单次降档与流式 Token 细项解析 |
| **样本池与增量回填保护** | `TracePoolStore`、`split_three_sets`、`collect_with_backfill` | 原子写与祖先目录防 symlink 淘汰高信号样本；确定性互斥三集切分；冷启动回填不回退增量游标 |
| **经验库防自锁与敏感键库** | `ExperienceLibrary.rebuild_index()`、`DEFAULT_SENSITIVE_TRACE_KEYS`、`SQL_BI_FORBIDDEN_TRACE_KEYS` | 清洗 `INDEX.md` 并原地原子自愈存量脏 JSONL（防下轮 `LeakageTripwire` 自锁）；按需组合传入 `forbidden_keys` 拦截常见敏感键（默认 `()` 不破坏既有调用） |
| **离线回放夹具构建** | `TraceToReplayFixtureBuilder`（`agent_core.checkpoint` 导出，`agent_evolve` 再导出） | 从脱敏生产轨迹一键导出兼容 `ToolRecordReplayInterceptor` 的夹具（支持嵌套 JSON 字符串脱敏、深度/循环引用防护与严格截断上限） |
| **评测诊断细项与前端回落** | `EvalSetSummary.failure_breakdown` / `sample_notes` / `to_dict()`、`sanitize_verdict_markers`；TS `EvalSampleNote` / `EvalSetSummaryView` / `EvolveOutcomeSummary` / `EvolveTokenBreakdown` | `KEEP_BASE` 与 `PROMOTE_CANDIDATE` 统一输出完整 `eval_summary`；零 DDL 下 `normalizeCheckpointConvergencePoint` 自动从 `evalSummary.token_breakdown.reasoning_tokens` 回落读取 `reasoningTokens` |

### 2. 两处安全语义收紧（升级前须知）

1. **`OpenAiCompatEvolveClient` 重试按 attempt 独立记账与安全校验**：
   - 首轮发生超时（如 `httpx.ReadTimeout`）或 HTTP `504` 并触发降档重试时，首轮已到达的局部 `usage` 与 1 次调用会先按 `f"{charge_id}:attempt{attempt_idx}"` 入账，次轮重试再单独记账（例如单次降档成功现在记 **`calls_used == 2`**，而非旧版的 `1`）。若宿主单测断言旧计次口径，请同步调整为按 attempt 计次；
   - 触发 `BudgetExceededError` 时立即上抛中断后续重试；`timeout_sec` 拒绝 `NaN`/`Inf`/`<= 0`/`bool`；发送请求强制 `follow_redirects=False` 并阻断跨域 302 重定向。
2. **`WorkerRunEventBody` 拒绝 `bool` Token 与局部摘要保留合并**：
   - `prompt_tokens`、`completion_tokens`、`cached_tokens`、`reasoning_tokens` 传入布尔值（`true`/`false`）现显式返回 HTTP **422**（不再静默强转为 `1`/`0`）；
   - 当 Worker 仅上报局部 `eval_summary`（如 `{"note": "partial"}`）且顶层 4 项均为 `None` 时，服务端不再裸覆盖抹除既有 `baseline` 与 `token_breakdown`，而是以既有摘要为基底保留合并；摘要内若同时出现 `tokenBreakdown` 与 `token_breakdown`，则按单调 `max` 合并后统一收口为 `token_breakdown` 并移除 `tokenBreakdown` 别名。

> 附加防御性变更提示：`TraceToReplayFixtureBuilder` 现严格保证截断后总长度 `<= max_output_chars`（含截断标记本身），超深嵌套与循环引用输出 `"[DEPTH_LIMITED]"` / `"[CIRCULAR]"`；`ExperienceLibrary.rebuild_index()` 默认在 `sanitize_verdict_markers=True` 时原地原子自愈 3 份 JSONL 并仅信任校验后的 `domain_dir.name`。

---

## 零-B、`v1.3.0-rc.1 -> v1.3.0-rc.2` 增量校准升级说明（本地候选，未 push）

> [!NOTE]
> **1.x 零破坏声明**：相对于已发布正式稳定线 `v1.2.0` GA 仍保持严格零破坏；`v1.3.0-rc.1 -> v1.3.0-rc.2` 属于 RC 预发布期针对双真实宿主联审校准的演进调整（见 [R09 报告](reviews/R09-v1-3-rc2-redteam-audit.md) 与 [SEAMS.md §五](SEAMS.md)）。若你的宿主已先行对接 `v1.3.0-rc.1` 管理面 API，请逐项核对以下变更。

### 1. 审批与路由状态解耦（行为语义校准）
- **`approve` 默认目标状态变化**：`POST /checkpoints/{checkpoint_id}/review` 在 `decision="approve"` 且未传 `targetStatus` 时，默认写入新状态 **`approved`**（不再直接跃迁为线上 `active`）。如需审批同时灰度/激活，须显式传 `targetStatus: "canary" | "active"`。
- **`reject` 必填非空理由**：`decision="reject"` 且 `reason` 为空或纯空白时，服务端返回 HTTP **422**。
- **门禁失败拦截（HTTP 409）**：当 `eval_summary` 中顶层 `gatePassed`/`gate_passed` 或嵌套 `gate_verdict.passed`/`gateVerdict.passed` 为 `False` 时，直接 `approve` 返回 HTTP **409**（`CHECKPOINT_GATE_FAILED`）。仅在确需人工特批时显式传 `forceOverride: true` 与非空 `reason`。
- **`PUT /routing` 禁止激活非可路由态**：`activeCheckpointId` 及全部 `canaryRules[*].checkpointId` 均须处于 `approved`/`canary`/`active` 状态；指向 `draft`/`rejected`/`archived` 将返回 HTTP **409**（`CHECKPOINT_NOT_ROUTABLE`）。

### 2. 管理面详情与检视响应结构对齐
- **`GET /checkpoints/{checkpoint_id}`（`CheckpointDetailResponse`）**：为嵌套结构 `{ record, archiveAvailable, archiveSha256?, surfaceFileCount, patchCount }`。使用 `@tidaltolabs/agent-client` 的调用方请改为读取 `detail.record.checkpointId` / `detail.record.status`。
- **`GET /checkpoints/{checkpoint_id}/inspection`（`CheckpointInspectionResponse`）**：
  - `patches` 元素结构统一为 `{ path, content, size?, truncated? }`（移除必填 `name`）；
  - `surfaceFiles` 为对象数组 `{ path, content, size }[]`（不再是 `string[]`）；
  - `surfaceDiff` 为 `{ hasParent, added, removed, changed, unifiedDiff } | null`（不再直接渲染为字符串）。
- **触发/取消响应对齐**：`TriggerEvolveRunRequest` 使用 `reason?` 与 `options?`（保留可选 `@deprecated metadata?` 兼容）；`CancelEvolveRunResponse` 新增可选 `message?`。

### 3. 新增独立管理/Worker 路由与对象存储归档配置
- **无 Coordinator 管理路由**：无需再为管理后台构造完整 `TurnLifecycleCoordinator`，直接挂载 `create_evolve_admin_router(...)`（10 端点，强制 `admin_auth_dependency`）。
- **Worker 内部闭环路由**：挂载 `create_evolve_worker_router(..., worker_auth_dependency=..., prefix="/internal/evolve")`（`POST /internal/evolve/runs`、`POST /internal/evolve/checkpoints`、`GET /internal/evolve/reviews`），必须配置与管理端独立的 `worker_auth_dependency`（交叉调用返 **403**）。Worker 侧 `RestStageReporter` 同时发送 `timestamp` 与 `event_timestamp` 并默认限读 16 MiB。
- **对象存储无状态归档**：无本地共享盘的多 Pod 宿主，可传入 `ObjectStorageCheckpointArchiveAdapter` 实现 `CheckpointArchiveStorage` 窄端口；使用本地盘仍默认 `LocalFsCheckpointArchiveStorage`。
- **可选参考表适配器**：无需手写 SQL 即可选用 `SqlAlchemyCheckpointStore` / `SqlAlchemyEvolveRunStore`（独立 `MetaData` 3 表，`agent_evolve_run` 含 `overfit_suspected` 与 `eval_summary_json`）或映射存量表的 `MappedSqlCheckpointStore` / `MappedSqlEvolveRunStore`。

### 4. 安全校验、录播回放与前端适配
- **`ShadowWriteInterceptor` / `ToolRecordReplayInterceptor`**：新增仅收紧参数 `deny_tools` 与 `deny_predicate`；离线回放可传入 `ToolReplayFixture`（`order=1`，`fail_closed`/`shadow_stub`/`passthrough`）。
- **`tenant_scope` 全链路隔离**：`global` 保持 `rc.1` 既有目录布局不变；启用多租户时通过 `tenant_scope` 隔离至 `tenants/<scope>/`。
- **前端 `CheckpointAdminClient` 与 `unwrapResponse`**：若宿主后端使用统一响应信封（如 `{ code, data }`），向 `new CheckpointAdminClient({ baseUrl, unwrapResponse })` 传入解包函数；通过 `AgentClient` 内部复用时勿重复解包。`agent-web-demo` 过拟合预警阈值 `DEFAULT_OVERFIT_GAP_THRESHOLD` 已与 `agent-web-core` 统一为 `0.15`。
- **路由灰度属性匹配**：`CanaryRoutingRule` 新增可选 `allowAttributes`（Python `allow_attributes`），按任意键命中允许值集合。

---

## 零-C、`v1.3.0` GA 前修瑕增量（`feat/v1.3-ga-polish`，零破坏兼容）

> [!NOTE]
> 以下 10 项 GA 前修瑕已在 4 个子仓本地分支 `feat/v1.3-ga-polish` 完成验证并提交（尚未升版 / 未 push），全部新增方法与参数均**可选且默认向后兼容** `v1.3.0-rc.2`；具体接缝签名见 [SEAMS.md §5.7](SEAMS.md)。

### 1. 推荐切换点（全部可选）

| 能力领域 | 推荐新入口 / 参数 | 说明 |
| --- | --- | --- |
| **前端管理分页元数据** | `listCheckpointsPage` / `listEvolveRunsPage`（返回 `CheckpointPageResult<T>` / `EvolveRunListResult`） | 需要读取 `X-Total-Count` / `X-Has-More` 的管理页面建议切换；旧 `listCheckpoints()` / `listEvolveRuns()` 保持返回裸数组不变 |
| **过拟合与评测摘要透传** | `EvolveRunRecord.overfitSuspected` / `evalSummary`、`CheckpointConvergencePoint.overfitSuspected` | 已直接纳入类型与归一化函数，自动兼容 `overfit_suspected`（仅保留布尔值，否则 `null`） |
| **服务端审阅人显示名** | `create_evolve_admin_router` / `create_fastapi_router(..., admin_display_name_extractor=...)` | 由宿主鉴权上下文提取可信操作人显示名写入 `reviewed_by_name` |
| **自定义角色提取与风险上限** | `apply_checkpoint_overlay(..., role_extractor=...)`、`DefaultCheckpointResolver(..., role_extractor=...)`、`ToolRiskPolicy.risk_ceiling` | 无须继承 `RoleBasedAccessPolicy` 即可接入宿主自定义角色结构与策略风险上限 |
| **流式归档前置限长** | `open_archive_stream(..., max_bytes=...)` | 对超大归档在流式读取前拦截并抛 `CheckpointArchiveError`（`resolve_archive_bytes_and_verify` 自动透传） |
| **Multipart 归档上传** | `RestCheckpointPublisher.register_checkpoint(..., upload_mode="multipart")` | 大归档包上传建议切换，跳过 base64 膨胀并基于精确请求体字节计算 HMAC 签名 |
| **检视 `surfaceDiff` 与信封分页头** | 无需调用方改码 | `_extract_bundle_surface_map` 自动覆盖全部声明式顶级段；`response_wrapper` 返回 `Response`/`JSONResponse` 时自动保留分页头 |

### 2. 需留意的安全与语义收紧

- **`ShadowWriteInterceptor` `deny_predicate` 空串拦截（Fail-Closed）**：现仅在 `deny_predicate` 返回 `None` 时放行；返回 `""` 或纯空白字符串一律拦截并记录 `denied_by_policy:predicate`（此前可能被误视为未命中）。
- **`review_checkpoint` 优先服务端显示名**：传入 `admin_display_name_extractor` 时优先采用服务端提取结果写入 `reviewed_by_name`，仅在缺失时回退客户端提交的 `body.reviewed_by_name`。
- **`RestReviewFeedbackSyncer.sync` UTC 游标比较**：双方时间戳皆为合法 ISO-8601 时按 UTC aware `datetime` 比较（消除不同时区字符串比较误差），否则回退原字符串比较；`next_cursor` 仍保留原始 `reviewed_at`。
- **`default_is_superadmin` 对称性与 `AgentClient` 信封解包**：裸 `Mapping` 与对象 `principal` 均做对称超管判断；`AgentClient` 已将 `options.unwrapResponse` 透传至内部 `CheckpointAdminClient`，避免 `*Page` 方法漏解包统一响应信封（单次解包不重复）。

---

## 零-A、`v1.2.0 -> v1.3.0` 零破坏增量接入指南（本地候选，待发版转正）

> [!NOTE]
> `v1.3.0` 严格遵循 `1.x` 向后兼容纪律：全部新增能力均默认关闭或可选，存量 `v1.2.0` 宿主**零改表、零破坏**即可平滑升级；公网线上稳定基线仍为 `v1.2.0` GA（见 [COMPATIBILITY.md](COMPATIBILITY.md)）。

### 1. 静态冷更新优先接入步骤（推荐默认形态，零 DB 建表）

1. **导出工具契约摘要**：在宿主 CI 或启动构建期调用 `tidaltolabs.agent_plugins.tools_manifest.export_tools_manifest(app, "surface/tools_manifest.json")`（纯鸭子协议，零 `agent_runtime` / `agent_evolve` 依赖）。
2. **声明不可变 `SurfaceSpec`**：定义允许读写边界、常驻字符上限、冻结工具、最大风险上限与防泄密 glob（模板见第 2 节）。
3. **默认静态目录加载**：使用 `agent-runtime` 内置 `StaticDirectoryCheckpointStore`（零 DB）配合 `DefaultCheckpointResolver` + `builtin_fallback`；未配置 `checkpoint_resolver` 时行为 100% 等同 `v1.2.0`。
4. **保持管理路由默认关闭**：`create_fastapi_router(..., include_evolve_admin=False)` 为默认值，静态冷更新宿主无需暴露任何在线管理 API。
5. **人工审阅与冷更新合入**：后台 Worker 产出的 `ckpt_<runtime_key>_<id>.tar.gz`（固定 6 项）通过 `CheckpointArchiver.verify()` 后，人工下载审阅并合入业务主仓随版本发版，开启下一代 0 历史 Epoch。

### 2. 宿主 `SurfaceSpec` 声明模板

```python
from tidaltolabs.agent_core import ToolRiskLevel
from tidaltolabs.agent_core.checkpoint import SurfaceSpec

# 声明受控可编辑表面与安全边界（构造期严格拦截 ..、绝对路径、越界与 FORBIDDEN 风险上限）
surface_spec = SurfaceSpec(
    runtime_key="sales-analytics",
    always_on_keys=("system_prompt.md", "guardrails.yaml"),
    always_on_max_chars=12_000,
    read_allowlist=("surface/", "prompts/", "skills/"),
    editable_surface=("surface/prompts/", "surface/skills/", "surface/guardrails.yaml"),
    frozen_tools=("execute_readonly_sql", "get_table_schema"),
    # 枚举值为 ToolRiskLevel.READ（并非 READ_ONLY）
    max_risk_ceiling=ToolRiskLevel.READ,
    leak_globs=("**/.env*", "**/secrets/**", "**/golden_holdout/**"),
    skill_trigger_required=True,
)
```

> 提示：可在本地或 CI 使用 `SurfaceValidator().validate(surface_spec, bundle, app.registry)` 检出死权重 Skill、常驻超帽、悬空工具引用与权限放宽；`ShadowWriteInterceptor` 仅精确放行 `ToolRiskLevel.READ`，其余非只读/未知风险工具一律 Fail-Closed 模拟拦截。

### 3. 差分镜像 `Dockerfile.evolve` 接入手册

独立子仓 `repos/agent-evolve/templates/Dockerfile.evolve` 提供参考差分镜像模板（与 `templates/k8s-evolve-worker.yaml` 配套），在不污染线上 Serving 主镜像的前提下，以 `FROM ${BASE_APP_IMAGE}` 增量叠加 `tidaltolabs-agent-evolve`、`tidaltolabs-agent-eval` 与 `git`：

```dockerfile
# 以业务主服务镜像作为底座，确保 ToolRegistry 与依赖锁文件 100% 同源零漂移
ARG BASE_APP_IMAGE=ghcr.io/tidaltolabs/example-app:1.3.0
FROM ${BASE_APP_IMAGE}

ARG EVOLVE_VERSION=1.3.0rc1
ARG EVAL_VERSION=1.3.0rc1

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir \
       "tidaltolabs-agent-evolve==${EVOLVE_VERSION}" \
       "tidaltolabs-agent-eval==${EVAL_VERSION}"

ENV EVOLVE_WORKSPACE_ROOT=/var/lib/agent-evolve
RUN mkdir -p "${EVOLVE_WORKSPACE_ROOT}/epoch_git" \
             "${EVOLVE_WORKSPACE_ROOT}/archives" \
             "${EVOLVE_WORKSPACE_ROOT}/persistent" \
    && chown -R 65532:65532 "${EVOLVE_WORKSPACE_ROOT}"

# 独立 Worker 进程以非 root 运行，严禁与线上 Serving 共进程
USER 65532:65532
WORKDIR /app

ENTRYPOINT ["python", "-m", "tidaltolabs.agent_evolve.worker"]
```

接入要点：
- **双区卷隔离**：将 `${EVOLVE_WORKSPACE_ROOT}/epoch_git` 与 `archives`（可按代归档）与 `persistent`（经验库 R、黄金回归集，换代绝不清零）挂载到独立持久卷；模板已含 `chown -R 65532:65532` 避免无 PVC `fsGroup` 场景报 `PermissionError`。
- **受鉴权只读拉取**：通过 `RestTraceSource`（Bearer 或 HMAC 鉴权）经只读分页 REST 拉取脱敏 `TraceCase`，严禁 Evolve Worker 直连生产主库。
- **预算与探针双熔断**：启动期必配 `EvolveBudgetGuard(max_tokens=..., max_usd=..., max_calls=...)` 与 `ShadowWriteInterceptor`。

### 4. 可选 PostgreSQL DDL 参考与无表热更切换路径

默认静态冷更新模式**无需建表**。仅当宿主需要在线灰度切换 `canary` / `active`、持久化演进运行账本与提供后台 Approve/Reject 页面时，按 [A12 §四](architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md) 建三张可选参考表：

- `agent_harness_checkpoint`（不可变 Checkpoint 版本系列，含 `runtime_key`、`tenant_scope`、`content_sha256`、`bundle_json`、`status`、`review_note`）
- `agent_runtime_routing_policy`（每个 `runtime_key + tenant_scope` 唯一一行的 `active_checkpoint_id` 与 `canary_rules_json`）
- `agent_evolve_run`（跨代演进任务可观测账本：三线分数 `diag_score` / `regression_score` / `holdout_score`、`tokens_used`、`cost_usd`、`stage`）

从无表冷更新平滑切换至可选热更的步骤：
1. 实现 `CheckpointStore` 与 `EvolveRunStore` 协议并用 `tidaltolabs.agent_runtime.testing.verify_checkpoint_store_contract()` / `verify_evolve_run_store_contract()` 跑通契约自检；
2. 将 `DefaultCheckpointResolver` 指向 DB `CheckpointStore`（保留 `builtin_fallback` 兜底）；
3. 在 `create_fastapi_router(...)` / `AgentRuntimeHandlers(...)` 显式开启 `include_evolve_admin=True`，**必须同时传入 `admin_auth_dependency` 与受控的 `archive_base_dir`**（将归档下载物理限制在授权目录内，防路径越界与依赖元数据信任风险）；
4. 仅限超管在前端调试栏携带 `explicitCheckpointId` 实测 `canary` 版本，确认三线指标达标后再调用 `PUT /routing` 推进 `active`。

### 5. `agent-web-demo` 薄类型待发版直引说明

- 在 `v1.3.0` 公网发版前，`repos/agent-web-demo` 暂未改写 `package.json` 依赖（保持 `^1.2.0`，避免写死本地 `/tmp` tarball 路径）。
- `repos/agent-web-demo/src/types/checkpoint.ts` 以薄类型接口与纯函数严格对齐 `M46b`（`@tidaltolabs/agent-client` / `@tidaltolabs/agent-state`）精确字段名（`CheckpointRecord`、`EvolveRunRecord`、`RuntimeRoutingPolicy`、`CheckpointSeriesState`）与 `M44a` 可选溯源字段 `checkpointSha`。
- **待 `v1.3.0` 正式版（或 `rc`）发布至 npm 后**，直接将 `agent-web-demo` 的薄类型切换为从 `@tidaltolabs/agent-client` 与 `@tidaltolabs/agent-state` 直引，并同步升级 `package.json` 依赖范围至 `^1.3.0`。

---

## 零、`v1.1 -> v1.2` 零破坏演进与新特性接入指引（`v1.2.0` GA 正式版）

自 `v1.2.0` 起恢复严格的 **`1.x` 向后兼容与 `N → N+1` 弃用窗口**，全部新增能力均为可选扩展，存量 `v1.1.0` 宿主无需大规模改造即可平滑升级。

### 1. 一键升级体检 CLI（纯标准库 AST，零额外依赖）

```bash
# 推荐用法（输出到精确文件:行号）
python -m tidaltolabs.agent_core.compat_check <target_dir> [--json] [--strict] [--rules AC001,AC002]
# 等价薄包装入口
python -m tidaltolabs.agent_core.migrate check <target_dir> [--json] [--strict] [--rules ...]
```

内置规则（映射数据来自随包 `migration_map.json`）：
- **`AC001`（error）**：导入已移除模块（如 `tidaltolabs.agent_core.egress_guards`）或旧顶层导出（如 `ReplyLanguageExitGateHook`、`SqlSafetyExitGateHook` 等）。
- **`AC002`（error）**：向已收敛为 `*Config` 的构造器传递废弃扁平关键字参数（如 `IntentGuardHook`、`SchemaValidateAndRepairHook`、`SubagentRunner`、`McpToolAdapter` 等）。
- **`AC003`（warning）**：中文业务文件构造相关组件时遗漏 `prompt_catalog` / `profile`（易静默退回英文默认）。
- **`AC004`（error / warning）**：字面量构造矛盾 `HitlResolution(action="revise"|"cancel", approved=True)` 或 `HitlResolution(action="confirm", approved=False)`，以及基于自然语言占位字符串的脆弱匹配（如 `startswith` / `in`）。

### 2. `v1.2.0` 重点新能力速查表

| 领域 / 层级 | 所属包 | 新增 / 增强公开 API | 解决的核心痛点 |
| --- | --- | --- | --- |
| **结构化 HITL 占位标记** | `agent-protocol`<br>`agent-core`<br>`agent-runtime` | `TOOL_RESULT_KINDS`、`ToolResultKind`、`ToolResultBlock.result_kind`、`get_tool_message_result_kind`、`is_placeholder_tool_message`、`make_tool_msg`、`LoopConfig.emit_hitl_waiting_placeholder`、`ToolResultUpsertItem`、`TOOL_RESULT_PLACEHOLDER_*`、`verify_tool_result_pairing_contract(..., check_placeholder_protection=False)` | 彻底告别脆弱的自然语言前缀白名单判断，保证占位态可原地覆写、真实结果不被误覆写；默认保持 `v1.1.0` 契约兼容，改造完成的宿主显式传 `check_placeholder_protection=True` 开启严检 |
| **LLM 拦截器与有界多配置池** | `agent-llm` | `LlmCallInterceptor`、`LlmCallContext`、`LlmCallOutcome`、`RouterOptions(interceptors=..., handoff_policy=...)`、`KeyedRouterPool`、`config_fingerprint`、`HandoffPolicy.for_locale`、`RoutedEmbeddingClient.embed(..., disable_retry=...)` | 消除宿主自建 `OrderedDict` 路由器缓存与数百行桥接包装，在单次 attempt 层统一承接账单、配额与 Trace |
| **SQL 泛型透传与方言 Profile** | `safe-sql` | `AllowedTableSpec[TMeta]`、`QueryStaticResult[TMeta]`、`SafeSqlProfile`、`StaticCheckErrorCode`、`STATIC_CHECK_ERROR_CODES`、`HiddenColumnSkipReason`、`HIDDEN_COLUMN_SKIP_REASONS` | 无需二次反查 `(catalog, schema, table)` 即可原样透传业务元数据；一次声明方言与默认目录，零 `sqlglot` 提前导入 |
| **应用级横切 Profile 与聚合门面** | `agent-core` | `tidaltolabs.agent_core.prompts`（`LocaleProfile`、`AgentKitProfile`、`SupportsPromptCatalogBinding`、`clone_and_bind_prompt_catalog`；保留 `prompts_zh.py` 垫片）、`agent_core.loop`、`agent_core.guards`、`agent_core.memory` | 一处声明语种与 SQL 方言，防 7~10 处漏传静默退回英文/ANSI；常用符号聚合为 4 个稳定门面 |
| **渐进暴露与消歧路由骨架** | `agent-core` | `DisclosureMode`（`ToolVisibilityReconciler` 三档 + `frozen_prefix_guard`）、`DisambiguationConfig`、`DisambiguationRouterHook` | KV Prefix-Safe 渐进工具暴露与零词表协议骨架消歧守卫 |
| **官方轻量测试双打** | `agent-core`<br>`agent-runtime` | `agent_core.testing`（`ScriptedLlmRouter`、`FakeChatClient`、`FakeDecisionClient`、`FakeModelInfo`、`ScriptedReply`、`collect_turn_frames`、`make_test_context`）；`agent_runtime.testing`（`InMemoryTurnPorts`、`InMemoryToolResultPairingPort`、`InMemoryEmptyReplyFallbackPort`、`InMemoryObjectStorageBackend`） | 消除重复手写鸭子类型测试桩导致的字段缺失回归 |
| **双层超时、存储组合与 HTTP 解耦** | `agent-runtime`<br>`agent-runtime-sqlalchemy`<br>`agent-runtime-fastapi` | `TurnRunnerConfig.timeout_grace_seconds`（及 `paused_sibling_placeholder` 自动语种派生）、`default_upsert_tool_results`、`RedisBrokerConfig.use_hash_tag`、`UNKNOWN_DIALECT` + 显式 `dialect`、`ObjectStorageBackend` / `StreamingObjectStorageBackend` / `ObjectStorageSqlArtifactStore`、`AgentRuntimeHandlers`、`ResponseWrapper`、`create_fastapi_router(..., auth_dependency=..., response_wrapper=..., include_*=...)` | 内核收口双层超时竞态与三态审计栅栏；Cluster 避免 `CROSSSLOT`；方言探测失败不再暗猜 `"postgresql"`；企业后台可渐进接管 FastAPI 路由与统一响应信封 |
| **统一 Hydrator 与深拷贝解冻** | `@tidaltolabs/agent-state` | `hydratePersistedTurn`、`normalizePersistedTurnSnapshot`、`PersistedNormalizeOptions`、`DeepMutable`、`cloneMutable`、`toMutableChartOption`、`toMutableEvidenceTable` | 打通流式 SSE 态与历史落库态（兼容 `camelCase` / `snake_case` 与 `metadata`），解决 `readonly` 帧解冻样板 |
| **随包 Golden Fixtures** | `agent-protocol`（Py + TS） | Python `load_golden_fixtures()`；TS `@tidaltolabs/agent-protocol/fixtures/*` | 跨 Python / TS / `agent-eval` 共享 SSE 帧、Canonical 消息与 TurnSnapshot 黄金夹具，杜绝跨端脱节 |
| **插件零渗漏与异步防重/交付桥** | `agent-plugins`<br>`agent-eval` | `SingleAsyncDispatchPerTurnHook`、`AsyncTaskDeliveryCardBridge`、`ExcelExportConfig` 方言 Profile 贯通、双语 `_i18n`；`agent-eval` 修复 `revise` 与富遥测，新增夹具/证据表格 helper | 裸装 `agent-plugins` 非 runtime 子包零加载 `agent_runtime` 与 `safe_sql` |

> **兼容提示**：
> - 实现了 `SupportsPromptCatalogBinding` 的插件 Hook（如 `MultiRoundHitlConfirmHook`、`TwoStageSafetyGuardHook`、`GatewayQuotaReconciler` 等）挂载到 `AgentRuntimeApp` 时会自动跟随 `app.prompt_catalog` 语种；未显式传入 `DefaultZhPromptCatalog()` / `LocaleProfile.zh()` 的存量中文宿主升级至 `1.2.0` 后将随默认目录统一切换为英文，请在启动处按清单显式声明语种。
> - 自定义 `PromptCatalog` 建议继承 `DefaultEnPromptCatalog` 或 `DefaultZhPromptCatalog`（而非裸鸭子类型），以便在启用 `frozen_prefix_guard` 等新特性时自动继承新增文案方法（如 `frozen_disclosure_notice` / `tool_not_unlocked_hint`）。
> - `hydratePersistedTurn` / `normalizePersistedTurnSnapshot` 默认保留未知历史顶层扩展 `snake_case` 键名（不强制自动转驼峰，避免破坏依赖原键名的存量消费方）；`v1.2.0-rc.2` 起可通过 `PersistedNormalizeOptions.camelizeLegacyMetadataKeys` 与 `legacyMetadataKeyAliases` 按需开启驼峰化与显式重命名。

### 3. `v1.2.0-rc.3` R07 终局深度自审加固要点（零破坏性修复）

基于 `v1.2.0-rc.2` 执行的 [R07 终局深度自审与三轮红队复审](reviews/R07-v1-2-ga-pre-release-audit.md) 一次性根治全部 **1 P0 + 13 P1 + 2 二轮增补 P1 + 精选高价值 P2**（全部向后兼容）：
- **`ObjectStorageSqlArtifactStore` 对称编解码与隔离安全（P0 + 2×P1）**：读/删路径统一走 `_normalize_expected_owner()`（对称调用 `try_encode_owner`，兼容变换型 `owner_codec`、`int` 含 `0`/`"007"` 与 `None`）；全路径（`SELECT`/`UPDATE`/`DELETE`/`purge_expired`）统一叠加 `*self._spec.base_where`；`metadata` 仅在 `INSERT` 且不在 `fixed_values` 时默认 `{}`，`UPDATE` 不清空既有 `metadata`；`save`/`save_file` 写前拦阻跨用户/无主覆写，`_upsert_metadata` 并发分支同步属主约束；补偿删除前复查 `_key_exists()` 防并发新建 TOCTOU 误删；新增 `wait_background_tasks()`。
- **FastAPI SSE 首帧超时断连修复（P1）**：`stream_sse_response` 在 `closing_async_iter(raw_stream)` 内层先 cancel 并等待 `pending_first_task` 退出后再调用 `raw_stream.aclose()`，根治 `RuntimeError: aclose(): asynchronous generator is already running`，确保 `on_disconnect()` 自动取消生效。
- **终态超时竞态与 `_flush_task` 全路径纳管（2×P1）**：`TurnRunner` / `TurnLifecycleCoordinator` 增加 `not saw_terminal` 保护并保留宽限期自然完成的 `salvaged_terminal` 终态帧，确保 DB 审计、终态帧与 Outcome 一致；`_cancel_and_track_flush_task()` 统一覆盖 5 条外部取消与 `aclose()` 超时路径。
- **`KeyedRouterPool` 活跃命中防泄漏与 `OpenAiEmbeddingsAdapter`（P1 + P2）**：`get_or_create()` 命中活跃键时立即将 TTL 过期路由器写入 `_pending_close` 彻底杜绝永久泄漏；`aclose_current_loop()` 防取消丢待关、`aclose()` 后置快照 `_bg_close_tasks`；补 `raise_for_inline_error`。
- **`safe-sql` 嵌套结构体点号列与 `EXISTS <struct>.*` 封堵（P1 + P2）**：补齐 2/3/4 段结构体点号访问解析与 `EXISTS / COUNT (<struct>.*)` 列级拦截（表级 `u.*` 零误杀）；`StaticCheckIssue.details` 包装为只读 `MappingProxyType`。
- **`agent-core` KV 前缀保真与 `AgentContext.step`（P1 + P2）**：`register_progressive_disclosure(disclosure_mode=...)` 同步 `kernel._cfg` 且 `with_pipeline` 保真（守住 `SubagentSpec(preserve_tool_prefix=True)` KV 前缀）；新增 `AgentContext.step: int = 0`（每轮复位、每步同步）；`compat_check` 4 处误漏报修复；`fallback_builder` 透传显式 `prompt_catalog`；Step 1 resolver 消除无变化双调；读侧兼容 camelCase `resultKind`。
- **`agent-web-core` 历史元数据确定性与 `customArtifacts`（2×P1）**：`mergeLegacyMetadata` 严格按三档确定性优先级写入（`原键 > 显式 alias > 通用 camelize`），与键序无关；`hydrateTurnState` 的 `customArtifacts` 完整贯通 `itemOptions`。
- **`agent-plugins` + `agent-eval` 并发与终态保护（2×P1 + P2）**：`SingleAsyncDispatchPerTurnHook` 结合真实 `AgentContext.step` 实现同一步并发拦截、跨步释放过期占位；`AsyncTaskDeliveryCardBridge` 补 per-`task_uid` 锁、全终态互斥单调保护（阻断回滚与跨终态互覆，仅同终态补充字段放行）与延迟 `_remember_view`；`excel/granularity.py` 支持 `sql_profile`；`ReportFastRouteHook` 接入双语 `_i18n`；`GoldenEvalRunner._run_one` 接入 `RichTelemetryBuffer`。
- **L0 协议与 7 仓 GA 发版防呆（P1 + P2）**：7 仓 `release_check*` 收紧 CHANGELOG 精确版本边界（防 `1.2.0` 误匹配 `1.2.0-rc.x` 或 `## [1.2.0]-rc.2`），6 Python 仓 AST 校验 `__init__.__version__`；`agent-plugins` 仅在预发布 Tag 输出 `--prerelease=allow`；`agent-protocol` `release.yml` npm 发布补齐幂等跳过与 `--no-provenance` 回退；`TurnUsage.cache_hit_pct` 拒收数字字符串、外部 `BaseModel` 走 wire 校验。
- **`agent-runtime` Redis 代理与混合回退（P2）**：Lua 路径直传 `stream_maxlen` 与 `compute_xadd_kwargs` `VAR_KEYWORD` 兼容；`eval_lua_cached` 兼容禁用 `SCRIPT` 的云代理；混合 `tool_result` 部分回退剥离脏占位标记/收窄 `placeholderCallIds`。

### 4. `v1.2.0-rc.2` 双宿主联审修复与打磨要点

针对 `huanxi-menagement` 与 `big-data-project` 对 `v1.2.0-rc.1` 的双份 `Conditional Go` 反馈，`v1.2.0-rc.2` 收口全部 **3 项 P1 + 6 项 P2**：
- **跨包占位 metadata 双写/双认/双清（P1）**：`agent-runtime` 维持 `TOOL_RESULT_PLACEHOLDER_META_KEY = "placeholder"`，写入占位时双写 `"placeholder": True` + `"is_placeholder": True` + `"result_kind"`，部分覆写保留双键、完全覆写双清、读端双认；`agent-core.context.is_placeholder_tool_message` 同步兼容识别 `"is_placeholder"`、`"placeholder"` 与 `result_kind in PLACEHOLDER_RESULT_KINDS`。
- **契约测试向后兼容（P1）**：`verify_tool_result_pairing_contract(..., check_placeholder_protection=False)` 默认值改回 `False`（避免未实现 `only_if_placeholder=True` 的存量 `1.1.0` 宿主直接红灯）；完成适配后显式传 `check_placeholder_protection=True` 开启严检。
- **`ObjectStorageSqlArtifactStore` 存量表编码与固定列修复（P1）**：`owner_id` / `expected_owner_id` 兼容 `str | int | None`，`_upsert_metadata` 的 `INSERT` 路径走 `TableMappingSpec.encode_owner` 并合并 `fixed_values`（`UPDATE` 路径排除 `created_at` 与非重叠 `fixed_values`），`_load_checked` / `delete` 按 `str(...)` Fail-Closed 归一化属主比对。
- **`compat_check` CLI 3 项修复（P2）**：区分 `AgentRuntimeApp`（唯一支持 `profile=`）与 `LoopConfig` 等其余组件（仅提示 `prompt_catalog=` / `AgentKitProfile`）；同作用域内传入带 `prompt_catalog`/`profile` 的 `AgentRuntimeApp` 时对 `LoopConfig` 免报 `AC003`；`migration_map.json` 增补常见中文暂停占位前缀并扩 `AC004` 扫描赋值容器字面量。
- **`register_hook` 返回值与浅拷贝绑定语义（P2）**：`AgentRuntimeApp.register_hook(hook)` 改为返回浅拷贝并绑定 `prompt_catalog` 后的实际挂载对象 `eff_hook`（忽略返回值的旧调用方零影响）；若单测需检验绑定后的行为，请接收返回值调用。
- **高频导出与 `AgentKitProfile` 工厂补齐（P2）**：`tidaltolabs.agent_core` 顶层 `__all__` 新增导出 `LocaleProfile` 与 `AgentKitProfile`；`AgentKitProfile` 新增 `working_memory(**kwargs)`、`subagent_runner_config(**kwargs)`、`micro_compact_messages(messages, **kwargs)`；`tidaltolabs.agent_runtime.testing` 重导出 `InMemoryConversationStore`。
- **连接池累计驱逐观测（P2）**：`KeyedRouterPool.retired_count` 在 docstring 明确为“待回收/在途退役条目数”，新增单调递增只读属性 `evicted_total` 记录历史累计过期/驱逐/退役次数（不随 `aclose()` 归零）。
- **历史扩展键驼峰化与别名映射（P2）**：`@tidaltolabs/agent-state` `PersistedNormalizeOptions` 新增可选 `camelizeLegacyMetadataKeys?: boolean`（默认 `false`）与 `legacyMetadataKeyAliases?: Readonly<Record<string, string>>`（优先级：`alias > camelize > 原键`，不覆写既有键，拦截 `__proto__` / `constructor` / `prototype`）。
- **方言参数兼容与 `Literal` 注释（P2）**：`BoundSessionProvider` 与 `SessionFactoryProvider` 新增兼容参数 `dialect: str | None = None`（与 `dialect_name` 冲突 Fail-Fast 抛 `ValueError`）；`safe-sql` 注明 `StaticCheckErrorCode` 与 `HiddenColumnSkipReason` 为 `typing.Literal` 类型别名（可用 `typing.get_args(...)` 反射，配套常量为 `frozenset[str]`）。

---

### 5. `v1.1.0` 历史背景（保留备查）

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
