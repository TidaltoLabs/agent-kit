# 版本兼容矩阵

最后更新：2026-12-20

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（当前公网正式稳定基线 **`v1.1.0` GA**；**`v1.2.0-rc.1`** 本地就绪推进中，协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.1 -> v1.2` 零破坏演进与 `v1.0 -> v1.1` 历史迁移对照见 [迁移指南](MIGRATION.md)。

## 一、`v1.2.0-rc.1` 候选子仓库收口矩阵（本地推进中，未推远端 / 未打 Tag）

> 说明：以下为 `v1.2.0-rc.1` 锁步候选矩阵（全部 8 仓已通过 [R06 终局四路红队盲审](reviews/R06-v1-2-redteam-reverification.md) **`PASS · 94/100 · 0 P0 / 0 P1`**）。发版确认前，各子仓跨仓外部依赖暂保持 `>=1.1.0,<2.0` / `^1.1.0`（`agent-runtime` 与 `agent-plugins` 单仓内部子包已对齐 `>=1.2.0rc1,<2.0`）；本地联调产物位于 `/tmp/agent-kit-1.2rc1-dist/`。待获发版指令后，统一刷齐跨仓下界并按 `L0 -> L1 -> L2 -> Demo` 推送 Tag。

| 子仓库 | 层级 | 运行时 | 本地候选版 | 本地 Commit | 当前状态与核心演进 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.2.0rc1` / `1.2.0-rc.1` | `f326e3e` | `ToolResultKind`、`load_golden_fixtures()` / TS `./fixtures/*`、3 项 P1 修复、CI 镜像兜底 + PR 模板；`R06` 路 1 `PASS`（`94/100`） |
| `agent-llm` | L0 | Python | `1.2.0rc1` | `0aec5d9` | `LlmCallInterceptor`、`KeyedRouterPool`、`HandoffPolicy.for_locale`、`RoutedEmbeddingClient.embed(disable_retry)`、`hypothesis` 属性测试；`R06` 路 1 二轮复审 `PASS`（`93/100`） |
| `safe-sql` | L0 | Python | `1.2.0rc1` | `30f55f2` | `AllowedTableSpec[TMeta]` / `QueryStaticResult[TMeta]`、`SafeSqlProfile`、`StaticCheckErrorCode`、`HiddenColumnSkipReason`、`pg`/`sr` 别名归一化；`R06` 路 1 `PASS`（`97/100`） |
| `agent-core` | L1 | Python | `1.2.0rc1` | `67fab76` | `ToolResult.result_kind`、`emit_hitl_waiting_placeholder`、`LocaleProfile`/`AgentKitProfile`、`loop`/`guards`/`memory` 门面、`testing` 双打、`compat_check`/`migrate` CLI、`DisambiguationRouterHook`、`12×12` 属性测试；`R06` 路 2 二轮复审 `PASS`（`95/100`） |
| `agent-web-core` | L1 | Node / TS | `1.2.0-rc.1`（2 包） | `6fa3844` | `hydratePersistedTurn` / `cloneMutable`、无表态零 404（含 `resumeIfActive` / `selectConversation`）、节流热路径优化、`sse-reader` 零分配熔断与 `maxTotalReconnects`；`R06` 路 4 `PASS`（`94/100`） |
| `agent-runtime` | L1 | Python | `1.2.0rc1`（3 包） | `dacd9dc` | `timeout_grace_seconds` 双层超时与三态审计栅栏、批量部分提交保护、`eval_lua_cached` 代理兼容、`artifacts/` 拆分、`ObjectStorageSqlArtifactStore`、`UNKNOWN_DIALECT`、`AgentRuntimeHandlers`、`InMemoryTurnPorts`；`R06` 路 3 二轮复审 `PASS`（`96/100`） |
| `agent-plugins` | L2 | Python | `1.2.0rc1`（2 包） | `bd28ba3` | 零 `agent_runtime` / `safe_sql` 渗漏、双语 `_i18n`、`SafeSqlProfile`、`SingleAsyncDispatchPerTurnHook`、`AsyncTaskDeliveryCardBridge`、`agent-eval` `revise` 修复与共享夹具；`R06` 路 4 `PASS`（`93/100`） |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.2.0-rc.1`（`private`） | `389b2ac` | 卸载调用 `seqStore.dispose()`、remote 模式去硬编码 `"conv_demo_1"`、`mockFetch.ts` 版本对齐；40/40 测试通过；`R06` 路 4 `PASS`（`93/100`） |

## 二、子仓库收口矩阵（`v1.1.0` GA 已正式发布基线）

> 说明：以下 8 个子仓已经两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）基于 `v1.1.0-rc.3` 联合验收并签字确认 **`Go for v1.1.0 GA`**，按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网正式版发布（7 个发包仓均已推送正式 Tag `v1.1.0`；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 主要演进与收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0` / `1.1.0` | `5995c33` / `v1.1.0` | 单一 JSON Schema 源、19 联判别联合、`HitlResolution` 对称校验、`EvidenceTablePayload<TMeta>`；锁步切正 `1.1.0` |
| `agent-llm` | L0 | Python | `1.1.0` | `8d64d82` / `v1.1.0` | 外置模型目录、`SystemOne` 插件化、`RouterOptions` 双参构造、`strip_version_suffix`、`probe` `locale`；锁步切正 `1.1.0` |
| `safe-sql` | L0 | Python | `1.1.0` | `8439ca2` / `v1.1.0` | 纯 SQL 化、统一 `lexer.py`、3 处 AST 绕过封堵、`unresolved_tables` + `extract_referenced_tables`；锁步切正 `1.1.0` |
| `agent-core` | L1 | Python | `1.1.0` | `a1aae3c` / `v1.1.0` | 正交子状态、`ExecutionProfile`、`PromptCatalog`、5 构造器 `*Config`、`ToolPauseHitl` 修复与 `loop_steps` 防御；锁步切正 `1.1.0` |
| `agent-web-core` | L1 | Node / TS | `1.1.0`（2 包） | `abbb8ce` / `v1.1.0` | 控制器自动联动、受鉴权 `request`/`requestBlob`、`EvidenceTableView<TMeta>` 与根入口规范化函数导出；锁步切正 `1.1.0` |
| `agent-runtime` | L1 | Python | `1.1.0`（3 包） | `9c20d01` / `v1.1.0` | 两层正交收口、`Ports × Config` 7 构造器规整、`MessageCodecAdapter` `ParentJoinSpec` 双拓扑与 Fail-Closed；锁步切正 `1.1.0` |
| `agent-plugins` | L2 | Python | `1.1.0`（2 包） | `e0eb3f1` / `v1.1.0` | 插件分层、`entry_points`、11 构造器 `*Config` 收敛、`ThrottledCardStreamSink` 熔断态对齐、零 `agent-runtime` 渗漏；锁步切正 `1.1.0` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0`（`private`） | `908edb4`（仅 `main`） | 依赖对齐 `^1.1.0`、`mockFetch.ts` 对齐 `1.1.0`、`htmlSanitizer.ts` 注释节点修复；37/37 测试通过、远端 CI 绿灯 |

## 三、公开 PyPI 包清单（共 9 个 `agent-kit` 包，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 已发布正式版 | 本地候选版 | 上一正式版 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.1.0` | `1.2.0rc1` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.1.0` | `1.2.0rc1` | `1.0.0` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 四、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `latest` 稳定线（已发布） | 本地候选版 | `rc` 历史线 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.1.0` | `1.2.0-rc.1` | `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.1.0` | `1.2.0-rc.1` | `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.1.0` | `1.2.0-rc.1` | `1.1.0-rc.3` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 五、`v1.1.0` GA 公网纯稳定版终验摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0`，内部依赖边界统一 `>=1.1.0,<2.0` / `^1.1.0`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性全过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.1.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_GA_OK`**（`tidaltolabs.__file__ is None`）。
- 公网 npm `dist-tags` 核验：3 包 `latest` 均已切换至 **`1.1.0`**。
- 双宿主联合终审（基于 `v1.1.0-rc.3`，与 GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.1.0 GA`**。
