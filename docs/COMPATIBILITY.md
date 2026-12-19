# 版本兼容矩阵

最后更新：2026-12-19

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 **`v1.1.0-rc.1` 架构纯化与真实故障淬火本地就绪候选基线** 及协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.0.0 -> v1.1.0` 破坏性变更迁移清单见 [迁移指南](MIGRATION.md)，独立复审对照见 [R02](reviews/R02-v1-1-post-refactor-reaudit.md)。

## 一、子仓库收口矩阵（`v1.1.0-rc.1` 本地就绪，待发版口令）

> 说明：以下 8 个子仓已完成本地 `main` 提交与全量隔离验测，**尚未推送远端、未打 Tag、未发布至 PyPI/npm**（上一线上正式版为 `v1.0.0` GA）。

| 子仓库 | 层级 | 运行时 | 候选版本 | 本地 Commit | 主要收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0rc1` / `1.1.0-rc.1` | `94fe590` | 单一 JSON Schema 源 `v1.1.0`、清零 5 漂移与 `isEmptyDefault`、BI 字段入 `metadata`、`schema_sync.test.ts` `import.meta.url` |
| `agent-llm` | L0 | Python | `1.1.0rc1` | `08c730e` | JSON 数据目录外置、`SystemOne` 插件化、P0-9/10 清零、4 协议 10 份 VCR 夹具、`ROUTER_CLOSED` 四端短路与孤儿分片排序归并 |
| `safe-sql` | L0 | Python | `1.1.0rc1` | `5339ae9` | 零强依赖、去 BI/`SpaceTable`、P0-11 封堵、真 SQLite3/DuckDB/PG16 三引擎与属性模糊测试 |
| `agent-core` | L1 | Python | `1.1.0rc1` | `df4929d` | 92→71 字段、`ExecutionProfile`、`PromptCatalog`、`__all__` 184→74、迁出 `egress_guards`、P0-1/2/3 清零、`mypy src tests` 0 错误 |
| `agent-runtime` | L1 | Python | `1.1.0rc1`（3 包） | `c291d2f` | 砍除 `AgentSessionService`/垫片、两层收口、P0-4~7 清零、真 Redis 7 + 真 PG 16 全绿、`jsonb_typeof` 变体解包、裸 `.wait()` 归零 |
| `agent-web-core` | L1 | Node / TS | `1.1.0-rc.1`（2 包） | `ce92eba` | P0-8 清零、控制器自动联动、`request`/`requestBlob` 401 单飞刷新、`circuit_breaker` 对齐、0 `>200 LOC` 用例块 |
| `agent-plugins` | L2 | Python | `1.1.0rc1`（2 包） | `3e64514` | 9 `entry_points`、零空 extras、19 符号 `__init__`、Config 对象、`P0-12/13/14` 清零、`_sanitize.py` 独立零依赖、真 Redis 7 + 真 PG 16 全绿 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0-rc.1`（`private`） | `19aa0e8` | `useAgentWorkbench.ts` 瘦身至 198 行（-43.4%）、确定性 fail-closed `htmlSanitizer.ts`、真 Blob 下载、多轮历史与远端错误态闭环 |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 候选版本（本地已验测） | 上一线上版本 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.1.0rc1` | `1.0.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.1.0rc1` | `1.0.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.1.0rc1` | `1.0.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.1.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.1.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.1.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.1.0rc1` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.1.0rc1` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.1.0rc1` | `1.0.0` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 候选预发布版本（本地已验测） | 当前线上 `latest` |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.1.0-rc.1` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.1.0-rc.1` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.1.0-rc.1` | `1.0.0` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 四、`v1.1.0-rc.1` 本地全量验测摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0rc1` / `1.1.0-rc.1`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **67/67** 黄金夹具 + `TS->Py` / `Py->TS` 双向往返全一致（零 `isEmptyDefault`）。
- `node scripts/check.mjs --fast --no-sync`（分批全量覆盖）：全 6 Python 仓与 3 Node 工程全部通过。
- `node scripts/check.mjs --infra --no-sync`（真 Redis 7 + 真 PostgreSQL 16 Docker 容器）：`safe-sql` **5 passed**、`agent-runtime` **1 passed**、`agent-runtime-sqlalchemy` **4 passed**、`agent-plugins` **3 passed**（合计 **13 passed in 2.5s**）。
- **12 包纯隔离共存烟雾**：全新 Python 3.12 venv 安装全部 9 个 `1.1.0rc1` wheel（`ECO_9_WHEELS_PEP420_COEXIST_OK 9 74`，PEP 420 `tidaltolabs.__file__ is None`、`discover_plugins()` 返回 9 插件、`AgentSessionService` 已移除）；`agent-eval` 与 `agent-plugins[pdf]` 独立 venv 均实测零 `agent-runtime` 反向依赖；3 个 Node 仓零 `file:/tmp` 残留。
- **独立复审 `R02`**：全 3 路 `PASS`（0 P0 / 0 P1），综合评分 **88 / 100**（较 `R01` `73 / 100` 提升 **+15 分**）。

## 五、已移除过渡兼容垫片（`D29`）

原 `v1.0` 的 4 处过渡兼容垫片（`agent_runtime.sqlalchemy`、`agent_runtime.fastapi`、`agent_plugins.eval`、`agent_plugins.hitl_confirm` 草案存储转发）已于 **`v1.1.0-rc.1`** 彻底移除，升级对照见 [迁移指南](MIGRATION.md)。
