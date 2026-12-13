# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.2` 全生态统一版本号（PyPI 6 包 `1.0.0b2` / npm `beta` tag 3 包 `1.0.0-beta.2` / `agent-web-demo` 对齐基线）已全面完成拓扑发版、公网 6 包 PEP 420 隔离拉取共存验证与总仓指针收口**（npm `latest` 稳妥保留 `0.5.x`，`safe-sql` 历史 `0.1.0` 稳定线不受预发布影响）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b2` / `1.0.0-beta.2`） | `8355f59d4f79cdbdef760ae9963d17c9bed7e1ff` | `v1.0.0-beta.2` | 19 类 SSE v1（含 `phase_changed`）、12 态 `TurnPhase`（含 `synthesis`）+ `ALLOWED_TRANSITIONS`、`PersistedProtocolModel(extra="ignore")` 与双端整数收紧校验 |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b2`） | `ce22ad563be390f49ff880229579c93202db71a3` | `v1.0.0-beta.2` | `coerce_llm_message` 全块兼容、`JudgmentSpec`、多适配器流式错误与取消透传加固、窗口探针二分策略 |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b2`） | `7e1b9ae83771e9c739394f2b96c9d8ed646f4bc5` | `v1.0.0-beta.2` | 词法态模板渲染防注入、`ast_guard` CTE/UNION/JOIN/INTO OUTFILE 递归静态沙箱增强，并统一对齐全仓 `1.0.0b2` / Pre-release 发版线 |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b2`） | `28d1deb63735719139045cce148fb1fe95ef3f1e` | `v1.0.0-beta.2` | `ReconcileLoopKernel` 8 表驱动 `PhaseHandler`（统一 `finalize -> parked_hitl`）、`context_compacted` + `rolling_summary` 闭环、实时 `emitted_artifact_ids` 守护与 `ToolBatchExecutor` 诚实收敛 |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b2`） | `bd291ca4b88d5396966fc3582c02b39a0f48ce1f` | `v1.0.0-beta.2` | Schema v2（`uq_*_msg_conv_task` / `owner_id` / `worker_id`）、行锁防撞、`get_recent_messages`、`refused` 审计修复、结构化 `detail.code`/`X-Error-Code`、多租户 FastAPI 与 Broker 治理 |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.2`） | `fd42808b3b90d115c95f7935aeff4bb098e8084a` | `v1.0.0-beta.2` | 实时 `phase_changed` 归约、F5 冷启动 `afterSeq=0` 回放、幽灵气泡过滤、结构化错误码透传、`downloadArtifact()` 与客户端重连修复 |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b2`） | `601de3e8e728e3daf8832ba526791f5e03c61284` | `v1.0.0-beta.2` | `GatewayQuotaReconciler`、`safety` 滑窗防绕过、`scheduler` 属主隔离、`eval` 真 LT 闭合（含 `ctx.subagent_id` 优先捕获）与全子包可靠性收口 |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐提交（`1.0.0-beta.2`） | `9c875883626b2212a1f22c103d47fbb4e32d94a0` | `v1.0.0-beta.2 (private)` | 不发包的参考样板：锁定公网 `1.0.0-beta.2`，演示 `ConversationSessionController`、`getVisibleSteps()`、`AuditObserverPanel` 12 态跃迁轨与 `lt_resilience_synthesis` 剧本 |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线 |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线 |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线（保留历史 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线 |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线 |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b2` | ✅ 已通过 PyPI OIDC 发布上线 |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.2` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.2` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.2` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧**：全部 6 个公网 PyPI 包（`tidaltolabs-{agent-protocol,agent-llm,agent-core,agent-runtime,agent-plugins,safe-sql}==1.0.0b2`）已在隔离环境中通过 `uv run --isolated --no-project --refresh --prerelease=allow` 验证拉取、同进程 PEP 420 共存与真实 FastAPI E2E（3/3 PASS：断流第 4 帧携 `afterSeq=4` 续传共 21 帧零重漏 + 熔断 `synthesis` 状态机轨迹 + `TwoStageSafetyGuardHook` 拦截尾部注入并落盘 `TurnAuditRecord.status=='refused'`）；各子仓 `pyproject.toml` 与 `uv.lock` 已统一对齐 `>=1.0.0b2`。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.2` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.2` 已发布至 npm `beta` dist-tag（`latest` 安全保留 `0.5.x` 稳定线），`agent-web-demo` 的 `pnpm-lock.yaml` 已锁定拉取公网 `1.0.0-beta.2` 并全检通过。
