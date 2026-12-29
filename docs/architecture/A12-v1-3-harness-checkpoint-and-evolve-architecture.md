---
title: A12 · v1.3.0 可存储 Checkpoint、无表演进微内核与 Harness² 离线自进化架构规格
type: architecture
status: draft-v1
arch_id: A12
updated: 2026-12-29
related:
  - "[[02-google-harness2-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
  - "[[D47-code-spine-vs-checkpoint-bundle-and-static-first]]"
  - "[[D48-dual-git-epoch-reset-and-persistent-library]]"
  - "[[D49-differential-image-rest-and-shadow-write-isolation]]"
  - "[[D50-bounded-read-surface-and-static-validator]]"
  - "[[D51-agent-evolve-package-placement-and-tableless-ports]]"
  - "[[D52-three-set-eval-gate-human-signoff-and-downloadable-archive]]"
---

# A12 · `v1.3.0` 可存储 Checkpoint、无表演进微内核与 Harness² 离线自进化架构规格

本规格将 [02-google-harness2-architecture.md](../research/02-google-harness2-architecture.md)、[03-harness2-paper-deep-reading.md](../research/03-harness2-paper-deep-reading.md) 及两大真实生产宿主（`huanxi-menagement`、`big-data-project`）的剖析结论固化为可执行约束（`C85`–`C94`）、模块写权边界、无表窄端口、可选持久化参考 DDL、差分镜像部署拓扑与关键时序流程。选型取舍与止损条件见 `D47`–`D52`。

---

## 一、设计约束（`C85`–`C94`）

