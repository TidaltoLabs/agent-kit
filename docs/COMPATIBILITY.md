# 版本兼容矩阵

最后更新：2026-12-14

本文档记录 `agent-kit` 规划及已锁定子仓库的基线提交、对应发版标签、公开 PyPI / npm 包清单及跨仓依赖对齐状态。跨包接缝契约总表见 [跨包接缝契约总表](SEAMS.md)。

## 一、子仓库基线指针

> 当前 **`v1.0.0-beta.6`（RC 预冻结清扫里程碑 `M12`–`M15` + 两轮零基 RC 深度审查 9 P0 + 33 P1 + 27 P2 全量修补）全部 8 个子仓库已严格遵循 `L0 -> L1 -> L2 -> Demo` 拓扑顺序同步提升下游依赖下界、推送 `v1.0.0-beta.6` Tag 完成 GitHub Actions OIDC 公开发布，并通过 PyPI 6 包隔离共存冒烟、PEP 740 Provenance 与 npm `beta` dist-tag 全量验收。**

| 子仓库 | 层级 | 运行时 | 状态 | 锁定基线提交 | 发布标签 | 主要收口内容 |
| --- | --- | --- | --- | --- | --- | --- |
| `agent-protocol` | L0 | Python + Node | ✅ 已发布（`1.0.0b6` / `1.0.0-beta.6`） | `338d4075da86ef1f39a66be878488671dc96242e` | `v1.0.0-beta.6` | 去 0.x 兼容与 `snake_case` wire shim；修补自由字典空串/null 误剥、嵌套 `snake_case`、严格整数/ISO-8601 与 `seq` 冻结；双端 50/50 黄金夹具+常量/往返全通 |
| `agent-llm` | L0 | Python | ✅ 已发布（`1.0.0b6`） | `64a7bbe797780919b33a7bd2a7626b57f304fb46` | `v1.0.0-beta.6` | 暴露 `resolve_context_window` 去魔数与僵尸类；修补 `openai_completions`/`google_genai` 流内错包检查、4 层能力覆写、thinking/tool_choice 冲突、多协议探活与配置校验 |
| `safe-sql` | L0 | Python | ✅ 已发布（`1.0.0b6`） | `2c0a9c1324ec12c428179c51fb6b950618df744f` | `v1.0.0-beta.6` | `check_query_static()` 默认 `default_catalog=None`；修补 `LATERAL` / 非白名单 `From`/`Join` 逃逸、`render_literal` 非有限值与 Unix socket 脱敏 |
| `agent-core` | L1 | Python | ✅ 已发布（`1.0.0b6`） | `97da895c81f53e9e15965134059bf20f811499c3` | `v1.0.0-beta.6` | 强类型 `AgentContext` 去 17 魔法键、`StateReconciler` 二趟收敛、`DispatchPayloadStore`；修补 80K KV 前缀守卫与瞬态尾注按步清理、`ExitForceContinue` 越界与 `max_len` 裁剪；依赖锁定 `>=1.0.0b6` |
| `agent-runtime` | L1 | Python | ✅ 已发布（`1.0.0b6`） | `cb1bc8ef27e7a2fa108f82fa70802c90efcea072` | `v1.0.0-beta.6` | 压平 Schema `v1`、`X-Error-Code`、异步敏感载荷隔离；修补 Redis Stream 原子 Lua 发布、`terminal_handled` 防双终态、并发选定模式权限、SQLite 锁重试与异步取消清理；依赖锁定 `>=1.0.0b6` |
| `agent-web-core` | L1 | Node / TS | ✅ 已发布（`1.0.0-beta.6`） | `513b82febcc20d22850702f3a96a71f67fb816af` | `v1.0.0-beta.6` | 复用协议 `HitlResolution`/`HitlAction` 与结构化错误提取；修补新 `runId` 状态重置、取消态同步、表单多选/取消载荷、`TaskBoardController` 防旧响应覆写与重连耗尽显式报错；锁定协议 `1.0.0-beta.6` |
| `agent-plugins` | L2 | Python | ✅ 已发布（`1.0.0b6`） | `b2bbce249a9d0ae365ccf8fc040254339e8104f1` | `v1.0.0-beta.6` | 全 8 插件强类型适配；修补安全复核总超时与 HITL 检测、HitlDraft 深拷贝、调度校验、PDF 上下文管理/取消、报告/Excel 参数与工作表名、`camelCase` 摘要、Eval 归并与 Gateway Cluster hash tag；4 个上游依赖全升至 `>=1.0.0b6` |
| `agent-web-demo` | Demo | Node / Vue 3 | ✅ 已对齐发布基线（`1.0.0-beta.6`） | `bf8070b77b45c59f7240217f6294c1601c15c433` | `v1.0.0-beta.6 (private)` | 不发包的参考样板：锁定公网 `^1.0.0-beta.6`，补全 7 剧本标准 12 态、`multiSelect` 取消出口、404 结构化错误、非流式 `cleanContent` 与会话隔离 |

