# 版本兼容矩阵

最后更新：2026-12-21

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（当前公网正式稳定基线 **`v1.1.0` GA**；预发布候选 **`v1.2.0-rc.2`** 已全 8 仓锁步公网发布并终验全绿，协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.1 -> v1.2` 零破坏演进与 `v1.0 -> v1.1` 历史迁移对照见 [迁移指南](MIGRATION.md)。

## 一、`v1.2.0-rc.2` 锁步预发布子仓库矩阵（✅ 已公网发布并终验全绿）

> 说明：全部 8 个子仓已合入两大生产宿主（`huanxi-menagement` 与 `big-data-project`）针对 `v1.2.0-rc.1` 反馈的全部 **3 项 P1 + 6 项 P2** 精准修复，并通过独立红队交叉审查 **`PASS（0 P0 / 0 P1）`**。跨仓依赖已统一锁步对齐 `>=1.2.0rc2,<2.0` / `^1.2.0-rc.2`（`version-matrix.mjs --strict` **0 漂移**），按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网发布（7 个发包仓均已推送 Tag `v1.2.0-rc.2`；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。npm 预发布走 `rc` dist-tag 隔离，不影响 `latest=1.1.0`。

| 子仓库 | 层级 | 运行时 | 已发布 RC 版本 | Commit / Tag | 当前状态与核心演进 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.2.0rc2` / `1.2.0-rc.2` | `db9037a` / `v1.2.0-rc.2` | 锁步升版 `1.2.0rc2` / `1.2.0-rc.2`（延续 `ToolResultKind`、`load_golden_fixtures()` / TS `./fixtures/*`）；Actions `50648502965` 通过 |
| `agent-llm` | L0 | Python | `1.2.0rc2` | `daea3be` / `v1.2.0-rc.2` | `KeyedRouterPool` 明确 `retired_count` 口径并新增累计只读属性 `evicted_total`；Actions `50648518175` 通过 |
| `safe-sql` | L0 | Python | `1.2.0rc2` | `0636065` / `v1.2.0-rc.2` | 文档注释注明 `StaticCheckErrorCode` 与 `HiddenColumnSkipReason` 为 `typing.Literal` 类型别名（配套常量为 `frozenset[str]`）；Actions `50648534088` 通过 |
| `agent-core` | L1 | Python | `1.2.0rc2` | `bc90f2d` / `v1.2.0-rc.2` | `is_placeholder_tool_message` 兼容识别 `placeholder`/`is_placeholder`/`result_kind`、`compat_check` 3 项修复、`register_hook` 返回 `eff_hook`、顶层导出 `LocaleProfile`/`AgentKitProfile` 与 3 新工厂；Actions `50649017678` 通过 |
| `agent-web-core` | L1 | Node / TS | `1.2.0-rc.2`（2 包） | `4ad186c` / `v1.2.0-rc.2` | `PersistedNormalizeOptions` 新增 `camelizeLegacyMetadataKeys` 与 `legacyMetadataKeyAliases`（防原型污染、不覆写既有键）；Actions `50648995326` 通过 |
| `agent-runtime` | L1 | Python | `1.2.0rc2`（3 包） | `5f131a0` / `v1.2.0-rc.2` | 占位 metadata 双写/双认/双清、`verify_tool_result_pairing_contract` 默认 `check_placeholder_protection=False`、`ObjectStorageSqlArtifactStore` 落实 `owner_codec`/`fixed_values`/属主归一化、`InMemoryConversationStore` 重导出、`dialect=` 兼容；Actions `50649283186` 通过 |
| `agent-plugins` | L2 | Python | `1.2.0rc2`（2 包） | `d41f9d3` / `v1.2.0-rc.2` | 锁步升版并对齐全部上游 `>=1.2.0rc2,<2.0`（保留 `markdown-kit>=0.8.1,<1.0`），19 模块零 `agent_runtime`/`safe_sql` 渗漏；Actions `50649676808` 通过 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.2.0-rc.2`（`private`） | `c6b3e24`（仅 `main`） | 依赖对齐 `^1.2.0-rc.2`、`mockFetch.ts` 版本对齐；40/40 测试与远端 CI `50649478739` 通过 |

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

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 正式稳定线 (`GA`) | 预发布 RC 线（已发布） | 上一正式版 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.1.0` | `1.2.0rc2` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.1.0` | `1.2.0rc2` | `1.0.0` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 四、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `latest` 稳定线（已发布） | `rc` 预发布线（已发布） | `rc` 历史线 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.1.0` | `1.2.0-rc.2` | `1.2.0-rc.1` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.1.0` | `1.2.0-rc.2` | `1.2.0-rc.1` / `1.1.0-rc.3` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.1.0` | `1.2.0-rc.2` | `1.2.0-rc.1` / `1.1.0-rc.3` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 五、`v1.1.0` GA 公网纯稳定版终验摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0`，内部依赖边界统一 `>=1.1.0,<2.0` / `^1.1.0`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性全过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.1.0` 稳定版包（`--refresh --no-cache --default-index https://pypi.org/simple`，无 `--prerelease`）：**`PEP420_PUBLIC_PYPI_9PKG_GA_OK`**（`tidaltolabs.__file__ is None`）。
- 公网 npm `dist-tags` 核验：3 包 `latest` 均已切换至 **`1.1.0`**。
- 双宿主联合终审（基于 `v1.1.0-rc.3`，与 GA 零业务逻辑差异）：`huanxi-menagement` 与 `big-data-project` 均已签字 **`Go for v1.1.0 GA`**。

## 六、`v1.2.0-rc.2` 公网预发布终验摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.2.0rc2` / `1.2.0-rc.2`，全部跨仓内部依赖统一对齐 `>=1.2.0rc2,<2.0` / `^1.2.0-rc.2`（`markdown-kit` 依赖维持 `>=0.8.1,<1.0` / `^0.8.1`）。
- `node scripts/contract-check.mjs`：Schema 严格校验 + 5 项归约语义一致性 + 全部黄金夹具均一致通过。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.2.0rc2` 包（`--refresh --no-cache --default-index https://pypi.org/simple --prerelease=allow`）：**`PUBLIC_PYPI_9PKG_12RC2_PEP420_OK: 9`**（`tidaltolabs.__file__ is None`）、**`FIXTURES_AND_RC2_GUARDS_OK: 3`**（验证 `load_golden_fixtures("sse-events.json")`、跨包 `is_placeholder_tool_message` 识别 `TOOL_RESULT_PLACEHOLDER_META_KEY`、`LocaleProfile`/`AgentKitProfile` 顶层导出、`InMemoryConversationStore` 重导出及 `verify_tool_result_pairing_contract` 默认 `check_placeholder_protection is False`）。
- 公网 PyPI 裸装 `tidaltolabs-agent-plugins==1.2.0rc2` + `tidaltolabs-agent-eval==1.2.0rc2` 导入 19 个非 runtime 模块：**`PUBLIC_PYPI_ZERO_LEAK_OK: 19`**（零 `agent_runtime` 与零 `safe_sql` 渗漏）。
- 公网 npm `dist-tags` 核验：**`PUBLIC_NPM_3PKG_RC2_OK`**（3 包均为 **`rc: "1.2.0-rc.2"`**、**`latest: "1.1.0"`**，稳定线未受影响）。
- `agent-web-demo`（`c6b3e24`，`private: true`，仅 `main`）：远端 CI **`50649478739` success**（40/40 用例 + `vite build` 全绿）。
