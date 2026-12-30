# 更新日志（CHANGELOG）

本文件记录 `TidaltoLabs/agent-kit` 总仓的重要演进节点，格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 与语义化版本规范。

> 说明：总仓采用「只聚合、不合并」治理范式，各子仓库独立的完整变更记录见对应 `repos/*/CHANGELOG.md`。

## [1.5.1] - 2026-12-30

### 实测流取消/TS DX 微瑕修复与 B 刀 P2 窄端口收口
- **全 9 仓 / 13 公开包锁步正式版发布（`1.5.1`）**：PyPI 10 包 + npm 3 包（`latest: 1.5.1`，`rc` 保持 `1.3.0-rc.2`）+ `agent-web-demo`（仅推 `main`，不打 Tag），跨仓依赖统一对齐 `>=1.5.1,<2.0` / `^1.5.1`。
- **核心修复与新能力**：
  - **`@tidaltolabs/agent-client`**：`body.cancel` 存在性守卫与同步/异步异常隔离、`readSseStream` `sourceCancelled` 一次性守卫防双次 cancel 与锁泄露、401 裸 `AgentTransportPort` 取消异常隔离、`getHeaders` 放宽 `Record<string, string | undefined>`。
  - **`tidaltolabs-safe-sql`**：零顶层 `sqlglot` 依赖 `dialects.py`（`DialectSpec` / `DialectRegistry` / 只读 `DEFAULT_DIALECT_REGISTRY` / 17 内置方言）收敛 4 处分散方言表；`SqlAstGuardHook` 单趟 AST 拷贝隔离与 `BaseException` Fail-Closed；新增 `CUSTOM_GUARD_VIOLATION`、`FORBIDDEN_SCHEMA`、`UNSUPPORTED_DIALECT` 稳定码（共 25 个）；`explain_prefix` 严格 ASCII 白名单正则；`SafeSqlProfile` 全面透传 `dialect_registry` / `forbidden_schemas` / `extra_forbidden_function_prefixes` / `custom_guards` / `strict_dialect`。
  - **`tidaltolabs-agent-plugins` & `tidaltolabs-agent-eval`**：`pdf`（`PdfRendererPort` / `SimplePdfRenderRequest` / `InMemoryPdfRenderer` + 文件名 Bidi 过滤与回退）、`safety`（`LexicalSafetyMatcher` / `SemanticSafetyRecheckerPort` + 外部复核器无 `ctx` 触发）、`excel`（`ExportArtifactMeta` / `TabularExportWriter` / `write_row` / `finalize` / `writer_factory` / `abort()` 异常隔离 / 无 `tell`/`seek` 流兼容）、`agent-eval`（`SingleTurnEvalOutcome` / `SingleTurnEvalTransport` / `RemoteSseSingleTurnTransport` / `ReplyJudgeProtocol` + 消除私有属性穿透）。
- **质量门禁与发布提交**：
  - [R15 双轨两轮独立只读红队盲审](docs/reviews/R15-v1-5-1-redteam-audit.md) **`R15-WEB PASS (P0=0, P1=0, P2=0)` / `R15-PY PASS (P0=0, P1=0, P2=2)`**；跨仓 E2E 全绿。
  - 子仓发版提交：`agent-protocol@c6604c9`、`agent-llm@efc7406`、`safe-sql@a5d372b`、`agent-core@1d3a6f0`、`agent-web-core@8bf2b2d`、`agent-runtime@6829335`、`agent-plugins@5f71eb2`、`agent-evolve@8dc5848`、`agent-web-demo@a4bc686`。

## [1.5.0] - 2026-12-30

### 全生态积木纯化（B 刀 P0/P1）与 `v1.4.1` 实机验收收口（G1–G4）
- **全 9 仓 / 13 公开包锁步正式版发布（`1.5.0`）**：
  - PyPI 10 包：`tidaltolabs-agent-protocol`、`tidaltolabs-agent-llm`、`tidaltolabs-safe-sql`、`tidaltolabs-agent-core`、`tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-fastapi`、`tidaltolabs-agent-runtime-sqlalchemy`、`tidaltolabs-agent-plugins`、`tidaltolabs-agent-eval`、`tidaltolabs-agent-evolve`。
  - npm 3 包（`latest` dist-tag，`rc` 保持 `1.3.0-rc.2`）：`@tidaltolabs/agent-protocol`、`@tidaltolabs/agent-client`、`@tidaltolabs/agent-state`。
  - 参考样板 `agent-web-demo`（`private: true`）对齐 `@tidaltolabs/agent-*@^1.5.0`（不打 Tag）。
  - 跨仓依赖统一对齐 `>=1.5.0,<2.0` / `^1.5.0`（B 刀 P2 `safe-sql` `DialectSpec` 与 `agent-plugins`/`agent-eval` 窄端口顺延至 `v1.5.1`）。
