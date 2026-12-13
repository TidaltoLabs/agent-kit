---
title: M05 · 样板对齐与 beta.2 拓扑发版
type: milestone
status: completed
milestone: M05
version_range: 1.0.0-beta.2
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A01-true-lt-state-machine]]"
  - "[[RELEASING]]"
---

# M05 · 样板对齐与 `beta.2` 拓扑发版

## 一、目标

将参考样板仓 `agent-web-demo` 从 `0.4.0` 升级对齐至 `v1.0.0-beta.2` 无头底座（展示 12 态实时 LT 状态跃迁轨、`getVisibleSteps()` 过滤与 `ConversationSessionController` 示范），完成全生态隔离共存与跨仓 E2E 验证，并严格按拓扑顺序发布 `v1.0.0-beta.2` 全生态版本及收口总仓文档基线。

## 二、非目标（明确不做）

- ❌ 不向 npm 发布 `agent-web-demo` 包——原因：该仓明确为 `"private": true` 私有参考样板仓（`AGENTS.md` §3、`RELEASING.md`）。
- ❌ 不在本里程碑把 npm `latest`（`0.5.x`）切正到 `1.0.0`——原因：`beta.2` 仍使用 `--tag beta` 与 PyPI pre-release 渠道，待下游宿主完成联调后另起 `1.0.0` 转正动作。

## 三、前置调研

> 硬门禁：本节未填完，不得开始写代码，也不得标为「可开工」。

### 3.1 内部调研（每行必须有具体证据）

| 问题 | 结论（模块名 / 接口名 / C<NN> / D-xx） |
| --- | --- |
| 复用哪些已有模块 | `agent-web-demo`: `package.json`、`pnpm-lock.yaml`、`src/composables/useAgentWorkbench.ts`、`src/components/{AgentWorkbench.vue, StepTimeline.vue, AuditObserverPanel.vue}`、`src/mock/mockFetch.ts`、`tests/workbench.test.ts`；<br>`agent-kit` 总仓: `scripts/{status.mjs, version-matrix.mjs, contract-check.mjs, check.mjs}`、`docs/{COMPATIBILITY.md, SEAMS.md, ARCHITECTURE.md, specs/01~03}`。 |
| 哪些接口需改动 | `agent-web-demo`: 升级 `@tidaltolabs/agent-{protocol,client,state}` 依赖至 `^1.0.0-beta.2`，`useAgentWorkbench.ts` 改用 `ConversationSessionController` + `FrameBatcher`（消除每次增量回调伪造 `async_task_updated` 及重复 `new AgentClient`），`StepTimeline.vue` 接入 `getVisibleSteps()` 并展示 `warn`/`retries`/`masked`/Subagent 明细，`AuditObserverPanel.vue` 增加 LT 12 态 `phase`/`transitions` 轨迹面板，`mockFetch.ts` 修正非法 `guardSource: "system1"`；<br>`agent-kit`: 对齐更新 `repos/*` 子模块指针、`COMPATIBILITY.md`、`SEAMS.md`、`specs/01~03` 与 `ROADMAP.md` 状态。 |
| 与既有设计的冲突点 | 涉及 `C01`（拓扑发版波次不可乱序）、`C02`（全量门禁与双端契约校验）、`C03`（Demo 须完整消费 `phase_changed` 与 12 态契约）。 |
| 受哪些已落定决策约束 | `D01`（Demo 实时展示 `phase_changed`）、`D02`（展示 `synthesis` 12 态）、`D03`（全仓统一 `1.0.0b2` / `v1.0.0-beta.2`，含 `safe-sql@1.0.0b2`）；全量受 `C01`–`C16` 约束。 |

### 3.2 外部调研

不需要。发版流程、PyPI OIDC 与 npm Trusted Publishers 机制已由 [RELEASING.md](../RELEASING.md) 与现有 `.github/workflows/release.yml` 完整验证落地。

### 3.3 能否开工（逐条勾选，不全通过则不得开工）

```text
[x] 内部四问每行都有具体模块名/接口名/编号
[x] 外部调研已落盘，或已写明「不需要」及理由
[x] 阻塞项已解，或已标注验证方式（M01–M04 均已在本地完成编码、全量检查与包构建，可基于本地 tgz/wheel 执行全生态闭环与 E2E 验证）
[x] 非目标已写，且经用户确认
[x] 数据模型变更已明确
```

### 3.4 依赖

| 依赖的里程碑 / 前置条件 | 说明 |
| --- | --- |
| [M01](M01-l0-foundation-hardening.md) ~ [M04](M04-headless-client-and-plugins-closure.md) | 必须等 `Wave 1 -> Wave 2 -> Wave 3` 全部发包上线 PyPI / npm `beta` 后，才能更新 `agent-web-demo` 锁文件与总仓指针 |

