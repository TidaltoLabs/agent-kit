# 版本兼容矩阵

最后更新：2026-12-20

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 **`v1.1.0-rc.2` 全 24 构造器 `Ports × Config` 新基线 + 双宿主反馈 8 项打磨已公开发布预发布基线** 及协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.0.0 -> v1.1.0-rc.2` 破坏性变更与全 24 构造器迁移对照见 [迁移指南](MIGRATION.md)。

## 一、子仓库收口矩阵（已发布 `v1.1.0-rc.2` 预发布基线）

> 说明：以下 8 个子仓已完成 `main` 推送，7 个发包仓已推送 `v1.1.0-rc.2` Tag 并通过 GitHub Actions OIDC 完成 PyPI（9 包 `1.1.0rc2`）与 npm（3 包 `rc` dist-tag `1.1.0-rc.2`，`latest` 稳定线安全保留 `1.0.0`）公开发布；`agent-web-demo` 保持 `private: true` 仅同步 `main`（远端 CI 通过）。

| 子仓库 | 层级 | 运行时 | 预发布版本 | 最终 Commit | 主要收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0rc2` / `1.1.0-rc.2` | `c20c1f1` | `HitlResolution` 补齐与 `HitlResolutionBody` 对称校验；TS `EvidenceTablePayload/MetaPayload<TMeta>` 泛型 |
| `agent-llm` | L0 | Python | `1.1.0rc2` | `c6ec53e` | `LlmRouter(cfg, options=RouterOptions(...))`（11→2 参）；`ModelCapabilityRegistry(..., strip_version_suffix=True)`；`adapters` 再导出 `SystemOneAdapter`/`register_systemone_adapter`；同步 `uv.lock` |
| `safe-sql` | L0 | Python | `1.1.0rc2` | `bcaa08a` | `QueryStaticResult.unresolved_tables`；新增 `extract_referenced_tables(...)`；修复 `normalize_sqlglot_dialect` `"pg"`/`"sr"` 别名；同步 `uv.lock` |
| `agent-core` | L1 | Python | `1.1.0rc2` | `322d50a` | 5 个多参构造器收敛为 Config（`IntentGuardConfig`/`SchemaRepairConfig`/`SubagentRunnerConfig`/`McpAdapterConfig`/`PackRouterConfig`）；`TimeContextSuffixHook` 挂载自动继承 `prompt_catalog` 语种；同步 `uv.lock` |
| `agent-web-core` | L1 | Node / TS | `1.1.0-rc.2`（2 包） | `e60fdab` | `EvidenceTableView<TMeta>` 与 `normalizeEvidenceTableView<TMeta>` 泛型对齐；86/86 测试通过；同步 `pnpm-lock.yaml` |
| `agent-runtime` | L1 | Python | `1.1.0rc2`（3 包） | `ba21561` | 7 个构造器收敛为 `Ports × Config`/`Spec`；`verify_task_ledger_contract(..., check_artifact_uid=True)`；`redis_broker.py` 540 LOC；同步 `uv.lock` |
| `agent-plugins` | L2 | Python | `1.1.0rc2`（2 包） | `c3928eb` | 11 个构造器收敛为 Config/Spec（含 `HitlConfirmConfig` 三分层与零 `agent-runtime` 依赖的 `excel/_write_config.py`）；`ThrottledCardStreamSink` 对齐 `circuit_breaker` 熔断态渲染；修复 `excel/__init__.py` 隔离泄漏；`hitl_confirm.py` 382 LOC；同步 `uv.lock` |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0-rc.2`（`private`） | `0cf3eda` | 升版对齐 `1.1.0-rc.2`；闭合 `O5`（`sanitizer.property.test.ts` 断言收紧）；36/36 测试通过；同步 `pnpm-lock.yaml`（CI 通过） |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（已上线 PyPI） | 上一稳定版 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.1.0rc2` | `1.0.0` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.1.0rc2` | `1.0.0` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.1.0rc2` | `1.0.0` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.1.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.1.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.1.0rc2` | `1.0.0` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.1.0rc2` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.1.0rc2` | `1.0.0` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.1.0rc2` | `1.0.0` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `rc` dist-tag（已上线 npm） | `latest` 稳定线 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.1.0-rc.2` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.1.0-rc.2` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.1.0-rc.2` | `1.0.0` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 四、`v1.1.0-rc.2` 公网发布与全量验测摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0rc2` / `1.1.0-rc.2`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性 + `TS->Py` / `Py->TS` 双向往返全一致。
- 全 8 仓 Python AST 扫描：手工 `__init__ >= 10` 参公开类构造器 **`24 → 0`**；`redis_broker.py` **540 LOC**、`hitl_confirm.py` **382 LOC**。
- `pnpm run test:e2e`：**12/12 PASS**；`pnpm run test:e2e:infra`（真 Redis 7 + 真 PostgreSQL 16）：**14/14 PASS**。
- **公网 PyPI 9 包 PEP 420 隔离共存终验**：`uv run --isolated --no-project --refresh --no-cache --default-index https://pypi.org/simple` 安装全部 9 包均为 `1.1.0rc2`，且 `tidaltolabs.__file__ is None`。
- **公网 npm 3 包频道隔离终验**：`@tidaltolabs/agent-protocol`、`@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 均满足 `dist-tags.rc === "1.1.0-rc.2"` 且 `dist-tags.latest === "1.0.0"`。
- **独立只读红队交叉复审**：**`PASS（0 P0 / 0 P1 / 0 P2）`**。
