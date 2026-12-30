---
title: A13 · v1.4.0 Harness² 框架化能力内收、六大薄契约与存储无关状态窄端口架构规格
type: architecture
status: active
arch_id: A13
updated: 2026-12-30
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[SEAMS]]"
  - "[[MIGRATION]]"
  - "[[ROADMAP]]"
  - "[[R11-v1-3-2-redteam-audit]]"
---

# A13 · `v1.4.0` Harness² 框架化能力内收、六大薄契约与存储无关状态窄端口架构规格

> [!NOTE]
> **重构目标设定点**：基于真实生产宿主（`big-data-project`）在 `v1.3.0 -> v1.3.2` 全链路落地中的代码盘点（当前宿主接入代码 **4,370 行**，其中 Worker 侧 **3,376 行**、前端协议解析 **950+ 行**，75%–80% 为跨宿主同质样板），`v1.4.0` 将 7 大高内聚通用闭环全量内收进 `agent-kit` 既有子仓，仅外置 6 个薄扩展契约；同时采用**方案 1**一并并入全仓审计检出的 **A 刀 6 项高价值硬耦合解耦**（归档纯内存/流化、`agent-evolve` 其余 4 处硬耦合抽端口、FastAPI 领域逻辑下沉 `agent-runtime` 主包、`ObjectStorageBackend` 上移主包、`agent-eval` `RunMarkStore` 存储无关化、`agent-web-core` 传输加固与 Demo 副本清零），并顺带收口 `P2-R4-1` 与 Demo `fast-check` 偶发用例。目标是将新宿主接入完整 Harness² 的纯业务声明代码压缩至 **<= 500 行**（仓内最小参考样板 **<= 200 行**），并保持对 `v1.3.x` 低层原语 100% 向后兼容。

> [!IMPORTANT]
> **存储解耦诊断（为什么必须重构现有 4 处本地文件硬耦合）**：以积木化标准审视 `repos/agent-evolve` 当前源码，唯有 [trace_source.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/trace_source.py) 第 320–326 行已做到标杆（定义纯 `TraceCursorStore` `Protocol`，将 `FileTraceCursorStore` 作为可选本地实现）；其余 4 处仍存在隐式本地盘硬耦合：
> 1. [trace_pool.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/trace_pool.py) 第 51–56 行：`TracePoolStore` 直接绑定 `pool_path: Path`（JSONL），且 `collect_with_backfill`（第 268–270 行）形参硬绑 `pool_store: TracePoolStore` 而非 Protocol；
> 2. [library.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/library.py) 第 132 行 + [engine.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/engine.py) 第 281 行：`ExperienceLibrary` 硬绑 `self.root_dir / "persistent" / self.runtime_key / "library"`，且 `EvolveEngine.build_evidence_tree` 直接读取磁盘文件 `self.library.library_dir / "INDEX.md"`；
> 3. [control_plane.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/control_plane.py) 第 397–398 行：`RestReviewFeedbackSyncer` 硬绑 `self.state_path: Path`（默认落到 `library.library_dir / f".review_sync_state_{self.tenant_scope}.json"`）；
> 4. [epoch_git.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/epoch_git.py) 第 205 行：`EpochGitWorkspace` 将跨代元数据 `.epoch_state.json` 绑在本地工作目录 `self.repo_dir / ".epoch_state.json"`（而单轮 `git diff` / `git apply` 沙箱本身只是临时工作区，不应承担跨轮持久化职责）。
>
> PVC、本地盘、REST 代理、SQL 数据库、对象存储均属**消费方的对接形态**，框架核心严禁假定或强绑定其中任何一种。

---

## 一、设计约束（`C95`–`C102`）

本规格严格接续 [A12](A12-v1-3-harness-checkpoint-and-evolve-architecture.md) 的 `C85`–`C94`，不改义、不复用旧号：