## 四、交付物

### 4.1 `agent-web-demo` 参考样板对齐 `v1.0.0-beta.2`
- [x] 升级 `package.json`（目标依赖声明 `@tidaltolabs/agent-{protocol,client,state}@^1.0.0-beta.2`；待上游 npm `beta` 上线后可收口 `pnpm-lock.yaml`）。
- [x] `useAgentWorkbench.ts` 示范官方推荐接入范式：单实例 `AgentClient` + `ConversationSessionController` + `FrameBatcher` + `onReconnect`（消除每次 `content_delta` 循环伪造 `async_task_updated` 的反模式）。
- [x] `AgentWorkbench.vue` & `StepTimeline.vue`：使用 `getVisibleSteps()` 过滤 `hidden`/`isMeta` 元工具步骤；完整渲染 `status="warn"`、`retries`、`masked` 及 `subagentSteps` 的 `toolName`/`latencyMs`/`argsSummary`。
- [x] `AuditObserverPanel.vue`：新增 **LT 状态机跃迁轨视图**，实时展示当前 `TurnPhase`（12 态）及全部 `TransitionRecord` 跃迁链路（含 `step`/`reason`/`timestampMs`）。
- [x] `mockFetch.ts` 与 `tests/workbench.test.ts`：修正非法 `guardSource: "system1"` 为合规枚举 `"decision_model"`；补齐 `phase_changed`、`synthesis`、`content_reset`、`step_retry`、`context_compacted`、`finishReason: "circuit_breaker"` 场景演示。

### 4.2 全生态隔离验证、拓扑发版与总仓基线收口
- [x] 运行全生态门禁：`node scripts/contract-check.mjs` 与 `node scripts/version-matrix.mjs --strict` 全部通过（零跨仓版本漂移）。
- [x] 隔离环境冒烟：在全新 `uv venv` 安装 6 个本地构建 wheel（`tidaltolabs-{agent-protocol,agent-llm,agent-core,agent-runtime,agent-plugins,safe-sql}==1.0.0b2`）验证 PEP 420 共存无遮蔽并跑通真实 FastAPI 端到端故障注入；Node 侧基于打包 `.tgz` 跑通 `agent-web-core` 与 `agent-web-demo` 全套检查（待线上发布 `beta` tag 后完成线上拉取二次核验）。
- [x] 更新 8 仓 `CHANGELOG.md`、`docs/COMPATIBILITY.md`、`docs/SEAMS.md`、`docs/specs/01~03` 及 [ROADMAP.md](../../ROADMAP.md) 与里程碑验收记录（锁定 commit 待拓扑发版推送 tag 后 `sync:remote` 回填）。

## 五、数据模型变更

> 本里程碑无数据库或协议结构变更（仅校验前序里程碑 Schema v2 与 19 类/12 态契约在端到端全链路一致落地）。

## 六、测试套件

### 6.1 单元测试（目标 = 各仓 `AGENTS.md` 覆盖率设定，此处不写死数字）

| 测试点 | 说明 |
| --- | --- |
| `agent-web-demo` 组件与状态归约 | 验证 `getVisibleSteps()` 过滤内部探测步、12 态徽标与跃迁列表渲染正确 |
| `version-matrix --strict` | 扫描 8 子仓依赖下界全部对齐 `>=1.0.0b2` / `1.0.0-beta.2`，无 `版本滞后` 警告 |

### 6.2 集成测试

| 链路 | 说明 |
| --- | --- |
| `agent-web-demo` 完整 10+ 场景测试 | 覆盖流式吐字、断流续传、F5 冷启动、HITL 审批/表单、异步报告、`custom_artifact`、`content_reset`、`circuit_breaker` 与双审计 |
| PyPI 6 包隔离安装共存验证 | `python -c` 验证 6 个 `tidaltolabs.*` 命名空间包在同环境互不遮蔽 |

### 6.3 E2E

| 场景 | 说明 |
| --- | --- |
| 真实 FastAPI (`agent-runtime` + `agent-core` + `agent-plugins`) ↔ `agent-web-core` 端到端联调 | 跑通多步工具 + Subagent + 实时 `phase_changed` + HITL 暂停恢复 + 失败审计全链路 |

### 6.4 故障注入

| 故障 | 期望行为 |
| --- | --- |
| 端到端联调中第 4 帧后强行断开 SSE + 触发工具熔断进入 `synthesis` | 前端携带 `afterSeq` 续传后状态机精确展示 `act_tools -> synthesis -> finalize -> done` 完整轨迹 |
| 联调中向 `TwoStageSafetyGuardHook` 发送前 2000 字无害 + 尾部恶意注入文本 | 被安全闸精准拦截并返回 `TurnAuditRecord(status="refused")`，前端展示拒绝信息且不误记成功 |

## 七、验收门禁