## 二、公开 PyPI 包清单（共 6 个，PEP 420 `tidaltolabs.*`）

| 所属仓库 | PyPI 分发名 | Import 命名空间 | 当前预发布版本（PEP 440） | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `tidaltolabs-agent-protocol` | `tidaltolabs.agent_protocol` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-llm` | `tidaltolabs-agent-llm` | `tidaltolabs.agent_llm` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `safe-sql` | `tidaltolabs-safe-sql` | `tidaltolabs.safe_sql` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200，保留 `0.1.0` 稳定线） |
| `agent-core` | `tidaltolabs-agent-core` | `tidaltolabs.agent_core` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-runtime` | `tidaltolabs-agent-runtime` | `tidaltolabs.agent_runtime` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |
| `agent-plugins` | `tidaltolabs-agent-plugins` | `tidaltolabs.agent_plugins` | `1.0.0b6` | ✅ 已通过 PyPI OIDC 发布上线（PEP 740 Provenance HTTP 200） |

## 三、公开 npm 包清单（共 3 个）

| 所属仓库 | npm 包名 | 当前 `beta` 频道版本 | `latest` 稳定版本 | 发布状态 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `@tidaltolabs/agent-protocol` | `1.0.0-beta.6` | `0.5.1` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-client` | `1.0.0-beta.6` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |
| `agent-web-core` | `@tidaltolabs/agent-state` | `1.0.0-beta.6` | `0.5.0` | ✅ 已通过 npm OIDC (`--tag beta`) + Provenance 发布上线 |

> 注：`agent-web-demo` 设定为 `private: true`，仅作为参考样板工程提供完整对接源码与测试，不向 npm 发包。

## 四、跨仓依赖对齐与公网冒烟说明

- **Python 侧**：全部 6 个公网 PyPI 包（统一 `1.0.0b6`，含 `tidaltolabs-agent-plugins[all]==1.0.0b6`）已在干净隔离环境中通过 `uv run --isolated --no-project --no-cache --refresh` 拉取并验证同进程 PEP 420 共存与 PyPI Simple + Integrity API PEP 740 Provenance 100% 校验（全部 HTTP 200）；各发版子仓 `pyproject.toml` 与 `uv.lock` 已锁定公网 `1.0.0b6`。
- **Node 侧**：`@tidaltolabs/agent-protocol@1.0.0-beta.6` 与 `@tidaltolabs/agent-{client,state}@1.0.0-beta.6` 已发布至 npm `beta` dist-tag（`latest` 安全保留 `0.5.x` 稳定线），`agent-web-demo` 的 `pnpm-lock.yaml` 已锁定拉取公网 `1.0.0-beta.6` 并全检通过（`vue-tsc` + 11/11 `vitest` + `vite build`）。
