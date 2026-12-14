---
title: M15 · Demo 对齐、全生态交叉审查与 v1.0.0-beta.6 本地收口
type: milestone
status: active
milestone: M15
version_range: v1.0.0-beta.6
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A04-rc-api-freeze-and-legacy-purge]]"
---

# M15 · Demo 对齐、全生态交叉审查与 `v1.0.0-beta.6` 本地收口

## 一、目标

完成 `agent-web-demo` 向 `1.0.0-beta.6` 无推导 SSE v1 / HITL 契约对齐，执行全 8 仓隔离联调、总仓契约自检与分域独立只读交叉审查（审查 -> 修复 -> 复审达成 0 P0 / 0 P1 / 0 遗留），并在本地 `main` 提交全部变更待确认后拓扑发版。

## 二、非目标

- ❌ 遵循决策 `5A`：**本阶段禁止执行 `git push`、打 `v1.0.0-beta.6` tag 或发布 PyPI/npm**（发版由用户确认后按拓扑统一推进）。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-web-demo/src/mock/mockFetch.ts`、`src/components/HitlPromptCard.vue`、`src/composables/useAgentWorkbench.ts`、`tests/workbench.test.ts`；总仓 `scripts/contract-check.mjs`、`docs/COMPATIBILITY.md`、`docs/SEAMS.md` |
| 哪些接口需增删调整 | 1. `mockFetch.ts` 为 `hitl_form`/`custom_artifact_card`/`hitl_approval`/`async_report` 4 个剧本补齐标准 12 态 `phase_changed` 与 `allowCustomInput: true`，更新 `/capabilities` 版本。<br>2. `HitlPromptCard.vue` 解耦旧 `data-option-id="approve"` 样式耦合与硬编码推断；`useAgentWorkbench.ts` 改用 `createInitialTurnState()` 与 `HitlAction` 并透传签名参数。<br>3. 更新 `README.md` 与自身版本 `1.0.0-beta.6`。 |
| 冲突点与强约束 | 移除前端旧 `phase` 推导后，`workbench.test.ts` 中的所有剧本必须通过真实 `phase_changed` 状态机流转测试。 |
| 受哪些决策约束 | 决策 `5A`（先本地审完验证再请用户拍板发版）、`C34`–`C40`。 |

## 四、交付物

- [x] `repos/agent-web-demo`（`1.0.0-beta.6`）：全 7 剧本标准 `phase_changed` 与 HITL 契约对齐，搭配新版 tarball 通过 `typecheck` / `build` / `test`；
- [x] 全 8 仓独立交叉审查报告（审查 -> 修复 -> 复审，**0 P0 / 0 P1 / 0 遗留**）；
- [x] 全生态 Python 6 包 + Node 3 包本地 `main` 提交，以及总仓 `M12`–`M15` 验收记录与 `COMPATIBILITY.md`/`SEAMS.md` 本地同步。

## 五、数据模型变更

- 无数据库变更；仅补充 Demo Mock SSE 剧本中的 `phase_changed` 帧与 `HitlPromptCard` 语义标识。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 契约 & 单测 | `node scripts/contract-check.mjs`；Demo `HitlPromptCard`、`useAgentWorkbench`、`workbench.test.ts` 全 7 剧本状态机完整性校验 | `agent-kit` + `agent-web-demo/tests/` |
| 全仓隔离验收 | 全 6 Python 包搭配本地隔离构建 `1.0.0b6` wheel 门禁全绿；全 3 Node 包 + Demo 搭配本地隔离 `1.0.0-beta.6` tarball 全绿 | 临时隔离 venv 与临时 node 工作区 |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-web-demo 通过 typecheck / build / test
[x] 全 8 仓均通过各自静态检查、单测与 >=85% 覆盖率门禁
[x] 分域独立只读审查 -> 修复 -> 复审达成 0 P0 / 0 P1 / 0 遗留
[x] 全 8 仓工作区干净且均已本地提交至 main，等待发版拍板
```

## 八、风险与未决

- 下游 `pyproject.toml` 精确版本下界（`>=1.0.0b6`）及 `uv.lock`/`pnpm-lock.yaml` 刷新将在确认发版并按 L0->L1->L2 发布上层仓后同步更新。

## 九、验收记录

> 状态：`🧪 本地全仓验证与三方交叉复审已通过（0 P0 / 0 P1 / 0 遗留兼容），待拍板按拓扑推进发版`

- **`agent-web-demo` (`1.0.0-beta.6`)**：在本地隔离目录挂载 3 个 `1.0.0-beta.6` tarball 后执行 `pnpm install && pnpm run typecheck && pnpm run build && pnpm test` -> **vue-tsc 零错、vite build 产物生成成功、10/10 集成测试全绿**；全 7 演示剧本均满足连续单调 `seq` 与合法 12 态 `phase_changed` 跃迁。
- **契约与基线校验**：`node scripts/contract-check.mjs`（**37/37 用例 TS ↔ Python 一致**）、`node scripts/version-matrix.mjs`（精准检出 5A 发版前滞后项）与全部 9 仓 `git diff --check`（零空白报错）。
- **三方独立只读复审结论**：
  - L0（`agent-protocol` / `safe-sql` / `agent-llm`）：**PASS（0 P0 / 0 P1 / 0 P2 / 0 遗留兼容）**；
  - L1（`agent-core` / `agent-runtime` / `agent-web-core`）：**PASS（0 P0 / 0 P1 / 0 遗留兼容）**；
  - L2 / Demo / 根仓文档（`agent-plugins` / `agent-web-demo` / `agent-kit`）：**PASS（5A 边界内 0 P0 / 0 P1 / 0 遗留兼容；发版必刷上游下界与锁文件待发版阶段执行）**。