- **核心能力与缺陷修复**：
  - **G1 [P0] Epoch Guard 发版世代熔断守卫**（`agent-runtime` 3 包 / `agent-web-core`）：`is_checkpoint_epoch_compatible`、`DefaultCheckpointResolver` 跨世代回落/报错策略、`allow_cross_epoch_explicit`、管理面 `epochCompatible`/`staleEpoch`、`PUT /routing` `409 CHECKPOINT_STALE_EPOCH` 与 `forceOverride`+`reason` 结构化 `WARNING` 审计日志。
  - **G2 / G3 / G4**（`agent-evolve` / `agent-eval` / `agent-runtime` / `agent-web-core`）：`eval_report.json` 与 `eval_summary` 统一写入 6 项顶层汇总指标（空样本/零步数严格 `None != 0`）、`build_unified_eval_summary(..., surface_spec=...)`、`mergeEvalReportDiagnostics` 字段级互补合并、`EvolveNarrativeFacts.durationMs`（严格 ISO 8601 + UTC 分量回读校验）、顶层导出 `WORKER_COMPLETION_EVOLVE_STAGES`、`ThreeSetGate.evaluate_three_sets`、`StrongLlmSlotConfig.for_role` 继承与 `_timing_budget_ms`。
  - **B 刀 P0**（`agent-web-core`）：平台无关 `AgentTransportPort`、`FetchAgentTransport`、`createCustomTransport`、`withUnauthorizedSingleFlight`（防双层刷新）、异步 `SeqCheckpointStore`、控制器结构端口与 `frameBatcherOptions`。
  - **B 刀 P1**（`agent-llm` / `agent-runtime`）：`ThinkingEncoderRegistry`（12 内置策略）、`BudgetLedgerStore`/`InMemoryBudgetLedgerStore`（`record_on_exceed` 纳入 Protocol、守卫实例级 `_latched_dimension` 隔离）、`preset_registry`、adapter `ping`、`AsyncHttpClientLike`、`JobDispatcherPort`（`InProcessAsyncJobDispatcher`/`WebhookJobDispatcher`/`CallableJobDispatcher`）、`CompositeAuditStore` 与 `runner/_pairing_rules.py` 上移主包、`CheckpointResolver.is_superadmin`/`lease`。
- **质量门禁与发布提交**：
  - [R14 双轨两轮独立只读红队盲审](docs/reviews/R14-v1-5-0-redteam-audit.md) **`PASS (P0=0, P1=0, P2=0)`**；跨仓 E2E（`test_v150_e2e.py` 5/5、`test_v141_e2e.py` 5/5、`test_v140_e2e.py` scenario 1–3、`test_v132_e2e.py`、`test_v131_e2e.py`）全绿。
  - 子仓发版提交：`agent-protocol@ff3ee7b`、`agent-llm@0382faf`、`safe-sql@11dd6cd`、`agent-core@6635a1a`、`agent-web-core@b645f3b`、`agent-runtime@463b52a`、`agent-plugins@de797cf`、`agent-evolve@3dab05d`、`agent-web-demo@dbcce86`。

## [1.0.0] - 2026-12-19

### 正式版 GA 里程碑
- **全 8 仓 / 12 公开包正式版发布（锁步 `1.0.0`）**：
  - PyPI 9 包（`latest` 稳定线，`PEP 420` 原生命名空间 + `PEP 561 py.typed` + PEP 740 Provenance）：`tidaltolabs-agent-protocol`、`tidaltolabs-agent-llm`、`tidaltolabs-safe-sql`、`tidaltolabs-agent-core`、`tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-fastapi`、`tidaltolabs-agent-runtime-sqlalchemy`、`tidaltolabs-agent-plugins`、`tidaltolabs-agent-eval`。
  - npm 3 包（`latest` dist-tag，`"sideEffects": false`）：`@tidaltolabs/agent-protocol`、`@tidaltolabs/agent-client`、`@tidaltolabs/agent-state`。
  - 参考样板 `agent-web-demo`（`private: true`）对齐 `@tidaltolabs/agent-*@^1.0.0` 与 `markdown-kit@^0.8.1`。
  - 全生态跨仓依赖下界统一锁定 `>=1.0.0,<2.0` / `^1.0.0`，`agent-plugins` 对齐 `markdown-kit>=0.8.1,<1.0`，全仓 `httpx>=0.27,<1.0`。