| # | 约束（可判真伪的事实） | 类型 | 来源 | 对应机验守卫（Eval / 测试） |
| --- | --- | --- | --- | --- |
| **`C85`** | `1.x` 零破坏兼容与协议可选字段零 diff：`agent-protocol` 新增 `runtimeKey`、`checkpointId`、`checkpointSha` 全部可选默认 `None`，`exclude_none=True` 下对 `v1.2.0` 黄金夹具字节级零 diff；不删除任何 `v1.2.0` 公开符号 | **客观** | [D47](../decisions/D47-code-spine-vs-checkpoint-bundle-and-static-first.md) + `AGENTS.md` | `M44` 双端黄金夹具回归 + `node scripts/contract-check.mjs`（L1/L2） |
| **`C86`** | Code Spine 与 Data Bundle 硬隔离 + 权限单调收紧：`HarnessCheckpoint` 仅承载纯声明式资产（Prompt、Guardrails、Skills、词表 Overlay、安全预算与参数化 Hook 配置），严禁包含线上可执行脚本或 Hook 代码；`SurfaceValidator` 必拒任何放宽代码层 `AccessPolicy` 或 `ToolRiskLevel` 的覆盖 | **工程** | [D47](../decisions/D47-code-spine-vs-checkpoint-bundle-and-static-first.md) + [D50](../decisions/D50-bounded-read-surface-and-static-validator.md) + `02` | `M45` 静态门禁单测 + 越权注入对抗测试（L1/L2） |
| **`C87`** | 有限可读代码面与防泄密绊线：`SurfaceSpec` 必须显式声明 `read_allowlist` 与 `editable_surface`，禁止全仓无界读取；`LeakageTripwire` 在进入优化器上下文前、入经验库前及归档导出前均扫描 `leak_globs` 与评判/敏感标记词，命中硬抛异常 | **客观** | [D50](../decisions/D50-bounded-read-surface-and-static-validator.md) + `02` | `M45` / `M47` / `M48` 逃逸与泄密绊线单测（L1） |
| **`C88`** | 无表微内核存储解耦与 Pin-on-Ingress：`agent-runtime` 仅暴露 `CheckpointStore`、`CheckpointResolver`、`EvolveRunStore` 窄端口（零 ORM/DB 依赖，默认内置 `StaticDirectoryCheckpointStore` 与 `builtin_fallback`）；单轮 Turn 及多轮 HITL 暂停恢复全程将入口解析的 `checkpoint_id + content_sha256` 锁死于 `RunMeta.metadata` 与 `TurnSnapshot`，在途绝不中途热切；超管显式覆盖必验权 | **工程** | [D47](../decisions/D47-code-spine-vs-checkpoint-bundle-and-static-first.md) + [D51](../decisions/D51-agent-evolve-package-placement-and-tableless-ports.md) + `C55` | `M46` Pin-on-Ingress 并发热切测试 + 越权 403 测试（L2） |
| **`C89`** | `agent-eval` 失败隔离、双指纹防脏缓存与三集防过拟合门禁：评判失败严格 `None != 0`（`graded=False` 不入均值分母且不缓存）；`runmark` 原子记录 `checkpoint_sha + inputs_sha`；标准轨迹投影守住 `obs_trunc >= 10_000` 并显式标渲染截断；`ThreeSetGate` 强制同时校验诊断集、全量回归集（0 退化红线）与隐藏 Holdout 留出集 | **工程** | [D52](../decisions/D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md) + `02` + `03` | `M47` 双指纹/崩溃隔离/三集门禁单测 + `BlindComparator` 反序翻转率测试（L2） |
| **`C90`** | 探针写副作用硬熔断（Fail-Closed）：差分镜像 Worker 在 Probe 模式下强制挂载最高优先级 `ShadowWriteInterceptor`（`order=0`, `failure_policy="fail_closed"`），任何非 `ToolRiskLevel.READ` 工具一律拦截返回模拟响应并记录拟调用参数，严禁触发线上真实写库、发 IM 消息或受控写 | **客观** | [D49](../decisions/D49-differential-image-rest-and-shadow-write-isolation.md) | `M45` / `M48` / `M50` 写工具穿透对抗测试（L2） |
| **`C91`** | 双 Git 隔离与按代归零 / 跨代持久分离：业务主代码仓与进化工作 Git 物理分离；`EpochGitWorkspace` 检测到 `app_version` 或 `app_base_commit` 升级时，先归档旧世代再以新基线 `surface/` 初始化 **0 历史 Initial Commit**；元级经验库（含人工审批/驳回批注）、黄金回归集与可观测长期账本必须存于独立持久目录，换代零丢失 | **工程** | [D48](../decisions/D48-dual-git-epoch-reset-and-persistent-library.md) + `03` | `M48` / `M50` 真 Git 换代归零与经验持久 E2E（L2） |
| **`C92`** | 自包含可下载 Checkpoint 归档与防路径穿越：每个收敛 Checkpoint 均经 `CheckpointArchiver` 产出确定性 `.tar.gz` 归档（含 `manifest.json`、`surface/`、`patches/`、`eval_report.json`、`EVIDENCE.md`、`checksums.sha256`），防 TarSlip 路径穿越，并通过 `LeakageTripwire` 终检与 SHA-256 校验，下载后可直接 `git apply` 到同基线业务仓 | **工程** | [D52](../decisions/D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md) | `M46` / `M48` / `M50` 打包校验与真 `git apply` 回归（L2） |
| **`C93`** | 独立子仓库边界与零反向污染：`tidaltolabs-agent-evolve` 归属第 9 个独立子仓库 `TidaltoLabs/agent-evolve`（本地路径 `repos/agent-evolve`，第 10 个 PyPI 包，PEP 420 零 `__init__.py`；PyPI OIDC 发布信息待仓库建立后由用户添加），最小生产包（`protocol`/`llm`/`core`/`runtime`/`plugins`）顶层导入零加载 `tidaltolabs.agent_evolve` 与 `tidaltolabs.agent_eval` | **客观** | [D51](../decisions/D51-agent-evolve-package-placement-and-tableless-ports.md) + `C01` + `C56` | `M48` / `M49` 干净虚拟环境隔离共存与导入哨兵测试（L2） |
| **`C94`** | 差分镜像同源部署、预算熔断与全链路可观测：`Dockerfile.evolve` 以 `FROM <base-app-image>` 增量构建；Evolve Worker 独立进程运行，通过内部受鉴权 REST API 与主系统解耦；每次演进任务受 `EvolveBudgetGuard`（Token/USD/步数硬上限）约束，全生命周期写入 `EvolveRunStore` 供后台追踪三线收敛曲线、Diff 与一键下载 | **工程** | [D49](../decisions/D49-differential-image-rest-and-shadow-write-isolation.md) + [D52](../decisions/D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md) | `M44` / `M48` / `M50` 预算熔断与真 REST 闭环 E2E（L2/L3） |

---

## 二、模块划分与依赖方向（兼作并发写权 Shard 参考边界）

`v1.3.0` 将总仓从 8 个子仓库 / 12 个公开包（9 PyPI + 3 npm）扩展为 **9 个子仓库 / 13 个公开包（10 PyPI + 3 npm）**（继续坚持只聚合不合并）：新增第 9 个独立子仓库 `TidaltoLabs/agent-evolve`（本地路径 `repos/agent-evolve`，发行包 `tidaltolabs-agent-evolve`；PyPI OIDC Trusted Publisher 待远端仓库建立后由用户添加）。

