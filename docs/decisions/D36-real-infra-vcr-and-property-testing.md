---
title: D36 · 真实基础设施（Redis/Lua + PostgreSQL + 真 SQL）、VCR 录播与对抗属性测试硬门禁
type: decision
status: accepted
decision_id: D36
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D36 · 真实基础设施（Redis/Lua + PostgreSQL + 真 SQL）、VCR 录播与对抗属性测试硬门禁

## 一、背景

`R01` 审计揭示了全仓最核心的工程元因：**全仓 393 个测试全绿、覆盖率 ≥85%、`mypy`/`tsc` 0 错，却仍有 14 项 P0 缺陷逃逸至 `v1.0.0` GA**。根本原因在于“纯 Mock 孤岛”：
- 4 段生产 Redis Lua 脚本从未在真实 Redis / Lua 引擎上跑过哪怕一次；
- `agent-runtime-sqlalchemy` 100% 跑在 SQLite 上，从未经过真 PostgreSQL 事务中止 / `FOR UPDATE` / `pg_advisory_xact_lock` / `asyncpg` 时区检验；
- `agent-llm` 4 大协议适配器依赖理想化手写假响应，无真机脱敏录播夹具；
- `excel/chunker` 与 `safe-sql` 缺乏真实 SQL 引擎执行校验与对抗模糊测试，且测试按里程碑堆砌出 500 行级巨无霸函数并用 monkey-patch 测死代码制造安全幻觉。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 继续维持纯内存 Mock 单测，仅补充针对已知 14 个 P0 的回归 Mock 用例** | 运行快（27s）、零外部容器依赖 | 治标不治本，下一轮演进仍会在真 Lua/PG/协议边缘重演同类线上故障 |
| **B. 建立分层测试硬门禁：`check:fast`（纯单测 + VCR + 属性测试）+ `check:infra`（真实 Redis + 真实 PostgreSQL + 真实 SQL 引擎容器实测）+ 强制故障注入与测试重构，并在 GitHub Actions CI 全量开启** | 彻底终结纯 Mock 幻觉，从工程机制上保证健壮性与 `pi` 级开源项目肩并肩 | 完整门禁与 CI 需拉起 Redis/PG 服务容器（耗时增加约 1–2 分钟），且需补充 `hypothesis`/`fast-check` dev 依赖 |

## 三、决定

采用**选项 B**：
1. 在总仓新增 `pnpm run check:infra`（及子仓 `pytest -m infra` 标记）并在各相关子仓 GitHub Actions CI 配置真实 **Redis** 与 **PostgreSQL** `services` 容器，强制真引擎跑通全部 4 段 Lua 脚本、跨 Worker 取消、PG SAVEPOINT / `FOR UPDATE` / `pg_advisory_xact_lock` / `asyncpg` naive+aware UTC 及真实 SQL 引擎（SQLite/DuckDB/PG）的 `safe-sql` 与 `excel/chunker` 校验；
2. 为 `agent-llm` 建立四大协议脱敏 **VCR 录播夹具库**（覆盖流式截断、多 thinking 块签名、`redacted_thinking`、`promptFeedback` 拦截、HTTP 200 内联错误、429 `Retry-After`）；
3. 为 `agent-protocol` 与 `safe-sql` 引入 **`hypothesis`（Python）+ `fast-check`（TS）对抗属性测试**；
4. 全面整治测试债务：拆解 500 行级巨无霸里程碑测试、抽取公共 `conftest.py` 夹具、确立红线——**严禁通过 monkey-patch 绕过真实业务路径覆盖死代码**。

## 四、理由

1. 健壮性不是写出来的，是在真实引擎与故障注入下“拷打”出来的；
2. 将 `check:fast`（秒级本地反馈）与 `check:infra`（真容器全量门禁）正交分层，既不拖慢日常编码节奏，又确保每个 PR 与发版窗口都经过真 Redis/PG/SQL 淬火。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| 全仓完全零容器依赖的单一 CI 运行模式 | 本地跑 `check:infra` 需启动 Docker（或设置指向本地实例的 `TEST_REDIS_URL`/`TEST_POSTGRES_URL`）；GitHub Actions CI 耗时增加 1–2 分钟 |
| 仅靠覆盖率百分比放行的单一测试验收观 | 需投入专项工期（`M33`）重构旧巨无霸测试并录制维护 VCR 夹具 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 未来引入新的外部中间件（如 Kafka / ClickHouse / StarRocks 容器） | 沿用同一 `check:infra` 机制按需扩展对应可选测试矩阵，而非退回纯 Mock |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C76` |
| `docs/milestones/M33-real-infra-r02-and-rc1.md` | 落地完整真基础设施测试框架、CI 容器配置与 `R02` 复审对照门禁 |
| `AGENTS.md`、`scripts/check.mjs` | 后续 `M33` 同步接入 `check:infra` 协同脚本说明 |