| # | 约束（可判真伪的事实） | 类型 | 来源 | 对应机验守卫（Eval / 测试） |
| --- | --- | --- | --- | --- |
| **`C95`** | `1.x` 向后兼容、零新三方依赖与包隔离红线：`v1.3.x` 全部公开低层原语（`EvolveEngine`、`EvolveWorker`、`RestTraceSource`、`OpenAiCompatEvolveClient`、`FileTraceCursorStore`、`TracePoolStore`、`ExperienceLibrary` 等）签名与默认行为保持兼容；零新增三方运行依赖；`agent-core` 顶层 `__all__ == 80`；`agent-evolve` 顶层导入零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`tidaltolabs.agent_runtime`/`tidaltolabs.safe_sql`；`agent-runtime` 主包继续零 `getattr` 与零 ORM/Web 依赖；`agent-evolve/engine.py` 维持 `< 800 LOC`；`ObjectStorageBackend`/`StreamingObjectStorageBackend` 上移主包后由 `agent-runtime-sqlalchemy` 兼容重导出 | **客观** | `C01` + `C85` + `C93` + `AGENTS.md` | `M51` / `M52` / `M52b` / `M54` / `M55` AST 静态扫描、最小隔离 venv 哨兵与 `test_v131_e2e.py` / `test_v132_e2e.py` 全量回归（L1/L2） |
| **`C96`** | 只读回放桩 Fail-Closed 双重熔断：`build_readonly_stub_registry(tool_names)` 生成的所有 `ToolSpec` 均固定为 `ToolRiskLevel.READ`，且 `handler` 内部禁止执行任何外部 I/O，一经触达立即抛出 `ReadonlyStubInvocationError`；配合 `order=0 ShadowWriteInterceptor` 与 `order=1 ToolRecordReplayInterceptor(on_miss="fail_closed")` 双重拦截，确保离线 Probe 中 `real_handler_calls == 0` | **客观** | `C90` + 宿主 `v1.3.2` 实机 `hits=0` 复盘 | `M51` 只读桩触达抛错测试 + `M54a` 越过回放熔断对抗测试（L1/L2） |
| **`C97`** | 探针夹具隔离防串扰：`ToolReplayFixture.clone()` 生成拥有独立 `_consumed` 集合的新实例（共享不可变条目与原始参数只读副本）；`OfflineReplayProbeRunner` 每次 `run_probe` 必基于克隆夹具构建独立 `ToolRecordReplayInterceptor` 并自动挂载只读桩注册表，杜绝 `INV`/`DOM` 双维 FIFO 串扰及空 `ToolRegistry()` 导致 `hits == 0` | **工程** | `R11` 附注 + 宿主 `v1.3.2` 实机复盘 | `M51` 克隆隔离单测 + `M54a` / `M55` 单条同键轨迹双维各命中 1 次 E2E（L2） |
| **`C98`** | 凭据隔离哨兵与双槽位预算隔离：`assert_no_forbidden_env(environ, extra_keys=...)` 命中消费方声明禁用的连接串或 AK/SK 环境变量时立即抛 `ForbiddenEnvironmentError`，报错信息**仅列出命中键名**、严禁回显任何环境变量值；`EvolveLlmRouter` 明确区分强模型付费槽位（`diagnoser` / `proposer` / `judge`）与探针镜像槽位（`probe`，成本记 `0.0`），并发计账受 `threading.Lock` 保护原子累加 | **客观** | `C94` + 生产凭据零泄露红线 | `M54a` 禁键命中/零值回显单测 + 并发多角色计费与 `400`/`429`/`504` 降级单测（L1/L2） |
| **`C99`** | 中性离线评估与确定性硬规则短路：`OfflineThreeSetEvaluator` 注入中性业务上下文包装器（严禁出现评估/脱敏观测/Rubric 等诱导模型复述触发误杀的元术语）；评估管道先执行确定性硬规则（内置 `empty_reply` / `length_truncated_empty_reply` / `length_truncated_reply` + 宿主 `HardRule`），硬规则失败样本短路跳过 Judge；Judge 解析或调用异常默认 `on_judge_error="ungraded"`（严守 `C89` `None != 0`，可选 `"fail"`）；全部 `sample_notes` 与 `failure_breakdown` 均经 `sanitize_verdict_markers` 清洗并截断 | **工程** | `C89` + 宿主 `v1.3.1`/`v1.3.2` 实机烟测 | `M54b` 硬规则短路、截断归因、中性 Prompt 断言与 Judge 异常 `None != 0` 单测（L1/L2） |
| **`C100`** | **存储无关的跨轮状态窄端口、领域控制下沉、归档流化、隔离、CAS 与防泄密**：框架核心**严禁假设或指定任何持久化介质**（PVC / 本地盘 / SQL / 对象存储 / REST 均属消费方可选对接形态）；全部跨轮状态必经两层窄端口流转——领域端口（`TraceCursorStore`、`TracePoolPort`、`ExperienceLibraryPort`、`ReviewSyncStatePort`、可选 `EpochStatePort`、`EvidenceReader`、`ArchiveStorePort`、`CheckpointPublisher`、`ReviewFeedbackSyncer`、`TraceSourcePort`、`EpochWorkspacePort`、`RunMarkStore`）与通用 KV+CAS 端口（`EvolveStateStore`），经 `_maybe_await` 同时兼容同步与异步实现；`CheckpointArchiver` 提供纯内存/流 `pack_bytes`/`verify_bytes`/`verify_stream`（FastAPI 零 `/tmp` 落盘）；Evolve/Checkpoint 审批门禁、归档检视、`surfaceDiff`、路由激活校验与 Worker 阶段状态机下沉 `agent-runtime` 主包（零 Web 依赖、零分叉）；`EvolveEngine`、`collect_with_backfill`、`RestReviewFeedbackSyncer`、`EvolveWorkerApp` **严禁直接读写本地文件路径**；凡实现 `EvolveStateStore` 及可选 `GET/PUT /internal/evolve/state/{namespace}` 均按 `(runtime_key, tenant_scope, namespace)` 强隔离，`namespace` 严格匹配 `^[a-z0-9][a-z0-9._-]{0,63}$`，可选 REST 端点默认关闭、强绑独立 `worker_auth_dependency`、单对象字节上限默认 `4 MiB` / 硬顶 `16 MiB`、支持 `ETag`/`If-Match` 乐观并发锁（冲突返 **HTTP 412**）并在写入前执行 `LeakageTripwire` 扫描（命中返 **HTTP 422**） | **客观** | `C87` + `C88` + `C94` + 方案 1 A 刀 #1–#5 | `M52` 越权/403、路径穿越/422、超限/413、`If-Match` 冲突/412、泄密/422、旧 `handlers.py` 分叉消除测试 + `M52b` `InMemoryRunMarkStore` 测试 + `M54a` 纯内存零磁盘全闭环回归（L1/L2） |
| **`C101`** | 零宿主业务硬编码与极简接入体量：框架代码严禁硬编码任何特定业务域名、数仓表名、SQL 方言、特定存储形态或特定 UI 文案/颜色；宿主仅通过 6 个薄扩展契约（§5.8）注入差异；仓内参考示例 `examples/minimal_host_evolve_adapter.py` 接入全套能力（双槽位 LLM + 离线录播 + 三集评估 + 手术式提案 + 存储无关窄端口注入 + CLI）纯业务声明代码 `<= 200 LOC` | **工程** | `AGENTS.md` + 宿主盘点目标 | `M55` `wc -l examples/minimal_host_evolve_adapter.py <= 200` + 端到端实跑通过（L2） |
| **`C102`** | 前端诊断解析纯函数零 UI 耦合：`@tidaltolabs/agent-state` 新增的 5 个协议诊断解析器（`parseEvolveRunDiagnostics`、`parseEvalReportDiagnostics`、`parseEvolveTokenBreakdown`、`parseEvolveReplayStats`、`flattenThreeSetDiagnostics`）保持零 DOM / 零组件库依赖、兼容 `camelCase`/`snake_case`、遵循零 DDL `reasoning_tokens` 回落、未评分值严格保留 `null`（严禁补 `0`），并统一按 `bestCandidate -> best_candidate -> candidate` 优先级解析候选摘要 | **工程** | `C89` + 前端解耦原则（`AGENTS.md` §1） | `M53` Vitest 单测与属性测试（`null` 保真、双风格、缺省/脏值容错、`tsc` 类型检查）（L1） |

---

## 二、模块划分、依赖方向与分包拆分计划（`M51`–`M56`）

`v1.4.0` 保持 **9 子仓 / 13 公开包（10 PyPI + 3 npm）** 不变，**不新增独立仓库**；所有新增能力均按既有依赖拓扑落位，确保零反向依赖。

```mermaid
flowchart TB
    subgraph L1["Wave 1 · L1 基础设施与契约并行 (M51 / M52 / M53)"]
        CORE["M51: agent-core<br/>build_readonly_stub_registry<br/>ReadonlyStubInvocationError<br/>ToolReplayFixture.clone()"]
        RT["M52: agent-runtime (3 包)<br/>EvolveStateStore 端口 + 内存/对象存储适配<br/>可选 GET/PUT /internal/evolve/state/{namespace}<br/>可选 agent_evolve_state 表 + MappedSql 适配"]
        WC["M53: agent-web-core<br/>@tidaltolabs/agent-state<br/>5 个纯函数诊断解析器"]
    end

    subgraph L2["Wave 2 · agent-evolve 存储无关与高内聚闭环内收 (M54a -> M54b)"]
        E1["M54a: 底座、窄端口解耦与执行模块<br/>env_config.py / llm_router.py / probe_runner.py<br/>state_store.py (EvolveStateStore + 4 桥接适配器 + 迁移)<br/>解耦 trace_pool / engine / control_plane / epoch_git"]
        E2["M54b: 编排与装配模块<br/>evaluator.py / surgical_proposer.py<br/>app.py (EvolveWorkerApp + CLI)<br/>control_plane.py (default_upload_mode)"]
        E1 --> E2
    end

    subgraph W3["Wave 3 · 最小宿主样板、Demo 与 E2E (M55)"]
        EX["examples/minimal_host_evolve_adapter.py<br/>(<= 200 LOC 声明式参考宿主)"]
        DM["agent-web-demo<br/>切换复用 @tidaltolabs/agent-state 解析器"]
        E2E["scripts/e2e/test_v140_e2e.py<br/>纯内存/REST/文件平权闭环 + 并发 412 + 双维录播"]
    end

    subgraph W4["Wave 4 · 红队盲审与全 9 仓锁步发版 (M56)"]
        R12["R12 多轮独立只读红队盲审 (0 P0 / 0 P1)"]
        REL["9 子仓 / 13 公开包锁步发布 v1.4.0"]
        R12 --> REL
    end

    CORE --> E1
    RT -. "可选 REST / 对象存储 / SQL 契约" .-> E1
    CORE & E2 --> EX & E2E
    RT --> E2E
    WC --> DM
    EX & DM & E2E --> R12
```

