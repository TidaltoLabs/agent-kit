---
title: 里程碑索引
type: milestone-index
status: active
updated: 2026-12-19
---

# 里程碑索引

> 目录级导航。里程碑与版本号映射的**唯一权威**在 [ROADMAP.md](../../ROADMAP.md)，上游约束依据在 [A01 真 LT 状态机架构规格](../architecture/A01-true-lt-state-machine.md)、[A02 beta.4 加固与多轮 HITL 规格](../architecture/A02-beta4-hardening-and-multi-round-hitl.md)、[A03 多模型适配组装规格](../architecture/A03-llm-model-adaptation-and-assembly.md)、[A04 RC API 预冻结清扫规格](../architecture/A04-rc-api-freeze-and-legacy-purge.md)、[A05 Excel/Report 工业级全链路与分布式 HITL 规格](../architecture/A05-excel-report-hitl-pipeline-and-streaming.md)、[A06 运行时懒解析、分块重写与全仓锁步规格](../architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md)、[A07 运行时无表微内核与单仓多包拆分规格](../architecture/A07-runtime-tableless-microkernel-and-package-split.md)、[A08 运行时四维正交微内核与双宿主闭环规格](../architecture/A08-runtime-orthogonal-runner-and-host-closure.md) 与 **[A09 `v1.1.0` 架构纯化与真实故障淬火规格](../architecture/A09-v1-1-architecture-purification-and-real-fault-hardening.md)**（审计基线见 [R01](../reviews/R01-v1-ga-external-architecture-audit.md)）。