```mermaid
flowchart TB
    subgraph L0["L0 契约、模型预算与 SQL 基座 (Wave 1 · M44)"]
        P["agent-protocol (Py + TS)<br/>runtimeKey / checkpointId / checkpointSha"]
        L["agent-llm<br/>EvolveBudgetGuard / BlindJudgeHelper"]
        S["safe-sql<br/>保持纯净零耦合"]
    end

    subgraph L1["L1 控制平面、无表运行时与无头前端 (Wave 2 · M45 / M46)"]
        C["agent-core (M45)<br/>SurfaceSpec / HarnessCheckpoint / SurfaceValidator<br/>ShadowWriteInterceptor / EVIDENCE_BOUNDARY"]
        R["agent-runtime 3 包 (M46a)<br/>CheckpointStore / CheckpointResolver / EvolveRunStore<br/>StaticDirectoryCheckpointStore / CheckpointArchiver<br/>Pin-on-Ingress / FastAPI 可观测与下载路由"]
        W["agent-web-core 2 包 (M46b)<br/>Evolve & Checkpoint 类型/客户端/三线收敛视图<br/>O2: 拆分 conversation-session.ts"]
    end

    subgraph L2["L2 插件、评测与独立离线自进化引擎 (Wave 3 · M47 / M48)"]
        PL["agent-plugins (M47)<br/>宿主参考适配器与工具契约导出"]
        EV["agent-eval (M47)<br/>runmark 双指纹 / None!=0 / BlindComparator<br/>LeakageTripwire / CanonicalTrajectory / ThreeSetGate"]
        EO["agent-evolve (M48 · 第 9 独立子仓 / 第 10 PyPI 包)<br/>EvolveTarget / RestTraceSource / EpochGitWorkspace<br/>ExperienceLibrary / INVxDOM Engine / EvolveWorker<br/>Dockerfile.evolve 模板"]
    end

    subgraph D["Demo 与总仓验收 (Wave 4 · M49 / M50)"]
        DM["agent-web-demo (M49)<br/>Checkpoint 切换栏 + 三线收敛曲线 + 一键下载样板"]
        KT["agent-kit (M49 / M50)<br/>SEAMS / MIGRATION / RELEASING / test:e2e / R08"]
    end

    P --> C & R & W & EV
    L --> C & EV & EO
    C --> R & PL & EV & EO
    R -. "REST 契约或可选进程内端口" .-> EO
    EV --> EO
    W --> DM
    EO -. "归档包 .tar.gz / git patch" .-> KT
```

| 仓库 / 包 | 并发写权 Shard | `v1.3.0` 归属里程碑 | 运行时硬依赖增量 |
| --- | --- | --- | --- |
| `agent-protocol`（Py + `@tidaltolabs/agent-protocol`） | `repos/agent-protocol/**` | `M44` | 零新增 |
| `agent-llm` | `repos/agent-llm/**` | `M44` | 零新增 |
| `safe-sql` | `repos/safe-sql/**` | `M44` | 零新增（仅兼容性与契约核验） |
| `agent-core` | `repos/agent-core/**` | `M45` | 零新增 |
| `agent-runtime`（3 包） | `repos/agent-runtime/**` | `M46a` | 零新增（主包保持零 ORM/Web 依赖） |
| `agent-web-core`（2 包） | `repos/agent-web-core/**` | `M46b` | 零新增 |
| `agent-plugins` + `agent-eval` | `repos/agent-plugins/packages/agent-eval/**`, `repos/agent-plugins/src/**` | `M47` | 零新增（保持 `agent-eval` 零 `agent-runtime` 硬依赖） |
| `tidaltolabs-agent-evolve`（第 9 独立子仓 `TidaltoLabs/agent-evolve`） | `repos/agent-evolve/**` | `M48` | 仅依赖 `agent-protocol`/`agent-llm`/`agent-core`/`agent-eval`/`httpx`（零 `sqlalchemy`/`fastapi` 硬依赖，可选 `[server]` extra 挂管理 API） |
| `agent-web-demo` + 总仓治理 | `repos/agent-web-demo/**`, `scripts/**`, `docs/**` | `M49` / `M50` | 对齐 `^1.3.0` |

---

## 三、进程、差分镜像部署与隔离模型

