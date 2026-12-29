---
title: M50 · 真跨仓 E2E、9 子仓 / 13 包隔离共存、R08 红队盲审与 v1.3.0-rc.1 收口
type: milestone
status: candidate-verified
milestone: M50
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[M44-l0-checkpoint-telemetry-blind-judge-and-budget-guard]]"
  - "[[M45-core-surface-spec-checkpoint-validator-and-shadow-write]]"
  - "[[M46-runtime-checkpoint-evolve-ports-api-and-webcore-observability]]"
  - "[[M47-eval-five-pack-and-three-set-anti-overfit-gate]]"
  - "[[M48-agent-evolve-engine-epoch-git-library-and-diff-image]]"
  - "[[M49-demo-observability-poc-probes-and-tooling-alignment]]"
---

# M50 · 真跨仓 E2E、9 子仓 / 13 包隔离共存、4 路红队盲审（`R08`）与 `v1.3.0-rc.1` 收口

> **并行批次**：`v1.3 · Wave 4B`（依赖 `M44`–`M49`；`v1.3.0-rc.1` 发版前终局守门）。

## 一、目标与设定点

完成 `v1.3.0` 全链路真实集成验收：在 `pnpm run test:e2e` 新增零 `mockFetch` 的 Evolve 端到端闭环（受鉴权 REST 拉取 Trace → 0 历史工作 Git → `ShadowWriteInterceptor` 硬拦写工具 → 三集门禁 → `.tar.gz` 归档下载与 `git apply` → 换代归零且经验库保留），在干净隔离虚拟环境验证全部 **9 子仓 / 13 个公开包（10 PyPI + 3 npm）** PEP 420 零遮蔽共存与最小生产包零反向污染，并拉起全新 4 路只读红队子代理完成 **`R08`** 交叉盲审（**0 P0 / 0 P1**），收口全 9 仓锁步 `v1.3.0-rc.1` 本地就绪状态等待人工拍板发版。

- **关联约束 / 决策**：`C85`–`C94` / `D47`–`D52`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 未获用户明确拍板前，禁止向任何远端仓库推送 `v1.3.0-rc.1` Tag 或发布 PyPI/npm；
  - 不跳过既有 `v1.2.0` 的全部真跨仓 E2E 与真容器（Redis 7 + PG 16）回归门禁。