| 编号 | 名称 | 目标版本 | 状态 | 依赖 | 并行批次 | 一句话目标 |
| --- | --- | --- | --- | --- | --- | --- |
| [M01](M01-l0-foundation-hardening.md) | L0 契约升级与安全/模型基座加固 | `1.0.0b2` / `1.0.0-beta.2` | ✅ | `v1.0.0-beta.1` | **Wave 1** | 打通 19 类事件 `phase_changed`、12 态 `ALLOWED_TRANSITIONS`、模型工具防穿透及 `safe-sql` 4 处绕过封堵与统一升版 |
| [M02](M02-true-lt-kernel-refactor.md) | 真 LT 状态机内核与控制平面收口 | `1.0.0b2` | ✅ | `M01` | **Wave 2A**（与 `M04a` 并行） | `ReconcileLoopKernel` 拆分为表驱动 `PhaseHandler` + 跃迁守卫 + 统一 `ToolBatchExecutor`，消除权限旁路与子代理盲区 |
| [M03](M03-runtime-reliability-and-security.md) | 运行时可靠持久化与多租户安全 | `1.0.0b2` | ✅ | `M01`, `M02` | **Wave 2C** | 根治 >40 条历史失忆、修复异常/拒答审计误报、升版 Schema v2 并发锁/多 Pod 隔离、封堵 FastAPI 越权与 Broker 泄漏 |
| [M04](M04-headless-client-and-plugins-closure.md) | 无头前端实时 LT 与官方插件闭环 | `1.0.0-beta.2` / `1.0.0b2` | ✅ | `M04a`←`M01`<br>`M04b`←`M02`, `M03` | **Wave 2B**（前端）<br>**Wave 3**（插件） | 前端流式实时展示 12 态且 F5 刷新不丢前半段 UI；封堵 `safety`/`scheduler` 越权并打通 `eval` 追踪与官方 `StateReconciler` |
| [M05](M05-demo-alignment-and-beta2-release.md) | 样板对齐与 `beta.2` 拓扑发版 | `v1.0.0-beta.2` | ✅ | `M03`, `M04` | **Wave 4** | 升级 `agent-web-demo` 演示 12 态 LT 观测面板，完成全生态隔离共存与故障注入 E2E 并按拓扑发版 |
| [M06](M06-l0-beta4-hardening.md) | L0 基座深度加固与多轮 HITL 自定义输入协议扩展 | `1.0.0b4` / `1.0.0-beta.4` | ✅ | `v1.0.0-beta.3` | **beta.4 · Wave 1** | 落地 HITL 自定义输入协议、`GuardSource` 归一、`LlmRouter`/`SystemOne` 修补与 `safe-sql` StarRocks 5 项修复 |
| [M07](M07-l1-lt-and-web-hardening.md) | L1 LT 内核、运行时可靠性与无头前端全面加固 | `1.0.0b4` / `1.0.0-beta.4` | ✅ | `M06` | **beta.4 · Wave 2** | 守护 KV 缓存与终态观测、修复 Broker 锁泄漏/409 竞态与无头前端真实断流续流、双端归约对齐与企业钩子 |
| [M08](M08-l2-plugins-safety-and-multi-round-hitl.md) | L2 官方插件加固、安全阀适配与 Excel/Report 多轮 HITL 确认底座 | `1.0.0b4` | ✅ | `M06`, `M07` | **beta.4 · Wave 3** | 落地 `hitl_confirm` + Excel/Report 多轮确认（防卡死自定义输入）、报告阶段解耦、`safety` 抗绕过与 `gateway`/`eval` 闭环 |
| [M09](M09-demo-full-review-and-beta4-release.md) | 样板对齐、全仓终局交叉审查与 `v1.0.0-beta.4` 拓扑发版 | `v1.0.0-beta.4` | ✅ | `M06`–`M08` | **beta.4 · Wave 4** | 对齐 `agent-web-demo` 多轮 HITL 样板、完成全仓终局交叉审查与复审并拓扑发布 `v1.0.0-beta.4` |
| [M10](M10-llm-model-adaptation-and-assembly.md) | `agent-llm` 多模型/多协议适配组装与无损切换升级 | `1.0.0b5` | ✅ | `v1.0.0-beta.4` | **beta.5 · Wave 1** | 落地「网关预设 × 能力四层叠加 × 五步统一装配」与四大协议双向标准化及原生兜底，已发布 `v1.0.0-beta.5` |
| [M11](M11-subagent-prefix-cache-and-excel-export-extensions.md) | Subagent 前缀缓存复用与 Excel/HITL 通用扩展点内收 | `1.0.0b5` | ✅ | `v1.0.0-beta.4` | **beta.5 · Wave 2** | 落地 `SubagentRunner` 静态前缀复用/防递归钩子/产物收集器，以及 Excel ET 捕获与快车道守卫 + HITL LT `draft_inspector` 自纠偏扩展点，已发布 `v1.0.0-beta.5` |
| [M12](M12-l0-rc-cleanup.md) | L0 三仓 RC 预冻结清扫与能力升格 | `1.0.0b6` / `1.0.0-beta.6` | ✅ | `v1.0.0-beta.5` | **beta.6 · Wave 1** | 砍除协议 0.x 兼容、统一 camelCase/StepRecord/HitlResolution、`agent-llm` 暴露 `resolve_context_window` 去魔数与僵尸类、`safe-sql` 默认 `catalog=None` |
| [M13](M13-l1-lt-and-runtime-rc-cleanup.md) | L1 核心内核、运行时与无头前端收口 | `1.0.0b6` / `1.0.0-beta.6` | ✅ | `M12` | **beta.6 · Wave 2** | `AgentContext` 强类型化去 17 魔法键、`StateReconciler` 二趟收敛、瞬态尾注、`DispatchPayloadStore`、删 `engine.py`/`raw_broker.py`、压平 Schema v1、前端去旧推导 |
| [M14](M14-l2-plugins-rc-cleanup.md) | L2 官方插件生态 RC 适配与清旧 | `1.0.0b6` | ✅ | `M12`, `M13` | **beta.6 · Wave 3** | 全 8 插件切换强类型 `AgentContext` 与 `camelCase` 遥测，清除 `allow_fallback_on_error`、旧鸭子回退、死方法与硬编码版本 |
| [M15](M15-demo-and-b6-review-closure.md) | Demo 对齐、全仓终局交叉审查与本地收口 | `v1.0.0-beta.6` | ✅ | `M12`–`M14` | **beta.6 · Wave 4** | 补齐 4 个 Mock 剧本标准 12 态 `phase_changed` 与 HITL 契约，全生态隔离联调并完成审查+修复+复审至 0 遗留，已拓扑发布定版 |
| [M16](M16-l0-l1-streaming-ast-and-hitl-seams.md) | L0/L1 流式零内存落盘、SQL 投影原语与 HITL 内核/前端接缝 | `1.0.0b7` / `1.0.0-beta.7` | ✅ | `v1.0.0-beta.6` | **beta.7 · Wave 1** | 落地 `safe-sql[ast]` 投影原语、`ArtifactResult(file_path)` 原子双清理、`emitted_task_uids`/`terminal_phase_override` 与 `hitl-form`/`audit-steps` |
| [M17](M17-excel-pipeline-and-redis-hitl.md) | L2 分布式 HITL 原子控制平面与 Excel 工业级全链路 | `1.0.0b7` | ✅ | `M16` | **beta.7 · Wave 2** | 落地 `RedisHitlDraftStore` + 0-LLM `on_revise`、原生多 Sheet 懒切换、零依赖 `excel/chunker.py`、防污染策略与真实行数 HITL |
| [M18](M18-report-pdf-eval-and-web-hitl.md) | Report/PDF 严格 CommonMark 闭环、环回剥离与多轮异步评测 | `1.0.0b7` (+`morphdoc-py 0.1.1`) | ✅ | `M16`, `M17` | **beta.7 · Wave 0 & 3** | 落地 `morphdoc-py` 环回资产清洗、`report/postprocess.py` 严格状态机、大纲 0-LLM 修订、`PdfRenderClient` 主题锁与多轮异步评测 |
| [M19](M19-demo-reader-migration-and-b7-closure.md) | Demo 在线阅读器样板、升级迁移指南与 `beta.7` 终局交叉审查收口 | `v1.0.0-beta.7` | ✅ | `M16`–`M18` | **beta.7 · Wave 4** | 升级 `HitlPromptCard.vue`、新增 `ReportReaderDrawer.vue`、补充 `b5->b7` 升级指南并完成全生态隔离共存与双路终审收口 |
| [M20](M20-l0-subagent-isomorphism-and-safesql-lockstep.md) | L0 子代理步骤同构、SQL 引号占位符公开与全仓锁步对齐 | `1.0.0b8` / `1.0.0-beta.8` | ✅ | `v1.0.0-beta.7` | **beta.8 · Wave 1** | 打通 `SubagentStepPayload`/`SnapshotSubagentStepRecord` 四字段、公开 `find_quoted_placeholders()` 并同步 `agent-llm` 锁步 |
| [M21](M21-l1-broker-lazy-resolve-and-subagent-views.md) | L1 运行时懒解析与属主取消、子代理视图同构 | `1.0.0b8` / `1.0.0-beta.8` | ✅ | `M20` | **beta.8 · Wave 2** | `RedisStreamBroker` 懒解析不锁死 + `metadata` + `ttl_provider` + `RunAccessError(403)`；全链路 Depth=1 视图同构与 `AuditStepInput.pack` |
| [M22](M22-l2-excel-chunker-exporter-and-pdf-hardening.md) | L2 Excel 原位分块引擎、多 Sheet 扩展点与 PDF 公共契约加固 | `1.0.0b8` | ✅ | `M20`, `M21` | **beta.8 · Wave 3** | 重构 `excel/chunker.py` 原位改写 + 真实分布打包 + 修 3 缺陷，`exporter.py` 全扩展钩子、`policies.py` P2-2 与 `pdf` 去反射 |
| [M23](M23-demo-dual-review-and-b8-lockstep-closure.md) | Demo 对齐、零 Peer Vite 实测、双路交叉复审与 `beta.8` 锁步就绪收口 | `v1.0.0-beta.8` (+`markdown-mermaid 0.1.1`) | ✅ | `M20`–`M22` | **beta.8 · Wave 0 & 4** | 验证零 peer Vite 兼容性、完成 9 包 PEP 420 共存与双路终审至 0 遗留，并交付 `big-data-project` 升级提示词 |
| [M24](M24-package-split-and-tableless-runtime.md) | `agent-runtime` 无表微内核与单仓多包拆分 | `1.0.0b9` | ✅ | `v1.0.0-beta.8` | **beta.9 · Wave 0 & 1** | 落地无表微内核、`agent-runtime-sqlalchemy`/`fastapi`、`agent-eval` 独立包与多包工具链 |
| [M25](M25-l0-l1-hardening-and-feedback.md) | L0/L1 核心 Bug 修复与双宿主反哺内收 | `1.0.0b9` / `1.0.0-beta.9` | ✅ | `M24` | **beta.9 · Wave 3A** | 闭环思考签名、修 L0/L1 Bug、内收热配置/表级列校验/KV安全压缩/前端看门狗 |
| [M26](M26-l2-plugins-and-eval-closure.md) | L2 插件安全/网关/IM/报告重构与 `markdown-kit 0.7.0` 对齐 | `1.0.0b9` | ✅ | `M24`, `M25` | **beta.9 · Wave 3B** | 补齐双宿主公开 API、`safety` 扫 HITL、`morphdoc-py 0.7.0` 委托与围栏去重 |
| [M27](M27-demo-cross-eco-and-b9-closure.md) | Demo 真实富媒体闭环、12 包隔离共存验收与 OIDC 就绪 | `v1.0.0-beta.9` (+`markdown-kit 0.7.0`) | ✅ | `M25`, `M26` | **beta.9 · Wave 4** | 重写 Demo 富媒体渲染、完成 12 包 PEP 420 共存验收并交付新包 OIDC 配置清单 |
| [M29](M29-l0-schema-llm-sql-purify.md) | L0 协议单一源、模型目录外置与 SQL 沙箱封堵 | `1.1.0rc1` / `1.1.0-rc.1` | ✅ | `v1.0.0` GA (`R01`/`A09`) | **1.1 · Wave 1** | 落地单一 JSON Schema 源清零 5 漂移与 BI 硬字段；外置模型数据目录并修 `or True`/32K/Responses/Anthropic/`SystemOne`；封堵 `safe-sql` 3 绕过+注入并去 BI 化 |
| [M30](M30-core-state-profile-i18n.md) | `agent-core` 正交重构、去开关汤国际化与 P0 清零 | `1.1.0rc1` | ✅ | `M29` | **1.1 · Wave 2A**（与 `M31b` 并行） | 92 字段三袋收敛、`ExecutionProfile` 消 7-flag、`PromptCatalog` 国际化并迁出 `egress_guards`/BI 模板；清零 `plain_text()`、作用域熔断、高风险裸奔、`-0`、配对幂等与子代理漏账 |
| [M31](M31-runtime-webcore-resilience.md) | 运行时两层收口/防泄漏/真 PG 安全与无头前端 DX 闭环 | `1.1.0rc1` / `1.1.0-rc.1` | ✅ | `M31a`←`M29`,`M30`<br>`M31b`←`M29` | **1.1 · Wave 2B/2C** | 砍除 `AgentSessionService` 与 4 垫片、修 SSE 泄漏/双删/`xread` 空转/跨 Worker 取消/PG SAVEPOINT/FastAPI 越权；修 `streamRun` 无限重连/子代理碰撞/幽灵轮询并实现控制器自动联动 |
| [M32](M32-plugins-layering-and-demo.md) | 插件分层去抽屉化、安全/Excel 根治与 Demo 标杆化 | `1.1.0rc1` / `1.1.0-rc.1` | ✅ | `M29`–`M31` | **1.1 · Wave 3** | 插件分层+`entry_points`+Config 对象消 34/29 参+`SqlDialectAdapter`；根治 Safety/Gateway 反转、Excel `ORDER BY`/全表扫/公式注入、HITL 竞态与 Report 单趟；Demo 真 Blob PDF 与多轮闭环 |
| [M33](M33-real-infra-r02-and-rc1.md) | 真实基础设施测试革命、`R02` 复审对照与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | ✅ | `M29`–`M32` | **1.1 · Wave 4** | 落地 `check:infra`（真 Redis/PG/SQL）+ 4 协议 VCR + 属性模糊测试与巨无霸测试拆解；落盘 `R02`（88/100）对照 `R01`（73/100）并完成全 8 仓锁步 `v1.1.0-rc.1` 本地就绪 |
| [M34](M34-l0-contracts-and-god-file-split.md) | L0 协议判别联合、LLM/SQL 上帝文件拆分与词法下沉 | `1.1.0rc1` / `1.1.0-rc.1` | 🔄 | `M33`, `R03` | **方案 B · Wave 1** | `SseEventFrame` 19 联判别联合、`metadata`/`reasoningTokens`/`circuit_breaker` 统一、拆 `router.py`/`assembly.py`/`ast_guard.py`、下沉 `safe-sql/lexer.py` |
| [M35](M35-l1-core-webcore-slimming-and-defense.md) | L1 核心防劫持/Thinking 签名/不可变容器与 WebCore 瘦身 | `1.1.0rc1` / `1.1.0-rc.1` | ⏳ | `M34` | **方案 B · Wave 2** | 闭合 L1 层 `P0-A~E`、`PromptCatalog` 去镜像化、Spec 不可变、`seq-store.ts` ~150 LOC、拆分 `client.ts`/`turn-reducer.ts` 与控制器韧性修复 |
| [M36](M36-runtime-plugins-demo-hardening.md) | Runtime/Plugins/Demo 全链路修复、高并发红线与 `markdown-kit` 对齐 | `1.1.0rc1` / `1.1.0-rc.1` | ⏳ | `M34`, `M35` | **方案 B · Wave 3** | 闭合全部 7 项跨仓 P0、`htmlSanitizer.ts` ~70 LOC、复用 `lexer.py`、对齐 `markdown-kit` 3 处接缝与修复多 Pod 生产红线 |
| [M37](M37-cross-repo-e2e-and-r04-reaudit.md) | 真跨仓 E2E 门禁、`R04` 四路红队复审与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | ⏳ | `M34`–`M36` | **方案 B · Wave 4** | 落地 `pnpm run test:e2e`（2 套真跨仓端到端流水线）+ 全新 4 路红队复审 `R04`（目标 `≥ 88/100`）+ 重打 12 包待发版 |

> 状态约定：⏳ 未开工 / 🔄 进行中 / 🧪 编码与 E2E 已实测（待终审发版） / ✅ 已验收

## 并行推进建议（`v1.1.0-rc.1`：`M29`–`M33`）

1. **Wave 1（`M29` 三仓并行）**：`agent-protocol`、`agent-llm` 与 `safe-sql` 相互正交，可并行完成 L0 协议单一源、模型目录外置与 SQL 沙箱封堵，并输出本地临时 wheel/tarball 供 Wave 2 隔离验测。
2. **Wave 2A / 2B 并行**：`M29` 就绪后，`M30`（`agent-core` 正交重构）与 `M31b`（`agent-web-core` 韧性与控制器联动）互不依赖，可并行推进。
3. **Wave 2C -> Wave 3 -> Wave 4 串行收口**：`M31a`（`agent-runtime` 两层收口与防泄漏/真 PG 安全）在 `M30` 后落地；随后 `M32`（`agent-plugins` 与 `agent-web-demo` 内部并行）完成分层去抽屉化与 Demo 标杆化；最终由 `M33` 完成真容器门禁、VCR、属性测试与 `R02` 复审对照 `R01` 后进入 `v1.1.0-rc.1` 发版窗口。