- **发版卫生与跨平台修复**：
  - `agent-eval`：`RemoteSseEvalRunner` 与 `RemoteHttpSseEvalTransport` 共享 `_validate_path_template` 完成构造期路径模板校验，并补齐 `{{literal}}` 花括号对称解包测试；修复 Python 3.10/3.11 f-string 测试兼容性。
  - `agent-runtime`：修复 Python 3.10 `asyncio.TimeoutError` 测试兼容；交付卡取消隔离、单列非外键自增主键判定与 `max_scan_rows=5000` 截断告警全部实测通过。
  - 全部 9 个 Python 包分类器升级至 `"Development Status :: 5 - Production/Stable"`。
- **GA 验收**：`huanxi-menagement`、`big-data-project` 与 `MorphDoc` 三方签字 Go for `v1.0.0`；纯稳定版三矩阵（最小生产 16 dists / 无表微内核 17 dists / 全量 33 dists，不带 `--prerelease`）隔离实测全绿。
- **GA 发布标签提交（子仓发版 Tag `v1.0.0`）**：`agent-protocol@983da7d`、`agent-llm@75c319f`、`safe-sql@4c7be8e`、`agent-core@f0d1916`、`agent-runtime@9a43d9c`、`agent-web-core@32d6d6b`、`agent-plugins@90794bc`、`agent-web-demo@a2f26b0`；总仓随后合入 `v1.0.0` 文档卫生与元数据校准提交（不重发子仓版本）。

## [1.0.0-rc.3] - 2026-12-19

### 变更与修复
- `agent-core`：`ToolBatchExecutor` 支持并行工具批量落库与 `asyncio.CancelledError` `shield` 护栏。
- `agent-llm`：`LlmRouter` 修复 `http_client_factory`（ACM）+ `loop_isolated_clients=True` 提前关闭客户端后重建退栈及跨线程调度回原属 event loop 回收。
- `agent-runtime`：`AsyncJobManager` 交付卡写入异常/取消严格隔离不覆写终态；`MappedSqlToolAuditStore` 精确区分单列非外键自增主键与外键/复合主键，无 `status` 列内存过滤增加 `max_scan_rows=5000` 截断上限与告警。
- `agent-plugins`：`BoundedTtlCache` 增加 `sliding_ttl` 命中续期与 `evict_under_pressure(..., threshold_ratio=..., include_expired=...)`；`agent-eval` `RemoteHttpSseEvalTransport` 构造期校验路径模板白名单；对齐 `markdown-kit>=0.8.1,<1.0`。
- `agent-web-core`：`AgentClient.streamTurnDirect` 大小写不敏感无损合并请求头；`ChartArtifactView` 全链路往返与 `metadata` 对称剔除 `null`/数组。

## [1.0.0-rc.2] - 2026-12-19

### 变更与新增
- `agent-llm`：支持 `http_client_factory` 与 `loop_isolated_clients=True` 协同池化复用及并发 `reload()` 二次校验。
- `agent-core`：`SubagentRunner` 支持传入 `loop_config` 覆盖子代理循环配置。
- `agent-runtime`：`ToolResultPairingPort` 新增可选批量 `upsert_tool_results`；`ArtifactStore.delete` 支持 `expected_owner_id`。
- `agent-plugins`：`deliver_final_card_reply` 支持 `neutralize_mentions` 与 `card_transform`；`BoundedTtlCache` 补齐 `configure` / `evict_expired` / `evict_under_pressure` / `stats`；协同对齐 `markdown-kit@0.8.0`。
- `agent-web-core`：加强同 `runId` 续流状态保护。

## [1.0.0-rc.1] - 2026-12-18