### 分仓新增模块清单与并发写权 Shard

| 里程碑 | 所属子仓 / 写权 Shard | 新增 / 修改文件（严格隔离，零跨仓越权） | 约束映射 |
| --- | --- | --- | --- |
| **`M51`** | `repos/agent-core/**` | 修改 `checkpoint/replay.py`（新增 `ToolReplayFixture.clone()`）、新建 `checkpoint/readonly_stub.py`（`ReadonlyStubInvocationError`、`build_readonly_stub_registry`）、从 `checkpoint/__init__.py` 导出（**不修改顶层 `__all__`**） | `C95`、`C96`、`C97` |
| **`M52`** | `repos/agent-runtime/**` | **A 刀 #4**：主包新建 `artifacts/protocol.py` 上移 `ObjectStorageBackend`/`StreamingObjectStorageBackend` 与公共键校验（SA 包兼容重导出），消除 `checkpoint_archive_storage.py` 鸭子探测；**A 刀 #1**：`checkpoint_archive.py` 增 `pack_bytes`/`verify_bytes`/`verify_stream`；**`C100`**：主包 `evolve_state_ports.py` + `evolve_state_stores.py`，FastAPI `evolve_state_routers.py`（可选 `GET/PUT /internal/evolve/state/{namespace}`），SA `evolve_state_tables.py` + `stores/evolve_state.py`；**A 刀 #3**：主包新建 `checkpoint_inspector.py` 与 `evolve_services.py`（`CheckpointInspector`/`CheckpointAdminService`/`EvolveWorkerService`，零 Web 依赖、零 `getattr`），FastAPI `evolve_admin_handlers.py`/`evolve_worker_handlers.py`/旧 `handlers.py` 薄委托并消除 `/tmp` 落盘与安全分叉 | `C95`、`C100` |
| **`M52b`** | `repos/agent-plugins/**`（仅改 `packages/agent-eval`） | **A 刀 #5**：`runmark.py` 抽 `RunMarkStore(Protocol)` + `FileRunMarkStore` + `InMemoryRunMarkStore` 与 `try_resume_from_store`/`persist_runmark_to_store`；`runner.py`/`async_runner.py` 支持可选 `runmark_store`（兼容 `runmark_path`）；导出新符号并补齐零磁盘续跑单测 | `C95`、`C100` |
| **`M53`** | `repos/agent-web-core/**` | 新建 `packages/agent-state/src/evolve-diagnostics.ts` 并从 `index.ts` 导出 5 个纯函数解析器及 `detectOverfitWarnings`/`formatShortSha`；**A 刀 #6**：升级 `EvolveAdminTransport` 支持框架无关响应对象（兼容 WHATWG `Response`），修补 `http-transport.ts` `resolveFetch().bind`、`endpoints.ts` 全局守卫与 `seq-store.ts` `sessionStorage` `try/catch`；补齐单测 | `C95`、`C102` |
| **`M54a`** | `repos/agent-evolve/**` | 新建 `env_config.py`、`llm_router.py`（面向 `EvolveLlmClient(Protocol)`，`OpenAiCompatEvolveClient` + `AgentLlmRouterEvolveAdapter`）、`state_store.py`（`EvolveStateStore` + 平权适配器 + 零落盘桥接 + `copy_evolve_state`）、`probe_runner.py`；**解耦既有 4 处本地耦合 + A 刀 #1/#2**：`trace_pool.py` 抽 `TracePoolPort`/`TraceSourcePort`，`library.py` 抽 `ExperienceLibraryPort`（含 `render_index_markdown()`），`engine.py` 消除 `library_dir`/`workspace.*_dir` 穿透（维持 `< 800 LOC`），`control_plane.py` 抽 `ReviewSyncStatePort`/`CheckpointPublisher`/`ReviewFeedbackSyncer` 并支持 `archive_bytes`，`worker.py` 面向端口编程，`epoch_git.py` 抽 `EpochStatePort`/`EpochWorkspacePort`，`archive.py` 增纯内存 `pack_bytes`/`verify_bytes`/`verify_stream` + `ArchiveStorePort`，`proposal_helpers.py` 抽 `EvidenceSnapshot`/`EvidenceReader`（兼容 `evidence_dir`）并顺手修 `P2-R4-1`（`scan_once`） | `C95`–`C98`、`C100` |
| **`M54b`** | `repos/agent-evolve/**` | 新建 `evaluator.py`（`HardRule` Protocol、3 条内置确定性硬规则、`JudgeRubricProvider`、`CaseContextFormatter`、`OfflineThreeSetEvaluator`）、`surgical_proposer.py`（`LlmSurgicalProposalGenerator`）、`app.py`（`HostEvolveAdapter` Protocol、`EvolveWorkerApp`、`run_evolve_worker_cli`）；增量修改 `control_plane.py`（`ControlPlaneClientConfig.default_upload_mode`）与 `__init__.py`（统一导出；**不膨胀 `engine.py`**） | `C95`、`C99`、`C101` |
| **`M55`** | `repos/agent-web-demo/**` + `agent-kit/examples/**` + `scripts/e2e/**` | **A 刀 #6**：`agent-web-demo` 删除 741 行 `src/types/checkpoint.ts` 重复副本，切回 `CheckpointAdminClient` 与 `@tidaltolabs/agent-state` 5 个新解析器 + `detectOverfitWarnings`，并顺手修复 `tests/sanitizer.property.test.ts` 的 `fast-check` 偶发用例；总仓新增 `examples/minimal_host_evolve_adapter.py`（`<= 200 LOC`）与 `scripts/e2e/test_v140_e2e.py`（纯内存/REST/文件平权全闭环 + 并发 412 + 双维录播命中 + 旧 `handlers.py` 门禁一致性） | `C95`–`C102` |
| **`M56`** | 全 9 仓 + `docs/**` | `docs/reviews/R12-v1-4-0-redteam-audit.md` 多轮独立红队盲审至 `0 P0 / 0 P1`；更新 `SEAMS.md`、`MIGRATION.md`、`COMPATIBILITY.md`、`ROADMAP.md`；锁步发布全 9 仓 / 13 公开包 `v1.4.0` | `C01`、`C54`、`C95` |

