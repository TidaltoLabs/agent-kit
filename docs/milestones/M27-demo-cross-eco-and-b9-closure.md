---
title: M27 · Demo 真实富媒体闭环、全生态 12 包隔离共存验收与 OIDC 就绪
type: milestone
status: completed
milestone: M27
version_range: v1.0.0-beta.9
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
---

# M27 · Demo 真实富媒体闭环、全生态 12 包隔离共存验收与 OIDC 就绪（`v1.0.0-beta.9`）

## 一、目标
升级 `agent-web-demo` 对接 `@tidaltolabs/agent-*@1.0.0-beta.9` 与 `markdown-kit@0.7.0`，实现真实 Markdown/ECharts/Mermaid/表格导出端到端渲染；完成两套生态全部 Python 与 Node 包本地隔离共存验收并输出待配 OIDC 清单。

## 二、交付清单
- [x] `agent-web-demo` 重写 `StreamingMarkdownView.vue`，接入 `@tidaltolabs/markdown-stream/chat`、`markdown-echarts`、`markdown-mermaid`、`markdown-themes`、`table-export`
- [x] 总仓 `docs/ARCHITECTURE.md`、`docs/SEAMS.md`、`docs/COMPATIBILITY.md`、`ROADMAP.md` 全面校准对齐
- [x] 12 个 PyPI wheel（`agent-kit` 9 包 + `markdown-kit` 3 包）PEP 420 隔离共存冒烟全绿
- [x] 两套总仓 `status` / `version-matrix --strict` / `contract-check` / `check` / `git diff --check` 全绿
- [x] 输出全部新增 PyPI/npm 发行包的 OIDC 配置清单，已完成配齐并正式发布