### 变更与冻结
- **公开 API 面冻结**：全 9 个 Python 包依赖收紧为 `>=1.0.0rc1,<2.0`；全 3 个 npm 包补齐 `"sideEffects": false`；全仓 9/9 PyPI 包齐备 `py.typed`。
- **兼容垫片 `1.x` 策略明文冻结**：明确 `agent_runtime.sqlalchemy`、`agent_runtime.fastapi`、`agent_plugins.eval`、`agent_plugins.hitl_confirm` 在 `1.x` 周期内零报错兼容。
- `agent-runtime`：`TurnRunOutcome` 区分 `timed_out` 与用户取消；`timeout_seconds` 覆盖 `prepare_turn` + 执行流；`TurnLifecycleCoordinator.start_turn` 对齐 `timeout_seconds` 与 `on_context_created` 类型；`testing.py` 补齐三大无表微内核窄端口契约校验套件。
- `agent-plugins`：PEP 562 `__getattr__` 缺失可选 extra 时统一抛出带安装指引的 `ImportError`。

## [1.0.0-beta.10 ~ 1.0.0-beta.12] - 2026-12-17 ~ 2026-12-18

### 重大架构与打磨
- **`A08` 四维正交微内核（`M28`）**：`agent-runtime` 拆出直驱 `TurnRunner` + `EventToFrameMapper` + 三大窄端口（`TurnContextLoader` / `ToolResultPairingPort` / `EmptyReplyFallbackPort`），`TurnLifecycleCoordinator` 退化为 `TurnRunner + RunStreamBroker` 组合壳。
- **双宿主反哺闭环**：`agent-runtime-sqlalchemy` 根治同 `run_id` 多行误覆盖、列时区 naive/aware UTC 自适配、外键 `ParentJoinSpec`、`CompositeAuditStore` 与 `record_tool_audits_batch`；`agent-llm` 补齐 `stream(disable_retry=...)`、`decide_via_chat_client` 与 `aclose_current_loop()`；`agent-plugins` 清零 `im`/`safety`/`gateway` 私有穿透；`safe-sql` 统一顶层 `LIMIT` 剥离。
- **架构细节打磨**：理顺 `PreparedTurn.system_prefix_override` 与 `GuardAllow.system_prefix_append` 优先级；补齐 `dedupe_paired_tool_results`、`used_default_empty_reply`、`AgentRuntimeApp(llm=None)` 与 `TurnRunner.run_turn(..., timeout_seconds=...)`。

## [1.0.0-beta.9] - 2026-12-17

### 重大变更（`M24`–`M27` · `A07`）
- **单仓多包拆分**：`agent-runtime` 拆分为 `tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-sqlalchemy`、`tidaltolabs-agent-runtime-fastapi` 3 包；`agent-plugins` 剥离零 `agent-runtime` 硬依赖的 `tidaltolabs-agent-eval`；`HitlDraftStore` 下沉至 `agent_runtime.hitl_store`。
- 协同 `markdown-kit@0.7.0` 完成 `agent-web-demo` 真实富媒体端到端渲染与 12 个 PyPI 包 PEP 420 共存验收。

## [1.0.0-beta.1 ~ 1.0.0-beta.8] - 2026-12

### 关键演进摘要
- **`v1.0.0-beta.8`（`M20`–`M23` · `A06`）**：确立全 8 仓严格锁步统一版本纪律；`RedisStreamBroker` 懒解析不锁死；Depth=0/1 子代理四字段同构；零派生表原位 `excel/chunker.py`。
- **`v1.0.0-beta.7`（`M16`–`M19` · `A05`）**：`ArtifactResult(file_path)` 零内存落盘；`RedisHitlDraftStore` 与 0-LLM 修订；`report/postprocess.py` 严格 CommonMark 状态机；多轮异步评测套件。
- **`v1.0.0-beta.6`（`M12`–`M15` · `A04`）**：清除 0.x 双轨兼容、17 个魔法键与 `AgentLoopEngine`/`RedisRawStreamBroker`；`StateReconciler` 二趟 `requeue`；`ephemeral_tail_messages`；Schema 压平为 `v1`。
- **`v1.0.0-beta.5`（`M10`–`M11` · `A03`）**：`ProviderPresetRegistry` × `ModelCapabilityRegistry` 四层叠加与四大主流 Wire 协议双向标准化；`SubagentRunner` 前缀缓存复用。
- **`v1.0.0-beta.4`（`M06`–`M09` · `A02`）**：12 P0 + 7 P1 生产加固、通用多轮 `hitl_confirm` 防卡死自定义输入与 `safe-sql` 多方言隔离。
- **`v1.0.0-beta.1 ~ beta.3`（`M01`–`M05` · `A01`）**：水平触发 `ReconcileLoopKernel`（12 态 `TurnPhase`、19 类 SSE 事件 `phase_changed`）、`safe-sql` 并入统一版本号、PyPI OIDC PEP 740 Provenance 全量启用。