> **零耦合提示**：`agent-evolve/state_store.py` 仅定义最小鸭子兼容 `EvolveStateStore` 协议及纯标准库/`httpx` 适配器，绝不导入 `tidaltolabs.agent_runtime`、`sqlalchemy` 或 `fastapi`（严守 `C93` / `C95`）。

---

## 三、存储无关的双层窄端口与消费方部署形态

框架**不内置、不预设、不强制**任何存储形式（无默认 PVC、无强制 `emptyDir` 镜像、无强制 REST 中转、无强制建表）。消费方可根据自身架构，从**两层窄端口**中任选其一对接：

```mermaid
flowchart TB
    subgraph Core["agent-evolve 核心编排层（100% 存储无关 · 零本地文件假设）"]
        ENG["EvolveEngine / EvolveWorkerApp<br/>collect_with_backfill / RestReviewFeedbackSyncer"]
    end

    subgraph L1Ports["第一层：领域窄端口（支持同步 / 异步 · _maybe_await 调用）"]
        P1["TraceCursorStore (既有)"]
        P2["TracePoolPort (新增)"]
        P3["ExperienceLibraryPort (新增)<br/>含 render_index_markdown()"]
        P4["ReviewSyncStatePort (新增)"]
        P5["EpochStatePort (可选)"]
    end

    subgraph L2Port["第二层：通用 KV+CAS 窄端口（可选桥接，零本地盘依赖）"]
        BRIDGE["StateStore* 桥接适配器<br/>(内存 JSONL 并集去重 + 412 重试 <= 3 次)"]
        KV["EvolveStateStore<br/>get_state / put_state / delete_state + ETag CAS"]
        BRIDGE --> KV
    end

    subgraph Consumers["五种平权消费方适配器（按宿主环境自由选用，无强制默认）"]
        A1["InMemoryEvolveStateStore<br/>单测 / 临时运行"]
        A2["FileEvolveStateStore + 旧 File*/Library<br/>单机 / 本地盘 / 宿主自管 PVC"]
        A3["RestEvolveStateStore<br/>零存储凭据隔离部署 (HMAC REST)"]
        A4["ObjectStorageEvolveStateAdapter<br/>S3 / MinIO / OSS (agent-runtime)"]
        A5["SqlAlchemy / MappedSqlEvolveStateStore<br/>PG / 自有表映射 (agent-runtime-sqlalchemy)"]
    end

    ENG --> P1 & P2 & P3 & P4 & P5
    P1 & P2 & P3 & P4 & P5 -. "消费方自定义直连 DB / Redis 等" .-> CUSTOM["宿主自有后端实现"]
    P1 & P2 & P3 & P4 & P5 --> BRIDGE
    KV --> A1 & A2 & A3 & A4 & A5
```

- **两层积木设计要点**：
  - **第一层（领域窄端口直连）**：已有数据库/Redis/内存框架的宿主，可直接实现 `TraceCursorStore`、`TracePoolPort`、`ExperienceLibraryPort`、`ReviewSyncStatePort`（及可选 `EpochStatePort`），无需绕道 KV 序列化。
  - **第二层（通用 `EvolveStateStore` + 桥接）**：希望只接一套简单 KV+CAS 后端的宿主，只需提供一个 `EvolveStateStore` 实例（从 5 种平权内置适配器任选或自写 3 个方法），直接挂载框架提供的 `StateStoreTraceCursorStore`、`StateStoreTracePoolStore`、`StateStoreExperienceLibrary`、`StateStoreReviewSyncState` 即可，**全程零本地盘文件读写**（不再需要 `emptyDir` 落盘镜像与 `StateSyncManager.pull_to_workdir/push_from_workdir`）。
- **关于 `EpochGitWorkspace` 的边界收窄**：`EpochGitWorkspace` 仅负责单轮 `git diff` / `git apply` 与生成补丁包所需的**临时计算沙箱**（可在任意临时目录按轮创建与销毁），不再强制绑定跨轮持久化的 `.epoch_state.json`；跨代世代锚定信息由可选 `EpochStatePort` 持久化，消费方也可直接从控制面已注册的最新 Checkpoint 元数据推导 `epoch_id`。
- **5 种平权消费方部署形态举例**：
  1. **单测 / CI / 无状态实验**：`InMemoryEvolveStateStore`（零 I/O）；
  2. **单机部署 / 宿主自管 PVC**：`FileEvolveStateStore` 或保留兼容的 `FileTraceCursorStore` / `TracePoolStore` / `ExperienceLibrary`（平滑兼容存量 `v1.3.x` 宿主）；
  3. **多副本 K8s 零存储凭据隔离**（如 `big-data-project`）：Worker 注入 `RestEvolveStateStore` 经 HMAC REST 调主服务，主服务侧任选 SQL 或对象存储承载；
  4. **直连对象存储**（独立授权 Bucket 场景）：`ObjectStorageEvolveStateAdapter`；
  5. **直连 PostgreSQL / 自有映射表**：`SqlAlchemyEvolveStateStore` / `MappedSqlEvolveStateStore`。
- **通用无预设迁移工具**：提供 `copy_evolve_state(source_store, target_store, *, runtime_key, tenant_scope="global", namespaces=None, dry_run=False)`，可在任意两种 `EvolveStateStore` 之间执行校验复制（如文件 ↔ REST、SQL ↔ 对象存储、老租户 ↔ 新环境），支持 `dry_run=True` 预检字节数与泄密扫描，不写死迁移方向。

---

## 四、数据模型（可选 PostgreSQL DDL）

> [!IMPORTANT]
> 本表**仅为 SQL 消费方提供的一种可选参考适配器实现**，不强制任何宿主建表；保持 `build_checkpoint_tables()` 既有 3 张表结构 **100% 零破坏**。宿主可选择建此第 4 表、映射自有表名（`MappedSqlEvolveStateStore`）、注入 `ObjectStorageEvolveStateAdapter`，或实现任意自定义 `EvolveStateStore` / 领域窄端口。

