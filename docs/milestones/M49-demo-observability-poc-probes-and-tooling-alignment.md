---
title: M49 · Demo 可观测样板、真实宿主 PoC 探针（Q1-Q4）与总仓治理对齐
type: milestone
status: partial-candidate-verified
milestone: M49
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
  - "[[D47-code-spine-vs-checkpoint-bundle-and-static-first]]"
  - "[[D52-three-set-eval-gate-human-signoff-and-downloadable-archive]]"
---

# M49 · Demo 可观测样板、真实宿主 PoC 探针（`Q1`–`Q4`）与总仓治理对齐

> **并行批次**：`v1.3 · Wave 4A`（依赖 `M44`–`M48`）。

## 一、目标与设定点

升级 `agent-web-demo` 演示超管 Checkpoint 切换、三线收敛曲线仪表盘、Diff/因果审查与归档包下载；同步更新总仓协同脚本（支持 **9 子仓 / 13 公开包 = 10 PyPI + 3 npm**，接入第 9 个独立子仓库 `repos/agent-evolve`）与跨包接缝/发版/迁移文档；并在进入终局审查前，执行 [02](../research/02-google-harness2-architecture.md) 与 [03](../research/03-harness2-paper-deep-reading.md) 登记的 **`Q1`–`Q4` 真实宿主（脱敏快照）PoC 验真**，将实测结论回填调研报告与 `A12` §八 校准节。

- **关联约束 / 决策**：`C85`–`C94` / `D47`–`D52`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-web-demo` 引入重型商业图表/后台框架或真实后端数据库依赖；
  - 不在未经双宿主各自确认前直接修改 `huanxi-menagement` 或 `big-data-project` 生产分支（PoC 仅基于脱敏导出的快照与临时隔离环境运行）；
  - 不在本里程碑推送远端正式发版 Tag（归 `M50` 复审达标并经人工拍板后执行）。
- **止损条件（Kill Criteria）**：
  - 若 `Q2` 测得 `BlindComparator` 翻转率 `>= 10%` 或一致率 `< 80%` → 按 `D52` 降级为仅人工盲审辅助，更新 `A12` 校准节；
  - 若 `Q4` 在 15–20 条真实宿主脱敏样本上，强模型离线锻造 `Skill + Guardrails` 迁给轻量模型未带来净提分或 ROI 倒挂 → 在 `A12` 校准节显式记录并收窄推荐适用域（仅限高收益垂类）。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M44`–`M48`。
- **独占写权路径（Shard）**：
  - `repos/agent-web-demo/**`
  - 总仓 `scripts/**`、`docs/SEAMS.md`、`docs/MIGRATION.md`、`docs/RELEASING.md`、`docs/COMPATIBILITY.md`
  - 实测结论回填：`docs/research/02-google-harness2-architecture.md`、`docs/research/03-harness2-paper-deep-reading.md`、`.eng-pending/M49-calibration-a12.md`
- **默认只读共享边界**：已冻结的前 8 个发包仓源码（含 `repos/agent-evolve`，除非 PoC 发现真实 Bug 需返修上游里程碑）。

## 四、交付物

- [ ] **`agent-web-demo` 演进可观测参考样板**：
  - 新增超管 Checkpoint 版本切换调试栏（对照 `active` vs `canary`）；
  - 新增演进可观测视图：Run Timeline、三线收敛曲线（诊断集 / 回归集 / Holdout）、Checkpoint 血缘树、Diff 与因果证据摘要、Approve/Reject（必填理由）与一键下载 `.tar.gz` 交互示范；
  - 全量通过 `pnpm --dir repos/agent-web-demo run build` / 类型检查与既有单测。
- [ ] **总仓工具链与权威文档升级至 9 子仓 / 13 公开包（10 PyPI + 3 npm）**：
  - 核查并更新 `scripts/status.mjs`、`scripts/version-matrix.mjs`、`scripts/contract-check.mjs`、`scripts/check-all.mjs` 与总仓 submodule 清单（纳入第 9 个独立子仓库 `repos/agent-evolve` / `tidaltolabs-agent-evolve`）；
  - 更新 `docs/SEAMS.md`（补充 `SurfaceSpec`/`CheckpointStore`/`ShadowWriteInterceptor`/`EpochGit`/`CheckpointArchiver` 接缝不变量）、`docs/MIGRATION.md`（`v1.2.0 -> v1.3.0` 零破坏增量接入指南与宿主 `Dockerfile.evolve` 接入手册）与 `docs/RELEASING.md`（补充 `TidaltoLabs/agent-evolve` / `tidaltolabs-agent-evolve` 的 PyPI OIDC Trusted Publisher 配置清单，待仓库建立后由用户添加）。
- [ ] **`Q1`–`Q4` 真实宿主脱敏 PoC 实测与回填**：
  - `Q1`：20–30 条脱敏宿主 Bad Case 上对比单维 Prompt vs `INV × DOM` 诊断的通过率与 Token 消耗；
  - `Q2`：30 对人工标注候选上运行 `BlindComparator` 两次反序洗牌，实测翻转率（目标 `< 10%`）与一致率（目标 `>= 80%`）；
  - `Q3`：基于 `huanxi-menagement` 与 `big-data-project` 运行时组装快照验证 `SurfaceValidator` 无须强改双宿主热配置真源即可零漂移扫描；
  - `Q4`：15–20 条真实报表/SQL 脱敏任务测试“旗舰模型离线锻造 `Skill + Script/Guardrail` → 轻量模型生产执行”的提分幅度与净成本变化；
  - 全部实测输出与结论归档至调研报告 `02`/`03` 与 `A12` 校准暂存片段。

## 五、机验 Eval 契约（核心门禁）

- **L1（Demo 构建与总仓脚本检查）**：`agent-web-demo` 构建/类型/单测通过，`version-matrix.mjs`、`contract-check.mjs`、`git diff --check` 全绿；
- **L2（PoC 实测证据）**：`Q1`–`Q4` 均附带真实运行记录与量化指标（无估算、无 Mock 冒充），若出现客观限制或指标未达标如实触发降级校准。

```eval-manifest
version: 1
milestone: M49
checks:
  - id: m49-demo-build
    level: L1
    cmd: "pnpm --dir repos/agent-web-demo run build"
    expect_exit: 0
  - id: m49-matrix-check
    level: L1
    cmd: "node scripts/version-matrix.mjs && node scripts/contract-check.mjs"
    expect_exit: 0
  - id: m49-diff-check
    level: L1
    cmd: "git diff --check"
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：无数据库 DDL 变更。
- **已知风险**：`Q1`/`Q4` 跑真实模型 API 产生一定费用，必须通过 `EvolveBudgetGuard` 设定单次实验预算上限，先以 3–5 条冒烟再扩至全样本。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. PoC 实测暴露 `M44`–`M48` 核心契约缺陷需要改上游冻结代码 → 停机上报，回到对应里程碑返修；
  3. 脱敏校验检出真实业务敏感数据未清洗干净 → 立即中止 PoC 并清理临时快照；
  4. 触及非目标（直接修改宿主生产代码或推送远端 Tag） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-web-demo` `5b3793a` / `agent-kit` `18f1915` | Demo 样板与 `CanaryRoutingRule`/P2-9 已对齐；总仓 9 仓 / 13 包脚本与权威文档已升级 | `demo` `typecheck+test+build` + `status`/`version-matrix --strict`/`contract-check` | `0` | Demo 46 passed；治理脚本全绿（含 P1-15 自动门禁） | **待用户确认**：是否执行真模型 `Q1`–`Q4` PoC 探针（需 API 预算与真实宿主脱敏快照） |