```mermaid
flowchart LR
    subgraph Serving["线上 Serving 工作负载 (纯净镜像 app:vX.Y.Z)"]
        API["业务主服务 + agent-core/runtime<br/>零 evolve/eval/git 依赖"]
        RODB[("只读从库 / 追溯表视图")]
        API -. "只读追溯" .-> RODB
    end

    subgraph Evolve["后台 Evolve 工作负载 (差分镜像 app-evolve:vX.Y.Z)"]
        IMG["FROM app:vX.Y.Z<br/>增量安装: tidaltolabs-agent-evolve + agent-eval + git"]
        WK["EvolveWorker (独立进程 + EvolveBudgetGuard)"]
        PRB["本地直跑 Probe<br/>强制挂 ShadowWriteInterceptor (order=0, fail_closed)"]
        MAPI["Evolve Admin REST API<br/>(Run Timeline / 三线曲线 / Diff / Approve·Reject / 下载)"]
        WK --> PRB
        WK --> MAPI
    end

    subgraph Storage["双区持久卷 (严禁混入业务主 Git)"]
        EP["Epoch 工作 Git (按 app_version 换代归零为 0 历史)<br/>+ 临时 runs/ 与归档包 archives/"]
        PERM["跨代持久卷<br/>library/ (经验库 R + 人工批注) / golden_eval/ / ledger"]
    end

    UI["后台可观测台 / 超管"]
    WK -- "受鉴权内部 REST API<br/>只读拉取脱敏 TraceCase" --> API
    RODB -. "脱敏导出" .-> API
    WK --> EP
    WK --> PERM
    UI -- "审阅 / 驳回 / 下载 .tar.gz / 灰度切换" --> MAPI
```

- **同源零漂移**：`app-evolve:vX.Y.Z` 基于 `FROM app:vX.Y.Z` 增量构建，与线上业务代码、依赖锁文件、`ToolRegistry` 100% 一致；线上主镜像零膨胀。
- **探针不反打线上 Serving**：Probe 直接在 Evolve 容器内部运行同源 Agent 代码，只读查询走只读副本或录播夹具，所有写/副作用工具一律被 `ShadowWriteInterceptor` 硬拦截（`C90`）。
- **独立限流配额**：Evolve Worker 的 LLM 调用独立绑定低优先级 `KeyedRouterPool` / `EvolveBudgetGuard`（`C94`），防止抢占线上 P99 延迟与 Token 配额。

---

## 四、数据模型（参考可选 DDL + 双区文件系统布局）

> [!IMPORTANT]
> **`agent-runtime` 与 `agent-evolve` 主包坚持无表微内核架构**（`C88` / `C93`）。以下 PostgreSQL DDL 仅为**可选参考契约**，供希望自建数据库持久化 `CheckpointStore`（启用超管灰度与热更）与 `EvolveRunStore` 的宿主直接复用；默认冷更新模式下宿主**零建表**。