```sql
-- 可选参考表 4：演进状态 KV+CAS 存储表（与对话 7 表及 Checkpoint 3 表完全解耦）
-- 隔离维度：runtime_key + tenant_scope + namespace（复合主键天然防跨租户/跨运行时/跨命名空间覆写）
CREATE TABLE IF NOT EXISTS agent_evolve_state (
    runtime_key     VARCHAR(128) NOT NULL,               -- 所属 Agent 运行时标识，校验安全标识符白名单
    tenant_scope    VARCHAR(128) NOT NULL DEFAULT 'global', -- 租户隔离域，全局默认 'global'
    namespace       VARCHAR(64)  NOT NULL                -- 状态命名空间（白名单：^[a-z0-9][a-z0-9._-]{0,63}$）
                    CHECK (namespace IN (
                        'experience_library',
                        'trace_cursor',
                        'trace_pool',
                        'review_cursor',
                        'epoch_meta'
                    ) OR namespace ~ '^[a-z0-9][a-z0-9._-]{0,63}$'),
    content_type    VARCHAR(64)  NOT NULL DEFAULT 'application/json', -- 内容类型（如 application/json、application/x-ndjson）
    payload_text    TEXT         NOT NULL,               -- UTF-8 序列化状态正文（经 LeakageTripwire 扫描）
    sha256          CHAR(64)     NOT NULL,               -- payload_text UTF-8 字节的 SHA-256 摘要
    etag            VARCHAR(64)  NOT NULL,               -- 乐观并发锁版本标识（sha256 或单调版本生成的强 ETag）
    size_bytes      INTEGER      NOT NULL CHECK (size_bytes >= 0 AND size_bytes <= 16777216), -- 单对象字节硬上限 16 MiB
    schema_version  INTEGER      NOT NULL DEFAULT 1,     -- 状态载荷格式版本号，便于未来演进
    updated_by      VARCHAR(128),                        -- 最近写入的 Worker Key ID（审计溯源）
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(), -- UTC 最后更新时间
    PRIMARY KEY (runtime_key, tenant_scope, namespace)
);

-- 支撑按运行时/租户批量盘点与清理
CREATE INDEX IF NOT EXISTS ix_agent_evolve_state_rt_tenant_updated
    ON agent_evolve_state (runtime_key, tenant_scope, updated_at DESC);
```

- **唯一索引与并发语义**：复合主键 `(runtime_key, tenant_scope, namespace)` 唯一锁定每份状态文档；`PUT` 写入携带 `expected_etag`（REST 对应 `If-Match`）时执行条件 `UPDATE ... WHERE etag = :expected_etag`（新记录首次写入用 `If-None-Match: *` 执行原子 `INSERT ... ON CONFLICT DO NOTHING`），影响行数为 0 一律返回 **HTTP 412 Precondition Failed**（严禁静默覆盖）。
- **表名映射适配**：`MappedSqlEvolveStateStore` 沿用既有 `TableMappingSpec` 风格，允许宿主映射自有前缀/表名（如 `t_ai_evolve_state`）。
- **对象存储适配键规约**：`ObjectStorageEvolveStateAdapter` 键路径为 `evolve-state/{runtime_key}/{tenant_scope}/{namespace}.json`（全部 3 段先过白名单校验防 `/`、`..`、控制字符穿越），并携带自定义元信息或 sidecar manifest 实现 `etag` CAS 校验（底层不支持原子条件写时显式标注并发边界并在进程侧校验 `etag`）。

---

## 五、接口与协议契约（7 大内收能力 + 6 大外置薄契约）

### 5.1 双槽位 LLM 路由器与凭据隔离（`agent-evolve/env_config.py` & `llm_router.py`）

- **`assert_no_forbidden_env(environ=None, *, extra_keys=(), patterns=...) -> None`**：
  - 默认内置常见敏感连接串/密钥黑名单与后缀模式（如 `DATABASE_URL`、`PG_DSN`、`POSTGRES_*`、`REDIS_URL`、`REDIS_PASSWORD`、`MINIO_*`、`S3_SECRET_*`、`AWS_SECRET_ACCESS_KEY`、`OSS_ACCESS_KEY_SECRET`、`CLICKHOUSE_*`、`DORIS_*`、`STARROCKS_*`）；
  - 命中后抛 `ForbiddenEnvironmentError(matched_keys=...)`，错误消息**仅含排序后的键名列表**，绝不打印值（`C98`）。注：若消费方有意部署 Worker 直连自有数据库或对象存储，可显式配置允许键名或绕过对应前缀检查，框架不强制剥夺合法架构选型。
- **`StrongLlmSlotConfig` / `ProbeLlmSlotConfig` / `EvolveLlmRouter`**：
  - `StrongLlmSlotConfig`：`base_url`、`model`、`api_key`、`reasoning_effort`、`service_tier`、`max_tokens`、`temperature`、`timeout_sec`、`input_price_per_1m_usd`、`output_price_per_1m_usd`、`cached_input_price_per_1m_usd`、`downgrade_chain`；支持按角色（`"diagnoser"`、`"proposer"`、`"judge"`）独立配置覆写，未单独指定时继承默认强模型槽位。
  - `ProbeLlmSlotConfig`：`base_url`、`model`、`api_key`、`temperature`、`top_p`、`max_tokens`、`timeout_sec`；费用固定记 `0.0`（镜像线上执行模型）。
  - `EvolveLlmResult`：`content`、`reasoning_content`、`finish_reason`、`is_length_truncated`、`usage`、`cost_usd`、`latency_ms`、`role`、`model`、`downgraded`、`stripped_params: tuple[str, ...]`。
  - 降级与重试策略（底层复用 `OpenAiCompatEvolveClient`）：
    - HTTP `400` 且报错体提示参数不支持时，自动单次剥离 `response_format` / `stream_options`（绝不剥离 `model`/`messages`）并在 `stripped_params` 中显式留痕；
    - HTTP `429` / `500` / `502` / `503` 与瞬态传输错误按指数退避重试（尊重 `Retry-After` 上限）；
    - HTTP `504` / 超时沿 `downgrade_chain` 执行单次降档重试（沿用 `v1.3.1` attempt 级独立 `charge_id` 防漏计与防双计）；
  - `total_usage_summary() -> dict[str, Any]`：线程安全返回总计与分角色（`diagnoser`/`proposer`/`judge`/`probe`）的 `calls`/`prompt_tokens`/`completion_tokens`/`cached_tokens`/`reasoning_tokens`/`cost_usd`/`stripped_count`。
- **`load_evolve_env_config(environ=None) -> EvolveEnvSettings`**：可选 `EVOLVE_*` 环境变量加载器（不强绑，纯代码构造入口同样一等支持）。

### 5.2 只读回放桩与 `OfflineReplayProbeRunner`（`agent-core` & `agent-evolve/probe_runner.py`）

- **`agent_core.checkpoint.readonly_stub`**：
  - `ReadonlyStubInvocationError(RuntimeError)`：只读桩被真实触达时抛出（含 `tool_name`）；
  - `build_readonly_stub_registry(tool_names: Iterable[str], *, descriptions: Mapping[str, str] | None = None) -> ToolRegistry`：去重校验工具名，统一注册 `risk_level=ToolRiskLevel.READ` 与触达即抛 `ReadonlyStubInvocationError` 的异步 `handler`（`C96`）。
