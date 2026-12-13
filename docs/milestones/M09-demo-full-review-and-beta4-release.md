---
title: M09 · 样板对齐、全仓终局交叉审查与 v1.0.0-beta.4 拓扑发版
type: milestone
status: planned
milestone: M09
version_range: 1.0.0-beta.4 / 1.0.0b4
updated: 2026-12-13
related:
  - "[[ROADMAP]]"
  - "[[A02-beta4-hardening-and-multi-round-hitl]]"
---

# M09 · 样板对齐、全仓终局交叉审查与 `v1.0.0-beta.4` 拓扑发版

## 一、目标

将 `agent-web-demo` 升级对齐至 `v1.0.0-beta.4`（演示多轮 HITL 动态表单 + **自定义输入出口防卡死** + LT 12 态实时观测），在全仓范围执行一轮**端到端整体交叉审查 + 修复 + 二次复审（0 阻塞 / 0 遗留）**，随后严格按 `L0 -> L1 -> L2 -> Demo` 拓扑顺序发布 PyPI 6 包 `1.0.0b4`（全量验证 PEP 740 Provenance）与 npm 3 包 `1.0.0-beta.4`（`beta` tag），最后同步总仓指针与文档收口。

## 二、依赖

- 前置依赖：[M06](M06-l0-beta4-hardening.md)、[M07](M07-l1-lt-and-web-hardening.md)、[M08](M08-l2-plugins-safety-and-multi-round-hitl.md) 全部门禁通过。

## 三、交付物

- [ ] `agent-web-demo` 对齐 `1.0.0-beta.4`：演示多轮 HITL 确认卡（含预设选项、动态表单编辑及自定义补充/修改输入口、`confirm`/`revise`/`cancel` 三态流转）与新 LT 状态机归约。
- [ ] **全仓终局整体交叉审查 + 修复 + 二次复审**：跨 8 仓逐项核验 `C01`–`C26`、`SEAMS.md`、`pnpm run check` 与 `pnpm run contract`，确认 **0 阻塞 / 0 遗留**。
- [ ] **拓扑发版与公网验证**：
  - Wave 1（L0）：`tidaltolabs-agent-protocol==1.0.0b4` + `@tidaltolabs/agent-protocol@1.0.0-beta.4`、`tidaltolabs-agent-llm==1.0.0b4`、`tidaltolabs-safe-sql==1.0.0b4`；
  - Wave 2（L1）：`tidaltolabs-agent-core==1.0.0b4`、`@tidaltolabs/agent-{client,state}@1.0.0-beta.4`、`tidaltolabs-agent-runtime==1.0.0b4`；
  - Wave 3（L2）：`tidaltolabs-agent-plugins==1.0.0b4`；
  - 公网隔离拉取验证 6 Python 包 PEP 420 共存 + PEP 740 Provenance（HTTP 200）+ npm `beta` tag（`latest` 维持 `0.5.x` 不变）。
- [ ] 更新总仓指针、`ROADMAP.md`、`docs/COMPATIBILITY.md`、`docs/SEAMS.md`、`docs/milestones/README.md` 并推送 `origin/main`。

## 四、验收门禁

- [ ] `G-M09-01`：`pnpm run check` 与 `pnpm run contract` 全绿，全仓终局交叉审查 + 复审 **0 阻塞 / 0 遗留**。
- [ ] `G-M09-02`：PyPI 6 包 `1.0.0b4`（Provenance HTTP 200）与 npm 3 包 `1.0.0-beta.4` 全部公网可拉取并通过 PEP 420 隔离共存冒烟，总仓基线指针已收口推送。
