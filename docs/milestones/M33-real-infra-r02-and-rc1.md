---
title: M33 · 真实基础设施测试革命、R02 复审对照与 v1.1.0-rc.1 收口
type: milestone
status: completed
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

- [x] **真实基础设施容器测试套件（`C76`）**：
  - [x] **真 Redis（Lua + Pub/Sub）**：在真实 Redis 7（`redis:7-alpine`）实跑 `agent-runtime` `test_infra_redis_real.py`（4 段生产 Lua、跨 Worker Pub/Sub 取消、`xread` 断连退避与 `shutdown()` 连接零泄漏）与 `agent-plugins` `RedisQuotaStoreAdapter`/`RedisHitlDraftStore` 并发 Lua 测试；
  - [x] **真 PostgreSQL（asyncpg）**：在真实 PostgreSQL 16（`postgres:16-alpine`）实跑 `agent-runtime-sqlalchemy` `test_postgres_infra.py`（4 passed：SAVEPOINT、8 协程 `pg_advisory_xact_lock`、双时区 UTC、`FOR UPDATE`、`JSON().with_variant(JSONB(), "postgresql")` + `TypeDecorator` `jsonb_typeof`）；
  - [x] **真 SQL 引擎**：在真实 PostgreSQL 16 + DuckDB + SQLite3 上执行 `safe-sql` 沙箱拦截、字面量执行、`OFFSET ... LIMIT`/`FETCH FIRST` 剥离及 `excel/chunker.py` 多方言分块与全局排序一致性验证。
- [x] **四协议 VCR 录播与对抗属性测试（`C76`）**：
  - [x] `agent-llm` 落地 4 协议 10 份脱敏 JSON VCR 夹具（`tests/fixtures/vcr/`）与 `tests/test_vcr_four_protocols.py`（诚实说明：当前为合成协议样本回放，已记入 `R02`）；
  - [x] `agent-protocol`（`hypothesis` + `fast-check`）与 `safe-sql`（`hypothesis`）对抗属性测试全部纳入 `check:fast` 常态门禁；
  - [x] 完成全部巨无霸测试拆解（**全 8 仓 Python 与 TS `>200 LOC` 测试函数/用例块 26 → 0**，零删断言，裸 `await *.wait()` 归零）。
- [x] **总仓协同脚本、CI 升级与全生态隔离共存**：
  - [x] 总仓 `scripts/check.mjs` + `package.json` 落地 `pnpm run check:infra` 与 `docker-compose.test.yml`（支持 `--infra`、`--no-sync`、`--docker`、`--redis-url`、`--postgres-url`）；
  - [x] `agent-runtime`、`agent-plugins`、`safe-sql` `.github/workflows/ci.yml` 开启 `redis:7-alpine` / `postgres:16-alpine` `infra-tests` 容器 job；
  - [x] 执行全 12 包（9 PyPI wheel `1.1.0rc1` + 3 npm tarball `1.1.0-rc.1`）纯隔离安装与 PEP 420 共存烟雾实测；
  - [x] 同步更新 `docs/MIGRATION.md`、`docs/SEAMS.md`、`docs/COMPATIBILITY.md`、`docs/ARCHITECTURE.md` 与全 8 仓 `CHANGELOG.md`。
- [x] **`R02` 独立复审与前后量化对照**：
  - [x] 3 路全新独立只读交叉审查全部 `PASS`（0 P0 / 0 P1），落盘 **`docs/reviews/R02-v1-1-post-refactor-reaudit.md`**（14/14 P0 清零、综合评分 **88 / 100** vs `R01` `73 / 100`）。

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

—— 编码阶段（已完成本地验收与锁步升版，停在就绪态等待发版口令）——
[x] `version-matrix.mjs --strict`、`contract-check.mjs`（67/67）、`check:fast --no-sync`、`check:infra --no-sync` 全绿通过
[x] 覆盖率全部达标（>= 85%），且全仓 0 个 `>200 LOC` 单体测试函数、0 处裸 `await *.wait()`、0 处 monkey-patch 死代码自证
[x] 真 Redis 7 + 真 PostgreSQL 16 容器门禁全部实跑通过（合计 **13 passed in 2.5s**）
[x] `docs/reviews/R02-v1-1-post-refactor-reaudit.md` 已落盘：`R01` 14 项 P0 缺陷 100% 清零，综合评分 **88 / 100**（+15 分）
[x] `docs/MIGRATION.md`、`docs/SEAMS.md`、`docs/COMPATIBILITY.md`、`docs/ARCHITECTURE.md`、`ROADMAP.md` 与全 8 仓 `CHANGELOG.md` 已完成一致性核查（0 死链、0 旧垫片残留条款）
[ ] 经用户确认验收并下达发版口令后，按 `L0 -> L1 -> L2 -> Demo` 拓扑推送 Tag 发布 `v1.1.0-rc.1`（当前严禁擅自 push/tag/publish）
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| 本地开发机可能未常驻启动 Docker 守护进程 | `check:infra` 支持两种模式：优先读取环境变量 `TEST_REDIS_URL`/`TEST_POSTGRES_URL`，未配置时自动检测 Docker 拉起临时容器；同时保持 `check:fast` 秒级零容器可用 |
| `R02` 复审如发现新的 P0/P1 回归或未达 88 分门槛 | 严格阻断 `v1.1.0-rc.1` 发版，按 `R02` 清单追加修补轮次直至复审 0 阻断级遗留 |