- **`ToolReplayFixture.clone() -> ToolReplayFixture`**：返回共享不可变 `entries`/`_raw_args`/`_by_key`、但持有全新空 `_consumed: set[int]` 的独立实例（`C97`）。
- **`OfflineReplayProbeRunner` & `BaseOfflineEvolveTarget`**：
  - 配置项：`readonly_replay_tools`、`deny_tools`、`deny_predicate`、`redact_output_keys`、`replay_ignore_keys`、`max_output_chars`、`on_miss="fail_closed"`、`case_concurrency=4`；
  - 自动完成：轨迹旧摘要字段归一 → `TraceToReplayFixtureBuilder` 构建夹具（产出 `fixture_sha256`）→ 构建 `build_readonly_stub_registry(readonly_replay_tools)` → 每轮调用 `fixture.clone()` 创建独立 `ToolRecordReplayInterceptor` → 挂载 `order=0 ShadowWrite -> order=1 ToolRecordReplay` → 执行 `llm_router.complete_probe(...)` 驱动循环 → 产出经过白名单约束的 `ProbeResult.replay_stats`（含 `hits`、`misses`、`hit_rate`、`missed_tools`、`fixture_entries`、`fixture_sha256`、`on_miss`、`real_handler_calls=0`、`offline_only=True`）及脱敏观测摘要列表供评估器消费。

### 5.3 可插拔三集离线评估骨架（`agent-evolve/evaluator.py`）

- **`HardRule` Protocol**：`name: str` + `check(case, reply_text, probe_meta) -> str | None`（返回错误码字符串表示命中失败，`None` 表示通过）。
- **内置 3 条基础确定性硬规则**：
  1. `empty_reply`：`reply_text.strip() == ""` 且非长度截断；
  2. `length_truncated_empty_reply`：`reply_text.strip() == ""` 且 `is_length_truncated is True`；
  3. `length_truncated_reply`：`reply_text.strip() != ""` 且 `is_length_truncated is True`。
- **`JudgeRubricProvider` / `CaseContextFormatter` Protocol**：宿主注入业务评分准则与可选脱敏上下文补充。
- **`OfflineThreeSetEvaluator`**：
  - 先以有界并发运行探针与硬规则，硬规则命中立即计入 `failure_breakdown` 与清洗后的 `sample_notes`，**短路跳过 Judge 调用**（节省强模型 Token）；
  - 通过硬规则的样本按 `judge_batch_size` 分批构造**中性业务上下文 Prompt**（严禁写入任何评估/脱敏观测/Rubric 元词）调用 `llm_router.complete_strong(role="judge", ...)`，经 `extract_json_object` 解析；
  - 解析失败归因 `judge_parse_error`、判定不通过归因 `judge_fail`；Judge 请求异常或返回空对象时按 `on_judge_error="ungraded"`（默认，严守 `C89` `None != 0`，不入通过率分母）或 `"fail"` 处理；
  - 汇总产出 `ThreeSetEvaluation`（`diag`、`regression`、`holdout` 含 `failure_breakdown`、`sample_notes` 与 `usage`/`cost_usd`）。

### 5.4 开箱即用手术式提案生成器（`agent-evolve/surgical_proposer.py`）

- **`LlmSurgicalProposalGenerator(SharedDiagnosisProposalGenerator)`**：
  - 构造参数：`llm_router`、`surface_spec`、`max_evidence_chars`、`diagnoser_system_prompt=None`、`proposer_system_prompt=None`、`require_skill_trigger=True`；
  - 继承 `SharedDiagnosisProposalGenerator` 单轮缓存与确定性 `diagnosis_charge_id` 防双计；
  - 自动按预算截断读取 `evidence_dir` 受控文件、调用 `diagnoser` 产出结构化根因 JSON、按 `INV`/`DOM` 调用 `proposer` 产出 `replace_blocks`（兼容 `search`/`replace`）+ `append_rules`；
  - 自动执行：`skill_trigger_required` 过滤（缺少触发条件的新 Skill 规则拒绝合并并记录原因）、`always_on_max_chars` 字符预算保护、`apply_surgical_prompt_edits` 与 `sanitize_verdict_markers(rationale)`；返回标准 `EvolveProposal | None`。

### 5.5 一体化 Worker 装配器与 CLI（`agent-evolve/app.py` & `control_plane.py`）

- **`ControlPlaneClientConfig.default_upload_mode: Literal["base64", "multipart"] = "base64"`**：
  - 低层 `ControlPlaneClientConfig` 默认维持 `"base64"`（100% 兼容 `v1.3.x`）；`RestCheckpointPublisher.register_checkpoint(..., upload_mode=None)` 缺省取 `config.default_upload_mode`；
  - 高层 `EvolveWorkerApp` 默认配置 `default_upload_mode="multipart"`（消除宿主继承覆写）。
- **`HostEvolveAdapter` Protocol**：汇总 6 大外置薄契约的核心声明接口（由宿主显式传入或构造所需的存储窄端口实例，不隐含本地路径或 REST 默认）。
- **`EvolveWorkerApp` & `run_evolve_worker_cli(host_adapter, argv=None) -> int`**：
  - 标准 CLI 参数：`--check-config`、`--force-run`、`--sample-per-set`、`--max-cases`、`--runtime-key`、`--tenant-scope`、`--json-report`；
  - 自动完成：可选 `assert_no_forbidden_env`（默认开启，按宿主 `ToolSafetyPolicy`/环境策略配置）→ 基线仓单提交/锚定校验 → 通过注入的 `ReviewSyncStatePort` + `ExperienceLibraryPort` 执行 `RestReviewFeedbackSyncer.sync()` → 通过注入的 `TraceCursorStore` + `TracePoolPort` 执行 `collect_with_backfill` 与零增量跳过守卫 → `split_three_sets` → `EvolveEngine` + `EvolveWorker` → `RestCheckpointPublisher` → 输出结构化 JSON 退出报告与明确退出码（`0` 成功/零增量跳过、`2` 配置或环境违禁、`3` 状态并发冲突未自愈、`4` 预算熔断、`1` 运行失败）。

### 5.6 存储无关两层窄端口、桥接适配器与可选 REST 协议（`agent-runtime*` & `agent-evolve/state_store.py`）

- **第一层：领域窄端口 Protocol（均支持同步或异步实现，框架经 `_maybe_await` 调度）**：
  1. `TraceCursorStore`（既有，位于 [trace_source.py](../../repos/agent-evolve/src/tidaltolabs/agent_evolve/trace_source.py) 第 320–326 行）：`load_cursor` / `save_cursor`；
  2. `TracePoolPort`（新增，位于 `trace_pool.py`）：`load() -> list[TraceCase]` / `add_cases(cases) -> list[TraceCase]`（解耦 `collect_with_backfill`）；
  3. `ExperienceLibraryPort`（新增，位于 `library.py`）：`record_entry` / `record_no_entry` / `record_human_review` / `render_index_markdown() -> str` / `list_entries`（解耦 `engine.py` 第 281 行读 `INDEX.md`）；
  4. `ReviewSyncStatePort`（新增，位于 `control_plane.py`）：`load_state() -> tuple[str | None, set[str]]` / `save_state(since, seen_ids) -> None`（解耦 `RestReviewFeedbackSyncer.state_path`）；
  5. `EpochStatePort`（可选，位于 `epoch_git.py`）：`load_state() -> EpochState | None` / `save_state(state) -> None`（将跨代锚定元数据与单轮临时工作目录解耦）。
