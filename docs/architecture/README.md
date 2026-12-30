---
title: 架构文档索引
type: architecture-index
status: active
updated: 2026-12-30
---

# 架构文档索引

本目录沉淀 `TidaltoLabs/agent-kit` 的全局架构规格与跨包强制约束（`A01`–`A13` 与 `C01`–`C102` 编号体系），供各子仓演进及工程里程碑（`M01`–`M56`）直接引用校验。

---

## 一、架构文档清单

| 编号 | 标题 | 回答的核心问题 | 状态 | 入口 |
| --- | --- | --- | --- | --- |
| **A01** | 真 LT（水平触发）状态机与全生态加固架构规格 | `v1.0.0-beta.2` 的表驱动 LT 控制平面、12 态状态机、19 类 SSE 事件、Schema v2 DDL 及跨仓不可违背约束长什么样 | `calibrated-v2` | [A01-true-lt-state-machine.md](A01-true-lt-state-machine.md) |
| **A02** | `v1.0.0-beta.4` 全生态生产加固、安全阀适配与多轮 HITL 确认架构规格 | `v1.0.0-beta.4` 如何修补 12 P0 + 7 P1 实证缺陷、适配企业安全阀，并落地带强制自定义输入出口的多轮 HITL 确认流 | `active` | [A02-beta4-hardening-and-multi-round-hitl.md](A02-beta4-hardening-and-multi-round-hitl.md) |
| **A03** | `agent-llm` 多模型/多协议适配组装与无损切换架构规格 | 如何通过双正交注册表、四层叠加、五步统一装配与四大协议双向标准化，实现「特化组装 + 原生兜底」与无损切模 | `active` | [A03-llm-model-adaptation-and-assembly.md](A03-llm-model-adaptation-and-assembly.md) |
| **A04** | RC API 预冻结与全生态旧兼容清扫架构规格（`v1.0.0-beta.6`） | 如何在进入 `1.0.0-rc.1` 前彻底清除 0.x 双轨兼容、魔法键、跨包私有穿透与冗余门面，冻结公共契约边界 | `active` | [A04-rc-api-freeze-and-legacy-purge.md](A04-rc-api-freeze-and-legacy-purge.md) |
| **A05** | Excel/Report 工业级全链路、零内存落盘与分布式 HITL 规格（`v1.0.0-beta.7`） | 如何落地零内存流式导出、自适应 SQL 分块、严格 CommonMark 后处理与分布式 HITL 草案态 | `active` | [A05-excel-report-hitl-pipeline-and-streaming.md](A05-excel-report-hitl-pipeline-and-streaming.md) |
| **A06** | 运行时懒解析、自适应分块重写、主从步骤同构与全仓锁步规格（`v1.0.0-beta.8`） | 如何实现懒解析不锁死 Broker、原位分块重写、Depth=0/1 步骤同构与全仓锁步发版 | `active` | [A06-runtime-broker-chunker-isomorphism-and-lockstep.md](A06-runtime-broker-chunker-isomorphism-and-lockstep.md) |
| **A07** | 运行时无表微内核、单仓多包拆分与双宿主反哺内收规格（`v1.0.0-beta.9`） | 如何将 `agent-runtime` 拆为无表微内核 + 持久化同构/FastAPI 契合包、独立 `agent-eval` 并内收双宿主痛点 | `active` | [A07-runtime-tableless-microkernel-and-package-split.md](A07-runtime-tableless-microkernel-and-package-split.md) |
| **A08** | 运行时四维正交微内核（`TurnRunner` / `Coordinator`）、SA 脚手架边界与双宿主全栈闭环规格（`v1.0.0-beta.10`） | 如何解耦执行核与 Broker、根治存量表适应漏洞，并彻底清零双宿主私有穿透与 `markdown-kit` 安全/渲染缺口 | `active` | [A08-runtime-orthogonal-runner-and-host-closure.md](A08-runtime-orthogonal-runner-and-host-closure.md) |
| **A09** | `v1.1.0` 架构纯化、边界重塑、14 项 P0 清零与真实故障淬火规格（`v1.1.0-rc.1`） | 如何在受控 Breaking Cleanup 下清除 4 处垫片与冗余门面，落地单一协议源、模型目录外置、内核状态/国际化纯化、插件分层与真 Redis/PG/VCR/属性测试门禁 | `active` | [A09-v1-1-architecture-purification-and-real-fault-hardening.md](A09-v1-1-architecture-purification-and-real-fault-hardening.md) |
| **A10** | `v1.1.0-rc.1` 契约加固、上帝文件瘦身与跨仓 E2E 规格（方案 B） | 如何在发版前一次性清零 `R03` 全部 7 项跨仓 P0 断链、Top 10 低价值代码/上帝文件、脆弱抽象契约与多 Pod 生产红线，并落地真跨仓 `test:e2e` 门禁 | `active` | [A10-v1-1-contract-hardening-and-slimming.md](A10-v1-1-contract-hardening-and-slimming.md) |
| **A11** | `v1.2.0` 架构纯化、横切 Profile、结构化占位与 DX 规格 | 如何在零破坏下引入 `ToolResultKind`、拦截器/路由池、`LocaleProfile`/`SafeSqlProfile`/`AgentKitProfile`、统一 Hydrator 与随包夹具 | `active` | [A11-v1-2-dx-and-hardening.md](A11-v1-2-dx-and-hardening.md) |
| **A12** | `v1.3.0` 可存储 Checkpoint、无表演进微内核与 Harness² 离线自进化架构规格 | 如何划分 Code Spine 与纯声明式 Checkpoint、构建无表窄端口与差分镜像 Worker、实现 0 历史工作 Git 换代与跨代经验库、三集防过拟合门禁与一键下载闭环 | `draft-v1` | [A12-v1-3-harness-checkpoint-and-evolve-architecture.md](A12-v1-3-harness-checkpoint-and-evolve-architecture.md) |
| **A13** | `v1.4.0` Harness² 框架化能力内收、六大薄契约与存储无关状态窄端口架构规格 | 如何将 7 大高内聚通用闭环与 A 刀 6 项硬耦合解耦（归档流化、FastAPI 领域逻辑下沉、`ObjectStorageBackend` 上移、`RunMarkStore`、传输加固与 Demo 副本清零）内收至框架、外置 6 个薄扩展契约并压至 <= 500 行（样板 <= 200 行） | `active` | [A13-v1-4-harness-framework-consolidation.md](A13-v1-4-harness-framework-consolidation.md) |