---

## 九、验收记录

> **状态**：✅ 已完成真容器全绿实测、`R02` 全 3 路独立交叉审查 `PASS`（**88 / 100**）、文档一致性核查及全 8 仓锁步升版 `1.1.0rc1` / `1.1.0-rc.1` 本地提交（**未 push、未打 Tag、未发包至 PyPI/npm、未改动总仓 `repos/*` 子模块指针**；停在本地就绪态等待最终发版口令）。

### 9.1 全 8 仓最终本地 Commit 与锁步版本

| 子仓 | 本地 Commit | 锁步版本 | 主要验证结果 |
| --- | --- | --- | --- |
| `agent-protocol` | `94fe590` | `1.1.0rc1` / `1.1.0-rc.1` | Py 34 passed / TS 6 files 28 passed（含 `hypothesis`/`fast-check`） |
| `agent-llm` | `08c730e` | `1.1.0rc1` | 94 passed / **`88.95%`**（4 协议 10 份 VCR + `ROUTER_CLOSED` 四端短路） |
| `safe-sql` | `5339ae9` | `1.1.0rc1` | `not infra` 52 passed / **`89.94%`** + 真 PG 16 **5 passed** |
| `agent-core` | `df4929d` | `1.1.0rc1` | `mypy src tests` 58 文件 0 错误 / 108 passed / **`91.65%`** |
| `agent-runtime` | `c291d2f` | `1.1.0rc1`（3 包） | 主包 65/`87.98%` + FastAPI 14/`95.74%` + SQLA 32/`91.00%` + 真 Redis 7 **1 passed** + 真 PG 16 **4 passed** |
| `agent-web-core` | `ce92eba` | `1.1.0-rc.1`（2 包） | `pnpm run check` **7 files / 58 passed**（Stmts `90.04%`） |
| `agent-plugins` | `3e64514` | `1.1.0rc1`（2 包） | 主包 119/`90.21%` + `agent-eval` 26/`89.65%` + 真 Redis 7/PG 16 **3 passed** |
| `agent-web-demo` | `19aa0e8` | `1.1.0-rc.1`（`private`） | `pnpm run check` **4 files / 33 passed** + `vite build` 270ms |

### 9.2 总仓门禁与 12 包隔离共存验收

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，12 包全部锁步 `1.1.0rc1` / `1.1.0-rc.1`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **67/67** 黄金夹具 + 双向往返全一致（零 `isEmptyDefault`）。
- `node scripts/check.mjs --infra --no-sync`（Docker `redis:7-alpine` `16379` + `postgres:16-alpine` `25432`）：**13 passed in 2.5s**（测毕已 `down -v` 清理）。
- 全新 Python 3.12 venv 安装全部 9 个 `1.1.0rc1` wheel：`ECO_9_WHEELS_PEP420_COEXIST_OK 9 74`；`agent-eval` 与 `agent-plugins[pdf]` 独立 venv 均验证零 `agent-runtime` 反向依赖；3 个 Node 仓零 `file:/tmp` 残留。
- 全部 12 包产物留存于 `/tmp/agent-kit-1.1rc1-dist/`（9 wheel + 3 tarball）。

### 9.3 独立审查 -> 修复 -> 终审闭环

- **Lane 1（L0，`ee1d776f`）**：`PASS`（0 P0/P1；顺手收口 `contract-check.mjs` `--no-sync`、`schema_sync.test.ts` `import.meta.url`、`openai_responses.py` 交替分片排序与 `router.py` `ROUTER_CLOSED` 四端短路）。
- **Lane 2（L1，`17dd445d`）**：检出 1 P1（`embedded_audit.py` `with_variant(JSONB)` 错发 `json_typeof`）→ `M33d` 根治并对称 SQLite 排除集、清零 18 处裸 `.wait()` → **`R02 Lane 2 Re-Reviewer`（`3e4575b7`）裁决 `PASS`**。
- **Lane 3（L2+Demo+跨仓接缝，`589a5a5e`）**：检出 2 P1（`[pdf]` 隐式依赖 `hitl_confirm`、`on_revise` 终轮 `allow_custom_input`）→ `M33e` 下沉 `_sanitize.py` 并补齐闭环 + 3 P2 → **`R02 Lane 3 Re-Reviewer`（`d1cf8761`）裁决 `PASS`**。
