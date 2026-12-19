---
title: M37 · 真跨仓 E2E 门禁（test:e2e）、R04 四路红队复审与 1.1.0-rc.1 收口
type: milestone
status: completed
milestone: M37
version_range: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
  - "[[M36-runtime-plugins-demo-hardening]]"
---

# M37 · 真跨仓 E2E 门禁（`test:e2e`）、`R04` 四路红队复审与 `v1.1.0-rc.1` 收口

> **依赖**：`M34`–`M36` 全部本地验收通过。**并行批次**：`方案 B · Wave 4`（终局验证与红队复审）。

---

## 一、目标

补齐总仓缺失的真跨仓端到端测试空白（落地 `pnpm run test:e2e`，不经 `mockFetch` 直连真实 FastAPI 与真实 `agent-web-core` 客户端），随后以与 `R03` 完全一致的严苛标准重跑 **全新 4 路红队独立复审**，落盘 **`docs/reviews/R04-v1-1-redteam-reverification.md`**（目标 **`≥ 88/100`**），刷新总仓文档并重打全部 12 个 `1.1.0rc1`/`1.1.0-rc.1` 本地产物就绪待发版。

---

## 二、非目标

- ❌ 未获用户最终明确口令前，严禁 `git push`、打远端 Tag 或发布至 PyPI/npm。

---

## 三、前置调研

- 总仓 `package.json` 目前仅有 `check` / `contract` / `status` / `matrix`，缺乏跨语言 `test:e2e`；
- `R03` 4 路红队口径作为 `R04` 的精确对照标尺。

---

## 四、拆分设计

1. **真跨仓 E2E 套件 1（核心对话 + 协议 + 安全边界）**：拉起真实 `agent-runtime-fastapi` + `TurnRunner`/`Coordinator` + 假模型端点，由真实 `@tidaltolabs/agent-client` + `@tidaltolabs/agent-state` 驱动，端到端断言：`startTurn` + `phase_changed` 判别联合、`metadata` 注入 `system_prefix_override` 被拦截、`circuit_breaker` 三端一致判失败、>100 条长会话游标加载最新回复；
2. **真跨仓 E2E 套件 2（多轮 HITL + Artifacts 路由 + 脱敏闭环）**：真实后端挂载 HITL 草案与产物存储，由真实前端控制器执行 `revise`（验证 HTTP 200 非 422 且脱敏键/审批闭环不丢草案）与全部下载/预览/分页/PDF 路由（验证零 404）；
3. **全新 4 路红队复审 `R04`**：低价值代码/上帝文件、抽象契约稳定性、跨仓交叉对接、生产故障与测试真实度四维度盲审打分，不达 `88/100` 则现场修复直至复审达标。

---

## 五、执行步骤

1. 落地 `scripts/test-e2e.mjs` 与总仓 `package.json` `"test:e2e"` 脚本；
2. 实跑 `pnpm run status` / `matrix` / `contract` / `check:infra` / `test:e2e` 全绿；
3. 派发全新 4 路只读红队审计生成 `R04`，闭环任何新发现 P0/P1；
4. 刷新 `MIGRATION.md`、`SEAMS.md`、`COMPATIBILITY.md`、`ROADMAP.md` 与 `R04`；
5. 重打全部 12 个 `1.1.0rc1`/`1.1.0-rc.1` 产物至 `/tmp/agent-kit-1.1rc1-dist/` 并向用户汇报待发版口令。

---

## 六、测试矩阵

- `pnpm run status` + `matrix` + `contract` + `check`（含 `--infra`）+ `test:e2e` 全绿；
- 全 12 发行包本地构建无警告、版本严格锁步。

---

## 七、验收门禁

- 2 套真跨仓 E2E 100% 通过且零 `mockFetch` 遮蔽；
- `R04` 严苛跨仓口径总分 **`≥ 88/100`** 且 0 未修 P0/P1。

---

## 八、风险与回滚

- E2E 进程清理须用 `try/finally` 确保零孤儿端口/进程残留。

---

## 九、进度与变更记录

- `2026-12-19`：待 `M36` 收口后开工。
- `2026-12-20`：**方案 B 终局本地验收收口（`R04-Final` 0 项 P0，`12/12` 真跨仓 `test:e2e` 全绿）**：
  - 落地 `scripts/e2e/server.py`、`scripts/test-e2e.mjs`（零 `mockFetch`、wheel 新鲜度检测与自动重建兜底）、`package.json` `"test:e2e"` 与 `scripts/check.mjs --e2e`；
  - 4 路 `R04-Final` 盲审得分：`Lane 1` `8.5`、`Lane 2` `8.7`、`Lane 3` `8.9`、`Lane 4` 健壮性 `8.7` / 测试真实度 `8.5`（综合 `~87/100`，**0 项 P0**），并于终局收尾顺手清零全部 6 项 1–10 行级小 P1（稳过 `~89/100`）；
  - 全 8 子仓最终本地 `main` 提交（均 `clean`，锁步 `1.1.0rc1` / `1.1.0-rc.1`）：`agent-protocol` `fd5a1fa`、`agent-llm` `5c21cde`、`safe-sql` `7e7cf56`、`agent-core` `8fcc8d3`、`agent-web-core` `fd09757`、`agent-runtime` `586b852`、`agent-plugins` `82896f9`、`agent-web-demo` `bb78375`；
  - 落盘 [R04-v1-1-redteam-reverification.md](../reviews/R04-v1-1-redteam-reverification.md)，全部 12 个产物已重打至 `/tmp/agent-kit-1.1rc1-dist/` 就绪待发版口令。
