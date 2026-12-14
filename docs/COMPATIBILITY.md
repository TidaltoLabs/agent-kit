# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.6`（RC 预冻结清扫里程碑 `M12`–`M15` + 两轮零基 RC 深度审查 9 P0 + 33 P1 + 27 P2 全量修补）全部 8 个子仓库已在本地 `main` 分支完成重构、跨仓隔离构建与全绿测试验证，等待正式发版指令再按 `L0 -> L1 -> L2 -> Demo` 拓扑推动远端打 tag 发布**。公网当前已发布的最新基线为 `v1.0.0-beta.5`（`agent-llm` / `agent-core` / `agent-plugins` `1.0.0b5`）与 `v1.0.0-beta.4`（其余 5 仓）；依据决策 `D14`/`5A`，各子仓在正式发版前暂保持下游依赖下界指向已发布的 `>=1.0.0b4`/`>=1.0.0b5`（`beta.4`/`beta.5`），**正式发版 `beta.6` 前须随拓扑层逐个提升并锁定下界至 `1.0.0b6` / `1.0.0-beta.6`**。

### 1.1 本地收口基线（`v1.0.0-beta.6` · 本地 `main` 已提交待发版）

| 子仓库 | 层级 | 运行时 | 本地版本号 | 本地基线提交 | 状态 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | `1.0.0b6` / `1.0.0-beta.6` | `338d407` | 🧪 本地已提交待发版 | 去 0.x 兼容与 `snake_case` wire shim；修补自由字典空串/null 误剥、嵌套 `snake_case`、严格整数/ISO-8601 与 `seq` 冻结；双端 50/50 黄金夹具+常量/往返全通 |
| `agent-llm` | L0 | Python | `1.0.0b6` | `64a7bbe` | 🧪 本地已提交待发版 | 暴露 `resolve_context_window` 去魔数与僵尸类；修补 `openai_completions`/`google_genai` 流内错包检查、4 层能力覆写、thinking/tool_choice 冲突、多协议探活与配置校验 |
| `safe-sql` | L0 | Python | `1.0.0b6` | `2c0a9c1` | 🧪 本地已提交待发版 | `check_query_static()` 默认 `default_catalog=None`；修补 `LATERAL` / 非白名单 `From`/`Join` 逃逸、`render_literal` 非有限值与 Unix socket 脱敏 |
| `agent-core` | L1 | Python | `1.0.0b6` | `5df30b1` | 🧪 本地已提交待发版 | 强类型 `AgentContext` 去 17 魔法键、`StateReconciler` 二趟收敛、`DispatchPayloadStore`；修补 80K KV 前缀守卫与瞬态尾注按步清理、`ExitForceContinue` 越界与 `max_len` 裁剪 |
| `agent-runtime` | L1 | Python | `1.0.0b6` | `e63e207` | 🧪 本地已提交待发版 | 压平 Schema `v1`、`X-Error-Code`、异步敏感载荷隔离；修补 Redis Stream 原子 Lua 发布、`terminal_handled` 防双终态、并发选定模式权限、SQLite 锁重试与异步取消清理 |
| `agent-web-core` | L1 | Node / TS | `1.0.0-beta.6` | `09186d5` | 🧪 本地已提交待发版 | 复用协议 `HitlResolution`/`HitlAction` 与结构化错误提取；修补新 `runId` 状态重置、取消态同步、表单多选/取消载荷、`TaskBoardController` 防旧响应覆写与重连耗尽显式报错 |
| `agent-plugins` | L2 | Python | `1.0.0b6` | `cc7762c` | 🧪 本地已提交待发版 | 全 8 插件强类型适配；修补安全复核总超时与 HITL 检测、HitlDraft 深拷贝、调度校验、PDF 上下文管理/取消、报告/Excel 参数与工作表名、`camelCase` 摘要、Eval 归并与 Gateway Cluster hash tag |
| `agent-web-demo` | Demo | Node / Vue 3 | `1.0.0-beta.6` (private) | `1e68022` | 🧪 本地已提交待发版 | 全 7 剧本标准 12 态、`multiSelect`/404 结构化错误与会话隔离；修补切换空会话状态重置、多选面板取消出口、非流式 `cleanContent` 展示与 `/tasks` 会话过滤 |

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
