# 版本兼容矩阵

最后更新：2026-12-20

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 **`v1.1.0-rc.1` 架构纯化 + 方案 B 红队深度清零本地就绪候选基线** 及协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.0.0 -> v1.1.0` 破坏性变更迁移清单见 [迁移指南](MIGRATION.md)，红队终审见 [R04](reviews/R04-v1-1-redteam-reverification.md)（对照 [R01](reviews/R01-v1-ga-external-architecture-audit.md) / [R02](reviews/R02-v1-1-post-refactor-reaudit.md) / [R03](reviews/R03-v1-1-redteam-contract-and-seam-audit.md)）。

## 一、子仓库收口矩阵（`v1.1.0-rc.1` 本地就绪，待发版口令）

> 说明：以下 8 个子仓已完成本地 `main` 提交与全量隔离验测，**尚未推送远端、未打 Tag、未发布至 PyPI/npm**（上一线上正式版为 `v1.0.0` GA）。

| 子仓库 | 层级 | 运行时 | 候选版本 | 本地 Commit | 主要收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0rc1` / `1.1.0-rc.1` | `fd5a1fa` | 19 联判别联合 + `readonly`、`HitlFormField.metadata`/`reasoningTokens`/`signature`、`circuit_breaker` 终态单调性、`SseEventFrame.model_validate` 线缆校验、组合 Schema 严格化 |
| `agent-llm` | L0 | Python | `1.1.0rc1` | `5c21cde` | 拆 `router.py`/`assembly.py`/`capabilities.py`、4 家 adapter 下沉、`WireApiRegistry` 克隆隔离、流式 `ChatStreamChunk.model`/`api`、Shared Azure helper、网关怪癖 VCR |
| `safe-sql` | L0 | Python | `1.1.0rc1` | `424b274` | 下沉零依赖 `lexer.py`（`iter_sql_tokens`/`SqlToken.closed`/`dialect_lex_flags` 原生支持 `"pg"`/`"sr"` 别名）、拆 `ast_guard.py`、MySQL 系统变量拦截与重复表别名 fail-closed |
| `agent-core` | L1 | Python | `1.1.0rc1` | `8fcc8d3` | 删 `PromptCatalog(Protocol)` 空壳、Thinking 签名/`reasoningTokens` 透传、防保留键劫持、`FrozenDict`/`FrozenList`、三方合并防环、窗口就近配对、多前导 `system` 自愈、审批 `cancel`/`revise` 防重弹、`extra_events` falsy 修复 |
| `agent-runtime` | L1 | Python | `1.1.0rc1`（3 包） | `7e73134` | 闭合 `P0-A/D/E/F/G`、`id_codec`/`status_to_db` 全打通、`BoundSessionProvider` 防死锁、`RedisStreamBroker` 拆薄至 522 LOC（`_redis_driver.py`）、统一唯一 `utc_now()`、缺口 410 与默认 `auto_fallback=False`、`LocalFsArtifactStore` `flock` + `weakref.finalize`、PG 服务端时间 Fencing、`to_protocol_chart` 透传 |
| `agent-web-core` | L1 | Node / TS | `1.1.0-rc.1`（2 包） | `da2912c` | 修复 `revise` 422 与递归/大小写脱敏对称、19 联判别联合 + `mergeCitations`、`seq-store.ts` 修复 2 处原型链 Bug（582 LOC）并补充 `fast-check@^4.11.1` 属性测试、拆 `client`/`turn-reducer`/`conversation-session`、`ChartArtifactView` 对齐、无表模式零 404 |
| `agent-plugins` | L2 | Python | `1.1.0rc1`（2 包） | `b9af0fb` | 复用 `safe-sql` 词法与 `dialect_lex_flags`（删方言别名垫片）、复用公开 `utc_now()`、`hitl_confirm.py` 拆薄至 419 LOC（`_hitl_flows.py`）、补充 `hypothesis` Excel 属性测试、对齐 `markdown-kit`、`KeyPrefixBucket` 默认 collation 安全 `SUBSTR`、`_draft_locks` 全覆盖 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0-rc.1`（`private`） | `f6a5b12` | `htmlSanitizer.ts` 854→118 LOC（`fast-check@^4.11.1` 属性测试挖出并修复 `escapeHtml` 引号转义与畸形标签名过滤 2 处缺陷）、修复 `revise` 422 与 `mockFetch` 误判、对齐 `/artifacts/{uid}` 与 404 优雅降级、`getChartTheme` 优先顶层 `echartsTheme`、无表模式门控 |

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
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性 + `TS->Py` / `Py->TS` 双向往返全一致。
- `pnpm run test:e2e`（`scripts/test-e2e.mjs` + `scripts/e2e/server.py`，零 `mockFetch`）：内存模式 **12/12 PASS**（`scripts/check.mjs --e2e` 已接入）。
- `pnpm run test:e2e:infra`（`scripts/test-e2e.mjs --infra`，真 Redis 7 + 真 PostgreSQL 16）：**14/14 PASS**（含真 Redis `Last-Event-ID` 断点续流回放与真 Postgres 对话/消息/审计持久化回读，`scripts/check.mjs --e2e-infra [--docker]` 已接入）。
- 基础设施单仓集成测试（真 Redis 7 + 真 PostgreSQL 16 Docker 容器）：`safe-sql` **104 passed**（`93.43%`、`not infra`）/ **5 infra passed**、`agent-runtime` 主包 **80 passed**（`88.43%`）/ `sqlalchemy` **43 passed**（`91.94%`）/ `fastapi` **21 passed**（`93.21%`）、`agent-plugins` 主包 **137 passed**（`90.72%`）/ `agent-eval` **26 passed**（`89.95%`）。
- Node 单元测试（含 `fast-check@^4.11.1` 属性模糊测试）：`agent-web-core` **83 passed**、`agent-web-demo` **36 passed**（`vue-tsc` 0 错 / `vite build` 255ms）。发版阶段发布上游 npm 包后在两仓执行 `pnpm install` 会将 `@tidaltolabs/*@1.1.0-rc.1` 与 `fast-check@^4.11.1` 一并写入 `pnpm-lock.yaml`。
- **独立红队终审 `R04-Final` + 方案 1 交叉复审**：均为 **0 项 P0 / 0 项 P1**。

## 五、已移除过渡兼容垫片（`D29`）

原 `v1.0` 的 4 处过渡兼容垫片（`agent_runtime.sqlalchemy`、`agent_runtime.fastapi`、`agent_plugins.eval`、`agent_plugins.hitl_confirm` 草案存储转发）已于 **`v1.1.0-rc.1`** 彻底移除，升级对照见 [迁移指南](MIGRATION.md)。
