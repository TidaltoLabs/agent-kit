---
title: TidaltoLabs Agent Kit 演进路线图
type: roadmap
status: active
updated: 2026-12-30
---

# TidaltoLabs Agent Kit 演进路线图

本文档定义 `TidaltoLabs/agent-kit` 总仓从 `v1.0.0-beta.1` 到 `v1.0.0` GA、`v1.1.0` GA 以及 **`v1.2.0` GA（经 `rc.1 ~ rc.3` 零破坏 DX 平台化、`R07` 终局深度自审与双宿主联合签字）**的演进节奏、已落定架构决策、里程碑总表及跨仓并行拓扑波次。

---

## 一、版本线与发版节奏

| 版本基线 | 定位与核心目标 | PyPI / npm 分布状态 | 当前状态 |
| --- | --- | --- | --- |
| **`v1.0.0-beta.1`** | 水平触发同构重构首版上线：引入 `ReconcileLoopKernel`、5 大步前协调器、`JudgmentSpec`/`RetryPolicy`、11 态 `TurnPhase`、8 大官方插件 extras | PyPI `1.0.0b1`（6 个 `agent-*` 核心仓）<br>npm `beta` tag `1.0.0-beta.1`（`latest` 保留 `0.5.x`）<br>`safe-sql` 维持 `v0.1.0` | ✅ 已发布基线 |
| **`v1.0.0-beta.2`** | **真 LT 状态机闭环与全生态版本统一加固**：重构内核为表驱动 `PhaseHandler` + `ALLOWED_TRANSITIONS`、打通 `phase_changed` 实时流式观测、完成 LT/接缝终局收口与 `safe-sql` 全仓统一版本至 `1.0.0b2`、对齐 `agent-web-demo` | PyPI `1.0.0b2`（全 6 包含 `safe-sql`）<br>npm `beta` tag `1.0.0-beta.2`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 升级对齐参考基线 | ✅ 已发布基线 |
| **`v1.0.0-beta.3`** | **PyPI Provenance 全量修复与 CI 烟雾防缓存加固**：全 6 Python 仓显式启用 `attestations: true`（消除 PyPI `Loss of provenance`），`Smoke test wheel` 增加 `--refresh`，全生态同步发布并完成 6 包 PEP 420 共存核验 | PyPI `1.0.0b3`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.3`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.3` | ✅ 已发布基线 |
| **`v1.0.0-beta.4`** | **全生态生产实证加固（12 P0 + 7 P1）、安全阀适配与可自定义输入多轮 HITL 确认底座**：反哺修补全 7 发包仓实证缺陷，新增通用 `hitl_confirm` 与 Excel/Report 多轮确认积木（强制自定义输入防卡死），补齐企业宿主扩展钩子并完成全仓终局交叉复审 | PyPI `1.0.0b4`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.4`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.4` | ✅ 已发布基线（`M06`–`M09`） |
| **`v1.0.0-beta.5`** | **`agent-llm` 多模型适配组装（`M10`）+ `agent-core`/`agent-plugins` Subagent 前缀缓存复用与 Excel/HITL 扩展点（`M11`）**：建立 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 双表四层叠加与四大协议双向标准化，并补齐子代理静态前缀复用/产物收集器及 Excel ET 捕获与 HITL LT 自纠偏扩展点 | PyPI `1.0.0b5`（`agent-llm` / `agent-core` / `agent-plugins`，Provenance HTTP 200；其余 3 包稳妥保持 `1.0.0b4`） | ✅ 已发布基线（`M10` / `M11`） |
| **`v1.0.0-beta.6`** | **RC API 预冻结与全生态旧兼容大清扫（`M12`–`M15` + 零基 RC 审查 P0–P2 全量修补）**：全面消除 `0.x -> 1.0` 过渡双轨、17 魔法键与跨包私有属性穿透；升格强类型 `AgentContext`、`StateReconciler` 二趟 `requeue`、`ephemeral_tail_messages`、`DispatchPayloadStore`、`resolve_context_window()`；删除 `AgentLoopEngine`、`RedisRawStreamBroker`、Schema `v1->v2` 迁移与协议旧别名；完成跨包 P0/P1/P2 接缝修补并统一全 8 仓版本线 | PyPI `1.0.0b6`（全 6 包 Provenance HTTP 200）<br>npm `beta` tag `1.0.0-beta.6`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.6` | ✅ 已验收发布（`M12`–`M15`） |
| **`v1.0.0-beta.7`** | **Excel/Report 工业级全链路、零内存落盘与分布式 HITL 内收（`M16`–`M19` + `morphdoc-py v0.1.1`）**：`ArtifactResult(file_path)` 零内存落盘与原子双清理、`safe-sql` 多方言只读投影原语、`RedisHitlDraftStore` 与 0-LLM 修订、`StreamingDualSheetWorkbookWriter` 原生多 Sheet、`excel/chunker.py` 零依赖自适应分块、`report/postprocess.py` 严格 CommonMark 状态机、`morphdoc-py` 预览环回剥离、前端 `hitl-form`/`audit-steps`/阅读抽屉样板及多轮异步评测引擎 | PyPI `1.0.0b7`（5 改动包 Provenance HTTP 200，`agent-protocol`/`agent-llm` 暂留 `1.0.0b6`）<br>npm `beta` tag `1.0.0-beta.7`<br>`morphdoc-py` `0.1.1` | ✅ 已验收发布（`M16`–`M19`） |
| **`v1.0.0-beta.8`** | **运行时懒解析、原位 SQL 自适应分块重写、子代理四字段同构与全仓锁步发版（`M20`–`M23` + `@tidaltolabs/markdown-mermaid@0.1.1`）**：`RedisStreamBroker` 按需懒解析与防永久锁死、`RunMeta.metadata`、`ttl_provider`、`RunAccessError(403)` 属主取消；`SubagentStepPayload`/`_SubagentEventProjector`/`SubagentStepView` Depth=0/1 同构；`excel/chunker.py` 原位改写 + 真实 `GROUP BY` 分布打包 + 3 缺陷修复；`StreamingDualSheetWorkbookWriter`/`ExcelExportExecutor` 全扩展；`policies.py` `P2-2`；`pdf/client.py` 去反射与 `build_render_payload`；`safe-sql` 公开 `find_quoted_placeholders`；全 8 仓严格锁步统一版本号 | PyPI `1.0.0b8`（全 6 包 Provenance HTTP 200）<br>npm `beta` tag `1.0.0-beta.8`（`latest` 保留 `0.5.x`）<br>`markdown-mermaid` `0.1.1` | ✅ 已验收发布（`M20`–`M23`） |
| **`v1.0.0-beta.9`** | **无表微内核、单仓多包拆分与双宿主反哺内收（`M24`–`M27` + `markdown-kit v0.7.0`）**：`agent-runtime` 拆分为无表微内核 + `agent-runtime-sqlalchemy`（三模式自有表同构与可裁剪规范套表）+ `agent-runtime-fastapi`；`agent-plugins` 剥离独立 `agent-eval` 并解除 `runtime` 顶层硬依赖；协同 `markdown-kit 0.7.0` 主题/分页收敛与 Demo 富媒体真闭环 | PyPI `1.0.0b9`（9 包，含 3 新包）<br>npm `beta` tag `1.0.0-beta.9`<br>`markdown-kit` `0.7.0` | ✅ 已验收发布 |
| **`v1.0.0-beta.10 ~ beta.12`** | **四维正交微内核（`A08`）与双宿主反哺全生态闭环（`M28` + `markdown-kit v0.7.1 ~ v0.7.3`）**：`agent-runtime` 拆出直驱 `TurnRunner`/`EventToFrameMapper`/窄端口，`agent-runtime-sqlalchemy` 根治 4 项存量表 P0 问题并补齐 `CompositeAuditStore`/`record_tool_audits_batch`，`agent-llm`/`agent-plugins`/`safe-sql` 清零双宿主私有穿透并收口 `morphdoc` 单源委托；理顺 `system_prefix_override` 与 `GuardAllow.system_prefix_append`、`AgentRuntimeApp(llm=None)` 与 `timeout_seconds` | PyPI `1.0.0b10 ~ 1.0.0b12`（全 9 包 OIDC）<br>npm `beta` tag `1.0.0-beta.10 ~ 12`（`latest` 保留 `0.5.x`） | ✅ 已验收发布（`M28`） |
| **`v1.0.0-rc.1 ~ rc.3`** | **公开 API 面冻结与生产级收口（协同 `markdown-kit@0.7.4 ~ 0.8.1`）**：PyPI 内部依赖补齐 `<2.0` 上界、npm 三包声明 `"sideEffects": false`、`py.typed` 全齐备、4 处兼容垫片 `1.x` 静默冻结；落地 `LlmRouter` 工厂+隔离池协同及跨线程 ACM 退栈、`ToolBatchExecutor` 批落库与 `CancelledError` shield、`AsyncJobManager` 交付卡取消隔离、`deliver_final_card_reply` 净化、`BoundedTtlCache` 滑动 TTL 与热配置、三大无表微内核窄端口契约测试 | PyPI `1.0.0rc1 ~ 1.0.0rc3`（全 9 包 OIDC）<br>npm `rc` tag `1.0.0-rc.1 ~ rc.3`<br>`markdown-kit` `0.8.1` | ✅ 已验收发布 |
| **`v1.0.0` GA** | **正式版切正发布**：三方宿主（`huanxi-menagement`、`big-data-project`、`MorphDoc`）终审签字 Go；补齐 `RemoteSseEvalRunner` 对称路径模板校验、修复 Python 3.10/3.11 测试兼容；纯稳定版三矩阵（无 `--prerelease`）全绿通过 | PyPI `1.0.0`（全 9 包 PEP 740）<br>npm `latest` `1.0.0`（全 3 包）<br>`agent-web-demo` `1.0.0` | ✅ 已正式发布 GA |
| **`v1.1.0-rc.1`** | **架构刮骨疗毒、领域纯化、14 项 P0 清零与真实基础设施测试革命（`R01` → `A09` / `M29`–`M33` → `R02`）+ 方案 B 红队深度清零（`R03` → `A10` / `M34`–`M37` → `R04`）+ 方案 1 发版前清债**：`R03` 4 路红队审计检出 7 项跨仓 P0 与上帝文件/低价值代码债（`66/100`）；经 `M34`–`M37` + `M37-Fix` 根治后，追加方案 1 清债（`safe-sql` 方言简称别名、统一唯一 `utc_now()`、拆薄 `redis_broker.py` 与 `hitl_confirm.py`、3 仓 `hypothesis`/`fast-check` 属性模糊测试再挖并修复 4 处真实边界 Bug、真 Redis/PG `test:e2e:infra` **14/14** 全绿），复审 **`PASS`（0 P0 / 0 P1）** | PyPI `1.1.0rc1`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.1`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.1`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0-rc.2`** | **全套件 24 个多参构造器 `Ports × Config` 新基线重构 + 双宿主实测反馈 8 项打磨**：不背旧扁平参数兼容包袱，一口气将全 8 仓全部 24 个 `>= 10` 参公开类构造器收敛为纯净 `Ports × Config` / `Spec`（AST 扫描 `24 → 0`）；同步落地 `HitlResolution` 对称校验、`EvidenceTablePayload/View<TMeta>` 泛型、`ModelCapabilityRegistry(..., strip_version_suffix)`、`adapters` 再导出 `SystemOneAdapter`/`register_systemone_adapter`、`safe-sql` `unresolved_tables`+`extract_referenced_tables`、`TimeContextSuffixHook` 挂载自动继承语种、`verify_task_ledger_contract(..., check_artifact_uid)`、`ThrottledCardStreamSink` `circuit_breaker` 熔断态渲染，及 `excel/__init__.py` 零 `agent-runtime` 隔离修复与 `O1`/`O5` 闭合 | PyPI `1.1.0rc2`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.2`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.2`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0-rc.3`** | **双宿主 `rc2` 实测终审 2 项 P1 + 3 项 P2 精准收口（GA 前最终候选）**：修复 `agent-core` `ToolPauseHitl` 误将暂停工具自身写入兄弟跳过文案、`agent-core` `loop_steps.py` 流式 `done` 属性 `getattr` 防御、`agent-runtime-sqlalchemy` `MessageCodecAdapter` 完整落地 `ParentJoinSpec` 外键子表读写路径与 Fail-Closed、`@tidaltolabs/agent-state` 根入口补齐 `normalizeEvidenceTableView`/`normalizeChartArtifactView` 导出、`agent-llm` `build_window_probe_messages` 增可选 `locale`；顺手修复 `agent-web-demo` `htmlSanitizer.ts` 注释节点边界缺陷 | PyPI `1.1.0rc3`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.3`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.3`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0` GA** | **正式版切正发布**：两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）基于 `v1.1.0-rc.3` 联合验收并签字确认 **`Go for v1.1.0 GA`**；零业务逻辑差异锁步切正，全 9 PyPI 包与全 3 npm 包（`latest`）及总仓基线 Tag `v1.1.0` 正式上线 | PyPI `1.1.0`（全 9 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.1.0`（全 3 包）<br>`agent-web-demo` `1.1.0`（仅 `main`，CI 通过） | ✅ 已正式发布 GA |
| **`v1.2.0-rc.1 ~ rc.3` / `v1.2.0` GA** | **1.x 零破坏 DX 平台化、极限韧性加固（`R05` → `A11` / `M38`–`M43`）、双宿主联审收口与 `R07` 终局深度自审清零**：`rc.1` 修复 `R05` 1 P0 + 24 P1 并落地 7 大新能力；`rc.2` 收口双宿主联审 3 P1 + 6 P2；`rc.3` 完成 [R07 终局深度自审](docs/reviews/R07-v1-2-ga-pre-release-audit.md) 全部 **1 P0 + 13 P1 + 2 二轮增补 P1 + 精选高价值 P2** 与 `AgentContext.step` 跨包契约修复，三轮双路红队复审 **`PASS（0 P0 / 0 P1）`**，真 Redis 7 + 真 PG 16 `16/16` 与真跨仓 E2E `12/12 + 14/14` 全绿；两大真实业务宿主联合签字 **`Go for v1.2.0 GA`** 后零业务逻辑差异锁步切正 | PyPI `1.2.0`（全 9 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.2.0`（全 3 包，`rc` 历史 `1.2.0-rc.3`）<br>`agent-web-demo` `1.2.0`（仅 `main`，CI 通过）<br>总仓 Tag `v1.2.0` | ✅ 已正式发布 GA |
| **`v1.3.0-rc.1 ~ rc.2` / `v1.3.0` GA** | **可存储 Checkpoint、无表演进微内核与 Harness² 离线自进化体系（`A12` / `D47`–`D52` / `M44`–`M50`）**：新增第 9 独立子仓 `TidaltoLabs/agent-evolve`（第 10 个 PyPI 包，分类器升级为 `Production/Stable`）；经 [R08](docs/reviews/R08-v1-3-redteam-audit.md) 与 [R09](docs/reviews/R09-v1-3-rc2-redteam-audit.md) 双轮红队盲审 **`PASS（0 P0 / 0 P1）`**、两大真实宿主（数据中台与寰汐）联合签字 **`Go`**，并合入 10 项 GA 前零破坏细节修瑕（`*Page` 分页头、`JSONResponse` 保留头、全声明式 `surfaceDiff`、服务端提取 `reviewed_by_name`、`upload_mode="multipart"` + HMAC、`deny_predicate` 空串拦截、`risk_ceiling`/`role_extractor` 等）后锁步切正发布 | PyPI `1.3.0`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.3.0`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.3.0`（仅 `main`，CI 通过）<br>总仓 Tag `v1.3.0` | ✅ 已正式发布 GA |
| **`v1.3.1`** | **6 项生产调优与 R10 三轮盲审加固（零破坏、零 DDL）**：预算只读预检/`charge_id` 防双计与 4 Token 细项透传、`eval_summary` 同构与裁决敏感词清洗、`proposal_concurrency`/共享诊断/OpenAI 兼容推理客户端、`TracePoolStore`/互斥切分/回填保护、`ExperienceLibrary` 防自锁自愈与敏感键库、`TraceToReplayFixtureBuilder` 递归脱敏与硬上限截断、TS 评测/Token 细项类型与 `reasoningTokens` 零 DDL 回落 | PyPI `1.3.1`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.3.1`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.3.1`（仅 `main`，CI 通过）<br>总仓 Tag `v1.3.1` | ✅ 已正式发布 GA |
| **`v1.3.2`** | **实机反馈 1 P0 + 3 P1 修复增强与 R11 四轮盲审加固（零破坏、零新依赖、零 DDL）**：`<think>` 字面量防截断与抗 DoS/防 `RecursionError` 线性 JSON 解析、`OpenAiCompatEvolveClient` `reasoning_content`/`finish_reason`/`service_tier`/JSON 回退、`replay_stats` 递归冻结与白名单/`EVIDENCE.md` 全链路透传、`[REDACTED]` 防切碎截断、`NETWORK_PRIVACY_TRACE_KEYS`、TS `EvolveReplayStats`/`candidate` 与 Demo `m49` 归档测试墙钟轮询修复 | PyPI `1.3.2`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.3.2`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.3.2`（仅 `main`，CI 首跑通过）<br>总仓 Tag `v1.3.2` | ✅ 已正式发布 GA |
| **`v1.4.0`** | **Harness² 框架化能力内收、存储无关窄端口与方案 1 A 刀 6 项硬耦合清零（[A13](docs/architecture/A13-v1-4-harness-framework-consolidation.md) / `M51`–`M56`）**：内收双槽位 `EvolveLlmRouter`、`OfflineReplayProbeRunner`、只读回放桩与 `clone()`、`OfflineThreeSetEvaluator`、`LlmSurgicalProposalGenerator`、`EvolveWorkerApp`+CLI、前端 5 大纯函数诊断解析器；两层存储无关窄端口（含可选 PG 表 4 / 对象存储 / REST / 内存 / 文件平权适配）；A 刀 6 项（归档纯内存/流化、`agent-evolve` 4 处耦合抽端口、FastAPI 领域逻辑下沉主包消除分叉、`ObjectStorageBackend` 上移、`agent-eval` `RunMarkStore`、`agent-web-core` 传输加固与 Demo 副本清零） | PyPI `1.4.0`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.4.0`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.4.0`（仅 `main`，CI 通过）<br>总仓 Tag `v1.4.0` | ✅ 已正式发布 GA |
| **`v1.4.1`** | **生产接入反馈收口（F1–F6）与 CI 稳定性修复（零破坏、零 DDL、零新依赖）**：TS `parseEvolveReplayStats` 越界与空对象收紧、`flattenThreeSetDiagnostics` 默认过滤零计数、`formatShortSha` 自定义 fallback、纯数据结构 `buildEvolveNarrativeFacts`；`EvalSetSummary.pass_rate: float \| None` 与 `OfflineThreeSetEvaluator` 严守 `None != 0`（`reject_ungraded`）；`EvolveLlmRouter` 原生槽位 `max_tokens`/`temperature`/`top_p` 与 `/v1` 安全 URL 归一化；`EvolveStateDecodeError` 异常体防护与 `RestTraceSource.cursor_commit_every_pages`；`awaiting_review` 写入并保留 Worker `finished_at`；修复 `agent-evolve` Python 3.10/3.11/3.13 递归/计时 CI 抖动与 `runmark.py` 重复常量（`R13` 盲审 `PASS: P0=0, P1=0`） | PyPI `1.4.1`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.4.1`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.4.1`（仅 `main`，CI 通过）<br>总仓 Tag `v1.4.1` | ✅ 已正式发布 GA |
| **`v1.5.0`** | **全生态积木纯化（B 刀 P0/P1）与 `v1.4.1` 实机验收收口（G1–G4，零破坏、零 DDL、零新依赖）**：G1 `DefaultCheckpointResolver` Epoch Guard 发版世代熔断守卫 + 控制面 `epochCompatible`/`staleEpoch` 与 `PUT /routing` `409 CHECKPOINT_STALE_EPOCH`；G2 `eval_report.json`/`eval_summary` 顶层 6 指标对齐 + 前端 `mergeEvalReportDiagnostics` 字段级互补合并；G3 顶层导出 `WORKER_COMPLETION_EVOLVE_STAGES` + `ThreeSetGate.evaluate_three_sets`；G4 `StrongLlmSlotConfig.for_role` 3 级继承 + `EvolveNarrativeFacts.durationMs` + `test_v132` 计时加固；B-P0 `agent-web-core` 平台无关 `AgentTransportPort` + 401 单飞刷新 + 异步 `SeqCheckpointStore` + 控制器结构接口；B-P1 `agent-llm` `ThinkingEncoderRegistry` + `BudgetLedgerStore`；B-P1 `agent-runtime` `JobDispatcherPort` + `CompositeAuditStore`/C7 纯规则上移主包 | PyPI `1.5.0`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.5.0`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.5.0`（仅 `main`，CI 通过）<br>总仓 Tag `v1.5.0` | ✅ 已正式发布 GA |
| **`v1.5.1`** | **实测流取消/TS DX 微瑕修复与 B 刀 P2 窄端口收口（零破坏、零 DDL、零新依赖）**：`agent-web-core` `body.cancel` 安全守卫与幂等一次性取消、`readSseStream` 防双次 cancel 与同步抛错隔离、401 裸 port 异常隔离、`getHeaders` 放宽 `string \| undefined`；`safe-sql` `DialectSpec`/`DialectRegistry` 收敛 4 处分散方言表 + `SqlAstGuardHook` 单趟 AST 拷贝隔离 + `explain_prefix` 严格 ASCII 白名单 + `forbidden_schemas`/`strict_dialect`；`agent-plugins` `PdfRendererPort`、`LexicalSafetyMatcher`/`SemanticSafetyRecheckerPort`（允许外部复核器无 `ctx` 运行）、`TabularExportWriter`（`write_row`/`finalize` + `writer_factory`）；`agent-eval` `SingleTurnEvalTransport`/`ReplyJudgeProtocol` | PyPI `1.5.1`（全 10 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.5.1`（全 3 包，`rc` 历史 `1.3.0-rc.2`）<br>`agent-web-demo` `1.5.1`（仅 `main`，CI 通过）<br>总仓 Tag `v1.5.1` | ✅ 已正式发布 GA |

> 覆盖率门禁与代码规范以总仓及各子仓 [AGENTS.md](AGENTS.md) 为唯一权威标准，本路线图不重复定义数字阈值。

---

## 二、已落定核心架构决策（`D01`–`D52`）

以下决策由架构评审拍板固化，作为 [A01 真 LT 状态机架构规格](docs/architecture/A01-true-lt-state-machine.md)（`M01`–`M05`）、[A02 `v1.0.0-beta.4` 生产加固与多轮 HITL 规格](docs/architecture/A02-beta4-hardening-and-multi-round-hitl.md)（`M06`–`M09`）、[A03 `agent-llm` 多模型/多协议适配组装规格](docs/architecture/A03-llm-model-adaptation-and-assembly.md)（`M10`）、[A04 RC API 预冻结清扫规格](docs/architecture/A04-rc-api-freeze-and-legacy-purge.md)（`M12`–`M15`）、[A05 Excel/Report 工业级全链路与分布式 HITL 规格](docs/architecture/A05-excel-report-hitl-pipeline-and-streaming.md)（`M16`–`M19`）、[A06 运行时懒解析、分块重写与全仓锁步规格](docs/architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md)（`M20`–`M23`）、[A07 运行时无表微内核与单仓多包拆分规格](docs/architecture/A07-runtime-tableless-microkernel-and-package-split.md)（`M24`–`M27`）、[A08 运行时四维正交微内核与双宿主闭环规格](docs/architecture/A08-runtime-orthogonal-runner-and-host-closure.md)（`M28`）以及 **[A09 `v1.1.0` 架构纯化与真实故障淬火规格](docs/architecture/A09-v1-1-architecture-purification-and-real-fault-hardening.md)（`M29`–`M33`）** 的上游强制输入：

| 编号 | 决策事项 | 拍板决定 | 放弃的备选方案 | 承担的代价与约束 |
| --- | --- | --- | --- | --- |
| **D01** | SSE 流式实时状态机可观测性 | **新增第 19 类 SSE 事件 `phase_changed`**（含 `seq`/`fromPhase`/`toPhase`/`step`/`reason?`/`isSubagent?`/`subagentId?`/`timestampMs?`），同时保留 `done.telemetry` 兼容读取 | 保持 18 类事件不变，仅在 `done`/`error` 终态输出 `phase`/`transitions` | 每次合法阶段跃迁增加 1 帧轻量 SSE 推送，需同步升级黄金夹具与双端解析器 |
| **D02** | `TurnPhase` 状态集合扩展 | **增补 `synthesis` 为第 12 态**（完整 12 态：`ingress`/`route`/`reconcile`/`call_llm`/`act_tools`/`exit_gate`/`synthesis`/`parked_hitl`/`finalize`/`done`/`failed`/`cancelled`） | 维持 11 态不变，无工具收口复用 `call_llm` + `reason="synthesis"` | 需同步升级 `agent-protocol` 双端类型、状态跃迁白名单、前端归约与 SQL 表字段长度校验 |
| **D03** | `safe-sql` 安全修复与全仓版本策略 | **纳入 `M01` 修复 4 处实证 AST/方言绕过，并自 `v1.0.0-beta.2` 起并入全仓统一版本号 `1.0.0b2` / `v1.0.0-beta.2`** | 原曾规划维持 `0.1.x` 独立稳定线（已由 `beta.2` 统一版本决议取代） | 同步升级 `safe-sql` 发版流水线支持 `vX.Y.Z-beta.N` 预发布映射，保持 `0.1.0` 既有稳定用户不受预发布干扰 |
| **D04** | HITL 反馈防卡死自定义输入契约 | **所有需要反馈的 HITL 统一标配自定义输入出口**（`HitlRequestPayload.allow_custom_input=True` + `HitlFormField.allow_custom` + `HitlResolution.action/custom_input`） | 仅提供封闭预设选项，无匹配项时用户只能重新发问或被卡死 | 协议与双端夹具同步扩展，所有前端卡片需同时渲染预设项与自定义输入出口 |
| **D05** | Excel / Report 多轮 HITL 确认双层解耦 | **在 `agent-plugins` 抽象 `HitlDraftStore` + `MultiRoundHitlConfirmHook` + Excel/Report 专用确认 Spec，经 `BeforeToolHook`/`TurnRouterHook` 实现零新静态工具与签批直通 0 LLM 推理** | 新增独立规划工具导致主循环 `tools` Schema 膨胀或破坏宿主 KV 前缀缓存 | 宿主按需实现持久化草案 Store（如 Redis TTL）并严格隔离敏感 SQL/票据于服务端 |
| **D06** | 深度报告阶段容错解耦与签批大纲直通 | **`DeepReportExecutor` 拆分 `plan_fallback_on_error=True` 与 `draft_fallback_on_error=False`，支持 `locked_outline` 跳过 Stage A 与 `post_process_markdown`** | 单一 `allow_fallback_on_error` 绑死全流程，造成 Stage A 超时炸单或 Stage D 静默假报告 | （`beta.4` 曾短暂保留旧参数兼容；已由 `A04` `C40` 与 `M14` 在 `1.0.0b6` 彻底删除，统一使用阶段级参数） |
| **D07** | `agent-llm` 多模型适配与网关差异收敛架构 | **采用「双正交注册表（`ProviderPresetRegistry` × `ModelCapabilityRegistry`）+ 四层确定性叠加 + 声明式 `Compat` 主干 + 纯函数 `RequestTransform` 微钩子」**，未命中特化自动走对应 Wire 协议原生兜底 | 照搬 LiteLLM 170 子类重继承树、新建第三套平行模型表，或引入 `zcode` CEL 表达式引擎 | 需将 `ModelCapabilityRegistry` 扩展支持 `provider_preset` 与 `compat`/`transform_names` 字段并保持旧 API 全兼容 |
| **D08** | 跨模型不兼容请求参数治理策略 | **分级处理 + 默认 `"warn"` 裁剪并记录 `diagnostics`**：传输/采样兼容参数可按 `warn`/`drop`/`raise` 裁剪或改写；强契约参数（`tools`/`response_format`/`tool_choice`）优先等价翻译，严禁静默丢弃 | 类似 LiteLLM 默认 `drop_params=True` 对所有字段静默吞没，或一律直接报 400 阻断切换 | 兼容所有消费方调用方式，日志与响应 `diagnostics` 明确记录每一次改写与裁剪 |
| **D09** | 主流协议双向标准化与切换心智 | **统一 `openai-completions`/`openai-responses`/`anthropic-messages`/`google-genai` 接入五步装配管线**，内建同模型签名/同轮 `reasoning_content` 重放与异构切换安全剥离，暴露 `normalized_finish_reason` 与 `to_assistant_message()` | 仅改造 `openai-completions` 而放任其余三协议各自为政，或把签名清洗完全推给消费方手工调用 | 保留旧 `finish_reason` 原值兼容现有测试，通过新增属性与便携方法渐进提供标准化语义 |
| **D10** | 零魔法键与零跨包私有穿透 | **全面清扫 `ctx.metadata`/`ctx.extras` 17 个魔法键与 `sync_packs_and_extra_metadata`，在 `AgentContext` 升格强类型运行态字段**；`agent-llm` `ModelSpec` 窗口改 `Optional` 并暴露 `resolve_context_window()`/`list_slots()`；`ToolRegistry` 暴露幂等 `key=` | 长期依赖动态字典键双轨同步、保留 `128_000` 魔数或跨包 `getattr(._*)` | 插件、运行时与部分单测须迁移到强类型属性与公开接口 |
| **D11** | `StateReconciler` 二趟收敛与瞬态尾注 | **`StateReconciler` 协议显式声明 `name`/`order`/`failure_policy`，`ReconcileResult.requeue` 在 `max_reconcile_passes=2` 内触发再收敛**；`TurnState.ephemeral_tail_messages` 承载预算提示等瞬态信号（发包拼接、零历史残留） | 单趟扫描盲区叠加 `BudgetNudgeReconciler` 永久污染 `state.messages` | 第三方自定义 `StateReconciler` 需声明 `name` 与 `failure_policy`，Reconciler 最多重跑一趟 |
| **D12** | 分布式异步载荷暂存与协议去双轨 | **抽象异步 `DispatchPayloadStore`（默认带 TTL 内存实现 + `agent-runtime` `RedisDispatchPayloadStore`）**；`agent-protocol` 统一单一 `camelCase`、补 `SnapshotStepRecord` 4 字段 & `HitlResolution`，删 `spaceCode`/候选升格/`GuardSource` 8 旧别名/`pending`；`safe-sql` 默认 `catalog=None` | 进程内 `OrderedDict` 硬编码、协议长期背负 0.x 历史别名与数仓硬编码目录 | 外部若仍依赖 0.x 旧别名或 `"lakehouse"` 隐式目录，须在升级 `1.0.0b6` 时显式适配 |
| **D13** | 公共 API 洁净度与唯一运行时栈 | **1A+2A+3B 果断清扫**：删除 `AgentLoopEngine`/`engine.py`、`RedisRawStreamBroker`/`raw_broker.py`、僵尸 `*Compat`、`AuditHook`、`compaction` 0.x `dict` 双轨与全部 `__all__` `_` 私有导出；SQLAlchemy Schema 压平为 `v1` 基线并去冗余索引；`telemetry` 全栈对齐 `camelCase` | 带着过渡包装类、两套 Broker、迁移补丁与私有符号进入 `1.0.0-rc.1` 冻结期 | 从 `b1~b3` 老表直接跨版本升级的宿主需按 `v1` 基线重建表；旧类名/Hook 彻底移除 |
| **D14** | `beta.6` 本地校验与确认后发版 | **5A**：严格遵循 `L0->L1->L2->Demo` 使用本地临时目录构建的 wheel/tarball 产物隔离验证，完成全仓审查->修复->复审（0 遗留）并本地提交后，等待用户最终拍板再按拓扑推动远端发版 | 边改边写死未发布版本号或提前推进远端 tag | 隔离验测完成后发版前再一次性刷齐跨仓下界与锁文件 |
| **D15** | `PdfRenderRequest.theme` 优先级语义 | **将 `PdfRenderRequest.theme` 改型为 `str \| None = None`**，严格保持 `locked_theme > request.theme > default_theme > "formal-report"` 优先级 | 维持 `theme: str = "formal-report"` 导致未传时遮蔽 `default_theme` | 显式传 `None` 或省略字段时优先采用客户端预设主题 |
| **D16** | `RedisHitlDraftStore` 故障默认策略 | **默认 `fail_open: bool = False`（Fail-Closed）**，阻断 Redis 故障时多 Pod 静默退回单机内存引发的草案丢失或二次绕过 | 默认自动降级 `InMemoryHitlDraftStore` | 本地无 Redis 开发可显式配置 `fail_open=True, fallback_store=...` |
| **D17** | `ExcelExportExecutor` 零内存落盘默认态 | **新增 `spool_to_disk: bool = True` 默认写盘**，返回 `ArtifactResult(file_path=..., delete_source_after_save=True)` 并经 `AsyncJobManager` 原子双清理 | 默认保持 `io.BytesIO` 整块返回造成百万行导出 OOM | 直调 `ExcelExportExecutor.run()` 且直接读取 `res.content` 的旧测试需同步适配 |
| **D18** | `DefaultExportSqlCapturePolicy` 防污染开关默认态 | **纯防污染开关（`reject_packed_single_column`/`protect_range_against_narrow_probe`/`protect_multicolumn_against_scalar`）默认 `True`**；高敏语义开关（`promote_multicolumn_sample_to_detail`/`allow_initial_probe_fallback`）默认 `False` | 全部默认设为 `True` 改变 `b6` 已有样本识别语义 | 启用 `LIMIT` 剥离导出与自纠偏的宿主需显式开启后两项 |
| **D19** | `morphdoc-py v0.1.1` 跨仓协同节奏 | **先行在 `markdown-kit` 完成 `morphdoc-py v0.1.1` 编码、测试与本地 wheel 构建供 `agent-plugins` 隔离验证**，待发版窗口按 `morphdoc-py v0.1.1 -> beta.7` 顺序发布 | 在 `agent-plugins/pyproject.toml` 提前硬写未发布下界 | 隔离验测阶段保持现有下界声明，正式发版前再升下界 |
| **D20** | `cancel_run(..., user_id=...)` 属主校验语义 | **归属不匹配抛出 `RunAccessError(status_code=403)`**；不存在/已终态返回 `False`；不传 `user_id` 兼容内部无校验取消 | 归属不匹配时静默返回 `False` | `service.py` / `fastapi.py` 映射 `RunAccessError` 为 403；异常回滚继续不传 `user_id` |
| **D21** | `@tidaltolabs/markdown-mermaid@0.1.1` 打包器兼容策略 | **根入口保持 `"sideEffects": false` + 惰性 `defaultRenderer` + `setDefaultMermaidLoader`**，静态字面量打包器入口隔离至 `/loader` 与 `/loader-elk` 子路径 | 根入口直接写死静态 `import("mermaid")` 与 `@mermaid-js/layout-elk` | 彻底避免炸毁零 peer 或仅装 `mermaid` 的 Vite/Rollup 宿主 |
| **D22** | `beta.8` 全 8 仓锁步统一发版与推进节奏 | **自 `v1.0.0-beta.8` 起全 8 仓严格锁步统一版本号发版**，本地 `Wave 0 -> Wave 4` 全绿与双路复审后待发版口令 | 仅改动仓单独升版造成依赖树参差不齐 | 零改动仓（如 `agent-llm`）同步升版与刷新 `CHANGELOG.md` |
| **D23** | 拆分后包的仓库组织形式 | 沿用现有子仓库，采用 **`uv` workspace 单仓多发行包**（`packages/*`） | 拆分后新增多个独立 Git 子模块 | 升级总仓脚本与发布流水线支持单仓多 PyPI 包构建；新增包需配置 PyPI OIDC |
| **D24** | `agent-runtime` 无表微内核边界 | 拆出 `tidaltolabs-agent-runtime-sqlalchemy` 与 `tidaltolabs-agent-runtime-fastapi`，主包零 DB/FastAPI 强依赖 | 保留全量 7 表绑定在主包内 | 既有直连 `sqlalchemy`/`fastapi` 消费方需按需引入对应子包 |
| **D25** | `agent-eval` 剥离策略 | 从 `agent-plugins` 独立为 `tidaltolabs-agent-eval`（零 `agent-runtime` 强依赖） | 评测框架继续留在生产插件包内 | 宿主评测/CI 需安装 `tidaltolabs-agent-eval` |
| **D26** | `HitlDraftStore` 与 `MorphdocClient` 策略归属 | `HitlDraftStore`/`RedisHitlDraftStore` 下沉 `agent-runtime`；`locked_theme`/深合并下沉 `morphdoc-py` | 插件层保留重复 Lua 脚本与 300+ 行镜像封装 | `agent-plugins` 保留薄兼容并删除重复实现 |
| **D27** | 跨生态 `markdown-kit` 版本对齐 | 直接对齐 `markdown-kit v0.7.0`（主题/分页包收敛、Mermaid 4 归 1、`/chat` 中层组合） | 停留在 `0.6.x` 碎包基线 | `agent-plugins` 依赖声明升至 `>=0.7.0,<1.0` |
| **D28** | `agent-runtime` 四维正交微内核（`A08`） | 拆出零 Broker/零 DB 直驱执行核 `TurnRunner`（`TurnContextLoader` / `ToolResultPairingPort` / `EmptyReplyFallbackPort` / `EventToFrameMapper`），`TurnLifecycleCoordinator` 退化为 `TurnRunner + RunStreamBroker` 薄组合壳；`agent-runtime-sqlalchemy` 定位于 80% 存量表脚手架并根治多行覆写/UTC/外键漏洞 | 强制 IM/CLI 宿主背负 Broker 与 `CanonicalMessage` 双重翻译，或将 `TableMappingSpec` 做成无限参数膨胀的 ORM | `TurnRunner` 为单轮不变量唯一事实来源，`TurnLifecycleCoordinator` 保持 100% 向后兼容 |
| **[D29](docs/decisions/D29-v1-1-breaking-cleanup-policy.md)** | `v1.1.0` 受控 Breaking Cleanup 策略 | 借鉴 Spring Boot `3.y.z` 风格，在 `v1.1.0` 彻底移除 `1.0` 遗留 4 处兼容垫片、冗余包装层与 34/29 参旧构造，并交付精确 `1.0 -> 1.1` 迁移清单 | 维持双轨兼容垫片与旧多参胶水直至 `2.0.0` | 既有 3 方宿主升 `1.1.0` 需按 `MIGRATION.md` 完成细部微调；修订原 `1.x` 垫片冻结条款 |
| **[D30](docs/decisions/D30-protocol-single-schema-source.md)** | `agent-protocol` 单一 JSON Schema 源与去 `isEmptyDefault` | 建立 `schema/protocol-v1.schema.json` 单一事实源、消除三套手写校验与 5 处 Py/TS 漂移、移除 `isEmptyDefault` 遮蔽、BI 私有字段收敛至 `metadata` | 继续手写维护三份校验器并逐条打补丁 | 消费 `evidence_table`/`evidence_meta` 顶层 BI 私有字段的宿主改读 `metadata` |
| **[D31](docs/decisions/D31-llm-data-catalog-and-pluggable-systemone.md)** | `agent-llm` 声明式模型目录外置与 `SystemOne` 插件化 | 将预设/能力表外置为打包 JSON 目录（支持精确 + 去日期后缀前缀匹配与热覆写）；`SystemOneAdapter` 降格为经 `WireApiRegistry` 显式注册的可插拔适配器 | 继续在 2,350 行 Python 源码内硬编码模型表与默认硬绑私有 `/v1/systemone` | 使用 `systemone` 的宿主需显式注册适配器；新增数据目录打包与校验测试 |
| **[D32](docs/decisions/D32-safesql-purity-and-plugins-layering.md)** | `safe-sql` 纯 SQL 化与 `agent-plugins` 分层去抽屉化 | `safe-sql` 剥离 `SpaceTable` 私有字段与 BI 中文意图正则；`agent-plugins` 分层为通用控制面 vs 垂直交付、接入 `entry_points` 发现、以 Config 对象替代 34/29 参、抽象 `SqlDialectAdapter`、砍掉 228 扁平导出与空 extras | 保留数仓模型在 L0、保留 34 参构造与 Doris/StarRocks 硬编码 | 既有宿主按子模块路径导入并切换至 `AllowedTableSpec` / `ExcelExportConfig` / `ReportPipelineConfig` |
| **[D33](docs/decisions/D33-core-substate-profile-and-i18n.md)** | `agent-core` 正交子状态、`ExecutionProfile` 与 `PromptCatalog` 国际化 | 拆清 92 字段三袋为正交子状态、`ExecutionProfile` 消除子代理 7-flag、`PromptCatalog` 收口 12 文件硬编码中文、`egress_guards` 与 BI/运维模板迁至 `agent-plugins`、7 Hook 显式 `failure_policy` | 保留 42 字段平铺 `TurnState`、7 开关子代理与内核中文硬编码 | 直接操作内核内部状态的扩展与中文出口改写导入路径需按 `1.1.0` 清单迁移 |
| **[D34](docs/decisions/D34-runtime-two-layer-and-explicit-ports.md)** | `agent-runtime` 两层收口与显式窄端口 | 砍除 `AgentSessionService` 冗余壳与 4 处垫片，确立 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型，消除全部 `getattr` 隐式端口探测 | 保留 4 层包装并手工同步参数与默认值 | 旧 `AgentSessionService` 宿主改用 `TurnLifecycleCoordinator` + 显式窄端口传入 `create_fastapi_router` |
| **[D35](docs/decisions/D35-webcore-controller-cohesion-and-auth.md)** | `agent-web-core` 控制器联动与受鉴权通用请求 | `ConversationSessionController` 自动联动 `turnController`/`taskBoard` 并暴露 `resumeIfActive()`；`AgentClient` 暴露受 401 单飞刷新保护的 `request`/`requestBlob` 并修 `streamRun` 无限重连 | 维持松散手动联动，放任下游手写 350 行胶水与裸 `fetch` | 调整 `selectConversation` 自动同步与 `circuit_breaker` 失败态归约 |
| **[D36](docs/decisions/D36-real-infra-vcr-and-property-testing.md)** | 真实基础设施、VCR 录播与对抗属性测试硬门禁 | 引入 `check:infra`（真 Redis/Lua + 真 PostgreSQL + 真 SQL 引擎容器）、4 协议脱敏 VCR 录播与 `hypothesis`/`fast-check` 属性模糊测试，拆解巨无霸测试、禁止 monkey-patch 死代码 | 停留在纯内存 Mock 单测 + 单纯覆盖率百分比放行 | 本地跑 `check:infra` 需 Docker（日常仍保留秒级 `check:fast`）；CI 耗时增加 1–2 分钟 |
| **[D37](docs/decisions/D37-redteam-b-cross-repo-p0-closure.md)** | 方案 B：发版前一次性清零 `R03` 全部 7 项跨仓 P0 | 冻结远端发版，在 `v1.1.0-rc.1` 本地基线上一次推进 `M34`–`M37` 根治全部 7 项跨仓 P0 断链 | 先发 `rc.1` 留待 `rc.2` 修补 | 延迟 RC 推送窗口直至 `R04 ≥ 88/100` |
| **[D38](docs/decisions/D38-low-value-code-and-god-file-slimming.md)** | 低价值代码清零、上帝文件拆分与 SQL 词法单一源 | L0 核心 `< 600–650 LOC`、`htmlSanitizer.ts` ~70 LOC、`seq-store.ts` ~150 LOC、统一 `safe-sql/lexer.py` | 保留千行上帝文件与重复扫描器 | 内部模块拆分与测试导入路径适配 |
| **[D39](docs/decisions/D39-contract-discriminated-union-and-immutability.md)** | 判别联合类型、不可变契约与安全优先执行序 | TS 19 联判别联合 + `readonly`、关键 Spec `kw_only=True`+只读容器、Schema 严校 `additionalProperties: false` | 靠文档约定防误用 | 部分构造点需改为关键字参数与只读容器 |
| **[D40](docs/decisions/D40-cross-repo-e2e-and-production-redlines.md)** | 真跨仓 E2E 硬门禁与多 Pod 生产红线防护 | 落地 `pnpm run test:e2e`（2 套真跨仓流水线）+ 修复多 Pod 并发/脑裂/Fencing 红线 + 全新 4 路红队复审 `R04` | 依赖 `mockFetch` 单仓测试 | 新增轻量跨语言端到端测试进程编排 |
| **D41**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | HITL 结构化 `ToolResultKind` 与暂停默认态 | 全链路引入 `ToolResultKind`；`BeforeToolHook.ToolPauseHitl` 对暂停工具自身默认保持 `rc.3` 行为，提供 `LoopConfig.emit_hitl_waiting_placeholder=False` 供纯内核按需开启 | 默认由内核直接落盘 `hitl_waiting` | 100% 兼容 `v1.1.0` 既有单测与恢复链路 |
| **D42**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | `agent-llm` 拦截器与有界多配置池 | `RouterOptions.interceptors` 切入单次发包 attempt 层（`ContextVar` 传 `parent_call_id`）；新增 `KeyedRouterPool`（LRU + `lease_count` 租约安全回收） | 宿主自建 `OrderedDict` 缓存与重包装层 | 无拦截器保持零开销快路径 |
| **D43**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | 横切 Profile 收敛（`Locale`/`SafeSql`/`AgentKit`） | `prompts/` 升包导出 `LocaleProfile` / `AgentKitProfile` / `SupportsPromptCatalogBinding`；`safe-sql` 导出 `SafeSqlProfile`；显式参数最高优先 | 继续在 10+ 位置手传 `DefaultZhPromptCatalog()` / `dialect` | 保留 `prompts_zh.py` 兼容垫片与旧参数签名 |
| **D44**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | 泛型元信息、方言安全回退与解耦存储/HTTP | `AllowedTableSpec[TMeta]`（`compare=False, hash=False`）+ `StaticCheckErrorCode`；`executor_dialect_name` 失败改 `"unknown"`；新增 `ObjectStorageSqlArtifactStore` 与 `AgentRuntimeHandlers` | 继续盲猜 `"postgresql"` 与全有或全无路由 | 去掉 `AllowedTableSpec` `slots=True` 以兼容 Python 3.10 |
| **D45**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | 统一 Hydrator、随包 Fixtures 与 DX 工具链 | 前端 `hydratePersistedTurn` + `cloneMutable`；`agent-protocol` 随包 Golden Fixtures 共享至 `agent-eval`；`agent_core.testing`/`agent_runtime.testing`/`compat_check` CLI | 宿主千行双轨翻译与手工 Duck 桩 | 随包夹具增加微少 wheel/tarball 静态资源体积 |
| **D46**（见 [A11](docs/architecture/A11-v1-2-dx-and-hardening.md)） | P2-7 三类编排 Hook 全纳入与 `v1.2.0-rc.1` 节奏 | 落地 `disclosure_mode` 三档、零词表 `DisambiguationRouterHook`、`SingleAsyncDispatchPerTurnHook` + `AsyncTaskDeliveryCardBridge`；连同 `R05` 1 P0 + 24 P1 统一推进至 `v1.2.0-rc.1` | 单独切 `v1.1.1` 造成双宿主连续升级 | 保持全部新 Hook 零 `agent-runtime` 依赖与默认向后兼容 |
| **[D47](docs/decisions/D47-code-spine-vs-checkpoint-bundle-and-static-first.md)** | Code Spine 与可存储 Checkpoint 分层及静态冷更新优先 | 严守代码骨架与纯声明式 Data Bundle 边界；默认静态目录 + 冷更新，预留无表端口供按需接入 DB 热更与超管灰度 | 全量资产入库热执行或继续分散硬编码 | 热更接入前声明式调整仍需走一次冷更新发版 |
| **[D48](docs/decisions/D48-dual-git-epoch-reset-and-persistent-library.md)** | 双 Git 物理隔离、工作 Git 按代归零与经验库跨代持久 | 业务主仓与进化工作 Git 分离；换代归档旧代并初始化 0 历史 Initial Commit；经验库/黄金集/长期账本跨代保留 | 主仓共用 Git 或跨代历史永不归零 | 需维护两类持久卷生命周期与换代归档 |
| **[D49](docs/decisions/D49-differential-image-rest-and-shadow-write-isolation.md)** | 差分镜像同源部署、REST 解耦与探针写副作用硬熔断 | `FROM <base-app-image>` 增量构建独立 Worker；受鉴权 REST 拉脱敏 Trace；Probe 强制 `ShadowWriteInterceptor`（Fail-Closed） | 外部黑盒调用或同进程跑演进循环 | CI 多维护一份差分镜像与只读 Trace 端点 |
| **[D50](docs/decisions/D50-bounded-read-surface-and-static-validator.md)** | 有限可读代码白名单与声明式资产静态校验门禁 | 三层受控视野（契约摘要 + `read_allowlist` + `editable_surface`）+ `SurfaceValidator` + `LeakageTripwire` | 开放全仓读取或完全盲改 | 宿主首次接入需显式声明白名单与不变量 |
| **[D51](docs/decisions/D51-agent-evolve-package-placement-and-tableless-ports.md)** | `tidaltolabs-agent-evolve` 独立子仓库（第 9 子仓）与无表端口 | 新增第 9 个独立子仓库 `TidaltoLabs/agent-evolve`（`repos/agent-evolve`，第 10 个 PyPI 包，PEP 420；全生态 9 子仓 / 13 公开包），全链路无表窄端口 | 原初稿单仓第三包（已修订替代）或塞入 `agent-eval`/`agent-core` | 需新建远端仓、待建仓后由用户添加 PyPI OIDC 并接入总仓 9 仓协同脚本 |
| **[D52](docs/decisions/D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md)** | 三集防过拟合门禁、人工签批与可下载归档包 | `ThreeSetGate`（诊断/回归 0 退化/Holdout）+ `None != 0` + 人工 Approve/Reject（批注回流经验库）+ 固定 6 项 `.tar.gz` 归档 | 无真值盲选直接晋升或只跑诊断集 | 后台需多跑回归/Holdout 并保留人工评审节点 |

---

## 三、里程碑总表（`M01`–`M50` · 含 `v1.0.0`–`v1.2.0` GA 与 `v1.3.0` 规划）

| 编号 | 名称 | 目标版本 | 涉及子仓 | 依赖 | 并行批次 | 一句话目标（可演示 / 可度量） | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [M01](docs/milestones/M01-l0-foundation-hardening.md) | L0 契约升级与安全/模型基座加固 | `1.0.0b2` / `1.0.0-beta.2` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.1` | **Wave 1**（三仓内部可并行） | 完成 19 类事件 `phase_changed`、12 态 `ALLOWED_TRANSITIONS`、模型工具参数/流式错误防穿透及 `safe-sql` 4 处绕过封堵与统一升版 | ✅ 已验收发布 |
| [M02](docs/milestones/M02-true-lt-kernel-refactor.md) | 真 LT 状态机内核与控制平面收口 | `1.0.0b2` | `agent-core` | `M01` | **Wave 2A**（与 `M04a` 并行） | `ReconcileLoopKernel` 拆分为表驱动 `PhaseHandler` + 跃迁守卫 + 统一 `ToolBatchExecutor`，消除权限旁路与子代理盲区 | ✅ 已验收发布 |
| [M03](docs/milestones/M03-runtime-reliability-and-security.md) | 运行时可靠持久化与多租户安全 | `1.0.0b2` | `agent-runtime` | `M01`, `M02` | **Wave 2C** | 根治 >40 条历史失忆、修复异常/拒答审计误报、升版 Schema v2 并发锁/多 Pod 隔离、封堵 FastAPI 越权与 Broker 泄漏 | ✅ 已验收发布 |
| [M04](docs/milestones/M04-headless-client-and-plugins-closure.md) | 无头前端实时 LT 与官方插件闭环 | `1.0.0-beta.2`<br>`1.0.0b2` | `agent-web-core`<br>`agent-plugins` | `M04a` 仅依赖 `M01`<br>`M04b` 依赖 `M02`, `M03` | **Wave 2B**（前端）<br>**Wave 3**（插件） | 前端流式实时展示 12 态且 F5 刷新不丢前半段 UI；封堵 `safety`/`scheduler` 越权并打通 `eval` 追踪与官方 `StateReconciler` | ✅ 已验收发布 |
| [M05](docs/milestones/M05-demo-alignment-and-beta2-release.md) | 样板对齐与 `beta.2` 拓扑发版 | `v1.0.0-beta.2` | `agent-web-demo`<br>`agent-kit` | `M03`, `M04` | **Wave 4** | 升级 `agent-web-demo` 演示 12 态 LT 观测面板，完成全生态隔离共存与故障注入 E2E，并按拓扑顺序发布 `beta.2` | ✅ 已验收发布 |
| [M06](docs/milestones/M06-l0-beta4-hardening.md) | L0 基座深度加固与多轮 HITL 自定义输入协议扩展 | `1.0.0b4` / `1.0.0-beta.4` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.3` | **beta.4 · Wave 1** | 落地 HITL 自定义输入协议、`GuardSource` 归一、`LlmRouter`/`SystemOne`/`run_judgment` 修复与 `safe-sql` 多方言精确隔离 | ✅ 已验收发布 |
| [M07](docs/milestones/M07-l1-lt-and-web-hardening.md) | L1 LT 内核、运行时可靠性与无头前端全面加固 | `1.0.0b4` / `1.0.0-beta.4` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M06` | **beta.4 · Wave 2** | 守护 KV 缓存与终态观测、修复 Broker 锁泄漏/409 竞态与无头前端真实断流续流、双端归约对齐与企业钩子 | ✅ 已验收发布 |
| [M08](docs/milestones/M08-l2-plugins-safety-and-multi-round-hitl.md) | L2 官方插件加固、安全阀适配与 Excel/Report 多轮 HITL 确认底座 | `1.0.0b4` | `agent-plugins` | `M06`, `M07` | **beta.4 · Wave 3** | 落地通用 `hitl_confirm` + Excel/Report 多轮确认（强制自定义输入出口）、报告阶段容错解耦、`safety` 抗绕过与 `gateway`/`eval` 闭环 | ✅ 已验收发布 |
| [M09](docs/milestones/M09-demo-full-review-and-beta4-release.md) | 样板对齐、全仓终局交叉审查与 `v1.0.0-beta.4` 拓扑发版 | `v1.0.0-beta.4` | `agent-web-demo`<br>`agent-kit` | `M06`–`M08` | **beta.4 · Wave 4** | 对齐 `agent-web-demo` 多轮 HITL 样板，完成全仓终局交叉审查+修复+复审并拓扑发布 `v1.0.0-beta.4` | ✅ 已验收发布 |
| [M10](docs/milestones/M10-llm-model-adaptation-and-assembly.md) | `agent-llm` 多模型/多协议适配组装与无损切换升级 | `1.0.0b5` | `agent-llm` | `v1.0.0-beta.4` | **beta.5 · Wave 1** | 落地 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 四层叠加、五步统一装配与四大协议双向标准化并拓扑发布 `v1.0.0-beta.5` | ✅ 已验收发布 |
| [M11](docs/milestones/M11-subagent-prefix-cache-and-excel-export-extensions.md) | Subagent 前缀缓存复用与 Excel/HITL 通用扩展点内收 | `1.0.0b5` | `agent-core`<br>`agent-plugins` | `v1.0.0-beta.4` | **beta.5 · Wave 2** | 落地 `SubagentRunner` 静态前缀 KV 复用与 `SubagentArtifactCollector`，以及 `excel/policies`（捕获策略/快车道粒度守卫）与 `MultiRoundHitlConfirmHook` 自纠偏 `draft_inspector` 并拓扑发布 `v1.0.0-beta.5` | ✅ 已验收发布 |
| [M12](docs/milestones/M12-l0-rc-cleanup.md) | L0 三仓 RC 预冻结清扫与能力升格 | `1.0.0b6`<br>`1.0.0-beta.6` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.5` | **beta.6 · Wave 1** | 砍除协议 0.x 兼容、统一 `camelCase`/`SnapshotStepRecord`/`HitlResolution`、`agent-llm` 暴露 `resolve_context_window` 去魔数与僵尸类、`safe-sql` 默认 `catalog=None` | ✅ 已验收发布 |
| [M13](docs/milestones/M13-l1-lt-and-runtime-rc-cleanup.md) | L1 核心内核、运行时与无头前端收口 | `1.0.0b6`<br>`1.0.0-beta.6` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M12` | **beta.6 · Wave 2** | `AgentContext` 强类型化去 17 魔法键、`StateReconciler` 二趟收敛、瞬态尾注、`DispatchPayloadStore`、删 `engine.py`/`raw_broker.py`、Schema 压平 `v1`、前端去旧推导与会话隔离 | ✅ 已验收发布 |
| [M14](docs/milestones/M14-l2-plugins-rc-cleanup.md) | L2 官方插件生态 RC 适配与清旧 | `1.0.0b6` | `agent-plugins` | `M12`, `M13` | **beta.6 · Wave 3** | 全 8 插件切换强类型 `AgentContext` 与 `camelCase` 遥测，清除 `allow_fallback_on_error`、旧鸭子回退、死方法与硬编码版本，对齐 Morphdoc/Eval/Gateway 接缝 | ✅ 已验收发布 |
| [M15](docs/milestones/M15-demo-and-b6-review-closure.md) | Demo 对齐、全生态交叉审查与拓扑定版 | `v1.0.0-beta.6` | `agent-web-demo`<br>`agent-kit` | `M12`–`M14` | **beta.6 · Wave 4** | 补齐 4 个 Mock 剧本标准 12 态 `phase_changed`、`multiSelect`/404 结构化错误与会话隔离；完成两轮零基 RC 审查全量 9 P0 + 33 P1 + 27 P2 修补与 50/50 跨端契约验证，并按拓扑顺序完成全生态发布定版 | ✅ 已验收发布 |
| [M16](docs/milestones/M16-l0-l1-streaming-ast-and-hitl-seams.md) | L0/L1 流式零内存落盘、SQL 投影原语与 HITL 内核/前端接缝 | `1.0.0b7`<br>`1.0.0-beta.7` | `safe-sql`<br>`agent-core`<br>`agent-runtime`<br>`agent-web-core` | `v1.0.0-beta.6` | **beta.7 · Wave 1** | 落地 `safe-sql[ast]` 多方言只读投影原语、`ArtifactResult(file_path)` + `AsyncJobManager` 原子双清理、`emitted_task_uids`/`terminal_phase_override` 接缝及前端 `hitl-form`/`audit-steps` | ✅ 已验收发布 |
| [M17](docs/milestones/M17-excel-pipeline-and-redis-hitl.md) | L2 分布式 HITL 原子控制平面与 Excel 工业级全链路 | `1.0.0b7` | `agent-plugins` | `M16` | **beta.7 · Wave 2** | 落地 `RedisHitlDraftStore`（5-`ARGV` Lua）+ 0-LLM `on_revise`、原生多 Sheet 懒切换、零依赖自适应 `excel/chunker.py`、防探针污染、真实行数 HITL 与临时文件落盘 | ✅ 已验收发布 |
| [M18](docs/milestones/M18-report-pdf-eval-and-web-hitl.md) | Report/PDF 严格 CommonMark 闭环、环回剥离与多轮异步评测 | `1.0.0b7` (+`morphdoc-py 0.1.1`) | `morphdoc-py`<br>`agent-plugins` | `M16`, `M17` | **beta.7 · Wave 0 & 3** | 落地 `morphdoc-py` 环回资产清洗、`report/postprocess.py` 严格围栏状态机、大纲 0-LLM 修订、`PdfRenderClient` 主题锁与双传输多轮异步评测套件 | ✅ 已验收发布 |
| [M19](docs/milestones/M19-demo-reader-migration-and-b7-closure.md) | Demo 在线阅读器样板、升级迁移指南与 `beta.7` 终局交叉审查收口 | `v1.0.0-beta.7` | `agent-web-demo`<br>`agent-kit` | `M16`–`M18` | **beta.7 · Wave 4** | 升级 `HitlPromptCard.vue` 消除修订死锁、新增纯 Vue 3 `ReportReaderDrawer.vue` 样板、补充 `b5->b7` 升级清单并完成全生态公网 OIDC 发布与共存验收 | ✅ 已验收发布 |
| [M20](docs/milestones/M20-l0-subagent-isomorphism-and-safesql-lockstep.md) | L0 子代理步骤同构、SQL 引号占位符公开与全仓锁步对齐 | `1.0.0b8`<br>`1.0.0-beta.8` | `agent-protocol`<br>`safe-sql`<br>`agent-llm` | `v1.0.0-beta.7` | **beta.8 · Wave 1** | 打通 `SubagentStepPayload`/`SnapshotSubagentStepRecord` 四字段、公开 `find_quoted_placeholders()` 并同步 `agent-llm` 锁步 | ✅ 已验收发布 |
| [M21](docs/milestones/M21-l1-broker-lazy-resolve-and-subagent-views.md) | L1 运行时懒解析与属主取消、子代理视图同构 | `1.0.0b8`<br>`1.0.0-beta.8` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M20` | **beta.8 · Wave 2** | `RedisStreamBroker` 懒解析不锁死 + `metadata` + `ttl_provider` + `RunAccessError(403)`；全链路 Depth=1 视图同构与 `AuditStepInput.pack` | ✅ 已验收发布 |
| [M22](docs/milestones/M22-l2-excel-chunker-exporter-and-pdf-hardening.md) | L2 Excel 原位分块引擎、多 Sheet 扩展点与 PDF 公共契约加固 | `1.0.0b8` | `agent-plugins` | `M20`, `M21` | **beta.8 · Wave 3** | 重构 `excel/chunker.py` 原位改写 + 真实分布打包 + 修 3 缺陷，`exporter.py` 全扩展钩子、`policies.py` P2-2 与 `pdf` 去反射 | ✅ 已验收发布 |
| [M23](docs/milestones/M23-demo-dual-review-and-b8-lockstep-closure.md) | Demo 对齐、零 Peer Vite 实测、双路交叉复审与 `beta.8` 锁步就绪收口 | `v1.0.0-beta.8` (+`markdown-mermaid 0.1.1`) | `markdown-mermaid`<br>`agent-web-demo`<br>`agent-kit` | `M20`–`M22` | **beta.8 · Wave 0 & 4** | 验证零 peer Vite 兼容性、完成 9 包 PEP 420 共存与双路终审至 0 遗留，并拓扑发布全生态且交付 `big-data-project` 升级提示词 | ✅ 已验收发布 |
| [M24](docs/milestones/M24-package-split-and-tableless-runtime.md) | `agent-runtime` 无表微内核与单仓多包拆分 | `1.0.0b9` | `agent-runtime`（3 包）<br>`agent-plugins`（2 包）<br>`agent-kit` | `v1.0.0-beta.8` | **beta.9 · Wave 0 & 1** | 落地无表微内核、`agent-runtime-sqlalchemy`/`fastapi`、`agent-eval` 独立包与多包工具链 | ✅ 已验收发布 |
| [M25](docs/milestones/M25-l0-l1-hardening-and-feedback.md) | L0/L1 核心 Bug 修复与双宿主反哺内收 | `1.0.0b9`<br>`1.0.0-beta.9` | `agent-protocol` / `agent-llm` / `safe-sql`<br>`agent-core` / `agent-web-core` | `M24` | **beta.9 · Wave 3A** | 闭环思考签名、修 L0/L1 Bug、内收热配置/表级列校验/KV安全压缩/前端看门狗 | ✅ 已验收发布 |
| [M26](docs/milestones/M26-l2-plugins-and-eval-closure.md) | L2 插件安全/网关/IM/报告重构与 `markdown-kit 0.7.0` 对齐 | `1.0.0b9` | `agent-plugins`（含 `agent-eval`） | `M24`, `M25` | **beta.9 · Wave 3B** | 补齐双宿主公开 API、`safety` 扫 HITL、`morphdoc-py 0.7.0` 委托与围栏去重 | ✅ 已验收发布 |
| [M27](docs/milestones/M27-demo-cross-eco-and-b9-closure.md) | Demo 真实富媒体闭环、12 包隔离共存验收与 OIDC 就绪 | `v1.0.0-beta.9` (+`markdown-kit 0.7.0`) | `agent-web-demo`<br>`agent-kit` | `M25`, `M26` | **beta.9 · Wave 4** | 重写 Demo 富媒体渲染、完成 12 包 PEP 420 共存验收并交付新包 OIDC 配置清单 | ✅ 已验收发布 |
| **M28** | 四维正交微内核（`A08`）与双宿主反哺闭环 | `v1.0.0-beta.10` (+`markdown-kit 0.7.1`) | 全 8 仓 | `M27` | **beta.10 · Wave 0–5** | 拆出直驱 `TurnRunner`、根治 `sqlalchemy` 四漏洞、清零双宿主私有穿透、收口 `pdf` 单源委托与 `markdown-kit 0.7.1` 安全/主题闭环 | ✅ 已验收发布 |
| [M29](docs/milestones/M29-l0-schema-llm-sql-purify.md) | L0 协议单一源、模型目录外置与 SQL 沙箱封堵 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0` GA (`R01`/`A09`) | **1.1 · Wave 1**（三仓并行） | 落地 `protocol-v1.schema.json` 清零 5 漂移与 `isEmptyDefault`；外置模型数据目录并修 `or True`/32K 塌陷/Responses/Anthropic/连接池竞态与 `SystemOne` 插件化；封堵 `safe-sql` 3 处绕过+注入并剥离 BI 意图与数仓私有字段 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M30](docs/milestones/M30-core-state-profile-i18n.md) | `agent-core` 正交重构、去开关汤国际化与 P0 清零 | `1.1.0rc1` | `agent-core` | `M29` | **1.1 · Wave 2A**（与 `M31b` 并行） | 收敛 92 字段三袋为正交子状态、`ExecutionProfile` 消除 7-flag、`PromptCatalog` 国际化并迁出 `egress_guards`/BI 模板；清零 `plain_text()`、作用域熔断、高风险审批裸奔、`-0` 切片、配对幂等、并发批早退与子代理漏账 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M31](docs/milestones/M31-runtime-webcore-resilience.md) | 运行时两层收口/防泄漏/真 PG 安全与无头前端 DX 闭环 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-runtime`（3 包）<br>`agent-web-core`（2 包） | `M31a`←`M29`,`M30`<br>`M31b`←`M29` | **1.1 · Wave 2B/2C** | 砍除 `AgentSessionService` 与 4 垫片、修 SSE `aclosing`/双删/`xread` 空转/跨 Worker 取消/PG SAVEPOINT/FastAPI 权限；修 `streamRun` 无限重连/子代理碰撞/幽灵轮询/`maxRevisions=0` 并实现 Session 自动联动与通用鉴权请求 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M32](docs/milestones/M32-plugins-layering-and-demo.md) | 插件分层去抽屉化、安全/Excel 根治与 Demo 标杆化 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-plugins`（2 包）<br>`agent-web-demo` | `M29`–`M31` | **1.1 · Wave 3** | 插件分层+`entry_points`+Config 对象消 34/29 参+`SqlDialectAdapter`；根治 Safety/Gateway 策略反转、Excel `ORDER BY`/全表扫/公式注入、HITL 脱敏与 `max_revisions`、Report 单趟管线与 `agent-eval` P95；Demo 真 Blob PDF/安全净化/多轮历史闭环 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M33](docs/milestones/M33-real-infra-r02-and-rc1.md) | 真实基础设施测试革命、`R02` 复审对照与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | 全 8 仓 + `agent-kit` | `M29`–`M32` | **1.1 · Wave 4** | 落地 `check:infra`（真 Redis/Lua + 真 PostgreSQL + 真 SQL 引擎）、4 协议 VCR 录播、`hypothesis`/`fast-check` 对抗属性测试与巨无霸测试拆解；产出 `docs/reviews/R02`（**88/100**）对照 `R01`（73/100）并完成全 8 仓锁步 `v1.1.0-rc.1` 本地就绪 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M34](docs/milestones/M34-l0-contracts-and-god-file-split.md) | L0 协议判别联合、LLM/SQL 上帝文件拆分与词法下沉 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `M33`, `R03` | **方案 B · Wave 1** | 判别联合与 `readonly`、`metadata`/`reasoningTokens`/`circuit_breaker` 统一、拆 `router.py`/`assembly.py`/`ast_guard.py`、下沉 `safe-sql/lexer.py` | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M35](docs/milestones/M35-l1-core-webcore-slimming-and-defense.md) | L1 核心防劫持/Thinking 签名/不可变容器与 WebCore 瘦身 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-core`<br>`agent-web-core` | `M34` | **方案 B · Wave 2** | 闭合 L1 层 `P0-A~E`、`PromptCatalog` 去镜像化、Spec 不可变、`seq-store.ts` 瘦身、拆分 `client.ts`/`turn-reducer.ts` 与控制器韧性修复 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M36](docs/milestones/M36-runtime-plugins-demo-hardening.md) | Runtime/Plugins/Demo 全链路修复、高并发红线与 `markdown-kit` 对齐 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-runtime`<br>`agent-plugins`<br>`agent-web-demo` | `M34`, `M35` | **方案 B · Wave 3** | 闭合全部 7 项跨仓 P0、`htmlSanitizer.ts` 854→110 LOC、复用 `lexer.py`、对齐 `markdown-kit` 3 处接缝与修复多 Pod 生产红线 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M37](docs/milestones/M37-cross-repo-e2e-and-r04-reaudit.md) | 真跨仓 E2E 门禁、`R04` 四路红队复审与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | 全 8 仓 + `agent-kit` | `M34`–`M36` | **方案 B · Wave 4** | 落地 `pnpm run test:e2e`（**12/12**）与 `test:e2e:infra`（**14/14**）+ 全新 4 路红队复审 `R04`（**0 P0**）+ 方案 1 清债并拓扑发布 `v1.1.0-rc.1` | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M38](docs/milestones/M38-l0-interceptor-pool-safesql-profile-fixtures.md) | L0 拦截器、路由池、`SafeSqlProfile` 与随包 Golden Fixtures | `1.2.0rc1`<br>`1.2.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.1.0` GA (`R05`/`A11`) | **1.2 · Wave 1** | 统一 `ToolResultKind`+随包夹具+3 P1 修复；`LlmCallInterceptor`+`KeyedRouterPool`+`HandoffPolicy` 贯通+`hypothesis`；`AllowedTableSpec[TMeta]`+`SafeSqlProfile`+`pg` 修复 | ✅ 已验收发布（已切正 `v1.2.0` GA） |
| [M39](docs/milestones/M39-core-profile-result-kind-facades-testing-cli.md) | `agent-core` 横切 Profile、结构化占位、聚合门面与迁移 CLI | `1.2.0rc1` | `agent-core` | `M38` | **1.2 · Wave 2A** | `ToolResult.result_kind`+并发取消/早退/重复调用修复；`LocaleProfile`/`AgentKitProfile` 全链传播；聚合门面+`testing` 双打+`compat_check` CLI+KV Prefix-Safe+`DisambiguationRouterHook`+`O4` 属性测试 | ✅ 已验收发布（已切正 `v1.2.0` GA） |
| [M40](docs/milestones/M40-runtime-timeout-storage-fastapi-and-web-hydrator.md) | Runtime 双层超时/存储/FastAPI 解耦与前端统一 Hydrator | `1.2.0rc1`<br>`1.2.0-rc.1` | `agent-runtime`（3 包）<br>`agent-web-core`（2 包） | `M40b`←`M38`<br>`M40a`←`M38`,`M39` | **1.2 · Wave 2B/2C** | `timeout_grace_seconds`+`session.py:125` 回退+Cluster hash-tag+`InMemoryTurnPorts`+`executor_dialect_name` 安全回退+`ObjectStorageSqlArtifactStore`+`AgentRuntimeHandlers`；前端 `hydratePersistedTurn`+`cloneMutable`+无表态/节流热路径修复 | ✅ 已验收发布（已切正 `v1.2.0` GA） |
| [M41](docs/milestones/M41-plugins-isolation-i18n-dispatch-and-eval-fixtures.md) | 插件零渗漏修复、双语/方言 Profile、异步防重与评测共享夹具 | `1.2.0rc1` | `agent-plugins`<br>`agent-eval` | `M38`–`M40` | **1.2 · Wave 3** | 修复 `agent-eval` `revise` P0 与进程内富遥测、`report` 渗漏；双语 `_i18n`+`SafeSqlProfile`；`SingleAsyncDispatchPerTurnHook`+`AsyncTaskDeliveryCardBridge`；共享夹具+`evidence.py` | ✅ 已验收发布（已切正 `v1.2.0` GA） |
| [M42](docs/milestones/M42-demo-seams-ci-mirror-and-pr-checklist.md) | Demo 修复、总仓治理、PyPI 镜像兜底与 `O6` PR Checklist | `1.2.0-rc.1` | `agent-web-demo`<br>`agent-kit` + 6 仓 CI | `M38`–`M41` | **1.2 · Wave 4A** | Demo 卸载清理与 Hydrator 示范；`SEAMS`/`RELEASING`/`MIGRATION` 更新、6 仓镜像兜底与隔离冒烟、5 仓 PR 模板与全套真 E2E 门禁 | ✅ 已验收发布（已切正 `v1.2.0` GA） |
| [M43](docs/milestones/M43-v1-2-redteam-r06-and-rc1-closure.md) | 终局 4 路红队盲审复验（`R06`）与 `v1.2.0-rc.1` 就绪收口 | `v1.2.0-rc.1` | 全 8 仓 + `agent-kit` | `M38`–`M42` | **1.2 · Wave 4B** | 4 路独立只读红队复审 `R06`（`94/100`，**0 P0 / 0 P1**）、修复复审、落盘报告并拓扑发布 `v1.2.0-rc.1`（后续经 `R07` 深度自审推进至 `v1.2.0-rc.3` 并正式切正） | ✅ 已正式发布 `v1.2.0` GA |
| [M44](docs/milestones/M44-l0-checkpoint-telemetry-blind-judge-and-budget-guard.md) | L0 Checkpoint 遥测字段、演进预算熔断与匿名判别辅助 | `1.3.0rc1`<br>`1.3.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.2.0` GA (`A12`) | **1.3 · Wave 1** | 可选 `runtimeKey`/`checkpointId`/`checkpointSha` 零 diff、`EvolveBudgetGuard`、匿名洗牌辅助与 `safe-sql` 基线确认 | 🧪 本地候选已收口（R08 PASS，未 push） |
| [M45](docs/milestones/M45-core-surface-spec-checkpoint-validator-and-shadow-write.md) | `agent-core` 声明式表面、Checkpoint 契约、静态校验与影子写拦截 | `1.3.0rc1` | `agent-core` | `M44` | **1.3 · Wave 2A** | 交付 `SurfaceSpec`/`HarnessCheckpoint`/`SurfaceValidator`、`ShadowWriteInterceptor`（`order=0`, `fail_closed`）与 `EVIDENCE_BOUNDARY` | 🧪 本地候选已收口（R08 PASS，未 push） |
| [M46](docs/milestones/M46-runtime-checkpoint-evolve-ports-api-and-webcore-observability.md) | 无表 Checkpoint/Evolve 窄端口、可下载归档、FastAPI 路由与前端可观测视图 | `1.3.0rc1`<br>`1.3.0-rc.1` | `agent-runtime`（3 包）<br>`agent-web-core`（2 包） | `M46b`←`M44`<br>`M46a`←`M44`,`M45` | **1.3 · Wave 2B/2C** | 无表窄端口+Pin-on-Ingress+`CheckpointArchiver`+默认关闭管理路由；前端三线曲线客户端与收口 `O2` | 🧪 本地候选已收口（R08 PASS，未 push） |
| [M47](docs/milestones/M47-eval-five-pack-and-three-set-anti-overfit-gate.md) | `agent-eval` 五件套增强与三集防过拟合门禁 | `1.3.0rc1` | `agent-eval`<br>`agent-plugins` | `M44`–`M46a` | **1.3 · Wave 3A** | 双指纹 `runmark`、`None!=0`、`BlindComparator`、`LeakageTripwire`、`obs_trunc>=10_000` 轨迹渲染、`ThreeSetGate` 与零凭据 demo | 🧪 本地候选已收口（R08 PASS，未 push） |
| [M48](docs/milestones/M48-agent-evolve-engine-epoch-git-library-and-diff-image.md) | `tidaltolabs-agent-evolve` 引擎、按代归零 Git、跨代经验库与差分镜像模板 | `1.3.0rc1` | `agent-evolve`（第 9 独立子仓） | `M44`–`M47` | **1.3 · Wave 3B** | 新增第 9 个独立子仓 `repos/agent-evolve`（第 10 个 PyPI 包，PEP 420，与 `M47` 无同仓冲突）：`RestTraceSource`、`EpochGitWorkspace`、`ExperienceLibrary`、`INV×DOM` 引擎、`EvolveWorker` 与 `Dockerfile.evolve` | 🧪 本地候选已收口（R08 PASS，待建远端仓） |
| [M49](docs/milestones/M49-demo-observability-poc-probes-and-tooling-alignment.md) | Demo 可观测样板、真实宿主 PoC 探针（`Q1`–`Q4`）与总仓治理对齐 | `1.3.0-rc.1` | `agent-web-demo`<br>`agent-kit` | `M44`–`M48` | **1.3 · Wave 4A** | 超管切换栏与三线收敛曲线样板、9 子仓 / 13 包协同脚本/接缝文档升级及 `Q1`–`Q4` 脱敏实测回填 | 🧪 样板与工具链已就绪（待确认 `Q1`–`Q4` PoC） |
| [M50](docs/milestones/M50-v1-3-e2e-redteam-r08-and-rc1-closure.md) | 真跨仓 E2E、9 子仓 / 13 包隔离共存、`R08` 红队盲审与 `v1.3.0-rc.1` 收口 | `v1.3.0-rc.1` | 全 9 仓 + `agent-kit` | `M44`–`M49` | **1.3 · Wave 4B** | 零 `mockFetch` Evolve 闭环 E2E、9 子仓 / 13 包隔离共存与导入哨兵、4 路红队 `R08`（0 P0/0 P1）并就绪待发版 | 🧪 本地收口完成（R08 PASS，待用户拍板发版） |
| **M51** | `agent-core` 只读回放桩与 `ToolReplayFixture.clone()` | `1.4.0` | `agent-core` | `v1.3.2` (`A13`) | **1.4 · Wave 1** | 实现 `ReadonlyStubInvocationError`/`build_readonly_stub_registry` 与 `clone()` 独立 FIFO，维持顶层 `__all__ == 80` | ✅ 已正式发布（`7290c93`） |
| **M52** | `agent-runtime` 3 包存储无关 `EvolveStateStore`、对象存储协议上移、归档流化与 FastAPI 领域控制下沉 | `1.4.0` | `agent-runtime`（3 包） | `v1.3.2` (`A13`) | **1.4 · Wave 1** | A 刀 #1/#3/#4 + `EvolveStateStore` + 可选 REST/SQL 第 4 表 + 消除旧 `handlers.py` 安全分叉 | ✅ 已正式发布（`1748ab2`） |
| **M52b** | `agent-eval` `RunMarkStore` 存储无关化 | `1.4.0` | `agent-plugins`（`packages/agent-eval`） | `v1.3.2` (`A13`) | **1.4 · Wave 1** | A 刀 #5：`RunMarkStore` Protocol + 内存/文件适配，兼容旧 `runmark_path` | ✅ 已正式发布（`3c5e4ff`） |
| **M53** | `agent-web-core` 5 个诊断解析纯函数与跨环境传输加固 | `1.4.0` | `agent-web-core` | `v1.3.2` (`A13`) | **1.4 · Wave 1** | `evolve-diagnostics.ts`、`detectOverfitWarnings`/`formatShortSha`、框架无关 `EvolveAdminTransport` 与 3 处全局守卫 | ✅ 已正式发布（`a9187da`） |
| **M54** | `agent-evolve` 存储无关两层窄端口、A 刀 #1/#2 与 7 大内收模块 | `1.4.0` | `agent-evolve` | `M51`, `M52`, `M52b` | **1.4 · Wave 2** | `M54a -> M54b`：两层窄端口、归档/证据树/控制面/LLM 协议解耦、`env_config`/`llm_router`/`probe_runner`/`evaluator`/`surgical_proposer`/`app` 与 `P2-R4-1` 修复 | ✅ 已正式发布（`9956aa2`） |
| **M55** | Demo 副本清零、最小宿主样板与 `v1.4.0` 跨仓 E2E | `1.4.0` | `agent-web-demo`<br>`agent-kit` | `M51`–`M54` | **1.4 · Wave 3** | 删除 Demo 741 行 Checkpoint 副本、修 `fast-check` 偶发用例、落地 `<= 200 LOC` 样板与 `test_v140_e2e.py` | ✅ 已正式发布（`58c9415` + `test_v140_e2e.py`） |
| **M56** | `R12` 多轮独立红队盲审、文档校准与 `v1.4.0` 锁步发版 | `v1.4.0` | 全 9 仓 + `agent-kit` | `M55` | **1.4 · Wave 4** | 独立盲审达 `0 P0 / 0 P1` 后完成全 9 仓 / 13 公开包锁步发布与公网共存冒烟 | ✅ 已正式发布 GA |

---

## 四、跨仓拓扑与可并行批次（`v1.3.0-rc.1`：`M44`–`M50`）

```mermaid
flowchart LR
    subgraph W1["Wave 1 · M44 (L0 三仓并行)"]
        M44P["M44a: agent-protocol<br/>可选溯源三字段零 diff"]
        M44L["M44b: agent-llm<br/>EvolveBudgetGuard + 匿名洗牌"]
        M44S["M44c: safe-sql<br/>纯净兼容基线确认"]
    end

    subgraph W2["Wave 2 · M45 & M46 (L1 核心与前端并行)"]
        M45["M45: agent-core<br/>SurfaceSpec + Checkpoint + Validator + ShadowWrite"]
        M46W["M46b: agent-web-core<br/>三线可观测客户端 + O2 拆分 (与 M45 并行)"]
        M46R["M46a: agent-runtime (3 包)<br/>无表窄端口 + Pin-on-Ingress + Archiver + 可选路由"]
    end

    subgraph W3["Wave 3 · M47 / M48 (L2 独立仓，可并行或顺序推进)"]
        M47["M47: agent-eval + agent-plugins<br/>五件套 + ThreeSetGate + demo"]
        M48["M48: agent-evolve (第 9 独立子仓 / 第 10 PyPI 包)<br/>Epoch Git + 跨代经验库 + INVxDOM + Dockerfile.evolve"]
    end

    subgraph W4["Wave 4 · M49 -> M50 (样板/PoC 与终局盲审)"]
        M49["M49: Demo 样板 + 9 仓/13 包工具链 + Q1-Q4 PoC"]
        M50["M50: 真 Evolve E2E + 9 仓/13 包共存 + R08 盲审 -> v1.3.0-rc.1"]
    end

    M44P & M44L --> M45
    M44P --> M46W
    M44P & M45 --> M46R
    M44S & M45 & M46R --> M47
    M44S & M45 & M46R --> M48
    M47 -. "联调依赖 agent-eval wheel" .-> M48
    M46W & M47 & M48 --> M49 --> M50
```

> 历史批次（`v1.1.0-rc.1` `M29`–`M33`、`v1.2.0` `M38`–`M43`）均已验收发布；发版操作顺序与 PyPI/npm OIDC 校验细则严格遵循 [协同发版手册](docs/RELEASING.md)。

### `v1.3.2` 生产反馈修复增强与 R11 四轮盲审收口状态（2026-12-30）

- **✅ 已正式发布 GA（全 9 仓 / 13 公开包已上线公网 + 总仓 Tag `v1.3.2`）**：
  - 1 项 P0 + 3 项 P1 + 1 项 Demo CI 抖动修复已在 4 个改动仓合入 `main` 并经 [R11 四轮独立只读红队盲审](docs/reviews/R11-v1-3-2-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0, P2 = 1)`**（Round 1–3 共 14 项 P1/P2 全部闭合，仅 1 项存量非阻塞 CPython `linecol()` 备注 `P2-R4-1`），全部 9 仓锁步切至 `1.3.2` 正式版：
    - `agent-protocol`：`477d890` / `v1.3.2`（Actions `52589682240` `success`）
    - `agent-llm`：`f1159b7` / `v1.3.2`（Actions `52589707564` `success`）
    - `safe-sql`：`6d2d146` / `v1.3.2`（Actions `52589730446` `success`）
    - `agent-core`：`61cde54` / `v1.3.2`（Actions `52590346187` `success`，含 `3c6fcc4`）
    - `agent-web-core`：`0831516` / `v1.3.2`（Actions `52590370082` `success`，含 `6ff5780`）
    - `agent-runtime`：`98174bc` / `v1.3.2`（Actions `52591262288` `success`）
    - `agent-web-demo`：`2d3e819` / 无 Tag（CI `52591275649` `success`，首跑通过，含 `8c883ee` 及墙钟轮询加固）
    - `agent-plugins` / `agent-eval`：`9d0bcf9` / `v1.3.2`（Actions `52591863081` `success`）
    - `agent-evolve`：`579e048` / `v1.3.2`（Actions `52592348004` `success`，含 `c4da26f`）
  - 总仓 `scripts/e2e/test_v132_e2e.py`（`2975f10`）4 场景零 Mock 闭环 E2E、`test_v131_e2e.py` 6 场景回归、`contract-check.mjs`（73/73）与全部静态红线（`agent-core` `__all__ == 80`、`engine.py` 797 LOC、`agent-evolve` 无 `uv.lock` 且最小隔离零泄漏）均全绿通过。
  - 公网 PyPI **纯稳定版（不带 `--prerelease`、`--no-cache`）** 全 10 包 `==1.3.2` 共存与 `tidaltolabs-agent-evolve==1.3.2` 最小隔离零泄漏冒烟均通过；npm 3 包 `dist-tags.latest` 均已切换至 `1.3.2`（`rc` 保持 `1.3.0-rc.2`）。
- **保留至 `v1.4.0` 路线规划 / 后续非阻塞优化**：
  - P2 去 PVC 存储端口化：抽象 `ExperienceLibrary` / `FileTraceCursorStore` / `TracePoolStore` 远端对象存储或 DB 端口（不阻塞 `v1.3.2` 发版）。
  - 可选后续小修：`proposal_helpers.py` 多独立坏块 `raw_decode` → `scan_once`（`P2-R4-1`）；`EvolveEngine` 跨维度共享 `ToolReplayFixture` 克隆选项；`agent-web-demo` `tests/sanitizer.property.test.ts` 畸形属性名 `<a <iframe="">` 偶发 `fast-check` 反例。

### `v1.3.1` 生产调优与 R10 盲审收口状态（2026-12-30）

- **✅ 已正式发布 GA（全 9 仓 / 13 公开包已上线公网 + 总仓 Tag `v1.3.1`）**：
  - 6 项生产调优已在 6 个改动仓落地合并至 `main` 并经 [R10 三轮独立只读红队盲审](docs/reviews/R10-v1-3-1-redteam-audit.md) 取得 **`PASS (P0 = 0, P1 = 0, P2 = 0)`**（累计 5 初始 P1 + 7 初始 P2 + `P1-4r` + `P2-8` 共 14 项全部独立实测清零），全部 9 仓锁步切至 `1.3.1` 正式版：
    - `agent-protocol`：`ea8798f` / `v1.3.1`（Actions `52569148885` `success`）
    - `agent-llm`：`1c1b6c2` / `v1.3.1`（Actions `52569165347` `success`，含 `075c3db`）
    - `safe-sql`：`0fe7c77` / `v1.3.1`（Actions `52569141081` `success`）
    - `agent-core`：`9376b52` / `v1.3.1`（Actions `52570194484` `success`，含 `0be95a7` + R10-fix `92d45f5`）
    - `agent-web-core`：`babf32f` / `v1.3.1`（Actions `52570129619` `success`，含 `ef94ad2` + R10-fix `499593e`）
    - `agent-runtime`：`9f9fb89` / `v1.3.1`（Actions `52570814062` `success`，含 `5774da4` + R10-fix `eabc79c`）
    - `agent-plugins` / `agent-eval`：`7c872e5` / `v1.3.1`（Actions `52571600843` `success`，含 `216d375`）
    - `agent-evolve`：`344c3b2` / `v1.3.1`（Actions `52572293651` `success`，含 `50ea825` + R10-fix `0818dcb` + R10-fix2 `292f024`）
    - `agent-web-demo`：`f087e2c` / 无 Tag（CI `52571035532` `success`，rerun 通过）
  - 总仓 `scripts/e2e/test_v131_e2e.py`（`91ea089` + `6d54b8f`）6 场景零 Mock 闭环 E2E、`test_v13_rc2_closed_loop_e2e.py`、`contract-check.mjs`（73/73）、`version-matrix.mjs --strict` 与全部静态红线（PEP 420、`agent-runtime` 0 `getattr`、`agent-evolve` 无 `uv.lock` 且 `min5` 零泄漏、`agent-core` `__all__ == 80`、全部 `src/` `< 800 LOC`）均全绿通过。
  - 公网 PyPI **纯稳定版（不带 `--prerelease`、`--no-cache`）** 全 10 包 `==1.3.1` 共存与 `tidaltolabs-agent-evolve==1.3.1` 最小隔离零泄漏冒烟均通过；npm 3 包 `dist-tags.latest` 均已切换至 `1.3.1`（`rc` 保持 `1.3.0-rc.2`）。
- **保留至 `v1.4.0` 路线规划**：
  - 远端存储端口化：抽象 `ExperienceLibrary` / `TraceCursorStore` / `TracePoolStore` 远程对象存储或 DB 端口（见 [A12 §九](docs/architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md)）。
  - 可选测试稳定性修瑕：`agent-web-demo` `tests/m49_checkpoint_observability.test.ts:306` 在 Linux CI 下存在 `vi.useFakeTimers()` 与异步 `CompressionStream` 偶发抖动（本轮 rerun 通过）。

### `v1.3.0-rc.2` 锁步预发布收口状态（2026-12-29）

- **已完成（全 9 仓 / 13 包已公网发布至 RC 渠道）**：
  - 基于寰汐与数据中台两份只读接入审查完成 `v1.3.0-rc.2` 全量实现：独立管理面与 Worker 内部闭环路由解耦、对象存储归档适配、离线录播回放与 `deny_tools`/`deny_predicate` 收紧、`approved` 7 态审批与路由状态解耦、`overfit_suspected` 与 `eval_summary` 落库、`AsyncTaskRecord` 溯源三字段、`checkpoint_pinning`、`tenant_scope` 全链路隔离与独立 `CheckpointAdminClient`。
  - 经 [R09 双轮红队盲审](docs/reviews/R09-v1-3-rc2-redteam-audit.md)（首轮 `FAIL: P0=0, P1=9, P2=16` → 修复核销 → 二轮 **`PASS: P0=0, P1=0`**）及零 Mock 闭环 E2E（`test_v13_rc2_closed_loop_e2e.py` 7 项回归、`test_v13_evolve_e2e.py`、`contract-check` 73/73）验证通过。
  - 全部 9 仓已锁步升版至 `1.3.0rc2` / `1.3.0-rc.2` 并按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑推送发布（10 PyPI `1.3.0rc2` + 3 npm `rc: 1.3.0-rc.2`，`latest: 1.2.0` 未被覆写）；公网 PyPI 全 10 包隔离共存与最小 `agent-evolve` 零反向泄漏冒烟通过（`tidaltolabs.__file__ is None`）。准确 SHA / Tag / Actions Run ID 见 [COMPATIBILITY.md](docs/COMPATIBILITY.md)。
- **残余非阻塞 P2 与延后项（归入后续 Backlog）**：
  - **R09 残余非阻塞 P2（已收口 7 项，保留 2 项）**：详见 [R09 报告 §5.2](docs/reviews/R09-v1-3-rc2-redteam-audit.md)——本次 `feat/v1.3-ga-polish` 已收口：~~`CheckpointAdminClient` 分页头透出~~、~~`default_is_superadmin` Mapping 对称性~~、~~旧 `handlers.py` `app_version` 下推~~、~~`response_wrapper` 返回 `JSONResponse` 时分页头~~、~~`_verify_pinned_ref` 去重~~、~~`RestReviewFeedbackSyncer` UTC `datetime` 游标~~、~~对象存储 `open_archive_stream` 预限长~~；**仍延后保留**：PG `JSONB` 变体、探针/轨迹边缘语义与可选 host 白名单。
  - **架构延后项**：`ExperienceLibrary` / `TraceCursorStore` 远程对象存储或 DB 端口抽象（见 [A12 §九](docs/architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md)）；~~`ToolRiskPolicy.risk_ceiling` 与 `role_extractor` 等宿主细粒度扩展端口~~（已于 `feat/v1.3-ga-polish` 本地收口）。

### `v1.3.0` GA 锁步正式发布收口状态（2026-12-29）

- **已完成（全 9 仓 / 13 包已公网正式发布 GA + 总仓正式 Tag `v1.3.0`）**：
  - 两大生产宿主（数据中台与寰汐）在 `v1.3.0-rc.2` 上均签字 **`Go`**，随后合入 4 仓共 10 项零破坏细节修瑕（`agent-core` `10bbcd7`、`agent-web-core` `a546956`、`agent-runtime` `33009f1`、`agent-evolve` `ac44a1d`）并通过全新隔离 venv 闭环 E2E 回归（新增 6 项断言全通过）。
  - 全部 9 仓已锁步切正至 **`1.3.0`**（跨仓依赖统一 `>=1.3.0,<2.0` / `^1.3.0`，`agent-evolve` 分类器升为 `Development Status :: 5 - Production/Stable`），按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑推送发布：PyPI 全 10 包 **`1.3.0`**、npm 全 3 包 **`latest: 1.3.0`**（`rc` 历史保留 `1.3.0-rc.2`）、`agent-web-demo` `1.3.0`（仅 `main`）。
  - 公网 PyPI **纯稳定版（不带 `--prerelease`）** 全 10 包隔离共存与最小 `agent-evolve==1.3.0` 零反向泄漏冒烟通过（`tidaltolabs.__file__ is None`）。准确 SHA / Tag / Actions Run ID 见 [COMPATIBILITY.md](docs/COMPATIBILITY.md)。
- **保留延后 Backlog（留待 `v1.3.x` / `v1.4.0`）**：
  - PG `JSONB` 列变体、探针/轨迹边缘语义与可选 host 白名单（见 [R09 报告 §5.2](docs/reviews/R09-v1-3-rc2-redteam-audit.md)）；
  - `ExperienceLibrary` / `TraceCursorStore` 远程对象存储或 DB 端口抽象（见 [A12 §九](docs/architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md)）。

#### `v1.3.0` GA 前修瑕并入记录（原 `feat/v1.3-ga-polish`，已合入各仓 `main` 并随 `v1.3.0` 发布）
  - `agent-core`（`feat/v1.3-ga-polish @ 10bbcd7`）：`ShadowWriteInterceptor` `deny_predicate` 空串/空白串 Fail-Closed 拦截（`denied_by_policy:predicate`）；`infer_mode_risk_ceiling` 识别自定义 `ToolRiskPolicy.risk_ceiling`；`_NarrowedAccessPolicy`/`apply_checkpoint_overlay` 支持可选 `role_extractor`。
  - `agent-web-core`（`feat/v1.3-ga-polish @ a546956`）：新增 `CheckpointPageResult<T>`、`EvolveRunListResult`、`listCheckpointsPage`/`listEvolveRunsPage` 并透传 `unwrapResponse`；`EvolveRunRecord` 补 `overfitSuspected`/`evalSummary`；`CheckpointConvergencePoint` 补 `overfitSuspected`（兼容 `overfit_suspected`）。
  - `agent-runtime`（`feat/v1.3-ga-polish @ 33009f1`）：`_attach_pagination_headers` 兼容 `response_wrapper` 返回 `Response`/`JSONResponse`；`_evolve_inspection_helpers.py` 扩展 `_extract_bundle_surface_map` 覆盖全部声明式段并瘦身 `evolve_admin_handlers.py` 至 `675 LOC`；`admin_display_name_extractor` 服务端提取 `reviewed_by_name`；旧 `handlers.py::list_checkpoints` 下推 `app_version` 与 `_verify_pinned_ref` 复用 `resolver.verify_pinned_checkpoint`；`default_is_superadmin` 对称性；`DefaultCheckpointResolver` 可选 `role_extractor`；`open_archive_stream(..., max_bytes=...)` 前置超限抛错。
  - `agent-evolve`（`feat/v1.3-ga-polish @ ac44a1d`）：`RestReviewFeedbackSyncer.sync` UTC aware `datetime` 游标比较；`RestCheckpointPublisher.register_checkpoint(..., upload_mode="base64"|"multipart")` 与精确请求体字节 HMAC 签名。

### `v1.3.0-rc.1` 锁步预发布收口状态（2026-12-29）

- **已完成（全 9 仓 / 13 包已公网发布至 RC 渠道）**：
  - 全部 9 个子仓已合入 `main`、通过本地全量预检与 [R08 双轮 4 路红队盲审](docs/reviews/R08-v1-3-redteam-audit.md)（**`PASS · P0=0, P1=0`**），按 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑完成 **`v1.3.0-rc.1`** 发布（10 PyPI `1.3.0rc1` + 3 npm `rc: 1.3.0-rc.1`，`latest: 1.2.0` 未被覆写）；
  - 第 9 独立仓 `TidaltoLabs/agent-evolve` 已建仓、统一 `release.yml`、绑定 PyPI OIDC、登记 `.gitmodules` 并正式迁入 `scripts/repos.mjs` 的 `REPOS`，**P1-15** 依赖下界已升至 `>=1.3.0rc1,<2.0`；
  - 公网 PyPI 全 10 包 `==1.3.0rc1` 隔离共存与最小 `agent-evolve` 零反向泄漏冒烟通过（`tidaltolabs.__file__ is None`），`version-matrix.mjs --strict` **9 仓 / 13 包 0 漂移**；最新提交/Tag/Actions 见 [COMPATIBILITY.md](docs/COMPATIBILITY.md)。
- **后续（切正 `v1.3.0` GA 前）**：
  1. 按需安排真模型与真实宿主脱敏快照执行 `Q1`–`Q4` PoC 探针；
  2. 由下游宿主基于 `v1.3.0-rc.1` 联审签字后启动 `v1.3.0` GA 切正（同步复跑 `pnpm run test:e2e:infra`）。

---

## 五、`v1.2+` 待办观察池（`v1.1.0-rc.1` 真实消费后决策）

> 以下条目属于**非阻断架构演进 / 工程增强债务**，在 `v1.1.0-rc.1` 方案 1 清债中**有意暂缓**。待 `v1.1.0-rc.1` 发布并经三方宿主真实消费观察后，按表中触发条件决定是否在 `v1.2.0` 推进（避免无实证痛点的过早抽象或无意义的 Breaking Change）。

| 编号 | 观察项 | 当前状态与保留原因 | 真实消费观察指标 | 推进触发条件 |
| --- | --- | --- | --- | --- |
| **O1** | ~~重量级服务构造器 `*Config` 收敛~~ | ✅ **已于 `v1.1.0-rc.2` 全量闭合**（零旧扁平参数兼容包袱，全 8 仓 24 个 `>= 10` 参公开类构造器 AST 扫描 `24 → 0`） | 已迁移为 `Ports × Config` / `Spec` 新基线 | 已闭合 |
| **O2** | ~~4 个略超 `650 LOC` 单职责文件~~ | ✅ **核心 `conversation-session.ts` 已于 `M46b` 拆分闭合**（`artifacts.py` 已在 `M40a` 拆分）；其余 `HitlPromptCard.vue`（672）、`scheduler.py`（659）维持职责内聚 | 后续迭代中是否出现单文件持续膨胀、合并冲突频发或局部修改回归风险升高 | 按需演进 |
| **O3** | Playwright 浏览器级 Demo UI E2E | 当前已落地无头跨仓 E2E（内存 `12/12` + 真 Redis/PG `14/14`），覆盖完整 HTTP/SSE/HITL/持久化契约；引入真实浏览器会拉长本地门禁耗时 | 真实消费中是否出现纯协议/状态层 E2E 无法拦截的 Vue 组件渲染、流式滚动或下载交互回归 | 拟在独立夜间/发版前 CI 流水线接入，不拖慢本地秒级门禁 |
| **O4** | ~~其余子仓属性模糊测试扩面~~ | ✅ **已于 `v1.2.0-rc.1` 扩面覆盖 7/8 仓**（新增 `agent-protocol` Py/TS、`agent-llm` `hypothesis` 与 `agent-core` `12×12` 全跃迁+随机序列 `hypothesis` 属性测试） | `M38`/`M39` 全量验证通过 | 已闭合 |
| **O5** | ~~`agent-web-demo` `dangerousUrlArb` 断言微收紧~~ | ✅ **已于 `v1.1.0-rc.2` 顺手闭合**（`tests/sanitizer.property.test.ts` 已收紧为 `expect(sanitized).toBe("")`） | 已验证通过 | 已闭合 |
| **O6** | ~~存量适配器兼容开关与契约测试成对约束~~ | ✅ **已于 `v1.2.0-rc.1` 制度化落地**（总仓与 4 个高接缝子仓均已落盘 `.github/PULL_REQUEST_TEMPLATE.md` 并写入总仓 `AGENTS.md` 第 5 节验证清单） | 长期生效 | 已闭合（持续执行） |

---

## 六、`v1.5.0` 规划清单（B 刀 · 全生态积木纯化）

> 触发前提：**先完成 `v1.4.1` 缺陷收口，基于 `big-data-project` 与 `huanxi` 实机接入后的真实 ROI 优先级推进 `v1.5.0`**。原则上不强抽 ROI 倒挂的抽象（如 `agent-protocol`、`safe-sql` 的 `sqlglot`、`agent-llm` 的 `httpx`），仅收敛真实的重复分支与隐式实现硬绑。

| 优先级 | 子仓 | B 刀候选改造项 | 设计约束与预期收益（基于宿主实机盘点） |
| --- | --- | --- | --- |
| **P0（最高优先）** | **`agent-web-core`** | 抽平台无关 **`AgentTransportPort`**（支持 Axios / Fetch / UniApp / 小程序 / Electron IPC 适配器模板）+ 统一 `onUnauthorized` **401 单飞刷新重放**钩子 + 响应头大小写归一化 + 统一 `unwrapResponse` 信封解包（同时服务 `AgentClient` 与 `CheckpointAdminClient`）；外置 `parseError`/`isUnauthorized`；`SeqCheckpointStore` 支持异步 `T \| Promise<T>`；`agent-state` 控制器改用最小结构接口取代具体类 `AgentClient` 并透传 `FrameBatcherOptions` | 保持纯无头框架无关与零破坏；预计压减宿主传输层样板 **300+ 行**（`big-data-project` `ai-evolve.ts` 422 行 → `<100` 行） |
| **P1（高价值）** | **`agent-llm`** | Provider / `ThinkingEncoder(Protocol)` 注册表消除重复 `if/elif` 堆叠；`EvolveBudgetGuard` 抽可插拔 **`BudgetLedgerStore(Protocol)`**（内存 / SQL / REST，使线上 Serving 与离线 Evolve 复用同一套 Token/USD 记账与熔断账本）；`parse_config_dict` 透传自定义 `preset_registry`；`_ping_pair` 供应商探活下沉适配器钩子；`pool.py` 放宽 `isinstance(..., httpx.AsyncClient)` | **保留多模型预配置定位以减轻消费方适配心智**；不推翻 `presets.json` / `capabilities.json` 预设体系，仅消除重复 `if/elif` 堆叠 |
| **P1（中后期运维提效）** | **`agent-runtime` / `agent-core`** | 新增标准 **`JobDispatcherPort`**（`dispatch(spec) -> JobDispatchRef` / `cancel(job_id)` / `get_status(job_id)` + `InProcessAsyncJobDispatcher` / `WebhookJobDispatcher` / `CallableJobDispatcher` 参考实现，直接对接 `create_evolve_admin_router` 的 `trigger_evolve_run` / `cancel_evolve_run`）；将 C7 配对规则（`runner/_pairing_rules.py`）与 `CompositeAuditStore` 从 SA 包上移主包（`ObjectStorageSqlArtifactStore` 因紧耦合 SQL 事务保持在 SA 包内）；`CheckpointResolver` 补公开 `is_superadmin()` / `lease()` 消除私有探测；提炼常规会话/任务无 Web 依赖应用服务 | 严守主包零 `getattr`、零 ORM/Web 依赖与 `1.x` 向后兼容；避免 K8s 宿主重复手写 Rancher/K8s Job 克隆与取消逻辑 |
| **P2（按需演进）** | **`safe-sql`** | 4 处分散方言 `frozenset` 收敛为可注册 **`DialectSpec`**（StarRocks / PostgreSQL / Doris / ClickHouse / Trino 差异化只读 AST 规则与函数白名单）；开放 `extra_forbidden_function_prefixes` 与自定义 AST 校验钩子 | 保持 `sqlglot` 收敛于 `[ast]` 可选 extra，不造自研 AST 抽象 |
| **P2（按需演进）** | **`agent-plugins` / `agent-eval`** | `pdf`/`report` 抽 `PdfRendererPort` + 纯 DTO 解耦 `morphdoc`；`safety` 抽 `LexicalSafetyMatcher` + `SemanticSafetyRecheckerPort`；`excel` 抽 `TabularExportWriter`；`agent-eval` 抽 `SingleTurnEvalTransport` 与 `ReplyJudgeProtocol` | 保留既有默认实现与零 `agent-runtime` 隔离红线 |