> 历史底层分包规格同步保留在 [docs/specs/](../specs/01-agent-protocol.md) 与 [docs/SEAMS.md](../SEAMS.md)（其中 `03-agent-core.md` 含早期归档设计说明，最新权威以 `A01`–`A10`、`SEAMS.md` 与 `MIGRATION.md` 为准）。

---

## 二、阅读顺序与依赖方向

```mermaid
flowchart LR
    R01["docs/reviews/R01<br/>(v1.0.0 外部审计基线)"]
    RM["ROADMAP.md & docs/decisions<br/>(D01~D36 决策与波次)"]
    A01["A01~A09 架构规格<br/>(C01~C76 约束 / DDL / 契约)"]
    SPECS["docs/specs/01~03 & SEAMS.md<br/>(既有协议与接缝基线)"]
    MS["docs/milestones/M01~M33<br/>(工程化施工与四层测试)"]

    R01 --> RM
    RM --> A01
    A01 --> SPECS
    A01 --> MS
    SPECS --> MS
```

1. 先读 [演进路线图](../../ROADMAP.md) 明确 `D01`–`D03` 架构决策与发布波次；
2. 再读 [A01-true-lt-state-machine.md](A01-true-lt-state-machine.md) 掌握 `C01`–`C16` 硬约束、12 态跃迁矩阵与 Schema v2 DDL；
3. 按拓扑顺序对照 [里程碑索引](../milestones/README.md) 推进各子仓施工。

---

## 三、全局约束索引（`C01`–`C102`）

> 规则：`C<NN>` 一旦分配不得改变语义；下游里程碑引用约束号时以此表及 `A01` 为唯一权威。

