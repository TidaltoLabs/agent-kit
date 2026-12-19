---
title: M33 · 真实基础设施测试革命、R02 复审对照与 v1.1.0-rc.1 收口
type: milestone
status: pending
milestone: M33
version_range: v1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D36-real-infra-vcr-and-property-testing]]"
---

# M33 · 真实基础设施测试革命、`R02` 复审对照与 `v1.1.0-rc.1` 收口

> **依赖**：`M29`、`M30`、`M31`、`M32` 全部本地验收通过。**并行批次**：`1.1 · Wave 4`（全仓收口与发版门禁）。

---

## 一、目标

彻底终结“纯 Mock 孤岛”测试反模式，建立总仓与 CI 统一的 **真 Redis(Lua) + 真 PostgreSQL + 真 SQL 引擎 + 4 协议脱敏 VCR 录播 + 对抗属性模糊测试** 淬火门禁（`pnpm run check:infra`）；同步拆解遗留巨无霸测试、更新 `docs/MIGRATION.md` / `docs/SEAMS.md` / `docs/COMPATIBILITY.md` 完整 `1.0 -> 1.1` 升级手册，按与 `R01` 完全一致的外部严苛标准产出 **`docs/reviews/R02-v1-1-post-refactor-reaudit.md`** 进行量化前后对照，达标后进入 `v1.1.0-rc.1` 拓扑发版窗口。

---

## 二、非目标

- ❌ **不未经用户发版口令擅自向远端推送 Tag 或发布 PyPI/npm**：本里程碑在本地隔离构建三矩阵与真容器全绿 + `R02` 复审达标后暂停待确认，获批后再按 `docs/RELEASING.md` 拓扑发版；
- ❌ **不在 CI 中依赖公网真实付费模型 API Key**：模型协议集成采用脱敏录制 VCR 夹具（保留手工可选 live 烟雾脚本，但 CI 零外网付费依赖保证确定性）。

---

## 三、前置调研

### 3.1 内部调研（四问与源码证据）

| 问题 | 具体证据 |
| --- | --- |
| **复用哪些已有模块** | 总仓 `scripts/{check,contract-check,version-matrix,status,repos}.mjs`、`package.json`、`docs/{MIGRATION,SEAMS,COMPATIBILITY,ARCHITECTURE}.md`；全部 8 个子仓的 `.github/workflows/ci.yml` 及 `tests/` 目录 |
| **哪些接口需增删调整** | 1. **总仓协同脚本**：`package.json` 与 `scripts/check.mjs` 新增 `check:infra`（支持 `--redis-url` / `--postgres-url` 或本地 Docker 编排）；<br>2. **各子仓 CI**：在 `agent-runtime`、`agent-plugins`、`safe-sql` 的 `.github/workflows/ci.yml` 增配真实 `redis:7` 与 `postgres:16` `services` 容器并运行 `pytest -m infra`；<br>3. **`agent-llm` 测试夹具**：新增 `tests/fixtures/vcr/{openai_completions,openai_responses,anthropic_messages,google_genai}/*.json` 脱敏录播套件；<br>4. **总仓文档**：刷新 `MIGRATION.md`（完整 `1.0 -> 1.1` 破坏性变更迁移对照表）、`SEAMS.md`、`COMPATIBILITY.md`，并新建 `docs/reviews/R02-v1-1-post-refactor-reaudit.md`。 |
| **与既有设计的冲突点** | `D29` 正式取代 `MIGRATION.md` 原“4 处垫片保留至 `2.0.0`”条款，本里程碑负责同步刷新所有引用处并执行 `eng-audit` 机械+逻辑一致性复查，杜绝旧条款残留。 |
| **受哪些已落定决策约束** | `C01`、`C54`、`C66`–`C76`、`D29`–`D36`。 |

### 3.2 外部调研判定

- **不需要新增外部调研**。原因：GitHub Actions Service Containers（Redis 7 / PostgreSQL 16）、`pytest` marker 分层、`hypothesis` 与 `fast-check` 均为成熟稳定标准。

---

## 四、交付物

- [ ] **真实基础设施容器测试套件（`C76`）**：
  - [ ] **真 Redis（Lua + Pub/Sub）**：在真实 Redis 7 实例运行 `agent-runtime` 全部 4 段生产 Lua 脚本（`_LUA_PUBLISH_EVENT`、`_LUA_CLEAR_ACTIVE_RUN`、`_LUA_GETDEL`、`RedisHitlDraftStore` 5-ARGV Lua）、`agent-plugins` `RedisQuotaStoreAdapter` 原子扣减 Lua、跨 Worker Pub/Sub 取消阻塞流、`xread` 断连退避与 `shutdown()` 连接零泄漏核验；
  - [ ] **真 PostgreSQL（asyncpg）**：在真实 PostgreSQL 16 实例运行 `agent-runtime-sqlalchemy` 全部 7 表 DDL、`BoundSessionProvider` 并发 `IntegrityError` SAVEPOINT 恢复（断言外层事务可继续提交）、`EmbeddedJsonAuditStore` `FOR UPDATE` 并发更新、`MessageCodecAdapter` `pg_advisory_xact_lock` 并发写 `seq`、`TIMESTAMP WITHOUT TIME ZONE` / `WITH TIME ZONE` 双时区列与 `MappedSqlTaskLedgerStore` 扁平产物闭环；
  - [ ] **真 SQL 引擎**：在真实 PostgreSQL + DuckDB + SQLite 上执行 `safe-sql` 沙箱绕过拦截与渲染执行、`excel/chunker.py` 多方言分块与全局排序一致性验证。
