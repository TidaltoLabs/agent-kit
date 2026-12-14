# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.5`（`M10` `agent-llm` + `M11` `agent-core` / `agent-plugins` 增量拓扑发版，PyPI 3 新包 `1.0.0b5` 与其余 3 基线包 `1.0.0b4` 全部 PEP 740 Provenance HTTP 200，6 包公网隔离 PEP 420 共存验证通过）已完成双轮独立审查（0 P0 / 0 P1 / 0 遗留）、拓扑发布与总仓指针收口**（未改动包 `agent-protocol`/`safe-sql`/`agent-runtime`/`agent-web-core`/`agent-web-demo` 稳妥保持 `v1.0.0-beta.4`，npm `latest` 保留 `0.5.x`，`safe-sql` 历史 `0.1.0` 稳定线不受预发布影响）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b4` / `1.0.0-beta.4`） | `42ea1289973659954cf072ac79fcfe5010eec796` | `v1.0.0-beta.4` | C17 多轮 HITL 强制自定义输入契约、`TaskStatus("expired")` 5 终态冻结、`subagent_step("warn")`、双端 `normalize_guard_source` 与 37/37 契约全通 |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b5`） | `eacb96a4389c7cb3cd3f5412912da5772de258e8` | `v1.0.0-beta.5` | `M10`：16 个主流网关 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 四层确定性叠加、五步统一装配管线、四大协议双向标准化与跨模型无损切换 |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b4`） | `2a9f88ffa9048d43f093e0837ba746b9c467c353` | `v1.0.0-beta.4` | PG/DuckDB 方言隔离整行拦截、放行 `EXISTS (SELECT * ...)`、可选 `default_catalog`、MySQL/StarRocks 反斜杠转义兼容与 `_ADDR_RE` 防误脱敏 |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b5`） | `ee7d393864034f908e212c38bf8f94c7d12d4d4d` | `v1.0.0-beta.5` | `M11`：`SubagentSpec` 静态前缀 KV 复用（`static_system_prefix`/`preserve_tool_prefix`/防递归钩子）、`SubagentArtifactCollector`、`ReconcileLoopKernel.with_pipeline()` 与 `DecisionPipeline.clone()` |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b4`） | `d312dd1e8d43b4c316bf966b90200a9fe07de295` | `v1.0.0-beta.4` | FastAPI `HitlResolutionBody` 透传 `action`/`customInput`、`AsyncJobManager.submit` 敏感载荷与公开摘要分离、Broker 原子锁清零、5 终态 CAS 冻结与非阻塞后台历史摘要 |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.4`） | `2f9a7ae958c79f08ba2afd2eb0df001dc064f0df` | `v1.0.0-beta.4` | 流读取 `SseStreamInterruptedError` 真实续流、`credentials`/`unwrapResponse`/`endpoints`/401 single-flight、`dehydrateTurnState`/`getTurnPhaseCategory` 与多轮 HITL 辅助 |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b5`） | `ddf93ff973633f6b0ee077fcd8254b1f30662783` | `v1.0.0-beta.5` | `M11`：Excel ET 扩展点（括号/CTE 粒度分类、候选捕获钩子、快车道粒度守卫）与 `MultiRoundHitlConfirmHook` LT `draft_inspector` 自纠偏、`on_before_confirm` 强兜底 C17/C18 |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐提交（`1.0.0-beta.4`） | `e816bbbe5edd1d5338024f81c814c1d716695bc5` | `v1.0.0-beta.4 (private)` | 不发包的参考样板：锁定公网 `1.0.0-beta.4`，演示 `multiselect`/`date`/`allowCustom`、强制自定义输入多轮 HITL 修订取消与 `dehydrateTurnState` |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b4` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b5` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b4` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b5` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b4` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b5` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.4` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.4` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.4` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧**：全部 6 个公网 PyPI 包（`agent-llm` / `agent-core` / `agent-plugins` `==1.0.0b5` 搭配 `agent-protocol` / `agent-runtime` / `safe-sql` `==1.0.0b4`）已在隔离环境中通过 `uv run --isolated --no-project --no-cache --refresh` 验证拉取、同进程 PEP 420 共存与 PyPI Integrity API PEP 740 Provenance 100% 校验（HTTP 200）；各发版子仓 `pyproject.toml` 与 `uv.lock` 已对齐最新公网锁。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.4` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.4` 已发布至 npm `beta` dist-tag（`latest` 安全保留 `0.5.x` 稳定线），`agent-web-demo` 的 `pnpm-lock.yaml` 已锁定拉取公网 `1.0.0-beta.4` 并全检通过（`vue-tsc` + 10/10 `vitest` + `vite build`）。