| 编号 | 约束摘要 | 类型 | 来源 |
| --- | --- | --- | --- |
| `C01` | 8 子仓只聚合不合并，独立发包，遵守 `L0 -> L1 -> L2 -> Demo` 与 PEP 420 命名空间 | 客观 | `AGENTS.md` §1 / §3 |
| `C02` | `agent-protocol` Python/TS 100% 同源，SSE `seq` 单调递增，通过双端黄金夹具 | 客观 | `docs/specs/01-agent-protocol.md` |
| `C03` | SSE v1 扩展至 19 类事件（新增 `phase_changed`），`TurnPhase` 扩展至 12 态（新增 `synthesis`） | 工程 | `D01` + `D02` |
| `C04` | `ALLOWED_TRANSITIONS` 在 `agent-protocol` 定义；4 个终态零出边；非法跃迁必抛 `InvalidTransitionError` | 工程 | `D02` |
| `C05` | `ReconcileLoopKernel` 采用 `TurnSpec × TurnState × PhaseHandler` 三分离表驱动；全部步前改写收归 `reconcile` 且含 `failure_policy` | 工程 | 项目定位 |
| `C06` | `agent-llm` 零依赖 `agent-protocol`；流式吐首片后绝不重拼；`fail_closed` 禁设 `fallback` 且必拦畸形工具 JSON | 工程 | `docs/SEAMS.md` 接缝 2 |
| `C07` | 流式非 2xx 错必先 `await resp.aread()` 再读错体；`LlmRouter.reload()` 不得强关在途客户端 | 客观 | `httpx` 流式传输特性 |
| `C08` | 主代理与 `SubagentRunner`（`max_depth=1`）共享内核，必透传 `is_cancelled`、隔离 `subagent_id` 与传播 `error` | 工程 | 项目定位 |
| `C09` | 工具发现/扩容必校验真实 `ModeSpec` 权限与风控；`agent-core` 默认正则与内核禁含业务词表 | 工程 | 安全边界 |
| `C10` | `safe-sql` 必小写归一 `blocked_columns`、按序校 CTE、全树拦非 `COUNT(*)` 星号/`NATURAL JOIN`/`FOR UPDATE` 与多方言引号 | 工程 | `D03` + 安全边界 |
| `C11` | `agent-runtime` 与 `scheduler` 所有读写/取消操作必在存储查询层按 `user_id`/`owner_id` 强隔离 | 工程 | 多租户安全 |
| `C12` | 消息追加与交付幂等由数据库唯一约束+行锁/重试保证；异步任务中断回收按 `worker_id` 隔离 | 客观 | PostgreSQL `READ COMMITTED` 与多 Pod 部署 |
| `C13` | 内存态 Broker/Quota/Cache 必落实有界或 TTL 淘汰；磁盘大产物读写走异步流式，禁阻塞事件循环 | 工程 | 运行时可靠性 |
| `C14` | 前端页面刷新冷启动续流必从 `afterSeq=0` 回放或先水合快照；`TurnController` 需支持批量归约单次通知 | 工程 | 前端无头体验 |
| `C15` | `safety` 语义复核按命中词偏移滑窗截取上下文；`DecisionTraceCollector` 与 `EvalTraceView` 事件字段同源对齐 | 工程 | 安全与评测闭环 |
| `C16` | 图表/PDF 能力复用 `markdown-kit`；跨包调用严禁访问上游私有属性（`._modes`/`._tools`/`._capabilities`） | 工程 | `docs/SEAMS.md` 接缝 7 |
| `C17` | **HITL 防卡死自定义输入契约**：`HitlRequestPayload` 标配 `allow_custom_input`/`custom_input_*`，`HitlFormField` 支持 `allow_custom`，`HitlResolution` 支持三态 `action` + `custom_input` | 工程 | `D04` + `A02` |
| `C18` | **多轮 HITL 期望态收敛**：以 `HitlDraftStore` + `MultiRoundHitlConfirmHook` 实现零新静态工具、签批直通 0 LLM 推理、服务端草案防篡改 | 工程 | `D05` + `A02` |
| `C19` | **深度报告阶段独立容错与签批大纲直通**：拆分 `plan`/`draft` 容错开关，支持 `locked_outline` 跳过 Stage A 与 `post_process_markdown` | 工程 | `D06` + `A02` |
| `C20` | **审计与任务协议兼容及终态单调**：`GuardSource` `BeforeValidator` 归一、`TaskStatus` 含 `"expired"`、`merge_task_record` 终态防覆写与 `TurnFrameAccumulator` 防倒退 | 工程 | `A02` |
| `C21` | **模型能力合并、Qwen 官方语义锁定与 System 1 质检**：`resolve_capability` 合并 `ModelSpec`、保持 `qwen -> reasoning_content`、`SystemOne` `uncertain` 防绕过与 `run_judgment` 单层退避 | 客观 / 工程 | `A02` |
| `C22` | **`safe-sql` 多方言精确隔离**：整行引用与美元引号仅限对应方言、放行 `EXISTS (SELECT *)`、允许 `default_catalog=None` 并收紧报错脱敏正则 | 客观 | `A02` |
| `C23` | **LT 预算 KV 缓存保护与终态闭环**：`ContextBudgetReconciler` 可控开关与 `on_micro_compacted` 联动、`TurnSummary` 透传终态、`ExitGate` 补 `iter_with_sink`、`SubagentRunner` 继承父取消 | 工程 | `A02` |
| `C24` | **运行时 Broker 原子锁回滚、CAS 终态与非阻塞收口**：`RedisRawStreamBroker` 启动回滚锁/先清锁再发终态/`RunNotFoundError`、`service.py` 异步摘要与准确计数、`TaskLedgerStore` 终态 CAS | 客观 / 工程 | `A02` |
| `C25` | **无头前端真实断流续流、双端归约对齐与企业扩展**：`AgentClient` 捕获读流网络错+透传 `credentials`+`unwrapResponse`/`endpoints`、`reduceTurnFrame` 终态收敛与归一化、修复控制器竞态 | 客观 / 工程 | `A02` |
| `C26` | **安全闸抗绕过、插件并发与评测追踪闭环**：`safety` `NFKD+casefold`/重叠滑窗/超时/`modes`、`gateway` 幂等与信号量清理、`excel` 异步化、`eval` `main_only`/`reply_sha256` | 工程 | `A02` |
| `C27` | **双正交注册表与四层叠加**：仅 `ProviderPresetRegistry` 与 `ModelCapabilityRegistry`（`协议基线 -> 通用模型 -> 网关×模型特化 -> ModelSpec 覆写`），禁建第三套模型表 | 工程 | `D07` + `A03` |
| `C28` | **声明式 Compat 主干与纯协议兜底**：95% 靠声明式画像 + 5% 纯函数微钩子；未命中特化的未知/私有模型自动走纯标准协议组装，禁注私有字段 | 工程 | `D07` + `A03` |
| `C29` | **分级参数治理**：支持 `warn`/`drop`/`raise`（默认 `warn` 记录诊断），强契约参数（`tools`/`response_format`/`tool_choice`）优先等价翻译，严禁静默丢弃 | 客观 / 工程 | `D08` + `A03` |
| `C30` | **四大主流协议双向标准化**：`openai-completions`/`openai-responses`/`anthropic-messages`/`google-genai` 统一五步装配、`normalized_finish_reason`、签名提取与 `StreamError`/JSON 容错 | 客观 / 工程 | `D09` + `A03` |
| `C31` | **跨模型切换心智与签名重放安全**：同模型无损回放 `thinking.signature`/`thoughtSignature` 与同轮 `reasoning_content`；跨轮/异构切换自动剥离并记诊断 | 客观 / 工程 | `D09` + `A03` |
| `C32` | **国内外主流模型与网关矩阵（守 `C21`）**：内置 CN/Intl 主流型号与网关（区分 Qwen vLLM vs DashScope），通用 `qwen` 坚守 `qwen_chat_template` + `reasoning_content` 与 32K 兜底 | 客观 / 工程 | `C21` + `A03` |
| `C33` | **干跑组装与排障自证**：提供 `assemble_chat_request()` 与 `LlmRouter.explain_model()` 零网络开销输出最终载荷、命中链与诊断 | 工程 | `A03` |
| `C34` | **零魔法键与强类型运行态上下文**：运行态收归 `AgentContext`/`TurnSpec`/`TurnState` 强类型字段，删 `sync_packs_and_extra_metadata` | 工程 | `D10` + `A04` |
| `C35` | **零跨包私有属性穿透**：`agent-llm` 暴露 `resolve_context_window`/`list_slots`（窗口改 `Optional`）、`ToolRegistry` 暴露幂等 `key=`、`ContextGovernance`/`ReconcileLoopKernel` 公开只读属性 | 工程 | `D10` + `A04` |
| `C36` | **`StateReconciler` 强契约与二趟有界收敛**：协议显式声明 `name`/`order`/`failure_policy`，`ReconcileResult.requeue` 在最多 2 趟内完成再收敛 | 工程 | `D11` + `A04` |
| `C37` | **瞬态控制提示投影尾注**：`TurnState.ephemeral_tail_messages` 每步重置，预算等瞬态提示只在发包投影尾部拼接、零历史残留 | 工程 | `D11` + `A04` |
| `C38` | **分布式异步载荷暂存端口**：抽象 `DispatchPayloadStore`（`stash`/`pop`），支持内存 TTL 默认实现与 Redis 跨 Pod 原子实现 | 工程 | `D12` + `A04` |
| `C39` | **L0 协议单一 `camelCase` 与无 0.x 别名**：删除 `spaceCode`/候选升格/`GuardSource` 8 旧别名/`pending`/TS `snake_case`，统一 `SnapshotStepRecord`/`HitlResolution`、`camelCase` 遥测与 `safe-sql` 默认 `catalog=None` | 客观 / 工程 | `D13` + `A04` |
| `C40` | **RC 冻结级 API 表面与唯一运行时栈**：清除全部 `__all__` 私有符号与 `AgentLoopEngine`/`RedisRawStreamBroker`/`*Compat`/`AuditHook`/`dict` 双轨；压平 Schema 为 `v1` 基线并补齐短路审计脱敏 | 工程 | `D14` + `A04` |
| `C41` | **零内存文件产物与原子双清理**：`ArtifactResult(content/file_path)` 严格互斥，经 `save_file` 与 `asyncio.shield` 原子落盘及孤儿/临时文件双清理 | 工程 | `A05` |
| `C42` | **任务发射去重与终态覆写接缝**：`AgentContext.emitted_task_uids` 防重发；`TurnFinalizeOutcome.terminal_phase_override` 经白名单合法切 `parked_hitl` | 工程 | `A05` |
| `C43` | **`safe-sql[ast]` 只读投影原语**：延迟导入 `sqlglot`、`blocked_columns` 强剔除、保留引号属性与二次解析回环验证 | 安全 | `A05` |
| `C44` | **分布式多轮 HITL 原子控制平面**：`RedisHitlDraftStore` 默认 `fail_open=False` 与 5-`ARGV` Lua 校验；`on_revise` 0-LLM 递增 `round_num` 与换新 `draft_id` | 安全 / 工程 | `A05` |
| `C45` | **Excel 流式分片与零依赖分块引擎**：写前懒切换原生多 Sheet 分片、`excel/chunker.py` 零外部依赖 `PlainSelect` 判定与防重行红线 | 工程 | `A05` |
| `C46` | **Report/PDF 严格 CommonMark 清洗**：`0..3` 空格围栏状态机、环回资产剥离与 `locked_theme > request.theme > default_theme` 优先级 | 工程 | `A05` |
| `C47` | **前端 HITL 表单工具与并发审计归组**：`hitl-form.ts` 严格 `camelCase` 防死锁；`audit-steps.ts` 修复并发子代理折叠归组 | 工程 | `A05` |
| `C48` | **多轮异步交付评测闭环**：`eval/artifacts.py` 零额外依赖校验 `.xlsx`/Markdown/PDF/HTML 产物 | 工程 | `A05` |
| `C49` | **运行时懒解析与不锁死降级**：`RedisStreamBroker` 运行期按需解析不永久锁死 fallback、`RunMeta.metadata`、动态 `ttl_provider`、`RunAccessError(403)` | 可靠性 / 安全 | `A06` |
| `C50` | **Depth=0/1 步骤主从同构**：`SubagentStepPayload`/`SnapshotSubagentStepRecord`/`SubagentStepView` 四字段同构增量保留 | 协议 / 同构 | `A06` |
| `C51` | **零派生表原位 SQL 分块与截断保真**：原表 `GROUP BY` 分布贪心合并、`KeyPrefixBucketChunkStrategy` 与 `+1` 行真实截断探测 | 工程 / 正确性 | `A06` |
| `C52` | **Excel 多表分片摘要与防穿透**：`StreamingDualSheetWorkbookWriter` 自动分片明细、`ExcelExportExecutor` 全扩展与单列打包 JSON 防穿透 | 工程 | `A06` |
| `C53` | **公共 API 去反射与零耦合打包器**：`PdfRenderClient` 去 `inspect.signature`、`safe-sql` 公开 `find_quoted_placeholders`、`markdown-mermaid` `/loader` 隔离 | 架构 / 工程 | `A06` |
| `C54` | **全 8 仓严格锁步统一版本号纪律**：自 `v1.0.0-beta.8` 起全 8 仓 / 12 包严格锁步升版与拓扑发布 | 发布治理 | `D22` + `A06` |
| `C55` | **无表微内核与细粒度微端口**：`agent-runtime` 零 ORM/Web 强依赖；`HitlDraftStore` 下沉；提供 `verify_*_contract` 契约自检 | 架构 / 解耦 | `D24` + `A07` |
| `C56` | **单仓多发行包边界**：`agent-runtime` 3 包与 `agent-plugins` 2 包（独立 `agent-eval`）PEP 420 共存无遮蔽 | 架构 / 发布 | `D23` + `D25` + `A07` |
| `C57` | **存量自有表三模式同构适配**：`SessionProvider` 反转事务所有权、模式 A/B/C 与可裁剪 `build_agent_tables(include=...)` | 持久化 / 同构 | `A07` |
| `C58` | **L0 契约保真与 `agent-llm`/`safe-sql` 加固**：思考签名重放、`ToolCallAccumulator` 修复、`DynamicConfigLlmRouter`、表作用域列校验与数组参数 | 正确性 / 安全 | `A07` |
| `C59` | **L1–L2 控制平面与插件反哺**：`ToolRegistry` 公开查询、结构化 HITL 占位、`prefix_cache_safe`、`safety` 滑窗公开、`gateway` 泛型热配置 | 工程 / 安全性 | `A07` |
| `C60` | **前端强健性与 `markdown-kit` 跨生态闭环**：SSE 心跳看门狗、`applyClientError`、委托 `morphdoc-py` 与 Demo 真富媒体渲染 | 前后端协同 | `D27` + `A07` |
| `C61` | **执行微内核与流传输层正交解耦**：直驱 `TurnRunner` + `EventToFrameMapper`；`TurnLifecycleCoordinator` 退为 `TurnRunner + Broker` 组合壳 | 架构 / 解耦 | `D28` + `A08` |
| `C62` | **宿主可插拔装载与协议不变量窄端口**：`TurnContextLoader`、`ToolResultPairingPort`（C7 配对）、`EmptyReplyFallbackPort` | 架构 / 协议 | `D28` + `A08` |
| `C63` | **`agent-runtime-sqlalchemy` 存量表安全性**：`EmbeddedJsonAuditStore` `base_where`+主键回写、UTC 时区自适应、`ParentJoinSpec`、`CompositeAuditStore` | 持久化 / 安全 | `A08` |
| `C64` | **清零私有穿透与单源委托**：`im`/`safety`/`gateway` 公开控制面、`stream(disable_retry=...)`、`aclose_current_loop()`、顶层 `LIMIT` 剥离 | 工程 / 反哺 | `A08` |
| `C65` | **`markdown-kit` 跨主题零污染与安全链接**：`#write` 作用域、XSS 协议白名单、`computeNoWrapColumns`、`stripMarkdown`、`TableChartPolicy` | 安全 / 前端协同 | `A08` |
| `C66` | **协议单一 Schema 事实源与零隐性漂移**：`protocol-v1.schema.json` 唯一源、删 `isEmptyDefault`、`allow_nan=False`、真日历校验、`TurnFrameAccumulator` 跃迁守卫、`CanonicalMessage` `extra="ignore"`、L0 BI 属性归 `metadata` | 客观 / 工程 | `R01` + `D30` + `A09` |
| `C67` | **模型数据目录外置、四协议保真与 `SystemOne` 插件化**：`data/{presets,capabilities}.json` 外置、精确+去日期后缀窗口匹配、修 `or True`/Responses `generationConfig`/Anthropic 多思考签名/Google `blockReason`/借用锁空窗、`SystemOne` 显式注册 | 客观 / 工程 | `R01` + `D31` + `A09` |
| `C68` | **`safe-sql` 纯 SQL 原语与全 AST 标量/方言封堵**：拦 PG 别名碰撞/DuckDB `COLUMNS()`/标量危险函数、`render_literal` 防反斜杠注入与方言布尔、`limit_strip` 认 `OFFSET ROWS`/`FETCH FIRST`/ANSI 引号、纯 `AllowedTableSpec` 去 BI 意图正则 | 客观 / 工程 | `R01` + `D32` + `A09` |
| `C69` | **`agent-core` 正交子状态与 `ExecutionProfile` 主从同构**：92 字段三袋收敛为正交子状态、`ExecutionProfile` 消 7-flag 与 6 特判、子代理父账本回加与超时闭合、`preserve_tool_prefix` 真前缀复用、收窄顶层导出与拆大文件 | 工程 | `R01` + `D33` + `A09` |
| `C70` | **内核语言/领域中性与核心正确性红线**：`PromptCatalog` 国际化、迁出 `egress_guards` 与 BI 兜底模板；修 `plain_text()` 误用、贯通 `scope_key` 熔断、修 `-0` 切片/配对幂等/Tier 2 故障锁/并发批早退、本地工具 timeout 与审计隔离 | 客观 / 工程 | `R01` + `D33` + `A09` |
| `C71` | **高风险审批零裸奔与 Hook 强策略契约**：`ToolRegistry.dispatch` 对未批 `require_approval` 强制 Fail-Closed；`RiskApprovalBeforeToolHook` 默认 `fail_closed`+参数哈希+`confirm` 校验；7 Hook 显式 `failure_policy` 与默认序修正 | 安全 / 工程 | `R01` + `D33` + `A09` |
| `C72` | **`agent-runtime` 两层收口、清零四大垫片与防泄漏/防双删**：砍除 `AgentSessionService` 与 4 垫片、显式窄端口零 `getattr`；SSE 全链路 `aclosing`+有界队列；`save_file(move=True)` 不双删与对象键全校验；Redis `xread` 退避/PubSub 取消/`EVALSHA`/`_url_client` 释放 | 客观 / 工程 | `R01` + `D29` + `D34` + `A09` |
| `C73` | **真实 PostgreSQL 事务安全与 FastAPI 零越权边界**：`BoundSessionProvider` SAVEPOINT、方言自探测、`upgrade_schema` 透传 `include`、扁平产物 `artifact_uid`、`EmbeddedJsonAuditStore` `FOR UPDATE`+去 500 饿死、Mode C 行锁；FastAPI `/capabilities` 鉴权、无表属主隔离、先鉴权后建表与全路由错误映射 | 客观 / 安全 | `R01` + `D34` + `A09` |
| `C74` | **`agent-web-core` 零死循环韧性与控制器联动**：`streamRun` 区分业务/网络异常+jitter+上限；401 `refreshEpoch`；`seqStore` 节流/淘汰；HTTP 204；公开 `request`/`requestBlob`；子代理联合键、`hydrateTurnState` 留 `lastSeq`、`circuit_breaker` 失败态、幽灵任务回收、`maxRevisions=0`；Session 自动联动 Turn/TaskBoard | 客观 / 工程 | `R01` + `D35` + `A09` |
| `C75` | **`agent-plugins` 分层去抽屉化、策略对齐与 Demo 标杆化**：通用控制面 vs 垂直交付分层、`entry_points`、删空 extras 与 228 倾倒、Config 对象替 34/29 参、`SqlDialectAdapter`；修 Safety/Gateway 反转、Excel `ORDER BY`/全表扫/公式注入、HITL `max_revisions` 与脱敏、Report 单趟、`agent-eval` P95；Demo 真 Blob PDF/安全净化/多轮历史 | 安全 / 工程 | `R01` + `D29` + `D32` + `A09` |
| `C76` | **真实基础设施、VCR 录播与对抗属性测试硬门禁**：`check:infra`（真 Redis/Lua + 真 PG + 真 SQL）、4 协议 VCR 录播、`hypothesis`/`fast-check` 对抗属性测试、拆解 500 行巨无霸测试与 `conftest.py`、禁 monkey-patch 死代码；验收产出 `R02` 对照 `R01` | 客观 / 工程 | `R01` + `D36` + `A09` |
| `C77` | **零信任入站元数据与防提示词劫持**：`StartTurnBody.metadata` 与 `converters.py` 剥离/拒绝服务端保留键，服务端 `PreparedTurn` 始终优先 | 安全 | `R03` + `D37` + `A10` |
| `C78` | **HITL 动作/脱敏/草案单一真源**：`revise`/`cancel` 禁默认 `approved: true`；脱敏键保护审批元数据；修订禁先 `consume()` 再跑 LLM 丢草案 | 工程 / 安全 | `R03` + `D37` + `A10` |
| `C79` | **多模态思考签名与 `reasoningTokens` 全链路保真**：贯穿 `agent-protocol` → `agent-llm` → `agent-core` → `agent-runtime` 落库回载 | 协议 / 正确性 | `R03` + `D37` + `A10` |
| `C80` | **终态语义、归约策略与 Schema 严格性唯一源**：`circuit_breaker` 统一 `failed`/`error`；`citations`/`step_start` 双端同构；19 联判别联合；`HitlFormField.metadata` 受控放行；`contract-check` 校 `additionalProperties: false` | 协议 | `R03` + `D39` + `A10` |
| `C81` | **统一路由、分页游标与 `markdown-kit` 接缝对齐**：Demo 4 路由对齐真 FastAPI；长会话游标分页；对齐 Mermaid `option.code`/ECharts 修复返回与主题字段 | 跨仓契约 | `R03` + `D37` + `A10` |
| `C82` | **低价值代码清零、上帝文件拆分与单一词法源**：L0 核心 `< 600–650 LOC`、`htmlSanitizer.ts` ~70 LOC、`seq-store.ts` ~150 LOC、统一 `safe-sql/lexer.py`、清零死函数与 `4×4` 嵌套重试 | 工程 | `R03` + `D38` + `A10` |
| `C83` | **契约不可变性与安全优先执行序**：关键 Spec `kw_only=True`+只读容器、并发工具隔离、TS `readonly`、Reconciler 默认序、Multi-Pod Fencing/缺口检测/防脑裂 | 可靠性 / 安全 | `R03` + `D39` + `A10` |
| `C84` | **真跨仓 E2E 硬门禁与红队复审达标**：`pnpm run test:e2e` 至少 2 套不经 `mockFetch` 的真跨仓端到端流水线；`R04` 严苛口径 `≥ 88/100` | 质量门禁 | `R03` + `D40` + `A10` |
| `C85` | **`1.x` 零破坏兼容与协议可选字段零 diff**：`runtimeKey`/`checkpointId`/`checkpointSha` 均默认 `None`，`exclude_none=True` 下黄金夹具零 diff | 客观 | `D47` + `A12` |
| `C86` | **Code Spine 与 Data Bundle 硬隔离 + 权限单调收紧**：`HarnessCheckpoint` 仅承载纯声明式资产，禁含可执行代码；`SurfaceValidator` 必拒放宽 `AccessPolicy`/`ToolRiskLevel` | 工程 | `D47` + `D50` + `A12` |
| `C87` | **有限可读代码面与防泄密绊线**：`SurfaceSpec` 强制声明 `read_allowlist` 与 `editable_surface`；`LeakageTripwire` 拦截 `leak_globs` 与评判/敏感标记词 | 客观 | `D50` + `A12` |
| `C88` | **无表微内核存储解耦与 Pin-on-Ingress**：`agent-runtime` 仅暴露 `CheckpointStore`/`CheckpointResolver`/`EvolveRunStore` 窄端口（默认静态+回落）；在途 Turn 与 HITL 恢复锁定版本，超管覆盖必验权 | 工程 | `D47` + `D51` + `A12` |
| `C89` | **`agent-eval` 失败隔离、双指纹防脏缓存与三集防过拟合门禁**：`None != 0`、`runmark` 双指纹、`obs_trunc >= 10_000`、`ThreeSetGate` 强制三集校验（回归 0 退化 + Holdout） | 工程 | `D52` + `A12` |
| `C90` | **探针写副作用硬熔断（Fail-Closed）**：Probe 模式强制挂载 `ShadowWriteInterceptor`（`order=0`, `fail_closed`），仅放行 `READ_ONLY` 工具 | 客观 | `D49` + `A12` |
| `C91` | **双 Git 隔离与按代归零 / 跨代持久分离**：主仓与进化工作 Git 物理分离；换代归档旧代并建 0 历史 Initial Commit；经验库/黄金集/长期账本跨代持久化 | 工程 | `D48` + `A12` |
| `C92` | **自包含可下载 Checkpoint 归档与防路径穿越**：`CheckpointArchiver` 产出固定 6 项 `.tar.gz`，防 TarSlip，过 `LeakageTripwire` 与 SHA-256 并支持 `git apply` | 工程 | `D52` + `A12` |
| `C93` | **独立子仓库边界与零反向污染**：`tidaltolabs-agent-evolve` 归属第 9 个独立子仓库 `TidaltoLabs/agent-evolve`（`repos/agent-evolve`，第 10 个 PyPI 包，PEP 420；全生态 9 子仓 / 13 公开包），最小生产包顶层导入零加载 `agent_evolve`/`agent_eval` | 客观 | `D51` + `C01` + `A12` |
| `C94` | **差分镜像同源部署、预算熔断与全链路可观测**：`FROM <base-app-image>` 增量构建、独立 Worker + 受鉴权 REST、`EvolveBudgetGuard` 硬上限与 `EvolveRunStore` 追踪 | 工程 | `D49` + `D52` + `A12` |
| `C95` | **`1.x` 零破坏、零新依赖与包隔离红线**：保留 `v1.3.x` 低层原语、零新三方依赖、`agent-core` `__all__ == 80`、`agent-evolve` 零反向依赖、`agent-runtime` 零 `getattr` 与 `engine.py < 800 LOC` | 客观 | `C01` + `C85` + `C93` + `A13` |
| `C96` | **只读回放桩 Fail-Closed 双重熔断**：`build_readonly_stub_registry` 固定 `ToolRiskLevel.READ` 且触达即抛 `ReadonlyStubInvocationError`，配合 `order=0/1` 拦截确保 `real_handler_calls == 0` | 客观 | `C90` + `A13` |
| `C97` | **探针夹具隔离防串扰**：`ToolReplayFixture.clone()` 提供独立 FIFO 消费集合，`OfflineReplayProbeRunner` 每轮克隆并自动挂只读桩杜绝 `INV`/`DOM` 串扰与 `hits == 0` | 工程 | `R11` + `A13` |
| `C98` | **凭据隔离哨兵与双槽位预算隔离**：`assert_no_forbidden_env` 仅报键名禁回显值；`EvolveLlmRouter` 分离强模型与零成本探针槽位并加锁原子计账 | 客观 | `C94` + `A13` |
| `C99` | **中性离线评估与确定性硬规则短路**：禁注入诱导元术语、内置 3 条空/截断硬规则并短路跳过 Judge、异常默认 `None != 0` 且动态文本经裁决词清洗 | 工程 | `C89` + `A13` |
| `C100` | **存储无关的跨轮状态窄端口、隔离、CAS 与防泄密**：框架严禁指定任何存储形态（PVC/本地盘/SQL/对象存储/REST 均属消费方对接形态）；经两层窄端口（领域端口 + `EvolveStateStore`）与 `_maybe_await` 解耦本地文件读写，按 `(runtime_key, tenant_scope, namespace)` 强隔离，可选 REST 端点默认关闭、强 HMAC、4/16 MiB 上限、`If-Match` 412 与写前 `LeakageTripwire` 422 | 客观 | `C87` + `C88` + `C94` + `A13` |
| `C101` | **零宿主业务硬编码与极简接入体量**：仅通过 6 个薄扩展契约注入业务差异，`examples/minimal_host_evolve_adapter.py` 纯业务声明 `<= 200 LOC` | 工程 | `AGENTS.md` + `A13` |
| `C102` | **前端诊断解析纯函数零 UI 耦合**：`@tidaltolabs/agent-state` 5 个解析器兼容双命名风格、零 DDL `reasoning_tokens` 回落、`null` 保真与 `bestCandidate -> best_candidate -> candidate` 优先级链 | 工程 | `C89` + `A13` |