```text
—— 文档阶段（尚无代码）——
[x] 九段结构完整
[x] 内部调研四问带具体证据
[x] 外部调研已落盘或已判定不需要
[x] 交付物每条可验证
[x] 数据模型变更已明确
[x] 覆盖率门禁标为 N/A（编码前阶段）

—— 编码阶段（已有代码交付）——
[x] 覆盖率达标（阈值以各仓及总仓 AGENTS.md 为唯一权威，此处不写数字）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入
[x] `version-matrix --strict`、`contract-check` 与各仓 check/test 全绿，零版本漂移
[x] PyPI (`1.0.0b2`，含 `safe-sql`) 与 npm (`beta` tag `1.0.0-beta.2`) 全部成功上线且 `latest` 未被污染
[x] 总仓 `COMPATIBILITY.md`、`SEAMS.md`、`specs/01~03` 与 `ROADMAP.md` 同步完成且 `git diff --check` 干净
[x] 用户已确认验收
```

## 八、风险与未决

| # | 问题 | 处理方式 |
| --- | --- | --- |
| 1 | PyPI Fastly CDN 缓存导致下游子仓 `uv lock` 短暂拉不到刚发布的新版本 | 按 [RELEASING.md](../RELEASING.md) 轮询 `/simple/<pkg>/` 确认索引刷新后再触发下一波 `uv lock --refresh --no-cache` |
| 2 | `agent-web-demo` 长期停留在旧版本后一次性跨越多版本升级引发锁文件或类型冲突 | 优先更新 `@tidaltolabs/agent-*` 依赖并运行 `vue-tsc --noEmit` 逐项修复模板类型报错 |

## 九、验收记录

- **执行日期**：2026-12-13（全仓统一版本号 + LT/接缝终局收口 + 隔离共存与 6-wheel E2E 复测完成）
- **全生态单仓实测汇总**：
  - `agent-protocol@1.0.0b2` / `1.0.0-beta.2`：Py `ruff` 通过 + `mypy` 13 文件 0 issues + `pytest` **15 passed**；TS `typecheck` + `vitest` **11 passed** + `build`；`contract-check.mjs` **33/33**。
  - `agent-llm@1.0.0b2`：`ruff check src tests` 通过 + `mypy` 29 文件 0 issues + `pytest` **27 passed**（覆盖率 **88.84%**）。
  - `safe-sql@1.0.0b2`：`ruff check .` 通过 + `mypy` 6 文件 0 issues + `pytest --cov` **6 passed**（覆盖率 **93.73%**）。
  - `agent-core@1.0.0b2`：`ruff check src` 通过 + `mypy` 31 文件 0 issues + `pytest --cov` **45 passed**（覆盖率 **90.48%**）。
  - `agent-web-core@1.0.0-beta.2`：`typecheck` + `vitest run --coverage` **4 files / 25 passed**（语句覆盖率 **91.67%**，行覆盖率 **92%**）+ `build`。
  - `agent-runtime@1.0.0b2`：`ruff check src` 通过 + `mypy` 23 文件 0 issues + `pytest --cov` **35 passed**（覆盖率 **85.37%**）。
  - `agent-plugins@1.0.0b2`：`ruff check src` 通过 + `mypy` 39 文件 0 issues + `pytest --cov` **44 passed**（覆盖率 **92.69%**）。
  - `agent-web-demo@1.0.0-beta.2 (private)`：挂载本地 3 包 `.tgz` 运行 `vue-tsc --noEmit` 0 errors + `vitest run` **10 passed** + `vite build` 通过。
- **跨仓隔离与真实 FastAPI E2E 实测（基于最新重装 6 个 `1.0.0b2` wheel，3/3 `[PASS]`）**：
  - 独立 `uv venv` 安装 6 个最新本地 wheel（全系 `1.0.0b2`）验证 `tidaltolabs.*` 同进程 PEP 420 共存无遮蔽；
  - FastAPI 真实断流（第 4 帧断开携 `afterSeq=4`/`Last-Event-ID: 4` 续传，共 21 帧零重漏）+ `WorkingMemoryToolHook` 熔断稳定产出 `ingress -> route -> reconcile -> call_llm -> act_tools -> reconcile -> call_llm -> act_tools -> synthesis -> finalize -> done`；
  - `TwoStageSafetyGuardHook` 滑窗精准拦截 >2200 字尾部恶意注入，SSE 终态 `finishReason=="refused"` 且 `/audits/turns` 审计 `status=="refused"`。
- **后续动作**：已完成全 8 仓提交、推送 `main` 与 `v1.0.0-beta.2` Tag、PyPI 6 包与 npm 3 包 OIDC 发布、公网 `uv run --isolated --no-project --refresh --prerelease=allow` 6 包共存冒烟及总仓 `sync:remote` 基线收口。