- [ ] **四协议 VCR 录播与对抗属性测试（`C76`）**：
  - [ ] `agent-llm` 落地 OpenAI Chat / OpenAI Responses / Anthropic Messages / Google GenAI 4 套脱敏 VCR 录播夹具（覆盖多 thinking 块签名、`redacted_thinking`、工具参数增量截断、HTTP 200 内联永久错、`promptFeedback.blockReason`、429 HTTP-date `Retry-After`）；
  - [ ] 确认 `agent-protocol`（`hypothesis` + `fast-check`）与 `safe-sql`（`hypothesis`）对抗属性测试全部纳入 `check:fast` 常态门禁；
  - [ ] 完成旧巨无霸测试拆解与公共 `conftest.py` 收敛（全仓无 >200 LOC 单体测试函数，无 monkey-patch 死代码自证用例）。
- [ ] **总仓协同脚本、CI 升级与全生态隔离共存**：
  - [ ] 总仓 `scripts/check.mjs` + `package.json` 落地 `pnpm run check:infra` 与可选 `docker-compose.test.yml`；
  - [ ] 子仓 `.github/workflows/ci.yml` 开启 `redis:7` / `postgres:16` 容器门禁；
  - [ ] 执行全 12 包（9 PyPI wheel + 3 npm tarball）纯隔离安装与 PEP 420 共存烟雾实测；
  - [ ] 同步更新 `docs/MIGRATION.md`（完整 `1.0 -> 1.1` 迁移手册）、`docs/SEAMS.md`、`docs/COMPATIBILITY.md`、`docs/ARCHITECTURE.md` 与 `CHANGELOG.md`。
- [ ] **`R02` 独立复审与前后量化对照**：
  - [ ] 独立重新审视全 8 仓源码并落盘 **`docs/reviews/R02-v1-1-post-refactor-reaudit.md`**，逐项对照 `R01`：14 项 P0 缺陷清零率、大文件数量变化、状态面与顶层导出收敛数据、五维度前后评分变化（目标综合分 ≥ 88 / 100）。

---

## 五、数据模型变更

- 无新业务表结构变更；新增总仓测试基础设施编排文件（如 `docker-compose.test.yml`）与 `agent-llm/tests/fixtures/vcr/` 脱敏录播夹具数据。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元** | `check:fast` 全 8 仓单测 + `hypothesis`/`fast-check` 属性模糊测试 | 各子仓 `tests/` |
| **集成** | `check:infra` 真 Redis 7（Lua/PubSub）+ 真 PostgreSQL 16（SAVEPOINT/锁/UTC）+ 真 DuckDB/SQLite + `agent-llm` 4 协议 VCR 录播 + `contract-check.mjs`（零 `isEmptyDefault`） | `scripts/check.mjs`、各子仓 `tests/*infra*` & `tests/fixtures/vcr/` |
| **E2E** | 9 PyPI wheel + 3 npm tarball 隔离环境全链路联调（含 FastAPI SSE -> Redis -> PG -> `AgentClient` -> `agent-web-demo` 完整闭环） | 隔离验测工作区 + `agent-web-demo/tests/` |
| **故障注入** | 真 Redis 断连/重启退避、真 PG 唯一约束碰撞外层事务存活、SSE 客户端强断连零连接泄漏、并发取消与超时全矩阵压测 | 各子仓 `tests/*infra*` & 故障注入套件 |

---

## 七、验收门禁

```
—— 文档阶段（当前状态）——
[x] 九段结构完整
[x] 内部调研四问带具体模块路径/接口名/编号证据
[x] 外部调研已判定不需要并给出理由
[x] 交付物每条可客观验证
[x] 数据模型变更已明确
[x] 覆盖率门禁：N/A（尚未进入本里程碑编码阶段）

—— 编码阶段（开工后逐项打勾）——
[ ] pnpm run check:fast、pnpm run check:infra、pnpm run contract、pnpm run matrix:strict 全绿通过
[ ] 覆盖率达标（阈值以 AGENTS.md 为唯一权威），且全仓 0 个 >200 LOC 单体测试函数、0 处 monkey-patch 死代码自证测试
[ ] 4 段生产 Lua 脚本在真 Redis 7 上 100% 实跑通过；PG 6 处冲突路径在真 PostgreSQL 16 上 100% 实跑通过
[ ] docs/reviews/R02-v1-1-post-refactor-reaudit.md 已落盘：R01 14 项 P0 缺陷 100% 清零，五维度综合评分达到目标线（≥ 88/100）
[ ] docs/MIGRATION.md、docs/SEAMS.md、docs/COMPATIBILITY.md、ROADMAP.md 与全 8 仓 CHANGELOG.md 已完成一致性审查（0 死链、0 旧垫片残留条款）
[ ] 经用户确认验收并下达发版口令后，按 L0 -> L1 -> L2 -> Demo 拓扑锁步发布 v1.1.0-rc.1
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| 本地开发机可能未常驻启动 Docker 守护进程 | `check:infra` 支持两种模式：优先读取环境变量 `TEST_REDIS_URL`/`TEST_POSTGRES_URL`，未配置时自动检测 Docker 拉起临时容器；同时保持 `check:fast` 秒级零容器可用 |
| `R02` 复审如发现新的 P0/P1 回归或未达 88 分门槛 | 严格阻断 `v1.1.0-rc.1` 发版，按 `R02` 清单追加修补轮次直至复审 0 阻断级遗留 |

---

## 九、验收记录

> 留待 `M33` 编码、`check:infra` 真容器验收与 `R02` 复审完成后由执行者如实填写。
