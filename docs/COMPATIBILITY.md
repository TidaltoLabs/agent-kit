# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.6`（RC 预冻结清扫里程碑 `M12`–`M15` + 零基 RC 深度审查 P0/P1/P2 全量修补）全部 8 个子仓库已在本地完成代码重构、隔离构建与全绿测试验证，本地已提交待复审与确认后按 `L0 -> L1 -> L2 -> Demo` 拓扑推进远端打 tag 发布**。公网当前已发布的最新基线为 `v1.0.0-beta.5`（`agent-llm` / `agent-core` / `agent-plugins` `1.0.0b5`）与 `v1.0.0-beta.4`（其余 5 仓）；依据决策 `D14`/`5A`，各子仓在正式发版前暂不向未发版上游写死 `>=1.0.0b6`/`1.0.0-beta.6` 依赖下界（待拓扑发版期间随层同步刷齐）。

### 1.1 本地收口基线（`v1.0.0-beta.6` · 本地已提交待复审与发版）

| 子仓库 | 层级 | 运行时 | 本地版本号 | 状态 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b6` / `1.0.0-beta.6` | 🧪 本地已提交待复审 | 砍除 0.x 兼容与 `snake_case` wire shim，补齐 `SnapshotStepRecord` 4 字段、`HitlResolution`、`ProtocolErrorCode` 与对称严格整数/布尔校验（40/40 黄金夹具全通） |
| `agent-llm` | L0 | Python | `1.0.0b6` | 🧪 本地已提交待复审 | 清理僵尸 `*Compat`、`qwen_vllm`、`__malformed_arguments__`、签名垫片与 `ModelSpec` 魔数，暴露 `resolve_context_window` / `disable_retry` / `Routed*Client` |
| `safe-sql` | L0 | Python | `1.0.0b6` | 🧪 本地已提交待复审 | `check_query_static()` 默认 `default_catalog=None` 并完成全量 AST/方言安全回归 |
| `agent-core` | L1 | Python | `1.0.0b6` | 🧪 本地已提交待复审 | 删 `engine.py`/`AgentLoopEngine` 与 17 魔法键；落地强类型 `AgentContext`、`StateReconciler` 二趟收敛、瞬态尾注、`DispatchPayloadStore` 与 P0-P2 接缝修补 |
| `agent-runtime` | L1 | Python | `1.0.0b6` | 🧪 本地已提交待复审 | 删 `raw_broker.py`、压平 Schema `v1`、清 5 处反射垫片与 `snake_case` 审计；统一 `X-Error-Code` 结构化 4xx、`selectedOptionIds`、`breakerTrippedScopes`、`RedisDispatchPayloadStore` 与异步任务孤儿回滚清理 |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.6` | 🧪 本地已提交待复审 | 清 `spaceCode`/`snake_case`/旧 `phase` 推导与正则 HITL 猜测；复用 `agent-protocol` `HitlResolution`/`HitlAction`、结构化错误提取与 `TaskBoardController.bindConversation` 会话隔离 |
| `agent-plugins` | L2 | Python | `1.0.0b6` | 🧪 本地已提交待复审 | 切换强类型 `AgentContext` 与 `camelCase` 遥测，对齐 `PdfRenderClient.list_themes() -> list[ReportThemeSummary]` 与 16 字段 `PdfRenderRequest`，清死代码并对齐 Gateway/Eval/IM 接缝 |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.6` (private) | 🧪 本地已提交待复审 | 补全全 7 剧本标准 `phase_changed` 与 `allowCustomInput`、落地 `HitlPromptCard` `multiSelect` / `resolveMulti`、404 结构化 `X-Error-Code` 与 `TaskBoardController.bindConversation` 会话隔离 |

### 1.2 当前公网已发布基线（`v1.0.0-beta.4` / `v1.0.0-beta.5`）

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