```sql
-- 参考可选表 1：不可变 Checkpoint 版本系列（一经写入严禁原地 UPDATE bundle/content_sha256）
-- 隔离维度：runtime_key（按 Agent 运行时分系列）+ tenant_scope（默认 'global' 或具体租户 ID）
CREATE TABLE IF NOT EXISTS agent_harness_checkpoint (
    id                  BIGSERIAL PRIMARY KEY,
    runtime_key         VARCHAR(128) NOT NULL,               -- 所属 Agent 运行时标识，如 'bigdata-data'
    tenant_scope        VARCHAR(128) NOT NULL DEFAULT 'global', -- 租户隔离维度，全局共享写 'global'
    checkpoint_id       VARCHAR(128) NOT NULL,               -- 版本标识，如 'ckpt_20261229_001'
    parent_id           VARCHAR(128),                        -- 血缘父版本 ID，用于 Diff 与回滚
    app_version         VARCHAR(64)  NOT NULL,               -- 锚定的业务发版版本，防跨大版本误用
    app_base_commit     VARCHAR(64)  NOT NULL,               -- 锚定的业务主仓 Commit SHA
    min_code_version    VARCHAR(64)  NOT NULL,               -- 依赖的宿主工具契约最低版本
    content_sha256      CHAR(64)     NOT NULL,               -- bundle 规范化 JSON 的 SHA-256 指纹
    status              VARCHAR(32)  NOT NULL                -- draft | eval_passed | canary | active | rejected | archived
                        CHECK (status IN ('draft','eval_passed','canary','active','rejected','archived')),
    origin              VARCHAR(32)  NOT NULL                -- manual | harness2_evolve
                        CHECK (origin IN ('manual','harness2_evolve')),
    evolve_run_id       VARCHAR(128),                        -- 关联演进运行 ID（人工创建时为 NULL）
    bundle_json         JSONB        NOT NULL,               -- 纯声明式资产（严禁可执行代码，见 C86）
    eval_summary_json   JSONB,                               -- 三集（诊断/回归/Holdout）得分摘要
    archive_uri         VARCHAR(512),                        -- 对应 .tar.gz 归档包存储 URI
    review_note         TEXT,                                -- 人工审批/驳回批注（驳回时回流经验库 R）
    reviewed_by         VARCHAR(128),
    reviewed_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 唯一索引：同一运行时与租户域下 checkpoint_id 唯一，保证不可变版本寻址确定性
CREATE UNIQUE INDEX IF NOT EXISTS uq_agent_ckpt_series_id
    ON agent_harness_checkpoint (runtime_key, tenant_scope, checkpoint_id);

-- 检索索引：按状态与创建时间列出版本谱系树
CREATE INDEX IF NOT EXISTS idx_agent_ckpt_status_created
    ON agent_harness_checkpoint (runtime_key, tenant_scope, status, created_at DESC);


-- 参考可选表 2：运行时路由与灰度指针（每个运行时+租户域唯一一行）
CREATE TABLE IF NOT EXISTS agent_runtime_routing_policy (
    runtime_key          VARCHAR(128) NOT NULL,
    tenant_scope         VARCHAR(128) NOT NULL DEFAULT 'global',
    active_checkpoint_id VARCHAR(128) NOT NULL,              -- 全量普通用户默认稳定基线
    canary_rules_json    JSONB        NOT NULL DEFAULT '[]'::jsonb, -- 超管/白名单/百分比灰度规则
    updated_by           VARCHAR(128),
    updated_at           TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (runtime_key, tenant_scope)
);


-- 参考可选表 3：Harness² 演进任务可观测账本（跨代持久化）
CREATE TABLE IF NOT EXISTS agent_evolve_run (
    evolve_run_id       VARCHAR(128) PRIMARY KEY,            -- 演进运行唯一 ID
    runtime_key         VARCHAR(128) NOT NULL,               -- 目标运行时
    tenant_scope        VARCHAR(128) NOT NULL DEFAULT 'global',
    app_version         VARCHAR(64)  NOT NULL,               -- 所属世代 Epoch 版本
    app_base_commit     VARCHAR(64)  NOT NULL,
    trigger_source      VARCHAR(32)  NOT NULL,               -- schedule | badcase_threshold | manual
    stage               VARCHAR(32)  NOT NULL                -- collecting | diagnosing | probing | composing | eval_gating | awaiting_review | promoted | rejected | budget_exceeded | failed
                        CHECK (stage IN ('collecting','diagnosing','probing','composing','eval_gating','awaiting_review','promoted','rejected','budget_exceeded','failed')),
    base_checkpoint_id  VARCHAR(128),
    result_checkpoint_id VARCHAR(128),
    dataset_sha256      CHAR(64),                            -- 脱敏追溯样本快照指纹
    diag_score          NUMERIC(8,4),                        -- 诊断集得分（三线收敛曲线之一）
    regression_score    NUMERIC(8,4),                        -- 全量回归集得分（硬红线 0 退化）
    holdout_score       NUMERIC(8,4),                        -- 隐藏留出集得分（防过拟合核心指标）
    tool_error_rate     NUMERIC(6,4),
    avg_steps           NUMERIC(8,2),
    prompt_chars        INTEGER,                             -- 常驻文本字符数（监控熵增）
    tokens_used         BIGINT       NOT NULL DEFAULT 0,
    cost_usd            NUMERIC(12,6) NOT NULL DEFAULT 0,
    error_message       TEXT,
    started_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    finished_at         TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_agent_evolve_run_series_time
    ON agent_evolve_run (runtime_key, tenant_scope, app_version, started_at DESC);
```

### 双区文件系统与归档包布局

```text
<evolve_data_root>/
├── epoch_git/<runtime_key>/              # 当前代 0 历史工作 Git（换代归档后重建，见 C91）
│   ├── manifest.yaml                     # app_version / app_base_commit / SurfaceSpec 快照
│   ├── surface/                          # 受控声明式资产树（omitted-is-inherited）
│   ├── patches/                          # 可选代码级守卫建议补丁（标准 git apply 格式）
│   └── eval_reports/                     # 对应三集差分报告
├── archives/<runtime_key>/<epoch>/       # 归档的旧代工作 Git + 可下载 ckpt_*.tar.gz（见 C92）
├── scratch/<evolve_run_id>/              # 临时脱敏快照、Probe 轨迹、runmark 缓存（可清理）
└── persistent/<runtime_key>/             # 跨代持久化区（换代绝不清零，见 C91）
    ├── library/<domain>/                 # 元级经验库 R（EXPERIENCE.md + 人工批注 + INDEX.md）
    └── golden_eval/                      # 永久防回归黄金集 + 隐藏 Holdout 集
```

归档包 `ckpt_<runtime_key>_<checkpoint_id>.tar.gz` 固定包含 6 项：`manifest.json`、`surface/`、`patches/`、`eval_report.json`、`EVIDENCE.md`、`checksums.sha256`（打包与解包均校验路径安全防 TarSlip）。

