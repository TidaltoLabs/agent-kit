---
title: M46 · 无表 Checkpoint/Evolve 窄端口、可下载归档、FastAPI 路由与前端可观测视图
type: milestone
status: candidate-verified
milestone: M46
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[D47-code-spine-vs-checkpoint-bundle-and-static-first]]"
  - "[[D51-agent-evolve-package-placement-and-tableless-ports]]"
  - "[[D52-three-set-eval-gate-human-signoff-and-downloadable-archive]]"
---

# M46 · 无表 Checkpoint/Evolve 窄端口、可下载归档、FastAPI 路由与前端可观测视图

> **并行批次**：`v1.3 · Wave 2B/2C`——拆分为 `M46b`（`agent-web-core`，仅依赖 `M44`，可与 `M45` 并行）与 `M46a`（`agent-runtime` 3 包，依赖 `M44` + `M45`）。

## 一、目标与设定点

在严守 `agent-runtime` 无表微内核原则下，交付 `CheckpointStore`、`CheckpointResolver`、`EvolveRunStore` 窄端口（默认内置 `StaticDirectoryCheckpointStore` 与 `builtin_fallback`）、`Pin-on-Ingress` 全链路版本锁定（保护在途 Turn 与多轮 HITL 恢复）、防 TarSlip 的 `CheckpointArchiver`（`.tar.gz` 打包校验与一键下载），以及默认关闭的可选 FastAPI 管理路由；同时在 `agent-web-core` 补齐演进可观测客户端/归约视图并顺手收口 `O2`（拆分 `conversation-session.ts`）。

- **关联约束 / 决策**：`C88`、`C92`、`C94` / `D47`、`D51`、`D52`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-runtime` 主包引入 SQLAlchemy/Redis 强依赖或自动建表逻辑（`A12` §四 DDL 仅为可选参考契约）；
  - 不默认开启 FastAPI 演进管理路由（`include_evolve_admin=False` 默认值保护存量宿主零新增暴露面）；
  - 不在 `agent-web-core` 封装 Vue/React UI 组件（UI 样板归 `M49` 的 `agent-web-demo`）。
- **止损条件（Kill Criteria）**：若 Pin-on-Ingress 锁定导致现有 HITL 多轮恢复契约回归且在 2 轮内无法兼容修复，则先保留 `RunMeta.metadata` 只读打标并熔断上报，严禁带病放行半路热切。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M46b` 仅依赖 `M44`；`M46a` 依赖 `M44`、`M45`。
- **独占写权路径（Shard）**：
  - `M46a`：`repos/agent-runtime/**`（主包 + `agent-runtime-fastapi` + `agent-runtime-sqlalchemy`）
  - `M46b`：`repos/agent-web-core/**`（`@tidaltolabs/agent-client` + `@tidaltolabs/agent-state`）
- **默认只读共享边界**：其他 6 个子仓、`docs/architecture/A12*`、`ROADMAP.md`、索引 `README.md`。
- **观察项顺手闭合**：`O2` — `conversation-session.ts`（当前 779 LOC）按职责自然拆分至 `< 500 LOC`。

## 四、交付物

- [ ] **`M46a` · `agent-runtime` 无表微内核（主包）**：
  - 新增 `checkpoint_ports.py`：`CheckpointStore`、`CheckpointResolver`、`EvolveRunStore` 协议、`RuntimeRoutingPolicy`、`CheckpointAccessError(403)`；
  - 内置零 DB 默认实现：`StaticDirectoryCheckpointStore`、`InMemoryCheckpointStore`、`InMemoryEvolveRunStore` 及有界租约缓存池（复用 `KeyedRouterPool` 租约计数思想，支持无锁热切与回滚）；
  - 在 `TurnRunner` / `TurnLifecycleCoordinator` 落地 **Pin-on-Ingress**：入口解析并校验超管显式 `checkpoint_id`（普通用户传 `explicit_id` 拒 403），将 `runtime_key`、`checkpoint_id`、`checkpoint_sha` 焊死在 `RunMeta.metadata`、`TurnSnapshot` 与 `done.telemetry`；故障时自动回落 `builtin_fallback`；
  - 新增 `checkpoint_archive.py`（`CheckpointArchiver`）：生成与校验确定性 `.tar.gz`（固定 6 项：`manifest.json`、`surface/`、`patches/`、`eval_report.json`、`EVIDENCE.md`、`checksums.sha256`），严格拦截 `..`、绝对路径、符号链接防 TarSlip，导出前必过 SHA-256 与声明式净化校验；
  - 在 `agent_runtime.testing` 增补 `verify_checkpoint_store_contract()` 与 `verify_evolve_run_store_contract()` 窄端口契约自检器。
