---
title: M23 · Demo 对齐、零 Peer Vite 实测、双路交叉复审与 beta.8 锁步就绪收口
type: milestone
status: completed
milestone: M23
version_range: v1.0.0-beta.8
updated: 2026-12-15
related:
  - "[[ROADMAP]]"
  - "[[A06-runtime-broker-chunker-isomorphism-and-lockstep]]"
---

# M23 · Demo 对齐、零 Peer Vite 实测、双路交叉复审与 `beta.8` 锁步就绪收口（`v1.0.0-beta.8`）

## 一、目标

依据 [A06](../architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md) `C50`、`C53`、`C54`，完成 `agent-web-demo` 与 `subagent_step` 四字段及 `@tidaltolabs/markdown-mermaid@0.1.1` tarball 的生产打包兼容性实测，执行 PyPI/npm 产物的全生态隔离共存冒烟与双路终局零基交叉审查（审查 -> 修复 -> 复审至 0 遗留），并刷新总仓基线文档使全 8 仓处于 `v1.0.0-beta.8` 本地锁步待发版状态，同时交付面向消费方 `big-data-project` 的 `b4/b5 -> b8` 升级提示词。

## 二、非目标

- ❌ 严格执行本地就绪收口：**本阶段等待用户发版口令前不执行 `git push`、`git tag` 或向 PyPI/npm 发版**；
- ❌ 严禁在 `agent-web-demo` 长期残留指向本地 `/tmp/` tarball 的未发布引用或污染锁文件。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-web-demo/src/{components/StepTimeline.vue,mock/mockFetch.ts}`；`/tmp/agent-kit-b8-dist/` 中全套 `.whl` 与 `.tgz` 产物；总仓 `scripts/{status,version-matrix,contract-check}.mjs` |
| 哪些接口需增删调整 | `agent-web-demo`：`mockFetch.ts` 补齐 `subagent_step` 四字段演示数据；隔离验证 `markdown-mermaid@0.1.1`（零 peer）与 `@tidaltolabs/agent-{protocol,client,state}@1.0.0-beta.8` 联合构建。 |
| 冲突点与强约束 | 必须用 `research` 双路独立交叉审查 Python 与 Web/总仓全部改动，任何 P0/P1/P2 问题必须修完并复审通过才算收口。 |
| 受哪些决策约束 | `C49`–`C54`、`D20`–`D22`。 |

## 四、交付物

- [x] `repos/agent-web-demo`：Mock 数据升级并通过 `pnpm run check`（`vue-tsc` + `vitest` + `vite build`），完成消费 `markdown-mermaid@0.1.1` 零 peer 实测；
- [x] 全 9 个 Python 命名空间包（6 个 `1.0.0b8` + 3 个 `markdown-kit` 包）本地隔离共存验收报告；
- [x] 双路零基交叉审查与复审报告（0 遗留）；
- [x] 总仓 `agent-kit` 本地指针、`ROADMAP.md`、`docs/COMPATIBILITY.md`、`docs/SEAMS.md` 更新及面向 `big-data-project` 的可复制升级提示词。

## 五、数据模型变更

- 无新增协议结构变更（仅更新参考 Demo Mock 数据与总仓文档基线）。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| Demo 组件与打包测试 | `pnpm run check`（`vue-tsc` + `vitest` + `vite build`）及隔离注入 `markdown-mermaid@0.1.1` tarball 实测 | `agent-web-demo` / 临时隔离目录 |
| 全生态 PEP 420 共存 | 隔离虚拟环境安装全部 6 个 `1.0.0b8` wheels + 3 个 `markdown-kit` 包，断言 `tidaltolabs.__file__ is None` 与 9 包 `__version__` 一致 | 临时隔离 venv |
| 总仓门禁 | `node scripts/status.mjs`、`node scripts/version-matrix.mjs`、`node scripts/contract-check.mjs`、`git diff --check` | `agent-kit` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] agent-web-demo pnpm run check 全绿且零 peer 消耗 markdown-mermaid@0.1.1 vite build 成功
[x] 全生态 9 包 PEP 420 共存验证全绿，8 仓本地版本均为 1.0.0b8 / 1.0.0-beta.8
[x] 终局双路只读交叉审查 -> 修复 -> 复审达成 0 遗留
[x] 总仓本地门禁通过并随全生态拓扑发版收口提交推送
```

## 八、风险与未决

- 正式发版窗口启动前，需按 `AGENTS.md` §3 新修订的锁步规则逐波更新跨仓版本下界后推送 `markdown-mermaid v0.1.1` 与全 8 仓 `v1.0.0-beta.8`。

## 九、验收记录

- `2026-12-15`：完成 `markdown-mermaid v0.1.1`（`9ad9504`）与全 8 仓锁步 `v1.0.0-beta.8` 拓扑公开发布；全部 6 个 PyPI 包共 12 份 `.whl`/`.tar.gz` 产物均通过 PEP 740 Provenance（HTTP 200），4 个 npm 包 `dist-tags` 隔离正确；公网 9 包 PEP 420 隔离共存实测输出 `PUBLIC_SMOKE_OK 9 0.1.1 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8 1.0.0b8`；双路零基终审（Track A `d5883970` + Track B `15738aa9`）均达成 PASS，总仓指针与基线文档完成推送收口。
