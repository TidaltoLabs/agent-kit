---
title: M42 · Demo 修复、总仓治理、PyPI 镜像兜底与 O6 PR Checklist
type: milestone
status: completed
milestone: M42
version_range: v1.2.0-rc.1
updated: 2026-12-20
related:
  - "[[R05-v1-1-ga-full-audit]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[M41-plugins-isolation-i18n-dispatch-and-eval-fixtures]]"
---

# M42 · Demo 修复、总仓治理、PyPI 镜像兜底与 `O6` PR Checklist

> **依赖**：`M38`–`M41`。**并行批次**：`v1.2 · Wave 4A`。

## 一、交付目标
1. **`agent-web-demo`**：`useAgentWorkbench.ts` 补 `onUnmounted` 调 `seqStore.dispose()`、remote 模式去硬编码 `conv_demo_1`，`tests/m42_rc1_demo.test.ts` 已就位（待 `agent-kit` 发版升至 `^1.2.0-rc.1` 依赖后接入 `src/` 的 `hydratePersistedTurn` 示范），`pnpm run check` 全绿。
2. **6 Python 仓 CI & `O6` 落地**：`.github/scripts/release_check.py` 自动附带国内 PyPI 镜像滞后 `--extra-index-url https://pypi.org/simple` 折叠块；`.github/workflows/release.yml` 冒烟加 `--default-index https://pypi.org/simple`（`agent-plugins` 扩展全非 runtime 子包零渗漏断言）；总仓与 4 个高接缝子仓落地 `.github/PULL_REQUEST_TEMPLATE.md`。
3. **总仓文档与全套 E2E 门禁**：同步 `docs/SEAMS.md`、`docs/RELEASING.md`、`docs/MIGRATION.md`（`v1.1 -> v1.2` 与 `compat_check` CLI）、`docs/COMPATIBILITY.md`、`AGENTS.md` 与 `ROADMAP.md`；跑通 `version-matrix`、`contract-check`、`test:e2e`、`test:e2e:infra`（真 Redis 7 + 真 PG 16）与 9 包 `1.2.0rc1` 隔离 PEP 420 共存验证。