- [ ] **`M46a` · `agent-runtime-fastapi`（默认关闭）**：
  - 在 `AgentRuntimeHandlers` / `create_fastapi_router` 新增 `include_evolve_admin: bool = False`、`checkpoint_store`、`evolve_run_store`、`admin_auth_dependency` 与 `checkpoint_archiver` 可选参数；
  - 开启时挂载受 `admin_auth_dependency` 保护的 5 类管理端点：`GET /checkpoints`、`GET /checkpoints/{id}/download`、`POST /checkpoints/{id}/review`、`GET/PUT /routing`、`GET /evolve/runs`（含 `Content-Disposition: attachment` 安全下载头与防路径穿越）。
- [ ] **`M46a` · `agent-runtime-sqlalchemy`**：
  - 提供可选参考实现与契约单测，确保不破坏既有 7 表与三模式自有表适配（`C57`/`C63`）。
- [ ] **`M46b` · `agent-web-core`**：
  - `@tidaltolabs/agent-client`：新增受 401 单飞保护的 Checkpoint 与演进可观测 API 方法（列表、切换路由、审阅提交、Blob 下载归档包、`evolve/runs` 查询）；
  - `@tidaltolabs/agent-state`：新增 `CheckpointSeriesState` 与三线收敛曲线数据归一化纯函数（`diagScore` / `regressionScore` / `holdoutScore`），识别并透传 `runtimeKey`/`checkpointId`/`checkpointSha`；
  - 收口 `O2`：将 `conversation-session.ts` 按职责拆分为内聚子模块，单文件 `< 500 LOC` 且对外导出零破坏。

## 五、机验 Eval 契约（核心门禁）

- **L1（确定性单测 / 类型 / Lint）**：Py 3 包 `pytest`/`ruff`/`mypy` 与 TS 2 包 `verify` 全绿；
- **L2（并发热切、越权与 TarSlip 对抗）**：并发热切 `active_checkpoint_id` 期间在途 Turn 与 HITL 恢复 100% 保持原 `checkpoint_id`；非超管传 `explicit_id` 必返 `403`；构造含 `../evil` 与 symlink 的恶意 `.tar.gz` 必被 `CheckpointArchiver.verify()` 拒绝。

```eval-manifest
version: 1
milestone: M46
checks:
  - id: m46-runtime-all
    level: L1
    cmd: "uv run --directory repos/agent-runtime pytest && uv run --directory repos/agent-runtime ruff check src packages tests && uv run --directory repos/agent-runtime mypy src packages/agent-runtime-fastapi/src packages/agent-runtime-sqlalchemy/src"
    expect_exit: 0
  - id: m46-runtime-tableless
    level: L2
    cmd: "uv run --directory repos/agent-runtime python -c \"import sys, tidaltolabs.agent_runtime; assert not any(m.startswith(('sqlalchemy','fastapi')) for m in sys.modules)\""
    expect_exit: 0
  - id: m46-webcore
    level: L1
    cmd: "pnpm --dir repos/agent-web-core run verify"
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：默认无强制 DDL；可选参考 PG DDL 已固化于 [A12](../architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md) §四（宿主按需启用）。
- **已知风险**：租约缓存池若未在异常取消（`CancelledError`）分支归还租约，会导致旧版本永久滞留内存；必须在 `try/finally` 内严格成对 `acquire/release` 并配单测覆盖取消路径。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. 出现必须向 `agent-runtime` 主包新增 ORM/Web 依赖的情况 → 停机上报；
  3. 发现普通用户可绕过鉴权覆盖 Checkpoint 或触发 TarSlip → 停机上报；
  4. 触及非目标（强推统一数据库表迁移） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-runtime` `db7290b` / `agent-web-core` `de3995d` | 修复 P1-04/05/06/07/08 + P2-1/2/3/4/5/6/7/8；`CanaryRoutingRule` 与 `CheckpointIntegrityError` 已对齐 | `runtime` 3 包 `pytest`/`ruff`/`mypy` + `web-core` `check` + R08 探针 | `0` | 主包 120 passed / `fastapi` 29 passed / `sqlalchemy` 53 passed / `web-core` 125 passed（Lines `94.9%`）；`O2` 已收口；0 P0 / 0 P1 | 生产宿主建议显式配置 `archive_base_dir`；其余低危 P2 见 [R08](../reviews/R08-v1-3-redteam-audit.md) |
