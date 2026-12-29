# 版本兼容矩阵

最后更新：2026-12-29

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单及跨仓依赖对齐状态：
- **当前公网正式稳定基线**：**`v1.2.0` GA**（8 子仓 / 12 公开包：9 PyPI + 3 npm；协同 `markdown-kit@0.8.x`）。
- **当前公网预发布基线（RC 渠道）**：**`v1.3.0-rc.1`**（**9 子仓 / 13 公开包：10 PyPI + 3 npm**，npm `dist-tags.rc=1.3.0-rc.1`，`latest=1.2.0` 未被覆写；详见下方「零」节）。

跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.2 -> v1.3` / `v1.1 -> v1.2` 演进与 `v1.0 -> v1.1` 历史迁移对照见 [迁移指南](MIGRATION.md)。

## 零、`v1.3.0-rc.1` 锁步预发布子仓库矩阵（✅ 已公网发布至 RC 渠道）

> [!NOTE]
> 全部 9 个子仓已合入 `main`、对齐跨仓依赖（`>=1.3.0rc1,<2.0` / `^1.3.0-rc.1`）并完成 `L0 -> L1 -> L2 -> agent-evolve -> Demo` 拓扑公网预发布（8 个发包仓均推送 `v1.3.0-rc.1` Tag，第 9 独立仓 `TidaltoLabs/agent-evolve` 已建仓入 `.gitmodules` 并正式迁入 `scripts/repos.mjs`；`agent-web-demo` 仅推 `main` 不打 Tag）。**npm 3 包 `dist-tags.latest` 仍安全保留 `1.2.0` GA，`rc` 指向 `1.3.0-rc.1`。**

| 子仓库 | 层级 | 运行时 | 已发布预发布版 | Commit / Tag | 入 `.gitmodules` | 核心内容与发布验证 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.0rc1` / `1.3.0-rc.1` | `907b9e4` / `v1.3.0-rc.1` | 是 | M44a：可选可空 `runtimeKey`/`checkpointId`/`checkpointSha`（缺省零 diff）；Actions `52438542848` `success` |
| `agent-llm` | L0 | Python | `1.3.0rc1` | `5ab20c4` / `v1.3.0-rc.1` | 是 | M44b：`EvolveBudgetGuard`、盲评辅助、`R08 P2-9`；Actions `52438610993` `success` |
| `safe-sql` | L0 | Python | `1.3.0rc1` | `5b1b26d` / `v1.3.0-rc.1` | 是 | M44c：只读契约边界测试（62 项导出、零 `sqlglot` 顶层导入）；Actions `52438561062` `success` |
| `agent-core` | L1 | Python | `1.3.0rc1` | `f1c49a9` / `v1.3.0-rc.1` | 是 | M45：`agent_core.checkpoint`、`ShadowWriteInterceptor`、R08 加固；补齐 `--prerelease=allow` 冒烟；Actions `52439218965` `success` |
| `agent-web-core` | L1 | Node / TS | `1.3.0-rc.1`（2 包） | `4bc046e` / `v1.3.0-rc.1` | 是 | M46b：`CheckpointSeriesState`、5 管理端点、`O2` 拆分、R08 对齐；Actions `52439013042` `success` |
| `agent-runtime` | L1 | Python | `1.3.0rc1`（3 包） | `47b795e` / `v1.3.0-rc.1` | 是 | M46a：无表 Checkpoint 套件、Pin-on-Ingress、FastAPI 管理路由、R08 加固；Actions `52439598377` `success` |
| `agent-plugins` | L2 | Python | `1.3.0rc1`（2 包） | `ab9946a` / `v1.3.0-rc.1` | 是 | M47：`agent-eval` 五件套 + `ThreeSetGate`、`tools_manifest`、R08 加固；Actions `52440009742` `success` |
| `agent-evolve` | L2 | Python | `1.3.0rc1`（第 10 PyPI 包） | `315f6a4` / `v1.3.0-rc.1` | 是 | M48：第 9 独立仓、统一 `release.yml` + 首次 PyPI OIDC 发布、闭环 **P1-15**；Actions `52440412369` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.0-rc.1`（`private`） | `8174f7c` / 无 Tag | 是 | M49：三线收敛图、审批警示、依赖对齐 `^1.3.0-rc.1`（仅推 `main`） |

> 注：公网 PyPI 全 10 包 `==1.3.0rc1` 无缓存隔离共存验证通过（`tidaltolabs.__file__ is None`），`tidaltolabs-agent-evolve==1.3.0rc1` 最小隔离零加载 `sqlalchemy`/`fastapi`/`uvicorn`/`agent_runtime`/`safe_sql` 验证通过；已通过 [R08 双轮红队盲审](reviews/R08-v1-3-redteam-audit.md)（**`PASS · P0=0, P1=0`**）。

## 零-B、`v1.3.0-rc.2` 本地候选子仓库矩阵（待发版确认，未 push）

> [!NOTE]
> 以下为基于 `v1.3.0-rc.1` 叠加真实宿主联审校准的本地候选基线（**全部未 `git push`、未打 Tag、未发包**），已通过 [R09 第二轮独立只读红队盲审](reviews/R09-v1-3-rc2-redteam-audit.md)（**`PASS · P0=0, P1=0`**）。**当前全部 9 仓包版本号仍锁步保留 `1.3.0rc1` / `1.3.0-rc.1`**，待发版确认后再统一升版至 `1.3.0rc2` / `1.3.0-rc.2` 并按拓扑推送 Tag 发布；上方 `v1.3.0-rc.1` 线上基线表保持不变。

| 子仓库 | 层级 | 运行时 | 当前本地候选版本（待升版） | 本地分支 / Commit | 较 `rc.1` 状态 | 核心演进摘要 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.3.0rc1` / `1.3.0-rc.1` | `feat/v1.3-rc2` / `5515737` | 本地改动未推 | `AsyncTaskRecord` 可选溯源三字段与 Pin-on-Ingress 合并语义 |
| `agent-llm` | L0 | Python | `1.3.0rc1` | `main` / `5ab20c4` | 无代码改动 | 保持 `v1.3.0-rc.1`（待锁步同步升版） |
| `safe-sql` | L0 | Python | `1.3.0rc1` | `main` / `5b1b26d` | 无代码改动 | 保持 `v1.3.0-rc.1`（待锁步同步升版） |
| `agent-core` | L1 | Python | `1.3.0rc1` | `feat/v1.3-rc2` / `fdf2756` | 本地改动未推 | `ShadowWriteInterceptor` `deny_tools`/`deny_predicate`、`ToolRecordReplayInterceptor`、`hook_param_bounds`、`resolve_prompt_slot` |
| `agent-web-core` | L1 | Node / TS | `1.3.0-rc.1`（2 包） | `feat/v1.3-rc2` / `af12de9`（含 `29f108d`） | 本地改动未推 | 独立 `CheckpointAdminClient`、`unwrapResponse`、`detectOverfitSuspected`、R09 P1-01/P1-02 与 P2-1 对齐 |
| `agent-runtime` | L1 | Python | `1.3.0rc1`（3 包） | `feat/v1.3-rc2` / `89fef54`（含 `1c6a321`） | 本地改动未推 | `CheckpointArchiveStorage`/对象存储适配、独立管理与 Worker 路由、SQLAlchemy 3 表适配器、`checkpoint_pinning`、R09 P1-03..P1-09 |
| `agent-plugins` | L2 | Python | `1.3.0rc1`（2 包） | `main` / `ab9946a` | 无代码改动 | 保持 `v1.3.0-rc.1`（待锁步同步升版） |
| `agent-evolve` | L2 | Python | `1.3.0rc1`（第 10 PyPI 包） | `feat/v1.3-rc2` / `518cffe`（含 `e6004b3`） | 本地改动未推 | 双向控制面闭环、`tenant_scope`、敏感键归一化拦截、录播回放、R09 P1-03/P1-07 与 SSRF/原子写加固 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.3.0-rc.1`（`private`） | `feat/v1.3-rc2` / `4f3ba7d`（含 `6f30786`） | 本地改动未推 | `approved` 7 态、预览/审阅面板、R09 P1-02 对齐、过拟合阈值 `0.15` |
| `agent-kit`（总仓） | 治理 | Node ESM | — | `main` / `bacfe22`（含 `bf3137e`） | 领先远端 `7975103` | `test_v13_rc2_closed_loop_e2e.py` 与 7 项 R09 P1 回归断言 |

> 验证摘要：本地 `/tmp/agent-kit-1.3rc2-dist/` 13 个产物（10 `.whl` + 3 `.tgz`）通过 `test_v13_rc2_closed_loop_e2e.py`、`test_v13_evolve_e2e.py`、`contract-check.mjs`（73/73）、`version-matrix.mjs --strict` 与 `min5-venv` 零反向泄漏哨兵。

## 一、`v1.2.0` GA 锁步正式版子仓库矩阵（✅ 已公网正式发布并终验全绿）

> 说明：基于 `v1.2.0-rc.2` 双宿主联审与 [R07 终局深度自审与三轮红队复审](reviews/R07-v1-2-ga-pre-release-audit.md)（**`PASS · 0 P0 / 0 P1`**），经 `v1.2.0-rc.3` 获两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）双双签字 **`Go for v1.2.0 GA`** 后，全部 8 个子仓零业务逻辑差异锁步切正至 **`v1.2.0` GA**。跨仓依赖统一对齐 `>=1.2.0,<2.0` / `^1.2.0`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网发布（7 个发包仓均已推送正式 Tag `v1.2.0`；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。npm 3 包 `dist-tags.latest` 均已切换至 **`1.2.0`**（历史 `rc` dist-tag 保持 `1.2.0-rc.3`）。

| 子仓库 | 层级 | 运行时 | 已发布正式版 | Commit / Tag | 核心演进与发布验证 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.2.0` / `1.2.0` | `9255f51` / `v1.2.0` | `ToolResultKind`、随包 Golden Fixtures、`release_check` 精确边界 + `__version__` 校验、`release.yml` npm 幂等/回退、`TurnUsage.cache_hit_pct` 拒收字符串；Actions `50688143033` `success` |
| `agent-llm` | L0 | Python | `1.2.0` | `d236cd7` / `v1.2.0` | `LlmCallInterceptor`、`KeyedRouterPool`（活跃命中回收 TTL 过期路由器 + `evicted_total`）、`aclose_current_loop`/`aclose` 加固、`OpenAiEmbeddingsAdapter` 内联错误检测；Actions `50688155668` `success` |
| `safe-sql` | L0 | Python | `1.2.0` | `6986c65` / `v1.2.0` | `AllowedTableSpec[TMeta]`、`SafeSqlProfile`、封堵 2/3/4 段结构体点号列及 `EXISTS / COUNT (<struct>.*)` 绕过（零误杀）、`StaticCheckIssue.details` 只读 `MappingProxyType`；Actions `50688169440` `success` |
| `agent-core` | L1 | Python | `1.2.0` | `985f792` / `v1.2.0` | `LocaleProfile`/`AgentKitProfile`、聚合门面、`compat_check` CLI、`DisclosureMode` + KV 前缀保真、`AgentContext.step: int = 0` 同步/复位、`agent_core.testing` 双打；Actions `50688498336` `success` |
| `agent-web-core` | L1 | Node / TS | `1.2.0`（2 包） | `fe994a7` / `v1.2.0` | `hydratePersistedTurn` / `cloneMutable`、`mergeLegacyMetadata` 三档确定性优先级（`原键 > alias > camelize`）、`customArtifacts` 贯通 `itemOptions`；Actions `50688493107` `success` |
| `agent-runtime` | L1 | Python | `1.2.0`（3 包） | `c844825` / `v1.2.0` | `ObjectStorageSqlArtifactStore` 对称 `owner_codec`/`base_where`/防劫持/TOCTOU/`wait_background_tasks`、`AgentRuntimeHandlers`、FastAPI 首帧超时断连修复、终态超时竞态与 `_flush_task` 5 路径纳管、Redis Lua `stream_maxlen`/禁用 `SCRIPT` 回退；Actions `50688761715` `success` |
| `agent-plugins` | L2 | Python | `1.2.0`（2 包） | `530b2b9` / `v1.2.0` | `SingleAsyncDispatchPerTurnHook` 跨步释放、`AsyncTaskDeliveryCardBridge` 并发锁/全终态互斥单调保护/延迟记忆、`excel/granularity` `sql_profile`、`ReportFastRouteHook` 双语、`GoldenEvalRunner` 富遥测；Actions `50689200998` `success` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.2.0`（`private`） | `a9a43f3`（仅 `main`） | 依赖对齐 `^1.2.0`（`markdown-kit` `^0.8.1`）、`mockFetch.ts` 版本对齐 `1.2.0`；40/40 测试与远端 CI `50689096265` `success` |

## 二、上一正式版基线矩阵（`v1.1.0` GA，历史留档）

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

## 三、公开 PyPI 包清单（既有 9 包已发布 + 第 10 包本地候选，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 正式稳定线 (`GA`) | 历史 RC 线（`v1.2.0`） | 上一正式版 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.2.0` | `1.2.0rc3` | `1.1.0` |
| `agent-evolve`（待建仓） | `tidaltolabs-agent-evolve` | `tidaltolabs.agent_evolve` | 未发布（待 `v1.3.0`） | 本地候选 `1.3.0rc1` | — |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 四、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `latest` 稳定线（已发布） | `rc` 历史线 | 更早 `rc` 历史线 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.2.0` | `1.2.0-rc.3` | `1.2.0-rc.2` / `1.2.0-rc.1` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.2.0` | `1.2.0-rc.3` | `1.2.0-rc.2` / `1.2.0-rc.1` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.2.0` | `1.2.0-rc.3` | `1.2.0-rc.2` / `1.2.0-rc.1` / `1.1.0-rc.3` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 五、`v1.2.0` GA 公网纯稳定版终验摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.2.0`，全部跨仓内部依赖统一对齐 `>=1.2.0,<2.0` / `^1.2.0`（`markdown-kit` 依赖维持 `>=0.8.1,<1.0` / `^0.8.1`）。
- `node scripts/contract-check.mjs`：全部黄金夹具及 5 项严格 Schema / 归约语义一致性校验一致通过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.2.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_12GA_OK: 9`**（`tidaltolabs.__file__ is None`、`load_golden_fixtures("sse-events.json")`、`AgentContext.step == 0`、`ObjectStorageSqlArtifactStore.wait_background_tasks` 全部核验通过）。
- 公网 PyPI 裸装 `tidaltolabs-agent-plugins==1.2.0` + `tidaltolabs-agent-eval==1.2.0` 导入 19 个非 runtime 模块：**`PUBLIC_PYPI_12GA_ZERO_LEAK_OK: 19`**（零 `tidaltolabs.agent_runtime` 与零 `tidaltolabs.safe_sql` 渗漏）。
- 公网 npm `dist-tags` 核验：**`PUBLIC_NPM_3PKG_12GA_LATEST_OK`**（3 包 `latest` 均已切换至 **`1.2.0`**，历史 `rc` 保持 `"1.2.0-rc.3"`）。
- 真基础设施与真跨仓 E2E（[R07 报告](reviews/R07-v1-2-ga-pre-release-audit.md)）：真 Redis 7 + 真 PG 16 **`16/16 PASSED (0 skipped)`**；`scripts/test-e2e.mjs` 现构 9 个 wheels 内存模式 **`12/12 PASS`**、真基建模式 **`14/14 PASS`**。
- 双宿主联合终审（基于 `v1.2.0-rc.3`，与 `v1.2.0` GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.2.0 GA`**。
- `agent-web-demo`（`a9a43f3`，`private: true`，仅 `main`）：远端 CI **`50689096265` success**（40/40 用例 + `vite build` 全绿）。

## 六、`v1.1.0` GA 公网纯稳定版终验摘要（历史留档）

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0`，内部依赖边界统一 `>=1.1.0,<2.0` / `^1.1.0`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性全过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.1.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_GA_OK`**（`tidaltolabs.__file__ is None`）。
- 公网 npm `dist-tags` 核验：3 包 `latest` 均已切换至 **`1.1.0`**。
- 双宿主联合终审（基于 `v1.1.0-rc.3`，与 GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.1.0 GA`**。
