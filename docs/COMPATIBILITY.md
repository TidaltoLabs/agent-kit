# 版本兼容矩阵

最后更新：2026-12-13

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.3` 全生态统一版本号（PyPI 6 包 `1.0.0b3` 全部恢复 PEP 740 Provenance / npm `beta` tag 3 包 `1.0.0-beta.3` / `agent-web-demo` 对齐基线）已全面完成拓扑发版、公网 6 包 PEP 420 隔离拉取共存验证与总仓指针收口**（npm `latest` 稳妥保留 `0.5.x`，`safe-sql` 历史 `0.1.0` 稳定线不受预发布影响）。

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b3` / `1.0.0-beta.3`） | `c8d2134fc33de64beabf294a131a6d07ede4fc48` | `v1.0.0-beta.3` | 19 类 SSE v1（含 `phase_changed`）、12 态 `TurnPhase`（含 `synthesis`）+ `ALLOWED_TRANSITIONS`、`PersistedProtocolModel(extra="ignore")`、双端整数校验与 CI OIDC `attestations: true` |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b3`） | `c94b419e93ec76d8b7e252257f701869f8ff8c53` | `v1.0.0-beta.3` | `coerce_llm_message` 全块兼容、`JudgmentSpec`、多适配器流式错误与取消透传加固、窗口探针二分策略与 CI OIDC `attestations: true` |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b3`） | `a2d72ba3f74d81992544895b0563f2928df0c2db` | `v1.0.0-beta.3` | 词法态模板渲染防注入、`ast_guard` CTE/UNION/JOIN/INTO OUTFILE 递归静态沙箱增强、统一对齐全仓 `1.0.0b3` 与 CI OIDC `attestations: true` |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b3`） | `1d63d89e7eec35f8b597124d6692e0920ec72ab6` | `v1.0.0-beta.3` | `ReconcileLoopKernel` 8 表驱动 `PhaseHandler`（统一 `finalize -> parked_hitl`）、`context_compacted` 闭环、实时 `emitted_artifact_ids` 守护、`ToolBatchExecutor` 与恢复 PyPI OIDC Provenance |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b3`） | `816074613edd32171b2fda22ac8c6155ffc2800c` | `v1.0.0-beta.3` | Schema v2（`uq_*_msg_conv_task` / `owner_id` / `worker_id`）、行锁防撞、`get_recent_messages`、`refused` 审计、多租户 FastAPI / Broker 治理与恢复 PyPI OIDC Provenance |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.3`） | `f570a235b3a0197f07ae0cdf35db793a66870c78` | `v1.0.0-beta.3` | 实时 `phase_changed` 归约、F5 冷启动 `afterSeq=0` 回放、幽灵气泡过滤、结构化错误码透传、`downloadArtifact()` 与 `@tidaltolabs/agent-protocol@1.0.0-beta.3` 对齐 |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b3`） | `2f4c10b043c683d04d3f7575a795aaa28512b6df` | `v1.0.0-beta.3` | `GatewayQuotaReconciler`、`safety` 滑窗防绕过、`scheduler` 属主隔离、`eval` 真 LT 闭合（含 `ctx.subagent_id` 优先捕获）、全子包可靠性收口与恢复 PyPI OIDC Provenance |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐提交（`1.0.0-beta.3`） | `358a51a03e99a04561f0c6100d9a8c2de3979777` | `v1.0.0-beta.3 (private)` | 不发包的参考样板：锁定公网 `1.0.0-beta.3`，演示 `ConversationSessionController`、`getVisibleSteps()`、`AuditObserverPanel` 12 态跃迁轨与 `lt_resilience_synthesis` 剧本 |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b3` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.3` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.3` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.3` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧**：全部 6 个公网 PyPI 包（`tidaltolabs-{agent-protocol,agent-llm,agent-core,agent-runtime,agent-plugins,safe-sql}==1.0.0b3`）已在隔离环境中通过 `uv run --isolated --no-project --no-cache --refresh` 验证拉取、同进程 PEP 420 共存与 PyPI Integrity API PEP 740 Provenance 100% 校验（HTTP 200）；各子仓 `pyproject.toml` 与 `uv.lock` 已统一对齐 `>=1.0.0b3`，`release.yml` 已全量开启 `attestations: true` 与 `Smoke test wheel --refresh`。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.3` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.3` 已发布至 npm `beta` dist-tag（`latest` 安全保留 `0.5.x` 稳定线），`agent-web-demo` 的 `pnpm-lock.yaml` 已锁定拉取公网 `1.0.0-beta.3` 并全检通过。
