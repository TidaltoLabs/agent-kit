---
title: M19 · Demo 在线阅读器样板、升级迁移指南与 beta.7 终局交叉审查收口
type: milestone
status: active
milestone: M19
version_range: v1.0.0-beta.7
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A05-excel-report-hitl-pipeline-and-streaming]]"
---

# M19 · Demo 在线阅读器样板、升级迁移指南与 `beta.7` 终局交叉审查收口（`v1.0.0-beta.7`）

## 一、目标

围绕 [A05](../architecture/A05-excel-report-hitl-pipeline-and-streaming.md) `C47`、`C48`，升级 `agent-web-demo` 对齐 `@tidaltolabs/agent-state` `hitl-form.ts` 消除修订上限死锁，并提供纯 Vue 3 `ReportReaderDrawer.vue` 连续/分页双模阅读样板；完成全生态 6 个改造仓 + `morphdoc-py` 的隔离共存冒烟与双路终局零基交叉审查（审查 -> 修复 -> 复审达成 0 P0 / 0 P1），同步补充 `big-data-project` `1.0.0b5 -> 1.0.0b7` 迁移指南并在总仓本地收口待确认发版。

## 二、非目标

- ❌ 本里程碑仍严守本地收口纪律：**不执行 `git push`、`git tag` 或 PyPI/npm 发版**；
- ❌ `agent-web-demo` 严禁引入 Ant Design Vue 或 `@vueuse/core` 等第三方 UI 依赖。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-web-demo/src/{components/HitlPromptCard.vue,components/AsyncTaskPanel.vue,components/AgentWorkbench.vue,components/StreamingMarkdownView.vue,composables/useAgentWorkbench.ts,mock/mockFetch.ts}`；`M16` 产出的 `@tidaltolabs/agent-state` `hitl-form.ts` 与全部 `1.0.0b7` wheels；总仓 `docs/COMPATIBILITY.md`、`docs/SEAMS.md`、`scripts/{status,version-matrix,contract-check}.mjs` |
| 哪些接口需增删调整 | 1. `agent-web-demo`：`HitlPromptCard.vue` 消费 `hitl-form.ts`，补齐 `resolved`/`disabled`/`resolvedSummary`、轮次徽标、紧凑收起条与多行 `topic`/`locked_outline`，修复 `revisionsExhausted` 死锁；新增 `ReportReaderDrawer.vue`；`mockFetch.ts` 新增 4 条阅读/预览/导出 PDF 端点并接通任务面板「在线阅读」入口。<br>2. `agent-kit/docs/COMPATIBILITY.md`：更新组件版本基线指针，增补 `big-data-project` 从 `1.0.0b5` 升级至 `1.0.0b7` 的 6 项精确破坏性差异清单及 `TwoStageSafetyGuardHook` 减重说明。 |
| 冲突点与强约束 | 验证期通过本地 tarball 挂载 `@tidaltolabs/agent-state@1.0.0-beta.7` 后，提交前须保持 `agent-web-demo/package.json` 依赖下界干净；跨端黄金契约 `contract-check.mjs` 必须保持 100% 全绿。 |
| 受哪些决策约束 | `C41`–`C48`、`D15`–`D19`。 |

## 四、交付物

- [ ] `repos/agent-web-demo`（`1.0.0-beta.7`）：升级 `HitlPromptCard.vue`、新增纯 Vue 3 `ReportReaderDrawer.vue` 与 `mockFetch.ts` 4 端点，通过 `vue-tsc` + `vitest` + `vite build`；
- [ ] 全生态隔离共存测试与双路终局零基交叉审查报告（0 P0 / 0 P1）；
- [ ] 总仓 `docs/COMPATIBILITY.md`（含 `b5 -> b7` 升级迁移清单）、`docs/SEAMS.md`、`ROADMAP.md` 与 `M16`–`M19` 验收记录，以及子模块指针本地提交。

## 五、数据模型变更

- 无后端协议与数据库 Schema 变更；仅丰富 `agent-web-demo` 前端 Mock 数据与阅读器状态。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 组件 & 集成测试 | `HitlPromptCard.vue` `revisionsExhausted` 消死锁/已处理态/无变更禁用；`ReportReaderDrawer.vue` 连续/分页模式切换、缩放防抖、竞态序号丢弃与 `srcdoc` 样式注入 | `agent-web-demo/tests/` |
| 全生态 E2E 共存 | 单隔离环境共存安装全部 `1.0.0b7` + `1.0.0b6` + `morphdoc-py 0.1.1` 包，执行 PEP 420 命名空间检验与 `AsyncMultiTurnEvalRunner` 端到端闭环 | 临时隔离 venv |
| 总仓门禁 | `node scripts/status.mjs`、`node scripts/version-matrix.mjs`、`node scripts/contract-check.mjs`、`git diff --check` | `agent-kit` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-web-demo 通过 pnpm run check（vue-tsc / vitest / vite build）
[x] 全部改动仓各自测试与 AGENTS.md 检查全绿，且隔离共存 E2E 通过
[x] 终局双路只读审查 -> 修复 -> 复审达成 0 P0 / 0 P1
[x] 总仓文档、MIGRATION 清单与子模块指针已在本地提交
```

## 八、风险与未决

- 在最终执行拓扑发版时，须严格按 `markdown-kit/morphdoc-py v0.1.1 -> agent-kit L0 (safe-sql) -> L1 (agent-core / agent-runtime / agent-web-core) -> L2 (agent-plugins) -> agent-web-demo -> agent-kit` 顺序逐层提升线上依赖下界并发布。

## 九、验收记录

- **Wave 4A（`agent-web-demo` `1.0.0-beta.7`, `46139702cbb13ba949c4d7975fbcc97620afe4b0`, 已推 `main` 不打 Tag）**：`package.json` 与 `pnpm-lock.yaml` 直接锁定公网 npm `@tidaltolabs/agent-{client,state}@^1.0.0-beta.7` 并全绿通过 `pnpm run check`（`vue-tsc --noEmit` 通过、12/12 `vitest` 全过、`vite build` 成功）。
- **公网 PEP 420 共存与 PEP 740 Provenance 验真**：干净隔离环境下拉取 PyPI 线上 `morphdoc==0.1.1`、`safe-sql[ast]==1.0.0b7`、`agent-protocol==1.0.0b6`、`agent-llm==1.0.0b6`、`agent-core==1.0.0b7`、`agent-runtime==1.0.0b7`、`agent-plugins[all]==1.0.0b7`，实测 `PUBLIC_SMOKE_OK 9`；5 个新发 PyPI 包（wheel + sdist）PEP 740 `/provenance` 均返回 HTTP 200；npm `beta` dist-tag 已指向 `1.0.0-beta.7`（`latest` 保留 `0.5.0`）。
- **终局双路交叉审查与全仓推送收口**：Python 全栈（`457420d2`）与 Web/文档（`0255b174`）双路均确认 **0 P0 / 0 P1 PASS**，总仓 `status.mjs` / `version-matrix.mjs` / `contract-check.mjs`（50/50）/ `git diff --check` 全过并推送远端。
