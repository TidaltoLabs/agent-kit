# 版本兼容矩阵

最后更新：2026-12-20

本文档记录 `agent-kit` 各子仓库的演进基线、公开 PyPI / npm 包清单（含 **`v1.1.0-rc.3` 双宿主 `rc2` 复验 2 P1 + 3 P2 精准收口** 及协同 `markdown-kit@0.8.x`）及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)，`v1.0.0 -> v1.1.0-rc.3` 破坏性变更与全 24 构造器迁移对照见 [迁移指南](MIGRATION.md)。

## 一、子仓库收口矩阵（`v1.1.0-rc.3` 已公开发布基线）

> 说明：以下 8 个子仓已完成 `v1.1.0-rc.3` 修复、独立红队交叉复审 `PASS（0 P0 / 0 P1）` 并按 `L0 -> L1 -> L2 -> Demo` 拓扑完成公网发布（7 个发包仓均已推送 `v1.1.0-rc.3` Tag；`agent-web-demo` 仅推送 `main` 且远端 CI 绿灯）。

| 子仓库 | 层级 | 运行时 | 已发布版本 | Commit / Tag | 主要收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.1.0rc3` / `1.1.0-rc.3` | `ffcd1c8` / `v1.1.0-rc.3` | 锁步升版至 `1.1.0-rc.3`；同步 `python/uv.lock` |
| `agent-llm` | L0 | Python | `1.1.0rc3` | `368df8d` / `v1.1.0-rc.3` | 【P2-2】`build_window_probe_messages` 与 `probe_context_window` 新增可选 `locale: Literal["en", "zh"] = "en"`；锁步升版 `1.1.0rc3` |
| `safe-sql` | L0 | Python | `1.1.0rc3` | `0eb3567` / `v1.1.0-rc.3` | 锁步升版至 `1.1.0rc3`；同步 `uv.lock` |
| `agent-core` | L1 | Python | `1.1.0rc3` | `7a0b138` / `v1.1.0-rc.3` | 【P1】`tool_batch.py` `ToolPauseHitl` 排除暂停工具 `tc.id` 本身，不再误写兄弟跳过文案；【P2-1】`loop_steps.py` 流式 `done` 属性改 `getattr` 防御；同步 `uv.lock` 并锁步升版 `1.1.0rc3` |
| `agent-web-core` | L1 | Node / TS | `1.1.0-rc.3`（2 包） | `253cd43` / `v1.1.0-rc.3` | 【P2】`@tidaltolabs/agent-state` 根入口补齐 `normalizeEvidenceTableView` 与 `normalizeChartArtifactView` 导出；同步 `pnpm-lock.yaml`；87/87 测试通过 |
| `agent-runtime` | L1 | Python | `1.1.0rc3`（3 包） | `5fb74e8` / `v1.1.0-rc.3` | 【P1】`MessageCodecAdapter` 完整落地 `ParentJoinSpec` 双拓扑外键关联与 Fail-Closed（含外键子表 `verify_history_port_contract` 与 `TurnRunner` HITL 恢复写回回归单测）；同步 `uv.lock` 并锁步升版 `1.1.0rc3` |
| `agent-plugins` | L2 | Python | `1.1.0rc3`（2 包） | `14c532c` / `v1.1.0-rc.3` | 锁步升版至 `1.1.0rc3`（对齐上游 `>=1.1.0rc3,<2.0`）；同步 `uv.lock`；隔离导入全通过 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.1.0-rc.3`（`private`） | `7cc50ff`（仅 `main`） | 锁步升版至 `1.1.0-rc.3`；修复 `htmlSanitizer.ts` `removeCommentNodes` 移除 HTML 注释节点边界缺陷（`fast-check` 反例）；37/37 测试通过、远端 CI 绿灯 |

## 二、公开 PyPI 包清单（共 9 个 `agent-kit` 包，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 已发布预发布版本 | 上一预发布版 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.1.0rc3` | `1.1.0rc2` |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-runtime` | `tidaltolabs-agent-runtime-fastapi` | `tidaltolabs.agent_runtime_fastapi` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-runtime` | `tidaltolabs-agent-runtime-sqlalchemy` | `tidaltolabs.agent_runtime_sqlalchemy` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.1.0rc3` | `1.1.0rc2` |
| `agent-plugins` | `tidaltolabs-agent-eval` | `tidaltolabs.agent_eval` | `1.1.0rc3` | `1.1.0rc2` |

协同 `markdown-kit` 公开包依赖维持：`tidaltolabs-markdown-echarts>=0.8.1,<1.0`、`tidaltolabs-markdown-mermaid>=0.8.1,<1.0`、`tidaltolabs-morphdoc>=0.8.1,<1.0`。

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | `rc` dist-tag（已发布） | `latest` 稳定线 |
| --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.1.0-rc.3` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.1.0-rc.3` | `1.0.0` |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.1.0-rc.3` | `1.0.0` |

> 注：`agent-web-demo` 保持 `private: true`，不向 npm 发包。

## 四、`v1.1.0-rc.3` 本地与公网全量验测摘要

- `node scripts/version-matrix.mjs --strict`：**0 漂移**，全 12 包锁步 `1.1.0rc3` / `1.1.0-rc.3`。
- `node scripts/contract-check.mjs`：Schema `v1.1.0` + **73/73** 黄金夹具 + 5 项严格 Schema / 归约语义一致性全过。
- `pnpm run test:e2e`：**12/12 PASS**；`pnpm run test:e2e:infra`（真 Redis 7 + 真 PostgreSQL 16）：**14/14 PASS**。
- 公网 PyPI 无缓存隔离安装全部 9 个 `1.1.0rc3` 包（`--refresh --no-cache --default-index https://pypi.org/simple`）：**`PEP420_PUBLIC_PYPI_9PKG_OK`**（共 27 包，`tidaltolabs.__file__ is None`）。
- 公网 npm `dist-tags` 核验：3 包均为 `rc=1.1.0-rc.3`、`latest=1.0.0`、`beta=1.0.0-beta.12`。
- 独立红队交叉复审：**`PASS（0 P0 / 0 P1 / 4 非阻断 P2）`**（其中 `MIGRATION.md` 标题已对齐至 `v1.1.0-rc.3`）。