- **第二层：通用 KV+CAS 窄端口 `EvolveStateStore` + 4 个纯内存/直写桥接适配器**：
  - 标准命名空间白名单（5 个）：`experience_library`、`trace_cursor`、`trace_pool`、`review_cursor`、`epoch_meta`（正则 `^[a-z0-9][a-z0-9._-]{0,63}$`，严禁 `/`、`\`、`..`、`:`、控制字符、末尾 `.`）。
  - 桥接适配器：`StateStoreTraceCursorStore`、`StateStoreTracePoolStore`、`StateStoreExperienceLibrary`、`StateStoreReviewSyncState`（以及可选 `StateStoreEpochState`）——**全程直接在内存中完成 JSON / JSONL 序列化与 CAS 写入，不创建也不读取任何本地持久化文件**。
  - **并发冲突内存合并重试**：遇 `EvolveStateConflictError`（REST 对应 `HTTP 412`）时按命名空间最多重试 3 次：JSONL 追加型命名空间（`experience_library`、`trace_pool`）在内存中按确定性 `entry_id`/`case_id` 并集去重合并后重推；单调游标（`trace_cursor`、`review_cursor`）保留较新值；非幂等元数据直接抛出冲突（退出码 `3`）。
- **可选 REST 内部端点契约**（挂于 `create_evolve_worker_router`，**强制独立 `worker_auth_dependency`**，默认关闭，仅供选择通过 REST 代理状态的消费方使用）：
  - `GET /internal/evolve/state/{namespace}?runtimeKey=...&tenantScope=...`
    - 存在：返回 `200 OK`，响应头附 `ETag: "<etag>"` 与 `X-Content-Sha256: <sha256>`，响应体为 `{ "runtimeKey", "tenantScope", "namespace", "contentType", "payload", "sha256", "etag", "sizeBytes", "schemaVersion", "updatedAt" }`；
    - 不存在：返回 `404 Not Found`（错误码 `EVOLVE_STATE_NOT_FOUND`）。
  - `PUT /internal/evolve/state/{namespace}`
    - 请求头：`If-Match: "<etag>"`（更新既有对象）或 `If-None-Match: *`（首次创建防并发覆写）；
    - 校验顺序：鉴权 → 标识符/命名空间白名单（422）→ 字节上限检查（默认 `4 MiB`、硬顶 `16 MiB`，超限返 `413`）→ `LeakageTripwire` 扫描（命中返 `422` `STATE_LEAKAGE_DETECTED`）→ 原子 CAS 写入（`etag` 不匹配返 `412` `STATE_ETAG_CONFLICT`）；
    - 成功返回 `200 OK`（更新）或 `201 Created`（新建），附最新 `ETag`。
- **通用状态迁移辅助**：`copy_evolve_state(source_store, target_store, *, runtime_key, tenant_scope="global", namespaces=None, dry_run=False)`——支持任意两种 `EvolveStateStore` 间无预设方向校验迁移（默认支持 `dry_run=True` 预检字节数与泄密扫描）。

### 5.7 前端纯函数诊断解析器（`@tidaltolabs/agent-state`）

新建 `packages/agent-state/src/evolve-diagnostics.ts` 并从根入口导出：

| 函数名 | 职责 |
| --- | --- |
| `parseEvolveTokenBreakdown(raw, options?)` | 归一化 4 项 Token 细项（`promptTokens`/`completionTokens`/`cachedTokens`/`reasoningTokens`），兼容 `camelCase`/`snake_case` 与零 DDL `evalSummary.token_breakdown` 回落，非法值/`bool` 归一为 `null` |
| `parseEvolveReplayStats(raw, options?)` | 归一化 `EvolveReplayStats`（`hits`/`misses`/`hitRate`/`missedTools`/`realHandlerCalls`/`fixtureEntries`/`fixtureSha256`/`offlineOnly`/`onMiss`），保留缺失值为 `null` |
| `parseEvalReportDiagnostics(raw, options?)` | 统一解析 `eval_report.json` / `evalSummary` 中的 `baseline`、候选摘要（优先级：`bestCandidate` → `best_candidate` → `candidate`）、`outcomes`、`tokenBreakdown`、`replayStats` 与 `failureBreakdown`/`sampleNotes` |
| `parseEvolveRunDiagnostics(run, options?)` | 面向 `EvolveRunRecord` 的一站式视图模型构建器（汇总收敛得分、Token、回放证明、过拟合标志与精简失败列表，零 UI 文案/颜色） |
| `flattenThreeSetDiagnostics(evalView)` | 将 `diag`/`regression`/`holdout` 三集的 `failureBreakdown` 与 `sampleNotes` 拍平为带 `setName` 标记的表格行数组，直接适配任意 UI 表格组件 |

### 5.8 明确外置给宿主的 6 大薄扩展契约（禁止框架硬编码）

| # | 契约名 | 宿主负责声明的内容 | 框架负责消化的样板 |
| --- | --- | --- | --- |
| 1 | **`SurfaceProvider`** | `SurfaceSpec`（可动面路径、常驻字数预算、`leak_globs`）与基线 `HarnessBundle` 加载 | 工作区同步、换代归零、静态校验与补丁导出 |
| 2 | **`ToolSafetyPolicy`** | `readonly_replay_tools`、`deny_tools`、复合工具参数级 `deny_predicate` | 只读桩生成、双拦截器装配、FIFO 克隆与 `replay_stats` 白名单上报 |
| 3 | **`TracePrivacyPolicy`** | 追加专属违禁键（并集复用官方 3 套敏感键常量）与自定义脱敏摘要提取 | 分页/游标/样本池、入站 `LeakageTripwire`、`[REDACTED]` 防切碎与夹具构建 |
| 4 | **`DomainEvalPolicy`** | 业务 `HardRule` 列表、Judge 业务 Rubric 与领域 `INV`/`DOM` Prompt 覆盖 | 硬规则短路、中性包装、批量 Judge、防自锁脱敏与三集门禁 |
| 5 | **`ControlPlaneAdapters`** | 状态存储实现（任选 5 种平权 `EvolveStateStore` 或直连领域窄端口）、PG 表映射（`TableMappingSpec`）、归档存储、鉴权依赖、`response_wrapper` 与触发/取消钩子 | 窄端口调度、CAS `ETag` 重试、路由挂载、HMAC 校验与 `multipart` 上传 |
| 6 | **`UiPresentationConfig`** | Vue/React 组件渲染、权限指令、多语言文案标签与色彩语义（如 `failureCodeMeta`、`stageMeta`） | `camel`/`snake` 双解析、零 DDL 回落、`null` 断点保真与三集拍平 |

---

## 六、关键流程（存储无关的单轮全闭环）

下图以抽象窄端口建模；右侧 `EvolveStateStore` 的具体后端（`InMemory` / `File` / `Rest` / `ObjectStorage` / `SqlAlchemy`）由消费方在装配期注入。若消费方选择零存储凭据的 `RestEvolveStateStore`，则图中与 `EvolveStateStore` 的交互经 HMAC REST 转发至主服务。

```mermaid
sequenceDiagram
    autonumber
    participant WK as "EvolveWorkerApp (消费方调度)"
    participant ST as "EvolveStateStore / 领域窄端口"
    participant CP as "主服务控制面 (可选 REST 示例)"
    participant LLM as "上游 LLM (Strong + Probe)"

    WK->>WK: "可选 assert_no_forbidden_env() + 基线仓预检"
    WK->>ST: "load_state(review_cursor) / load_cursor / load(trace_pool)"
    ST-->>WK: "返回状态载荷 + ETag (或空冷启动)"
    WK->>CP: "GET /internal/evolve/reviews (同步人工批注)"
    WK->>ST: "record_human_review() + save_state(review_cursor)"
    WK->>CP: "GET /internal/evolve/traces (增量拉取 + 回填保护)"
    WK->>ST: "add_cases(trace_pool) + save_cursor"
    alt "增量样本不足 min_new_cases 且未传 --force-run"
        WK-->>WK: "零 Token 跳过，退出码 0"
    else "执行演进轮次"
        WK->>ST: "render_index_markdown() (构建证据树，零本地盘读取)"
        WK->>LLM: "OfflineReplayProbeRunner (克隆 FIFO + 只读桩 + Probe 槽位)"
        WK->>LLM: "OfflineThreeSetEvaluator (硬规则短路 + 中性 Judge)"
        WK->>LLM: "LlmSurgicalProposalGenerator (共享诊断 + 手术式编辑)"
        WK->>CP: "POST /internal/evolve/runs (上报终态 + Token 4 细项 + replay_stats)"
        opt "PROMOTE_CANDIDATE"
            WK->>CP: "POST /internal/evolve/checkpoints (multipart 上传归档)"
        end
        WK->>ST: "put_state(If-Match: ETag + LeakageTripwire)"
        alt "412 / EvolveStateConflictError"
            WK->>ST: "重新读取 → 内存 JSONL 并集去重合并 → 重试写入 (<=3 次)"
        end
    end