---

## 五、接口与协议契约

| 归属包 | 契约 / 类名 | 输入 / 输出 | 失败与降级语义 |
| --- | --- | --- | --- |
| `agent-protocol` | `DecisionTelemetry` / `Snapshot` / `SseEventFrame` 可选字段 | 新增 `runtimeKey`、`checkpointId`、`checkpointSha`（均 `Optional[str] = None`） | 未传时 `exclude_none=True` 输出与 `v1.2.0` 完全一致（`C85`） |
| `agent-llm` | `EvolveBudgetGuard` | `max_tokens`、`max_usd`、`max_calls`、`record(usage)` | 超阈值立即抛 `BudgetExceededError`，终止本轮后台演进并标记 `budget_exceeded`（`C94`） |
| `agent-core` | `SurfaceSpec`（不可变 `dataclass(frozen=True, kw_only=True)`） | `runtime_key`、`always_on_keys`、`always_on_max_chars`、`read_allowlist`、`editable_surface`、`frozen_tools`、`max_risk_ceiling`、`leak_globs` | `read_allowlist` 或 `editable_surface` 含 `..` / 绝对路径时构造期直接抛 `ValueError`（`C87`） |
| `agent-core` | `HarnessCheckpoint`（不可变 `dataclass(frozen=True, kw_only=True)`） | 元数据（`runtime_key`/`checkpoint_id`/`parent_id`/`app_version`/`app_base_commit`/`content_sha256`/`status`/`origin`）+ `bundle` | 提供 `compute_content_sha256()` 规范化摘要；禁止包含可执行脚本字段（`C86`） |
| `agent-core` | `SurfaceValidator.validate(spec, bundle, registry)` | 返回 `SurfaceValidationReport(ok, issues, stats)`（含预算余量与死权重 Skill 列表） | 检出越权放宽、超预算、悬空工具/脚本引用、死权重 Skill 或泄密标记时返回结构化可操作错误文本（供重试修正，`C86`/`C87`） |
| `agent-core` | `ShadowWriteInterceptor`（`BeforeToolHook`, `order=0`, `failure_policy="fail_closed"`） | 仅放行 `ToolRiskLevel.READ`；其余工具记录 `ShadowCallRecord` 并返回确定性模拟 `ToolShortCircuit` | 无法判定风险等级时默认 Fail-Closed 拦截（`C90`） |
| `agent-runtime` | `CheckpointStore` / `CheckpointResolver`（`Protocol`） | `get` / `put` / `get_routing` / `set_routing` / `resolve(runtime_key, ctx, explicit_id=None)` | 默认实现 `StaticDirectoryCheckpointStore`；存储故障时回落 `builtin_fallback`；非超管传 `explicit_id` 抛 403 `CheckpointAccessError`（`C88`） |
| `agent-runtime` | `EvolveRunStore`（`Protocol`）+ `CheckpointArchiver` | 记录演进阶段、三集分数、Token/USD 账本；`pack(dir, out)` / `verify(archive)` | 默认内置 `InMemoryEvolveRunStore`；解包遇 `..`、绝对路径或 symlink 立即拒绝防 TarSlip（`C92`） |
| `agent-runtime-fastapi` | 可选管理路由（`include_evolve_admin=False` 默认关闭） | `/checkpoints`、`/checkpoints/{id}/download`、`/checkpoints/{id}/review`、`/routing`、`/evolve/runs` | 强制走宿主传入的 `admin_auth_dependency`，默认不开启以保护存量宿主（`C88`/`C92`/`C94`） |
| `agent-eval` | `runmark` / `BlindComparator` / `LeakageTripwire` / `CanonicalTrajectoryRenderer` / `ThreeSetGate` | 双指纹原子标记、`None != 0` 评审隔离、反序洗牌盲选、泄密词扫描、`obs_trunc >= 10_000`、`ThreeSetGate.evaluate(diag, reg, holdout)` | 任一 `LeakageTripwire` 命中硬抛 `LeakageError`；回归集退化或 Holdout 低于容差一律判 `gate_passed=False`（`C87`/`C89`） |
| `agent-evolve` | `EvolveTarget` / `RestTraceSource` / `EpochGitWorkspace` / `ExperienceLibrary` / `EvolveEngine` | 对接宿主受鉴权 REST Trace、维护 0 历史工作 Git 与跨代经验库、执行 `INV × DOM` 诊断→Probe→Compose→三集门禁→Archive | 换代先归档旧工作 Git；`Review` 驳回原因必写入跨代 `library/`；任何异常绝不写入主业务仓（`C91`–`C94`） |

