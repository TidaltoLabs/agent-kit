---
title: D40 · 真跨仓 E2E 硬门禁与多 Pod 生产红线防护
type: decision
status: accepted
decision_id: D40
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A10-v1-1-contract-hardening-and-slimming]]"
---

# D40 · 真跨仓 E2E 硬门禁与多 Pod 生产红线防护

## 一、背景

`R03` RedTeam 3/4 证实了一个残酷事实：全 8 仓虽有单仓单测与 `check:infra`，但 **真跨仓集成测试为 0 条**——Demo 的 `remote-faults.test.ts` 喂的是 `mockFetch`，直接遮蔽了 4 条 404 路由、`revise` 422 拒绝、脱敏键错位与 >100 条消息截断。同时，多 Pod 场景下仍存在 `ScheduleRunner` 失锁无 Fencing、`RedisStreamBroker` 裁剪缺口与 `auto_fallback=True` 脑裂、`BoundSessionProvider` 并发撞车及 `LocalFsArtifactStore` 无锁风险。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 继续依赖单仓单测 + `mockFetch` 联调** | 测试极快、零跨语言编排 | 无法防止前后端契约漂移再次逃逸 |
| **B. 新增总仓 `pnpm run test:e2e`，启动真实 FastAPI 后端（接真 `TurnRunner`/`Coordinator`）并由真实 `agent-web-core` 客户端驱动端到端断言，同时加固多 Pod 生产红线并执行全新 4 路红队复审 `R04`** | 直接打穿前后端契约孤岛，真实捕获 HTTP 状态码、JSON 键名、游标、终态与路由错误 | 端到端测试需同时调起 Python 与 Node 运行时 |

## 三、决定

采用 **选项 B**，要求在 `M36` 完成运行时与插件多 Pod 生产红线修复，在 `M37` 落地至少 **2 套真跨仓 E2E**（覆盖 `startTurn` / `phase_changed` / `revise` / `circuit_breaker` / 长会话游标 / 产物下载与预览路由）并将 `pnpm run test:e2e` 固化进总仓发版前必跑门禁。

## 四、理由

唯有让真实后端与真实前端客户端直接对话，才能把“单仓 88、跨仓 58”的假象彻底消除。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| 零跨语言 E2E 维护成本 | 新增约 2 套轻量进程级跨仓测试脚本与 CI 步骤 |

## 六、推翻条件

无（属于核心质量底线）。
