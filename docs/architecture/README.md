---
title: 架构文档索引
type: architecture-index
status: active
updated: 2026-12-17
---

# 架构文档索引

本目录沉淀 `TidaltoLabs/agent-kit` 的全局架构规格与跨包强制约束（`A<N>` 与 `C<NN>` 编号体系），供各子仓重构及工程里程碑（`M01`–`M10`）直接引用校验。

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

> 历史底层分包规格同步保留在 [docs/specs/](../specs/01-agent-protocol.md) 与 [docs/SEAMS.md](../SEAMS.md)，已完成与 `v1.0.0-beta.2` 编码实际的对齐校准。

---

## 二、阅读顺序与依赖方向

```mermaid
flowchart LR
    RM["ROADMAP.md<br/>(D01~D03 决策与波次)"]
    A01["A01 真 LT 状态机架构规格<br/>(C01~C16 约束 / DDL / 契约)"]
    SPECS["docs/specs/01~03 & SEAMS.md<br/>(既有协议与接缝基线)"]
    MS["docs/milestones/M01~M05<br/>(工程化施工与四层测试)"]

    RM --> A01
    A01 --> SPECS
    A01 --> MS
    SPECS --> MS
```

1. 先读 [演进路线图](../../ROADMAP.md) 明确 `D01`–`D03` 架构决策与发布波次；
2. 再读 [A01-true-lt-state-machine.md](A01-true-lt-state-machine.md) 掌握 `C01`–`C16` 硬约束、12 态跃迁矩阵与 Schema v2 DDL；
3. 按拓扑顺序对照 [里程碑索引](../milestones/README.md) 推进各子仓施工。

---

## 三、全局约束索引（`C01`–`C40`）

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