---

## 六、关键流程

### 6.1 运行时 Pin-on-Ingress 与超管灰度切换流程

```mermaid
sequenceDiagram
    participant U as "用户 / 超管"
    participant RT as "agent-runtime (Coordinator / Runner)"
    participant RS as "CheckpointResolver"
    participant ST as "CheckpointStore (默认 Static / 可选 DB)"
    participant K as "agent-core (ReconcileLoopKernel)"

    U->>RT: "发起 Turn (可选携带 explicit_checkpoint_id)"
    RT->>RS: "resolve(runtime_key, user_ctx, explicit_id)"
    alt "携带 explicit_id 但非超管"
        RS-->>RT: "抛 CheckpointAccessError (403)"
        RT-->>U: "拒绝越权覆盖"
    else "合法解析"
        RS->>ST: "读取 routing_policy 与对应 Checkpoint"
        ST-->>RS: "返回不可变 HarnessCheckpoint (故障则回落 builtin_fallback)"
        RS-->>RT: "返回已校验视图 (经租约缓存池)"
    end
    RT->>RT: "Pin-on-Ingress: 写入 RunMeta.metadata 与 TurnSnapshot"
    RT->>K: "执行 Turn (全程锁定同一 checkpoint_id + sha256)"
    Note over RT,ST: "即使此时后台热更 active 指针，本轮在途与 HITL 恢复仍锁定原版本"
    K-->>U: "SSE 流式输出 (Telemetry 附 runtimeKey/checkpointId/checkpointSha)"
```

### 6.2 后台 Epoch 0 历史演进与人工闭环流程

```mermaid
flowchart TB
    Start["差分镜像 EvolveWorker 启动"] --> Check{"检测 app_version / base_commit 变化?"}
    Check -- "是 (新发版)" --> Arch["归档旧代 Epoch 工作 Git 至 archives/"]
    Arch --> Init["以新基线 surface/ 初始化 0 历史 Initial Commit"]
    Check -- "否 (同代)" --> Pull["通过内部受鉴权 REST 拉取新增脱敏 TraceCase"]
    Init --> Pull
    Pull --> Clean["LeakageTripwire 清洗 + 切分诊断集/回归集/Holdout"]
    Clean --> Diag["载入跨代经验库 R -> INV x DOM 双维提案 (受 read_allowlist 限制)"]
    Diag --> Probe["本地直跑 Probe (ShadowWriteInterceptor 硬拦写工具) + EvolveBudgetGuard"]
    Probe --> Gate["SurfaceValidator + ThreeSetGate (诊断提升 & 回归 0 退化 & Holdout 守住)"]
    Gate -- "未通过" --> RejectAuto["记录轨迹并丢弃草稿 (scratch/ 可清理，不污染工作 Git)"]
    Gate -- "通过" --> Commit["在 Epoch 工作 Git 提交干净 Checkpoint + 打包 .tar.gz"]
    Commit --> Review["后台可观测台等待人工核验 (三线收敛曲线 + Diff + 因果证据)"]
    Review -- "驳回 (附批注)" --> FeedBack["驳回原因写入跨代经验库 R"]
    Review -- "通过 (冷更新)" --> Download["一键下载 .tar.gz -> 人工合入业务主仓发版 -> 开启下一代 0 历史 Epoch"]
    Review -- "通过 (可选热更新)" --> Promote["写入宿主 DB CheckpointStore -> 超管灰度 -> Promote Active"]
```

---

## 七、明确不做（架构级）

1. **禁止在在线用户请求路径运行 Harness² 递归**：`Propose–Probe–Compose` 仅在后台独立 Evolve Worker 异步执行（参见 [03](../research/03-harness2-paper-deep-reading.md) §四）。
2. **禁止线上热执行 LLM 生成的 Python 脚本或 Hook 代码**：可执行变更一律以 `.patch` 形式随归档包交付，走业务主仓人工 Code Review 与冷更新发版（`C86`）。
3. **禁止 Evolve Worker 直连生产主库或真实触发写工具**：只能经受鉴权只读 REST 拉取脱敏 Trace，Probe 强制 Fail-Closed 拦截非只读工具（`C90`）。
4. **禁止将脱敏原始业务数据或 API 密钥写入任何 Git 仓**：数据快照仅存于隔离 `scratch/` 与跨代评测卷，且经过 `LeakageTripwire` 扫描（`C87`）。
5. **禁止 `agent-core` / `agent-runtime` 反向依赖 `agent-evolve` 或 `agent-eval`**：严格维持单向拓扑与 PEP 420 零污染（`C93`）。

---

## 八、校准记录