```

---

## 七、明确不做（架构级）

1. **不新增第 10 个独立子仓库**：7 大内收能力均按既有拓扑落位 `agent-core`、`agent-runtime`、`agent-web-core`、`agent-evolve` 与 `agent-web-demo`。
2. **不把 `EvolveLlmRouter` 放进线上 `agent-llm`**：强/探针双槽位、演进单价计费与 `EVOLVE_*` 环境变量隔离属离线 Worker 专属，避免污染线上低延迟推理主包。
3. **不在框架内指定或默认绑定任何存储形态**：不假定 PVC、不要求 `emptyDir` 落盘镜像、不强制 REST 中转、不强制建 PG 表、不强制 S3/MinIO；全部存储选择权归还消费方。
4. **不在框架内硬编码任何业务语义或 UI 样式**：不出现数仓表名、SQL 业务方言、中文业务禁词、特定模型品牌价格表或 Vue/AntD 组件代码。
5. **不移除或破坏任何 `v1.3.x` 低层原语**：`EvolveEngine`、`EvolveWorker`、`RestTraceSource`、`OpenAiCompatEvolveClient`、`FileTraceCursorStore`、`TracePoolStore`、`ExperienceLibrary` 等全部保留向后兼容。

---

## 八、校准记录

- **2026-12-30 · `M51`–`M56` 施工与 `R12` 四轮盲审收口（全票 `PASS · P0=0, P1=0`）**：
  - 全部 6 个改动子仓（`agent-core @ a9e6d4f`、`agent-runtime @ d5120f0`、`agent-plugins/agent-eval @ d3e00d4`、`agent-web-core @ c94c6fa`、`agent-evolve @ 211c21c`、`agent-web-demo @ 95c5405`）均在 `feat/v1.4.0` 通过全量单测、静态门禁与跨仓 E2E（[test_v140_e2e.py](../../scripts/e2e/test_v140_e2e.py) 6/6、`test_v131_e2e.py` 6/6、`test_v132_e2e.py` 4/4），最小宿主样板 [minimal_host_evolve_adapter.py](../../examples/minimal_host_evolve_adapter.py) 为 **190 LOC**（严守 `C101`）。
  - 关键校准点：
    1. `EvolveStateStore` HTTP 路由补挂 `DELETE /internal/evolve/state/{namespace}`（齐备 `GET/PUT/DELETE` 全契约，均强绑 `worker_auth_dependency` 与严格 RFC 9110 `If-Match`/`If-None-Match`）。
    2. 归档键纳入 `tenant_scope`（`{rk}/{ts}/{cid}.tar.gz`），双端 `CheckpointArchiver` 统一基于 `zlib.decompressobj(16 + MAX_WBITS)` 严格校验单成员 gzip CRC32/ISIZE/EOF、无尾随字节/多成员拼接与 `<= 64KB` 零输出块上限。
    3. 防泄密扫描统一升级为严格 `O(n)` 字节与 `str.find("\\u")` 扫描（拦截非法 UTF-8、UTF-8 BOM + 多层 JSON `\u` 转义、8 轮未收敛序列）；JSON 围栏提取抽离 `_json_scan_helpers.py` + `_json_fence_index.py`（线段树），彻底消除 `O(n²)` / `O(L^{1.5})` 退化。
    4. `EvolveLlmRouter` 计账防碰撞改用 `bundle` 指纹 + 轮次 nonce，`EvolveEngine` 5 处对共用同一 `budget_guard` 已记账路径跳过重复 `record`；`EvolveWorkerApp` 在 `split.diag` 为空时直接跳过（禁回退污染 `holdout`/`regression`）。
    5. `agent-web-core` 收紧 `toNullableNonNegativeInt` 为严格非负安全整数（拒收小数与进制串）并在过拟合比较中加入 `1e-9` 浮点容差；`agent-web-demo` `htmlSanitizer.ts` 补齐原始 `attr.name`/`tagName` ASCII 白名单与 `<style>` 外带 URL 清洗。
  - 详表见 [R12 盲审报告](../reviews/R12-v1-4-0-redteam-audit.md)；严格停在锁步发版前待确认。