- **止损条件（Kill Criteria）**：若 `R08` 复审出现任何 P0 安全漏洞（如写工具穿透、TarSlip、泄密绕过、越权热切）或 P1 契约断链，立即冻结发版窗口，逐项修复并二次盲审达 `0 P0 / 0 P1` 后方可提交发版审批。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M44`–`M49` 全部验收绿灯。
- **独占写权路径（Shard）**：总仓 `docs/reviews/R08-v1-3-redteam-audit.md`、总仓 `tests/e2e`（新增 Evolve E2E 用例）、`CHANGELOG.md`、`ROADMAP.md`、`docs/COMPATIBILITY.md` 与单点消费 `.eng-pending/*`。
- **默认只读共享边界**：所有已完成子仓源码（若 `R08` 检出 P0/P1 则回退授权对应子仓修补）。

## 四、交付物

- [ ] **真跨仓 Evolve 闭环 E2E 套件（零 `mockFetch`）**：
  - 启动真实 FastAPI 宿主桩（含内部受鉴权只读 Trace REST + 模拟写工具）与 `EvolveWorker`，完整跑通：① REST 拉取脱敏 Trace；② 换代检测归档旧代并生成 `git rev-list --count HEAD == 1` 的 0 历史新起点；③ Probe 强制拦截非只读工具；④ `ThreeSetGate` 准确阻断回归/过拟合用例、放行真收敛用例；⑤ 产出 `.tar.gz` 经 HTTP 下载、校验 SHA-256、防 TarSlip 检验及 `git apply --check` 通过；⑥ 模拟人工驳回并验证跨代换版后 `persistent/library/` 仍完整保留该驳回批注；⑦ 并发热切 `active_checkpoint_id` 验证 Pin-on-Ingress 不中途换脑子。
- [ ] **9 子仓 / 13 包（10 PyPI + 3 npm）隔离共存与导入哨兵验证**：
  - 在全新临时虚拟环境安装全部 10 个本地构建 wheel，校验 `tidaltolabs.__file__ is None`（PEP 420 原生命名空间）；
  - 在仅安装最小生产 5 包的干净环境验证 `tidaltolabs.agent_evolve` / `tidaltolabs.agent_eval` / `sqlalchemy` / `fastapi` 均未被意外导入。
- [ ] **全新 4 路只读红队盲审报告 `docs/reviews/R08-v1-3-redteam-audit.md`**：
  - 分 4 路对抗审查：① 协议零 diff 与 Pin-on-Ingress/越权；② `SurfaceValidator` / `ShadowWriteInterceptor` / `LeakageTripwire` 安全红队；③ `EpochGitWorkspace` / `CheckpointArchiver`（TarSlip/`git apply`）/ 并发与预算熔断；④ `agent-eval` 三集门禁 / 依赖边界与文档一致性；
  - 达到 **0 P0 / 0 P1** 并附完整证据输出。
- [ ] **单点整合收口与发版就绪清单**：
  - 消费 `.eng-pending/`，刷新 `ROADMAP.md`、`CHANGELOG.md`、`docs/COMPATIBILITY.md` 与 `docs/architecture/A12` 校准节；
  - 输出包含 9 子仓 / 10 PyPI（含新增独立仓库 `TidaltoLabs/agent-evolve` 的 `tidaltolabs-agent-evolve` OIDC 检查提示，待仓库建立后由用户添加）+ 3 npm 锁步拓扑发版步骤清单，呈交用户最终拍板。

## 五、机验 Eval 契约（核心门禁）

- **L2（跨仓契约 / 隔离 / E2E）**：`status`、`version-matrix --strict`、`contract-check`、既有 + 新增 `test:e2e` 与 `git diff --check` 全绿；
- **L3（真实基础设施容器门禁）**：真 Redis 7 + 真 PG 16 容器 `test:e2e:infra` 全绿（无回归）；
- **L4（独立红队盲审）**：4 路只读红队 `R08` 结论 **`PASS（0 P0 / 0 P1）`**。

```eval-manifest
version: 1
milestone: M50
checks:
  - id: m50-status-matrix-contract
    level: L2
    cmd: "node scripts/status.mjs && node scripts/version-matrix.mjs --strict && node scripts/contract-check.mjs && git diff --check"
    expect_exit: 0
  - id: m50-e2e-full
    level: L2
    cmd: "pnpm run test:e2e"
    expect_exit: 0
  - id: m50-e2e-infra
    level: L3
    cmd: "pnpm run test:e2e:infra"
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：无新增强制 DDL；若 `M49`/`M50` 期间发现 `A12` §四 参考 DDL 缺陷，通过追加校准节同步修订。
- **已知风险**：`tidaltolabs-agent-evolve` 为独立新仓库 `TidaltoLabs/agent-evolve` 首次发布的新 PyPI 包，正式推 Tag 前必须待仓库建立后由用户在 PyPI 后台完成 OIDC Trusted Publisher 绑定，避免发布流水线 403。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. `R08` 发现 P0 安全缺陷或客观约束不成立 → 停机上报并冻结发版；
  3. 发现未授权改动宿主机环境或跳过门禁直接发版风险 → 立即熔断；
  4. 未获用户当轮确认前严禁执行 `git push` 或打发版 Tag。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 一轮盲审 | 2026-12-29 | 总仓 `e061e2d` | 4 路只读红队对抗盲审触发止损 | 4 路独立只读复现 | — | **FAIL**：`P0=0, P1=14 + P1-15, P2=27`（详见 [R08](../reviews/R08-v1-3-redteam-audit.md)） | 冻结发版，全量按仓修复 |
| R08 二轮复审 | 2026-12-29 | 总仓 `18f1915`（9 子仓最新 SHA 见 [COMPATIBILITY.md](../COMPATIBILITY.md)） | 14 项 P1 + 关键 P2 实跑探针全通过；P1-15 门禁就绪 | `status` + `version-matrix --strict` + `contract-check` + `test_v13_evolve_e2e.py`（10 `.whl` + 最小 5 包隔离） | `0` | **PASS**：`P0=0, P1=0`；13 个本地产物（10 `.whl` + 3 `.tgz`）就绪（此前 Docker Redis 7 + PG 16 基线 `14/14 PASS`） | **待用户确认 / 外部动作**：① 建远端仓 `TidaltoLabs/agent-evolve` 并写 `.gitmodules`；② 绑 PyPI OIDC；③ 确认 `Q1`–`Q4` PoC；④ 锁步升版 `v1.3.0-rc.1`、刷 `uv.lock`、推送打 Tag |