> 本节用于实施阶段追加演进，禁止直接覆盖前文已编号约束。

- `draft-v1`（`2026-12-29`）：基于 `agent-kit v1.2.0` GA（`base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9`）初始定稿。待 `M49` 真实宿主 PoC（`Q1`–`Q4`）完成后按实测结果追加 `v1.3` 校准节。
- `symbol-sync`（`2026-12-29`）：按 [R08 双轮红队盲审报告](../reviews/R08-v1-3-redteam-audit.md)（P2-10）修正本文残留的两个旧符号名：`ToolRiskLevel.READ_ONLY` → `ToolRiskLevel.READ`（见 `agent_core/policy.py`）、`TurnTelemetry` → `DecisionTelemetry`（见 `agent_protocol/tasks.py`）；全部 9 仓本地候选已通过 R08 第二轮独立盲审（**PASS · P0=0, P1=0**），真模型 `Q1`–`Q4` PoC 探针待用户确认后执行。

---

## 九、`v1.3.0-rc.2` 真实宿主接入校准演进

基于 `v1.3.0-rc.1` 上线后寰汐与数据中台两份只读接入审查的真实宿主反馈，本轮 `v1.3.0-rc.2` 本地候选（已通过 [R09 双轮红队盲审](../reviews/R09-v1-3-rc2-redteam-audit.md) **`PASS · P0=0, P1=0`**）完成以下 6 项架构校准，保持对 `v1.2.0` GA 零破坏与对 `agent-runtime` 零反向依赖边界不变：

1. **无 Coordinator 管理面解耦**：拆出独立 `create_evolve_admin_router`（`EvolveAdminHandlers`）与 `create_evolve_worker_router`（`EvolveWorkerHandlers`，强制独立 `worker_auth_dependency`），管理后台与控制面无需实例化在线对话 `TurnLifecycleCoordinator` 即可独立挂载，并配套独立 `MetaData` 的 3 表 SQLAlchemy 适配器（`MappedSqlCheckpointStore` / `MappedSqlEvolveRunStore` 及默认薄封装）与前端轻量 `CheckpointAdminClient`。
2. **对象存储无状态归档**：抽象 `CheckpointArchiveStorage` 窄端口，在 `LocalFsCheckpointArchiveStorage` 之外提供 `ObjectStorageCheckpointArchiveAdapter`（流式读取与 SHA-256 校验、防越界 `prefix`/空 `bucket`/symlink 逃逸），支撑多 Pod 无共享本地盘部署与安全只读 `/inspection` 预览。
3. **离线录播回放与细粒度 `READ` 工具收紧**：`ShadowWriteInterceptor`（硬锁 `order=0`）增设仅收紧参数 `deny_tools` 与 `deny_predicate`（异常/非法返回一律 Fail-Closed）；新增 `ToolRecordReplayInterceptor`（硬锁 `order=1`）与 `ToolReplayFixture` 支撑离线无副作用确定性回放；`SurfaceSpec` 增加 `hook_param_bounds` 参数区间约束。
4. **审批与路由状态解耦**：`CheckpointStatus` 扩展 `approved` 态（7 态模型），默认 `approve -> approved` 而非直接上线 `active`；门禁失败（含顶层与嵌套 `gate_verdict.passed`）拦截为 HTTP 409 除非显式 `forceOverride` + 非空 `reason`；`PUT /routing` 强制拦截 `draft`/`rejected`/`archived` 等非可路由状态（`activeCheckpointId` 与全部 `canaryRules` 一视同仁）。
5. **Worker 与控制面双向闭环及 `overfit_suspected` 持久化**：打通 `POST /internal/evolve/runs`、`POST /internal/evolve/checkpoints` 与 `GET /internal/evolve/reviews` 双向闭环（含全量分页游标防淹没、终态不可变与跨运行时/租户归属冲突 409）；`overfit_suspected` 与 `eval_summary` 正式落入 `EvolveRunRecord` 及 `agent_evolve_run` 物理表，确保拒收态过拟合结论权威可追溯。同时补齐 `AsyncTaskRecord` 可选溯源三字段、`checkpoint_pinning` / `verify_pinned_checkpoint`、`CanaryRoutingRule.allow_attributes` 与全链路 `tenant_scope` 隔离。
6. **明确延后项（留后续版本按实证需求推进）**：
   - `ExperienceLibrary` 与 `TraceCursorStore` 的远程对象存储 / DB 端口抽象（当前仍基于受控持久卷 + `FileTraceCursorStore` 原子写入）；
   - `ToolRiskPolicy.risk_ceiling` 与 `role_extractor` 等宿主细粒度策略扩展端口。
