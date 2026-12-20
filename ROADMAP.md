---
title: TidaltoLabs Agent Kit 演进路线图
type: roadmap
status: active
updated: 2026-12-20
---

# TidaltoLabs Agent Kit 演进路线图

本文档定义 `TidaltoLabs/agent-kit` 总仓从 `v1.0.0-beta.1` 到 `v1.0.0` GA 及 **`v1.1.0` GA（经 `rc.1 ~ rc.3` 架构纯化、构造器新基线收敛、真实故障淬火与双宿主联合终审）**的演进节奏、已落定架构决策、里程碑总表及跨仓并行拓扑波次。

---

## 一、版本线与发版节奏

| 版本基线 | 定位与核心目标 | PyPI / npm 分布状态 | 当前状态 |
| --- | --- | --- | --- |
| **`v1.0.0-beta.1`** | 水平触发同构重构首版上线：引入 `ReconcileLoopKernel`、5 大步前协调器、`JudgmentSpec`/`RetryPolicy`、11 态 `TurnPhase`、8 大官方插件 extras | PyPI `1.0.0b1`（6 个 `agent-*` 核心仓）<br>npm `beta` tag `1.0.0-beta.1`（`latest` 保留 `0.5.x`）<br>`safe-sql` 维持 `v0.1.0` | ✅ 已发布基线 |
| **`v1.0.0-beta.2`** | **真 LT 状态机闭环与全生态版本统一加固**：重构内核为表驱动 `PhaseHandler` + `ALLOWED_TRANSITIONS`、打通 `phase_changed` 实时流式观测、完成 LT/接缝终局收口与 `safe-sql` 全仓统一版本至 `1.0.0b2`、对齐 `agent-web-demo` | PyPI `1.0.0b2`（全 6 包含 `safe-sql`）<br>npm `beta` tag `1.0.0-beta.2`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 升级对齐参考基线 | ✅ 已发布基线 |
| **`v1.0.0-beta.3`** | **PyPI Provenance 全量修复与 CI 烟雾防缓存加固**：全 6 Python 仓显式启用 `attestations: true`（消除 PyPI `Loss of provenance`），`Smoke test wheel` 增加 `--refresh`，全生态同步发布并完成 6 包 PEP 420 共存核验 | PyPI `1.0.0b3`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.3`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.3` | ✅ 已发布基线 |
| **`v1.0.0-beta.4`** | **全生态生产实证加固（12 P0 + 7 P1）、安全阀适配与可自定义输入多轮 HITL 确认底座**：反哺修补全 7 发包仓实证缺陷，新增通用 `hitl_confirm` 与 Excel/Report 多轮确认积木（强制自定义输入防卡死），补齐企业宿主扩展钩子并完成全仓终局交叉复审 | PyPI `1.0.0b4`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.4`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.4` | ✅ 已发布基线（`M06`–`M09`） |
| **`v1.0.0-beta.5`** | **`agent-llm` 多模型适配组装（`M10`）+ `agent-core`/`agent-plugins` Subagent 前缀缓存复用与 Excel/HITL 扩展点（`M11`）**：建立 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 双表四层叠加与四大协议双向标准化，并补齐子代理静态前缀复用/产物收集器及 Excel ET 捕获与 HITL LT 自纠偏扩展点 | PyPI `1.0.0b5`（`agent-llm` / `agent-core` / `agent-plugins`，Provenance HTTP 200；其余 3 包稳妥保持 `1.0.0b4`） | ✅ 已发布基线（`M10` / `M11`） |
| **`v1.0.0-beta.6`** | **RC API 预冻结与全生态旧兼容大清扫（`M12`–`M15` + 零基 RC 审查 P0–P2 全量修补）**：全面消除 `0.x -> 1.0` 过渡双轨、17 魔法键与跨包私有属性穿透；升格强类型 `AgentContext`、`StateReconciler` 二趟 `requeue`、`ephemeral_tail_messages`、`DispatchPayloadStore`、`resolve_context_window()`；删除 `AgentLoopEngine`、`RedisRawStreamBroker`、Schema `v1->v2` 迁移与协议旧别名；完成跨包 P0/P1/P2 接缝修补并统一全 8 仓版本线 | PyPI `1.0.0b6`（全 6 包 Provenance HTTP 200）<br>npm `beta` tag `1.0.0-beta.6`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.6` | ✅ 已验收发布（`M12`–`M15`） |
| **`v1.0.0-beta.7`** | **Excel/Report 工业级全链路、零内存落盘与分布式 HITL 内收（`M16`–`M19` + `morphdoc-py v0.1.1`）**：`ArtifactResult(file_path)` 零内存落盘与原子双清理、`safe-sql` 多方言只读投影原语、`RedisHitlDraftStore` 与 0-LLM 修订、`StreamingDualSheetWorkbookWriter` 原生多 Sheet、`excel/chunker.py` 零依赖自适应分块、`report/postprocess.py` 严格 CommonMark 状态机、`morphdoc-py` 预览环回剥离、前端 `hitl-form`/`audit-steps`/阅读抽屉样板及多轮异步评测引擎 | PyPI `1.0.0b7`（5 改动包 Provenance HTTP 200，`agent-protocol`/`agent-llm` 暂留 `1.0.0b6`）<br>npm `beta` tag `1.0.0-beta.7`<br>`morphdoc-py` `0.1.1` | ✅ 已验收发布（`M16`–`M19`） |
| **`v1.0.0-beta.8`** | **运行时懒解析、原位 SQL 自适应分块重写、子代理四字段同构与全仓锁步发版（`M20`–`M23` + `@tidaltolabs/markdown-mermaid@0.1.1`）**：`RedisStreamBroker` 按需懒解析与防永久锁死、`RunMeta.metadata`、`ttl_provider`、`RunAccessError(403)` 属主取消；`SubagentStepPayload`/`_SubagentEventProjector`/`SubagentStepView` Depth=0/1 同构；`excel/chunker.py` 原位改写 + 真实 `GROUP BY` 分布打包 + 3 缺陷修复；`StreamingDualSheetWorkbookWriter`/`ExcelExportExecutor` 全扩展；`policies.py` `P2-2`；`pdf/client.py` 去反射与 `build_render_payload`；`safe-sql` 公开 `find_quoted_placeholders`；全 8 仓严格锁步统一版本号 | PyPI `1.0.0b8`（全 6 包 Provenance HTTP 200）<br>npm `beta` tag `1.0.0-beta.8`（`latest` 保留 `0.5.x`）<br>`markdown-mermaid` `0.1.1` | ✅ 已验收发布（`M20`–`M23`） |
| **`v1.0.0-beta.9`** | **无表微内核、单仓多包拆分与双宿主反哺内收（`M24`–`M27` + `markdown-kit v0.7.0`）**：`agent-runtime` 拆分为无表微内核 + `agent-runtime-sqlalchemy`（三模式自有表同构与可裁剪规范套表）+ `agent-runtime-fastapi`；`agent-plugins` 剥离独立 `agent-eval` 并解除 `runtime` 顶层硬依赖；协同 `markdown-kit 0.7.0` 主题/分页收敛与 Demo 富媒体真闭环 | PyPI `1.0.0b9`（9 包，含 3 新包）<br>npm `beta` tag `1.0.0-beta.9`<br>`markdown-kit` `0.7.0` | ✅ 已验收发布 |
| **`v1.0.0-beta.10 ~ beta.12`** | **四维正交微内核（`A08`）与双宿主反哺全生态闭环（`M28` + `markdown-kit v0.7.1 ~ v0.7.3`）**：`agent-runtime` 拆出直驱 `TurnRunner`/`EventToFrameMapper`/窄端口，`agent-runtime-sqlalchemy` 根治 4 项存量表 P0 问题并补齐 `CompositeAuditStore`/`record_tool_audits_batch`，`agent-llm`/`agent-plugins`/`safe-sql` 清零双宿主私有穿透并收口 `morphdoc` 单源委托；理顺 `system_prefix_override` 与 `GuardAllow.system_prefix_append`、`AgentRuntimeApp(llm=None)` 与 `timeout_seconds` | PyPI `1.0.0b10 ~ 1.0.0b12`（全 9 包 OIDC）<br>npm `beta` tag `1.0.0-beta.10 ~ 12`（`latest` 保留 `0.5.x`） | ✅ 已验收发布（`M28`） |
| **`v1.0.0-rc.1 ~ rc.3`** | **公开 API 面冻结与生产级收口（协同 `markdown-kit@0.7.4 ~ 0.8.1`）**：PyPI 内部依赖补齐 `<2.0` 上界、npm 三包声明 `"sideEffects": false`、`py.typed` 全齐备、4 处兼容垫片 `1.x` 静默冻结；落地 `LlmRouter` 工厂+隔离池协同及跨线程 ACM 退栈、`ToolBatchExecutor` 批落库与 `CancelledError` shield、`AsyncJobManager` 交付卡取消隔离、`deliver_final_card_reply` 净化、`BoundedTtlCache` 滑动 TTL 与热配置、三大无表微内核窄端口契约测试 | PyPI `1.0.0rc1 ~ 1.0.0rc3`（全 9 包 OIDC）<br>npm `rc` tag `1.0.0-rc.1 ~ rc.3`<br>`markdown-kit` `0.8.1` | ✅ 已验收发布 |
| **`v1.0.0` GA** | **正式版切正发布**：三方宿主（`huanxi-menagement`、`big-data-project`、`MorphDoc`）终审签字 Go；补齐 `RemoteSseEvalRunner` 对称路径模板校验、修复 Python 3.10/3.11 测试兼容；纯稳定版三矩阵（无 `--prerelease`）全绿通过 | PyPI `1.0.0`（全 9 包 PEP 740）<br>npm `latest` `1.0.0`（全 3 包）<br>`agent-web-demo` `1.0.0` | ✅ 已正式发布 GA |
| **`v1.1.0-rc.1`** | **架构刮骨疗毒、领域纯化、14 项 P0 清零与真实基础设施测试革命（`R01` → `A09` / `M29`–`M33` → `R02`）+ 方案 B 红队深度清零（`R03` → `A10` / `M34`–`M37` → `R04`）+ 方案 1 发版前清债**：`R03` 4 路红队审计检出 7 项跨仓 P0 与上帝文件/低价值代码债（`66/100`）；经 `M34`–`M37` + `M37-Fix` 根治后，追加方案 1 清债（`safe-sql` 方言简称别名、统一唯一 `utc_now()`、拆薄 `redis_broker.py` 与 `hitl_confirm.py`、3 仓 `hypothesis`/`fast-check` 属性模糊测试再挖并修复 4 处真实边界 Bug、真 Redis/PG `test:e2e:infra` **14/14** 全绿），复审 **`PASS`（0 P0 / 0 P1）** | PyPI `1.1.0rc1`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.1`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.1`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0-rc.2`** | **全套件 24 个多参构造器 `Ports × Config` 新基线重构 + 双宿主实测反馈 8 项打磨**：不背旧扁平参数兼容包袱，一口气将全 8 仓全部 24 个 `>= 10` 参公开类构造器收敛为纯净 `Ports × Config` / `Spec`（AST 扫描 `24 → 0`）；同步落地 `HitlResolution` 对称校验、`EvidenceTablePayload/View<TMeta>` 泛型、`ModelCapabilityRegistry(..., strip_version_suffix)`、`adapters` 再导出 `SystemOneAdapter`/`register_systemone_adapter`、`safe-sql` `unresolved_tables`+`extract_referenced_tables`、`TimeContextSuffixHook` 挂载自动继承语种、`verify_task_ledger_contract(..., check_artifact_uid)`、`ThrottledCardStreamSink` `circuit_breaker` 熔断态渲染，及 `excel/__init__.py` 零 `agent-runtime` 隔离修复与 `O1`/`O5` 闭合 | PyPI `1.1.0rc2`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.2`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.2`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0-rc.3`** | **双宿主 `rc2` 实测终审 2 项 P1 + 3 项 P2 精准收口（GA 前最终候选）**：修复 `agent-core` `ToolPauseHitl` 误将暂停工具自身写入兄弟跳过文案、`agent-core` `loop_steps.py` 流式 `done` 属性 `getattr` 防御、`agent-runtime-sqlalchemy` `MessageCodecAdapter` 完整落地 `ParentJoinSpec` 外键子表读写路径与 Fail-Closed、`@tidaltolabs/agent-state` 根入口补齐 `normalizeEvidenceTableView`/`normalizeChartArtifactView` 导出、`agent-llm` `build_window_probe_messages` 增可选 `locale`；顺手修复 `agent-web-demo` `htmlSanitizer.ts` 注释节点边界缺陷 | PyPI `1.1.0rc3`（9 包 OIDC 已发布，PEP 420 共存 OK）<br>npm `rc` tag `1.1.0-rc.3`（3 包 OIDC 已发布，`latest` 保留 `1.0.0`）<br>`agent-web-demo` `1.1.0-rc.3`（CI 通过） | ✅ 已验收发布（RC 预发布） |
| **`v1.1.0` GA** | **正式版切正发布**：两大真实业务宿主（`huanxi-menagement` 与 `big-data-project`）基于 `v1.1.0-rc.3` 联合验收并签字确认 **`Go for v1.1.0 GA`**；零业务逻辑差异锁步切正，全 9 PyPI 包与全 3 npm 包（`latest`）及总仓基线 Tag `v1.1.0` 正式上线 | PyPI `1.1.0`（全 9 包 OIDC 稳定版，PEP 420 共存 OK）<br>npm `latest` `1.1.0`（全 3 包）<br>`agent-web-demo` `1.1.0`（仅 `main`，CI 通过） | ✅ 已正式发布 GA |

> 覆盖率门禁与代码规范以总仓及各子仓 [AGENTS.md](AGENTS.md) 为唯一权威标准，本路线图不重复定义数字阈值。

---

## 二、已落定核心架构决策（`D01`–`D40`）

以下决策由架构评审拍板固化，作为 [A01 真 LT 状态机架构规格](docs/architecture/A01-true-lt-state-machine.md)（`M01`–`M05`）、[A02 `v1.0.0-beta.4` 生产加固与多轮 HITL 规格](docs/architecture/A02-beta4-hardening-and-multi-round-hitl.md)（`M06`–`M09`）、[A03 `agent-llm` 多模型/多协议适配组装规格](docs/architecture/A03-llm-model-adaptation-and-assembly.md)（`M10`）、[A04 RC API 预冻结清扫规格](docs/architecture/A04-rc-api-freeze-and-legacy-purge.md)（`M12`–`M15`）、[A05 Excel/Report 工业级全链路与分布式 HITL 规格](docs/architecture/A05-excel-report-hitl-pipeline-and-streaming.md)（`M16`–`M19`）、[A06 运行时懒解析、分块重写与全仓锁步规格](docs/architecture/A06-runtime-broker-chunker-isomorphism-and-lockstep.md)（`M20`–`M23`）、[A07 运行时无表微内核与单仓多包拆分规格](docs/architecture/A07-runtime-tableless-microkernel-and-package-split.md)（`M24`–`M27`）、[A08 运行时四维正交微内核与双宿主闭环规格](docs/architecture/A08-runtime-orthogonal-runner-and-host-closure.md)（`M28`）以及 **[A09 `v1.1.0` 架构纯化与真实故障淬火规格](docs/architecture/A09-v1-1-architecture-purification-and-real-fault-hardening.md)（`M29`–`M33`）** 的上游强制输入：

| 编号 | 决策事项 | 拍板决定 | 放弃的备选方案 | 承担的代价与约束 |
| --- | --- | --- | --- | --- |
| **D01** | SSE 流式实时状态机可观测性 | **新增第 19 类 SSE 事件 `phase_changed`**（含 `seq`/`fromPhase`/`toPhase`/`step`/`reason?`/`isSubagent?`/`subagentId?`/`timestampMs?`），同时保留 `done.telemetry` 兼容读取 | 保持 18 类事件不变，仅在 `done`/`error` 终态输出 `phase`/`transitions` | 每次合法阶段跃迁增加 1 帧轻量 SSE 推送，需同步升级黄金夹具与双端解析器 |
| **D02** | `TurnPhase` 状态集合扩展 | **增补 `synthesis` 为第 12 态**（完整 12 态：`ingress`/`route`/`reconcile`/`call_llm`/`act_tools`/`exit_gate`/`synthesis`/`parked_hitl`/`finalize`/`done`/`failed`/`cancelled`） | 维持 11 态不变，无工具收口复用 `call_llm` + `reason="synthesis"` | 需同步升级 `agent-protocol` 双端类型、状态跃迁白名单、前端归约与 SQL 表字段长度校验 |
| **D03** | `safe-sql` 安全修复与全仓版本策略 | **纳入 `M01` 修复 4 处实证 AST/方言绕过，并自 `v1.0.0-beta.2` 起并入全仓统一版本号 `1.0.0b2` / `v1.0.0-beta.2`** | 原曾规划维持 `0.1.x` 独立稳定线（已由 `beta.2` 统一版本决议取代） | 同步升级 `safe-sql` 发版流水线支持 `vX.Y.Z-beta.N` 预发布映射，保持 `0.1.0` 既有稳定用户不受预发布干扰 |
| **D04** | HITL 反馈防卡死自定义输入契约 | **所有需要反馈的 HITL 统一标配自定义输入出口**（`HitlRequestPayload.allow_custom_input=True` + `HitlFormField.allow_custom` + `HitlResolution.action/custom_input`） | 仅提供封闭预设选项，无匹配项时用户只能重新发问或被卡死 | 协议与双端夹具同步扩展，所有前端卡片需同时渲染预设项与自定义输入出口 |
| **D05** | Excel / Report 多轮 HITL 确认双层解耦 | **在 `agent-plugins` 抽象 `HitlDraftStore` + `MultiRoundHitlConfirmHook` + Excel/Report 专用确认 Spec，经 `BeforeToolHook`/`TurnRouterHook` 实现零新静态工具与签批直通 0 LLM 推理** | 新增独立规划工具导致主循环 `tools` Schema 膨胀或破坏宿主 KV 前缀缓存 | 宿主按需实现持久化草案 Store（如 Redis TTL）并严格隔离敏感 SQL/票据于服务端 |
| **D06** | 深度报告阶段容错解耦与签批大纲直通 | **`DeepReportExecutor` 拆分 `plan_fallback_on_error=True` 与 `draft_fallback_on_error=False`，支持 `locked_outline` 跳过 Stage A 与 `post_process_markdown`** | 单一 `allow_fallback_on_error` 绑死全流程，造成 Stage A 超时炸单或 Stage D 静默假报告 | （`beta.4` 曾短暂保留旧参数兼容；已由 `A04` `C40` 与 `M14` 在 `1.0.0b6` 彻底删除，统一使用阶段级参数） |
| **D07** | `agent-llm` 多模型适配与网关差异收敛架构 | **采用「双正交注册表（`ProviderPresetRegistry` × `ModelCapabilityRegistry`）+ 四层确定性叠加 + 声明式 `Compat` 主干 + 纯函数 `RequestTransform` 微钩子」**，未命中特化自动走对应 Wire 协议原生兜底 | 照搬 LiteLLM 170 子类重继承树、新建第三套平行模型表，或引入 `zcode` CEL 表达式引擎 | 需将 `ModelCapabilityRegistry` 扩展支持 `provider_preset` 与 `compat`/`transform_names` 字段并保持旧 API 全兼容 |
| **D08** | 跨模型不兼容请求参数治理策略 | **分级处理 + 默认 `"warn"` 裁剪并记录 `diagnostics`**：传输/采样兼容参数可按 `warn`/`drop`/`raise` 裁剪或改写；强契约参数（`tools`/`response_format`/`tool_choice`）优先等价翻译，严禁静默丢弃 | 类似 LiteLLM 默认 `drop_params=True` 对所有字段静默吞没，或一律直接报 400 阻断切换 | 兼容所有消费方调用方式，日志与响应 `diagnostics` 明确记录每一次改写与裁剪 |
| **D09** | 主流协议双向标准化与切换心智 | **统一 `openai-completions`/`openai-responses`/`anthropic-messages`/`google-genai` 接入五步装配管线**，内建同模型签名/同轮 `reasoning_content` 重放与异构切换安全剥离，暴露 `normalized_finish_reason` 与 `to_assistant_message()` | 仅改造 `openai-completions` 而放任其余三协议各自为政，或把签名清洗完全推给消费方手工调用 | 保留旧 `finish_reason` 原值兼容现有测试，通过新增属性与便携方法渐进提供标准化语义 |
| **D10** | 零魔法键与零跨包私有穿透 | **全面清扫 `ctx.metadata`/`ctx.extras` 17 个魔法键与 `sync_packs_and_extra_metadata`，在 `AgentContext` 升格强类型运行态字段**；`agent-llm` `ModelSpec` 窗口改 `Optional` 并暴露 `resolve_context_window()`/`list_slots()`；`ToolRegistry` 暴露幂等 `key=` | 长期依赖动态字典键双轨同步、保留 `128_000` 魔数或跨包 `getattr(._*)` | 插件、运行时与部分单测须迁移到强类型属性与公开接口 |
| **D11** | `StateReconciler` 二趟收敛与瞬态尾注 | **`StateReconciler` 协议显式声明 `name`/`order`/`failure_policy`，`ReconcileResult.requeue` 在 `max_reconcile_passes=2` 内触发再收敛**；`TurnState.ephemeral_tail_messages` 承载预算提示等瞬态信号（发包拼接、零历史残留） | 单趟扫描盲区叠加 `BudgetNudgeReconciler` 永久污染 `state.messages` | 第三方自定义 `StateReconciler` 需声明 `name` 与 `failure_policy`，Reconciler 最多重跑一趟 |
| **D12** | 分布式异步载荷暂存与协议去双轨 | **抽象异步 `DispatchPayloadStore`（默认带 TTL 内存实现 + `agent-runtime` `RedisDispatchPayloadStore`）**；`agent-protocol` 统一单一 `camelCase`、补 `SnapshotStepRecord` 4 字段 & `HitlResolution`，删 `spaceCode`/候选升格/`GuardSource` 8 旧别名/`pending`；`safe-sql` 默认 `catalog=None` | 进程内 `OrderedDict` 硬编码、协议长期背负 0.x 历史别名与数仓硬编码目录 | 外部若仍依赖 0.x 旧别名或 `"lakehouse"` 隐式目录，须在升级 `1.0.0b6` 时显式适配 |
| **D13** | 公共 API 洁净度与唯一运行时栈 | **1A+2A+3B 果断清扫**：删除 `AgentLoopEngine`/`engine.py`、`RedisRawStreamBroker`/`raw_broker.py`、僵尸 `*Compat`、`AuditHook`、`compaction` 0.x `dict` 双轨与全部 `__all__` `_` 私有导出；SQLAlchemy Schema 压平为 `v1` 基线并去冗余索引；`telemetry` 全栈对齐 `camelCase` | 带着过渡包装类、两套 Broker、迁移补丁与私有符号进入 `1.0.0-rc.1` 冻结期 | 从 `b1~b3` 老表直接跨版本升级的宿主需按 `v1` 基线重建表；旧类名/Hook 彻底移除 |
| **D14** | `beta.6` 本地校验与确认后发版 | **5A**：严格遵循 `L0->L1->L2->Demo` 使用本地临时目录构建的 wheel/tarball 产物隔离验证，完成全仓审查->修复->复审（0 遗留）并本地提交后，等待用户最终拍板再按拓扑推动远端发版 | 边改边写死未发布版本号或提前推进远端 tag | 隔离验测完成后发版前再一次性刷齐跨仓下界与锁文件 |
| **D15** | `PdfRenderRequest.theme` 优先级语义 | **将 `PdfRenderRequest.theme` 改型为 `str \| None = None`**，严格保持 `locked_theme > request.theme > default_theme > "formal-report"` 优先级 | 维持 `theme: str = "formal-report"` 导致未传时遮蔽 `default_theme` | 显式传 `None` 或省略字段时优先采用客户端预设主题 |
| **D16** | `RedisHitlDraftStore` 故障默认策略 | **默认 `fail_open: bool = False`（Fail-Closed）**，阻断 Redis 故障时多 Pod 静默退回单机内存引发的草案丢失或二次绕过 | 默认自动降级 `InMemoryHitlDraftStore` | 本地无 Redis 开发可显式配置 `fail_open=True, fallback_store=...` |
| **D17** | `ExcelExportExecutor` 零内存落盘默认态 | **新增 `spool_to_disk: bool = True` 默认写盘**，返回 `ArtifactResult(file_path=..., delete_source_after_save=True)` 并经 `AsyncJobManager` 原子双清理 | 默认保持 `io.BytesIO` 整块返回造成百万行导出 OOM | 直调 `ExcelExportExecutor.run()` 且直接读取 `res.content` 的旧测试需同步适配 |
| **D18** | `DefaultExportSqlCapturePolicy` 防污染开关默认态 | **纯防污染开关（`reject_packed_single_column`/`protect_range_against_narrow_probe`/`protect_multicolumn_against_scalar`）默认 `True`**；高敏语义开关（`promote_multicolumn_sample_to_detail`/`allow_initial_probe_fallback`）默认 `False` | 全部默认设为 `True` 改变 `b6` 已有样本识别语义 | 启用 `LIMIT` 剥离导出与自纠偏的宿主需显式开启后两项 |
| **D19** | `morphdoc-py v0.1.1` 跨仓协同节奏 | **先行在 `markdown-kit` 完成 `morphdoc-py v0.1.1` 编码、测试与本地 wheel 构建供 `agent-plugins` 隔离验证**，待发版窗口按 `morphdoc-py v0.1.1 -> beta.7` 顺序发布 | 在 `agent-plugins/pyproject.toml` 提前硬写未发布下界 | 隔离验测阶段保持现有下界声明，正式发版前再升下界 |
| **D20** | `cancel_run(..., user_id=...)` 属主校验语义 | **归属不匹配抛出 `RunAccessError(status_code=403)`**；不存在/已终态返回 `False`；不传 `user_id` 兼容内部无校验取消 | 归属不匹配时静默返回 `False` | `service.py` / `fastapi.py` 映射 `RunAccessError` 为 403；异常回滚继续不传 `user_id` |
| **D21** | `@tidaltolabs/markdown-mermaid@0.1.1` 打包器兼容策略 | **根入口保持 `"sideEffects": false` + 惰性 `defaultRenderer` + `setDefaultMermaidLoader`**，静态字面量打包器入口隔离至 `/loader` 与 `/loader-elk` 子路径 | 根入口直接写死静态 `import("mermaid")` 与 `@mermaid-js/layout-elk` | 彻底避免炸毁零 peer 或仅装 `mermaid` 的 Vite/Rollup 宿主 |
| **D22** | `beta.8` 全 8 仓锁步统一发版与推进节奏 | **自 `v1.0.0-beta.8` 起全 8 仓严格锁步统一版本号发版**，本地 `Wave 0 -> Wave 4` 全绿与双路复审后待发版口令 | 仅改动仓单独升版造成依赖树参差不齐 | 零改动仓（如 `agent-llm`）同步升版与刷新 `CHANGELOG.md` |
| **D23** | 拆分后包的仓库组织形式 | 沿用现有子仓库，采用 **`uv` workspace 单仓多发行包**（`packages/*`） | 拆分后新增多个独立 Git 子模块 | 升级总仓脚本与发布流水线支持单仓多 PyPI 包构建；新增包需配置 PyPI OIDC |
| **D24** | `agent-runtime` 无表微内核边界 | 拆出 `tidaltolabs-agent-runtime-sqlalchemy` 与 `tidaltolabs-agent-runtime-fastapi`，主包零 DB/FastAPI 强依赖 | 保留全量 7 表绑定在主包内 | 既有直连 `sqlalchemy`/`fastapi` 消费方需按需引入对应子包 |
| **D25** | `agent-eval` 剥离策略 | 从 `agent-plugins` 独立为 `tidaltolabs-agent-eval`（零 `agent-runtime` 强依赖） | 评测框架继续留在生产插件包内 | 宿主评测/CI 需安装 `tidaltolabs-agent-eval` |
| **D26** | `HitlDraftStore` 与 `MorphdocClient` 策略归属 | `HitlDraftStore`/`RedisHitlDraftStore` 下沉 `agent-runtime`；`locked_theme`/深合并下沉 `morphdoc-py` | 插件层保留重复 Lua 脚本与 300+ 行镜像封装 | `agent-plugins` 保留薄兼容并删除重复实现 |
| **D27** | 跨生态 `markdown-kit` 版本对齐 | 直接对齐 `markdown-kit v0.7.0`（主题/分页包收敛、Mermaid 4 归 1、`/chat` 中层组合） | 停留在 `0.6.x` 碎包基线 | `agent-plugins` 依赖声明升至 `>=0.7.0,<1.0` |
| **D28** | `agent-runtime` 四维正交微内核（`A08`） | 拆出零 Broker/零 DB 直驱执行核 `TurnRunner`（`TurnContextLoader` / `ToolResultPairingPort` / `EmptyReplyFallbackPort` / `EventToFrameMapper`），`TurnLifecycleCoordinator` 退化为 `TurnRunner + RunStreamBroker` 薄组合壳；`agent-runtime-sqlalchemy` 定位于 80% 存量表脚手架并根治多行覆写/UTC/外键漏洞 | 强制 IM/CLI 宿主背负 Broker 与 `CanonicalMessage` 双重翻译，或将 `TableMappingSpec` 做成无限参数膨胀的 ORM | `TurnRunner` 为单轮不变量唯一事实来源，`TurnLifecycleCoordinator` 保持 100% 向后兼容 |
| **[D29](docs/decisions/D29-v1-1-breaking-cleanup-policy.md)** | `v1.1.0` 受控 Breaking Cleanup 策略 | 借鉴 Spring Boot `3.y.z` 风格，在 `v1.1.0` 彻底移除 `1.0` 遗留 4 处兼容垫片、冗余包装层与 34/29 参旧构造，并交付精确 `1.0 -> 1.1` 迁移清单 | 维持双轨兼容垫片与旧多参胶水直至 `2.0.0` | 既有 3 方宿主升 `1.1.0` 需按 `MIGRATION.md` 完成细部微调；修订原 `1.x` 垫片冻结条款 |
| **[D30](docs/decisions/D30-protocol-single-schema-source.md)** | `agent-protocol` 单一 JSON Schema 源与去 `isEmptyDefault` | 建立 `schema/protocol-v1.schema.json` 单一事实源、消除三套手写校验与 5 处 Py/TS 漂移、移除 `isEmptyDefault` 遮蔽、BI 私有字段收敛至 `metadata` | 继续手写维护三份校验器并逐条打补丁 | 消费 `evidence_table`/`evidence_meta` 顶层 BI 私有字段的宿主改读 `metadata` |
| **[D31](docs/decisions/D31-llm-data-catalog-and-pluggable-systemone.md)** | `agent-llm` 声明式模型目录外置与 `SystemOne` 插件化 | 将预设/能力表外置为打包 JSON 目录（支持精确 + 去日期后缀前缀匹配与热覆写）；`SystemOneAdapter` 降格为经 `WireApiRegistry` 显式注册的可插拔适配器 | 继续在 2,350 行 Python 源码内硬编码模型表与默认硬绑私有 `/v1/systemone` | 使用 `systemone` 的宿主需显式注册适配器；新增数据目录打包与校验测试 |
| **[D32](docs/decisions/D32-safesql-purity-and-plugins-layering.md)** | `safe-sql` 纯 SQL 化与 `agent-plugins` 分层去抽屉化 | `safe-sql` 剥离 `SpaceTable` 私有字段与 BI 中文意图正则；`agent-plugins` 分层为通用控制面 vs 垂直交付、接入 `entry_points` 发现、以 Config 对象替代 34/29 参、抽象 `SqlDialectAdapter`、砍掉 228 扁平导出与空 extras | 保留数仓模型在 L0、保留 34 参构造与 Doris/StarRocks 硬编码 | 既有宿主按子模块路径导入并切换至 `AllowedTableSpec` / `ExcelExportConfig` / `ReportPipelineConfig` |
| **[D33](docs/decisions/D33-core-substate-profile-and-i18n.md)** | `agent-core` 正交子状态、`ExecutionProfile` 与 `PromptCatalog` 国际化 | 拆清 92 字段三袋为正交子状态、`ExecutionProfile` 消除子代理 7-flag、`PromptCatalog` 收口 12 文件硬编码中文、`egress_guards` 与 BI/运维模板迁至 `agent-plugins`、7 Hook 显式 `failure_policy` | 保留 42 字段平铺 `TurnState`、7 开关子代理与内核中文硬编码 | 直接操作内核内部状态的扩展与中文出口改写导入路径需按 `1.1.0` 清单迁移 |
| **[D34](docs/decisions/D34-runtime-two-layer-and-explicit-ports.md)** | `agent-runtime` 两层收口与显式窄端口 | 砍除 `AgentSessionService` 冗余壳与 4 处垫片，确立 `TurnRunner` + `TurnLifecycleCoordinator` 两层正交模型，消除全部 `getattr` 隐式端口探测 | 保留 4 层包装并手工同步参数与默认值 | 旧 `AgentSessionService` 宿主改用 `TurnLifecycleCoordinator` + 显式窄端口传入 `create_fastapi_router` |
| **[D35](docs/decisions/D35-webcore-controller-cohesion-and-auth.md)** | `agent-web-core` 控制器联动与受鉴权通用请求 | `ConversationSessionController` 自动联动 `turnController`/`taskBoard` 并暴露 `resumeIfActive()`；`AgentClient` 暴露受 401 单飞刷新保护的 `request`/`requestBlob` 并修 `streamRun` 无限重连 | 维持松散手动联动，放任下游手写 350 行胶水与裸 `fetch` | 调整 `selectConversation` 自动同步与 `circuit_breaker` 失败态归约 |
| **[D36](docs/decisions/D36-real-infra-vcr-and-property-testing.md)** | 真实基础设施、VCR 录播与对抗属性测试硬门禁 | 引入 `check:infra`（真 Redis/Lua + 真 PostgreSQL + 真 SQL 引擎容器）、4 协议脱敏 VCR 录播与 `hypothesis`/`fast-check` 属性模糊测试，拆解巨无霸测试、禁止 monkey-patch 死代码 | 停留在纯内存 Mock 单测 + 单纯覆盖率百分比放行 | 本地跑 `check:infra` 需 Docker（日常仍保留秒级 `check:fast`）；CI 耗时增加 1–2 分钟 |
| **[D37](docs/decisions/D37-redteam-b-cross-repo-p0-closure.md)** | 方案 B：发版前一次性清零 `R03` 全部 7 项跨仓 P0 | 冻结远端发版，在 `v1.1.0-rc.1` 本地基线上一次推进 `M34`–`M37` 根治全部 7 项跨仓 P0 断链 | 先发 `rc.1` 留待 `rc.2` 修补 | 延迟 RC 推送窗口直至 `R04 ≥ 88/100` |
| **[D38](docs/decisions/D38-low-value-code-and-god-file-slimming.md)** | 低价值代码清零、上帝文件拆分与 SQL 词法单一源 | L0 核心 `< 600–650 LOC`、`htmlSanitizer.ts` ~70 LOC、`seq-store.ts` ~150 LOC、统一 `safe-sql/lexer.py` | 保留千行上帝文件与重复扫描器 | 内部模块拆分与测试导入路径适配 |
| **[D39](docs/decisions/D39-contract-discriminated-union-and-immutability.md)** | 判别联合类型、不可变契约与安全优先执行序 | TS 19 联判别联合 + `readonly`、关键 Spec `kw_only=True`+只读容器、Schema 严校 `additionalProperties: false` | 靠文档约定防误用 | 部分构造点需改为关键字参数与只读容器 |
| **[D40](docs/decisions/D40-cross-repo-e2e-and-production-redlines.md)** | 真跨仓 E2E 硬门禁与多 Pod 生产红线防护 | 落地 `pnpm run test:e2e`（2 套真跨仓流水线）+ 修复多 Pod 并发/脑裂/Fencing 红线 + 全新 4 路红队复审 `R04` | 依赖 `mockFetch` 单仓测试 | 新增轻量跨语言端到端测试进程编排 |

---

## 三、里程碑总表（`M01`–`M37` · 含 `v1.0.0` GA、`v1.1.0-rc.1` 与 `v1.1.0-rc.2`）

| 编号 | 名称 | 目标版本 | 涉及子仓 | 依赖 | 并行批次 | 一句话目标（可演示 / 可度量） | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [M01](docs/milestones/M01-l0-foundation-hardening.md) | L0 契约升级与安全/模型基座加固 | `1.0.0b2` / `1.0.0-beta.2` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.1` | **Wave 1**（三仓内部可并行） | 完成 19 类事件 `phase_changed`、12 态 `ALLOWED_TRANSITIONS`、模型工具参数/流式错误防穿透及 `safe-sql` 4 处绕过封堵与统一升版 | ✅ 已验收发布 |
| [M02](docs/milestones/M02-true-lt-kernel-refactor.md) | 真 LT 状态机内核与控制平面收口 | `1.0.0b2` | `agent-core` | `M01` | **Wave 2A**（与 `M04a` 并行） | `ReconcileLoopKernel` 拆分为表驱动 `PhaseHandler` + 跃迁守卫 + 统一 `ToolBatchExecutor`，消除权限旁路与子代理盲区 | ✅ 已验收发布 |
| [M03](docs/milestones/M03-runtime-reliability-and-security.md) | 运行时可靠持久化与多租户安全 | `1.0.0b2` | `agent-runtime` | `M01`, `M02` | **Wave 2C** | 根治 >40 条历史失忆、修复异常/拒答审计误报、升版 Schema v2 并发锁/多 Pod 隔离、封堵 FastAPI 越权与 Broker 泄漏 | ✅ 已验收发布 |
| [M04](docs/milestones/M04-headless-client-and-plugins-closure.md) | 无头前端实时 LT 与官方插件闭环 | `1.0.0-beta.2`<br>`1.0.0b2` | `agent-web-core`<br>`agent-plugins` | `M04a` 仅依赖 `M01`<br>`M04b` 依赖 `M02`, `M03` | **Wave 2B**（前端）<br>**Wave 3**（插件） | 前端流式实时展示 12 态且 F5 刷新不丢前半段 UI；封堵 `safety`/`scheduler` 越权并打通 `eval` 追踪与官方 `StateReconciler` | ✅ 已验收发布 |
| [M05](docs/milestones/M05-demo-alignment-and-beta2-release.md) | 样板对齐与 `beta.2` 拓扑发版 | `v1.0.0-beta.2` | `agent-web-demo`<br>`agent-kit` | `M03`, `M04` | **Wave 4** | 升级 `agent-web-demo` 演示 12 态 LT 观测面板，完成全生态隔离共存与故障注入 E2E，并按拓扑顺序发布 `beta.2` | ✅ 已验收发布 |
| [M06](docs/milestones/M06-l0-beta4-hardening.md) | L0 基座深度加固与多轮 HITL 自定义输入协议扩展 | `1.0.0b4` / `1.0.0-beta.4` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.3` | **beta.4 · Wave 1** | 落地 HITL 自定义输入协议、`GuardSource` 归一、`LlmRouter`/`SystemOne`/`run_judgment` 修复与 `safe-sql` 多方言精确隔离 | ✅ 已验收发布 |
| [M07](docs/milestones/M07-l1-lt-and-web-hardening.md) | L1 LT 内核、运行时可靠性与无头前端全面加固 | `1.0.0b4` / `1.0.0-beta.4` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M06` | **beta.4 · Wave 2** | 守护 KV 缓存与终态观测、修复 Broker 锁泄漏/409 竞态与无头前端真实断流续流、双端归约对齐与企业钩子 | ✅ 已验收发布 |
| [M08](docs/milestones/M08-l2-plugins-safety-and-multi-round-hitl.md) | L2 官方插件加固、安全阀适配与 Excel/Report 多轮 HITL 确认底座 | `1.0.0b4` | `agent-plugins` | `M06`, `M07` | **beta.4 · Wave 3** | 落地通用 `hitl_confirm` + Excel/Report 多轮确认（强制自定义输入出口）、报告阶段容错解耦、`safety` 抗绕过与 `gateway`/`eval` 闭环 | ✅ 已验收发布 |
| [M09](docs/milestones/M09-demo-full-review-and-beta4-release.md) | 样板对齐、全仓终局交叉审查与 `v1.0.0-beta.4` 拓扑发版 | `v1.0.0-beta.4` | `agent-web-demo`<br>`agent-kit` | `M06`–`M08` | **beta.4 · Wave 4** | 对齐 `agent-web-demo` 多轮 HITL 样板，完成全仓终局交叉审查+修复+复审并拓扑发布 `v1.0.0-beta.4` | ✅ 已验收发布 |
| [M10](docs/milestones/M10-llm-model-adaptation-and-assembly.md) | `agent-llm` 多模型/多协议适配组装与无损切换升级 | `1.0.0b5` | `agent-llm` | `v1.0.0-beta.4` | **beta.5 · Wave 1** | 落地 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 四层叠加、五步统一装配与四大协议双向标准化并拓扑发布 `v1.0.0-beta.5` | ✅ 已验收发布 |
| [M11](docs/milestones/M11-subagent-prefix-cache-and-excel-export-extensions.md) | Subagent 前缀缓存复用与 Excel/HITL 通用扩展点内收 | `1.0.0b5` | `agent-core`<br>`agent-plugins` | `v1.0.0-beta.4` | **beta.5 · Wave 2** | 落地 `SubagentRunner` 静态前缀 KV 复用与 `SubagentArtifactCollector`，以及 `excel/policies`（捕获策略/快车道粒度守卫）与 `MultiRoundHitlConfirmHook` 自纠偏 `draft_inspector` 并拓扑发布 `v1.0.0-beta.5` | ✅ 已验收发布 |
| [M12](docs/milestones/M12-l0-rc-cleanup.md) | L0 三仓 RC 预冻结清扫与能力升格 | `1.0.0b6`<br>`1.0.0-beta.6` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0-beta.5` | **beta.6 · Wave 1** | 砍除协议 0.x 兼容、统一 `camelCase`/`SnapshotStepRecord`/`HitlResolution`、`agent-llm` 暴露 `resolve_context_window` 去魔数与僵尸类、`safe-sql` 默认 `catalog=None` | ✅ 已验收发布 |
| [M13](docs/milestones/M13-l1-lt-and-runtime-rc-cleanup.md) | L1 核心内核、运行时与无头前端收口 | `1.0.0b6`<br>`1.0.0-beta.6` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M12` | **beta.6 · Wave 2** | `AgentContext` 强类型化去 17 魔法键、`StateReconciler` 二趟收敛、瞬态尾注、`DispatchPayloadStore`、删 `engine.py`/`raw_broker.py`、Schema 压平 `v1`、前端去旧推导与会话隔离 | ✅ 已验收发布 |
| [M14](docs/milestones/M14-l2-plugins-rc-cleanup.md) | L2 官方插件生态 RC 适配与清旧 | `1.0.0b6` | `agent-plugins` | `M12`, `M13` | **beta.6 · Wave 3** | 全 8 插件切换强类型 `AgentContext` 与 `camelCase` 遥测，清除 `allow_fallback_on_error`、旧鸭子回退、死方法与硬编码版本，对齐 Morphdoc/Eval/Gateway 接缝 | ✅ 已验收发布 |
| [M15](docs/milestones/M15-demo-and-b6-review-closure.md) | Demo 对齐、全生态交叉审查与拓扑定版 | `v1.0.0-beta.6` | `agent-web-demo`<br>`agent-kit` | `M12`–`M14` | **beta.6 · Wave 4** | 补齐 4 个 Mock 剧本标准 12 态 `phase_changed`、`multiSelect`/404 结构化错误与会话隔离；完成两轮零基 RC 审查全量 9 P0 + 33 P1 + 27 P2 修补与 50/50 跨端契约验证，并按拓扑顺序完成全生态发布定版 | ✅ 已验收发布 |
| [M16](docs/milestones/M16-l0-l1-streaming-ast-and-hitl-seams.md) | L0/L1 流式零内存落盘、SQL 投影原语与 HITL 内核/前端接缝 | `1.0.0b7`<br>`1.0.0-beta.7` | `safe-sql`<br>`agent-core`<br>`agent-runtime`<br>`agent-web-core` | `v1.0.0-beta.6` | **beta.7 · Wave 1** | 落地 `safe-sql[ast]` 多方言只读投影原语、`ArtifactResult(file_path)` + `AsyncJobManager` 原子双清理、`emitted_task_uids`/`terminal_phase_override` 接缝及前端 `hitl-form`/`audit-steps` | ✅ 已验收发布 |
| [M17](docs/milestones/M17-excel-pipeline-and-redis-hitl.md) | L2 分布式 HITL 原子控制平面与 Excel 工业级全链路 | `1.0.0b7` | `agent-plugins` | `M16` | **beta.7 · Wave 2** | 落地 `RedisHitlDraftStore`（5-`ARGV` Lua）+ 0-LLM `on_revise`、原生多 Sheet 懒切换、零依赖自适应 `excel/chunker.py`、防探针污染、真实行数 HITL 与临时文件落盘 | ✅ 已验收发布 |
| [M18](docs/milestones/M18-report-pdf-eval-and-web-hitl.md) | Report/PDF 严格 CommonMark 闭环、环回剥离与多轮异步评测 | `1.0.0b7` (+`morphdoc-py 0.1.1`) | `morphdoc-py`<br>`agent-plugins` | `M16`, `M17` | **beta.7 · Wave 0 & 3** | 落地 `morphdoc-py` 环回资产清洗、`report/postprocess.py` 严格围栏状态机、大纲 0-LLM 修订、`PdfRenderClient` 主题锁与双传输多轮异步评测套件 | ✅ 已验收发布 |
| [M19](docs/milestones/M19-demo-reader-migration-and-b7-closure.md) | Demo 在线阅读器样板、升级迁移指南与 `beta.7` 终局交叉审查收口 | `v1.0.0-beta.7` | `agent-web-demo`<br>`agent-kit` | `M16`–`M18` | **beta.7 · Wave 4** | 升级 `HitlPromptCard.vue` 消除修订死锁、新增纯 Vue 3 `ReportReaderDrawer.vue` 样板、补充 `b5->b7` 升级清单并完成全生态公网 OIDC 发布与共存验收 | ✅ 已验收发布 |
| [M20](docs/milestones/M20-l0-subagent-isomorphism-and-safesql-lockstep.md) | L0 子代理步骤同构、SQL 引号占位符公开与全仓锁步对齐 | `1.0.0b8`<br>`1.0.0-beta.8` | `agent-protocol`<br>`safe-sql`<br>`agent-llm` | `v1.0.0-beta.7` | **beta.8 · Wave 1** | 打通 `SubagentStepPayload`/`SnapshotSubagentStepRecord` 四字段、公开 `find_quoted_placeholders()` 并同步 `agent-llm` 锁步 | ✅ 已验收发布 |
| [M21](docs/milestones/M21-l1-broker-lazy-resolve-and-subagent-views.md) | L1 运行时懒解析与属主取消、子代理视图同构 | `1.0.0b8`<br>`1.0.0-beta.8` | `agent-core`<br>`agent-runtime`<br>`agent-web-core` | `M20` | **beta.8 · Wave 2** | `RedisStreamBroker` 懒解析不锁死 + `metadata` + `ttl_provider` + `RunAccessError(403)`；全链路 Depth=1 视图同构与 `AuditStepInput.pack` | ✅ 已验收发布 |
| [M22](docs/milestones/M22-l2-excel-chunker-exporter-and-pdf-hardening.md) | L2 Excel 原位分块引擎、多 Sheet 扩展点与 PDF 公共契约加固 | `1.0.0b8` | `agent-plugins` | `M20`, `M21` | **beta.8 · Wave 3** | 重构 `excel/chunker.py` 原位改写 + 真实分布打包 + 修 3 缺陷，`exporter.py` 全扩展钩子、`policies.py` P2-2 与 `pdf` 去反射 | ✅ 已验收发布 |
| [M23](docs/milestones/M23-demo-dual-review-and-b8-lockstep-closure.md) | Demo 对齐、零 Peer Vite 实测、双路交叉复审与 `beta.8` 锁步就绪收口 | `v1.0.0-beta.8` (+`markdown-mermaid 0.1.1`) | `markdown-mermaid`<br>`agent-web-demo`<br>`agent-kit` | `M20`–`M22` | **beta.8 · Wave 0 & 4** | 验证零 peer Vite 兼容性、完成 9 包 PEP 420 共存与双路终审至 0 遗留，并拓扑发布全生态且交付 `big-data-project` 升级提示词 | ✅ 已验收发布 |
| [M24](docs/milestones/M24-package-split-and-tableless-runtime.md) | `agent-runtime` 无表微内核与单仓多包拆分 | `1.0.0b9` | `agent-runtime`（3 包）<br>`agent-plugins`（2 包）<br>`agent-kit` | `v1.0.0-beta.8` | **beta.9 · Wave 0 & 1** | 落地无表微内核、`agent-runtime-sqlalchemy`/`fastapi`、`agent-eval` 独立包与多包工具链 | ✅ 已验收发布 |
| [M25](docs/milestones/M25-l0-l1-hardening-and-feedback.md) | L0/L1 核心 Bug 修复与双宿主反哺内收 | `1.0.0b9`<br>`1.0.0-beta.9` | `agent-protocol` / `agent-llm` / `safe-sql`<br>`agent-core` / `agent-web-core` | `M24` | **beta.9 · Wave 3A** | 闭环思考签名、修 L0/L1 Bug、内收热配置/表级列校验/KV安全压缩/前端看门狗 | ✅ 已验收发布 |
| [M26](docs/milestones/M26-l2-plugins-and-eval-closure.md) | L2 插件安全/网关/IM/报告重构与 `markdown-kit 0.7.0` 对齐 | `1.0.0b9` | `agent-plugins`（含 `agent-eval`） | `M24`, `M25` | **beta.9 · Wave 3B** | 补齐双宿主公开 API、`safety` 扫 HITL、`morphdoc-py 0.7.0` 委托与围栏去重 | ✅ 已验收发布 |
| [M27](docs/milestones/M27-demo-cross-eco-and-b9-closure.md) | Demo 真实富媒体闭环、12 包隔离共存验收与 OIDC 就绪 | `v1.0.0-beta.9` (+`markdown-kit 0.7.0`) | `agent-web-demo`<br>`agent-kit` | `M25`, `M26` | **beta.9 · Wave 4** | 重写 Demo 富媒体渲染、完成 12 包 PEP 420 共存验收并交付新包 OIDC 配置清单 | ✅ 已验收发布 |
| **M28** | 四维正交微内核（`A08`）与双宿主反哺闭环 | `v1.0.0-beta.10` (+`markdown-kit 0.7.1`) | 全 8 仓 | `M27` | **beta.10 · Wave 0–5** | 拆出直驱 `TurnRunner`、根治 `sqlalchemy` 四漏洞、清零双宿主私有穿透、收口 `pdf` 单源委托与 `markdown-kit 0.7.1` 安全/主题闭环 | ✅ 已验收发布 |
| [M29](docs/milestones/M29-l0-schema-llm-sql-purify.md) | L0 协议单一源、模型目录外置与 SQL 沙箱封堵 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `v1.0.0` GA (`R01`/`A09`) | **1.1 · Wave 1**（三仓并行） | 落地 `protocol-v1.schema.json` 清零 5 漂移与 `isEmptyDefault`；外置模型数据目录并修 `or True`/32K 塌陷/Responses/Anthropic/连接池竞态与 `SystemOne` 插件化；封堵 `safe-sql` 3 处绕过+注入并剥离 BI 意图与数仓私有字段 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M30](docs/milestones/M30-core-state-profile-i18n.md) | `agent-core` 正交重构、去开关汤国际化与 P0 清零 | `1.1.0rc1` | `agent-core` | `M29` | **1.1 · Wave 2A**（与 `M31b` 并行） | 收敛 92 字段三袋为正交子状态、`ExecutionProfile` 消除 7-flag、`PromptCatalog` 国际化并迁出 `egress_guards`/BI 模板；清零 `plain_text()`、作用域熔断、高风险审批裸奔、`-0` 切片、配对幂等、并发批早退与子代理漏账 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M31](docs/milestones/M31-runtime-webcore-resilience.md) | 运行时两层收口/防泄漏/真 PG 安全与无头前端 DX 闭环 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-runtime`（3 包）<br>`agent-web-core`（2 包） | `M31a`←`M29`,`M30`<br>`M31b`←`M29` | **1.1 · Wave 2B/2C** | 砍除 `AgentSessionService` 与 4 垫片、修 SSE `aclosing`/双删/`xread` 空转/跨 Worker 取消/PG SAVEPOINT/FastAPI 权限；修 `streamRun` 无限重连/子代理碰撞/幽灵轮询/`maxRevisions=0` 并实现 Session 自动联动与通用鉴权请求 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M32](docs/milestones/M32-plugins-layering-and-demo.md) | 插件分层去抽屉化、安全/Excel 根治与 Demo 标杆化 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-plugins`（2 包）<br>`agent-web-demo` | `M29`–`M31` | **1.1 · Wave 3** | 插件分层+`entry_points`+Config 对象消 34/29 参+`SqlDialectAdapter`；根治 Safety/Gateway 策略反转、Excel `ORDER BY`/全表扫/公式注入、HITL 脱敏与 `max_revisions`、Report 单趟管线与 `agent-eval` P95；Demo 真 Blob PDF/安全净化/多轮历史闭环 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M33](docs/milestones/M33-real-infra-r02-and-rc1.md) | 真实基础设施测试革命、`R02` 复审对照与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | 全 8 仓 + `agent-kit` | `M29`–`M32` | **1.1 · Wave 4** | 落地 `check:infra`（真 Redis/Lua + 真 PostgreSQL + 真 SQL 引擎）、4 协议 VCR 录播、`hypothesis`/`fast-check` 对抗属性测试与巨无霸测试拆解；产出 `docs/reviews/R02`（**88/100**）对照 `R01`（73/100）并完成全 8 仓锁步 `v1.1.0-rc.1` 本地就绪 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M34](docs/milestones/M34-l0-contracts-and-god-file-split.md) | L0 协议判别联合、LLM/SQL 上帝文件拆分与词法下沉 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-protocol`<br>`agent-llm`<br>`safe-sql` | `M33`, `R03` | **方案 B · Wave 1** | 判别联合与 `readonly`、`metadata`/`reasoningTokens`/`circuit_breaker` 统一、拆 `router.py`/`assembly.py`/`ast_guard.py`、下沉 `safe-sql/lexer.py` | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M35](docs/milestones/M35-l1-core-webcore-slimming-and-defense.md) | L1 核心防劫持/Thinking 签名/不可变容器与 WebCore 瘦身 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-core`<br>`agent-web-core` | `M34` | **方案 B · Wave 2** | 闭合 L1 层 `P0-A~E`、`PromptCatalog` 去镜像化、Spec 不可变、`seq-store.ts` 瘦身、拆分 `client.ts`/`turn-reducer.ts` 与控制器韧性修复 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M36](docs/milestones/M36-runtime-plugins-demo-hardening.md) | Runtime/Plugins/Demo 全链路修复、高并发红线与 `markdown-kit` 对齐 | `1.1.0rc1`<br>`1.1.0-rc.1` | `agent-runtime`<br>`agent-plugins`<br>`agent-web-demo` | `M34`, `M35` | **方案 B · Wave 3** | 闭合全部 7 项跨仓 P0、`htmlSanitizer.ts` 854→110 LOC、复用 `lexer.py`、对齐 `markdown-kit` 3 处接缝与修复多 Pod 生产红线 | ✅ 已随 `v1.1.0-rc.1` 发布 |
| [M37](docs/milestones/M37-cross-repo-e2e-and-r04-reaudit.md) | 真跨仓 E2E 门禁、`R04` 四路红队复审与 `v1.1.0-rc.1` 收口 | `v1.1.0-rc.1` | 全 8 仓 + `agent-kit` | `M34`–`M36` | **方案 B · Wave 4** | 落地 `pnpm run test:e2e`（**12/12**）与 `test:e2e:infra`（**14/14**）+ 全新 4 路红队复审 `R04`（**0 P0**）+ 方案 1 清债并拓扑发布 `v1.1.0-rc.1` | ✅ 已随 `v1.1.0-rc.1` 发布 |

---

## 四、跨仓拓扑与可并行批次（`v1.1.0-rc.1`：`M29`–`M33`）

```mermaid
flowchart LR
    subgraph W1["Wave 1 · M29 (L0 三仓并行纯化)"]
        M29P["M29a: agent-protocol<br/>单一 Schema 源 + 5 漂移清零"]
        M29L["M29b: agent-llm<br/>外置目录 + SystemOne 插件化 + P0 清零"]
        M29S["M29c: safe-sql<br/>3 绕过封堵 + 去 BI 化"]
    end

    subgraph W2["Wave 2 · M30 & M31 (L1 核心与前端并行)"]
        M30["M30: agent-core<br/>正交子状态 + ExecutionProfile + PromptCatalog"]
        M31W["M31b: agent-web-core<br/>streamRun 容错 + 控制器联动 (与 M30 并行)"]
        M31R["M31a: agent-runtime<br/>两层收口 + 清泄漏/双删/PG SAVEPOINT (依赖 M30)"]
    end

    subgraph W3["Wave 3 · M32 (L2 插件分层与 Demo 标杆)"]
        M32P["M32a: agent-plugins + agent-eval<br/>分层去抽屉 + Config 对象 + 策略对齐"]
        M32D["M32b: agent-web-demo<br/>真 Blob PDF + 多轮渲染 + 删 40% 胶水"]
    end

    subgraph W4["Wave 4 · M33 (真基础设施淬火与 R02 验收)"]
        M33["M33: Redis/PG/SQL 容器 + VCR + 属性测试<br/>R02 对照 R01 打分 -> v1.1.0-rc.1"]
    end

    M29P & M29L --> M30
    M29P --> M31W
    M29P & M30 --> M31R
    M29S & M30 & M31R --> M32P
    M31W --> M32D
    M32P & M32D --> M33
```

> 发版操作顺序与 PyPI/npm OIDC 校验细则严格遵循 [协同发版手册](docs/RELEASING.md)。

---

## 五、`v1.2+` 待办观察池（`v1.1.0-rc.1` 真实消费后决策）

> 以下条目属于**非阻断架构演进 / 工程增强债务**，在 `v1.1.0-rc.1` 方案 1 清债中**有意暂缓**。待 `v1.1.0-rc.1` 发布并经三方宿主真实消费观察后，按表中触发条件决定是否在 `v1.2.0` 推进（避免无实证痛点的过早抽象或无意义的 Breaking Change）。

| 编号 | 观察项 | 当前状态与保留原因 | 真实消费观察指标 | 推进触发条件 |
| --- | --- | --- | --- | --- |
| **O1** | ~~重量级服务构造器 `*Config` 收敛~~ | ✅ **已于 `v1.1.0-rc.2` 全量闭合**（零旧扁平参数兼容包袱，全 8 仓 24 个 `>= 10` 参公开类构造器 AST 扫描 `24 → 0`） | 已迁移为 `Ports × Config` / `Spec` 新基线 | 已闭合 |
| **O2** | 4 个略超 `650 LOC` 单职责文件 | `artifacts.py`（675）、`HitlPromptCard.vue`（672）、`conversation-session.ts`（668）、`scheduler.py`（659）均仅超 9–25 行，职责内聚且易读，硬拆收益为负 | 后续迭代中是否出现单文件持续膨胀、合并冲突频发或局部修改回归风险升高 | 任一文件增长超过 `750 LOC` 或出现明显职责分裂时自然拆分 |
| **O3** | Playwright 浏览器级 Demo UI E2E | 当前已落地无头跨仓 E2E（内存 `12/12` + 真 Redis/PG `14/14`），覆盖完整 HTTP/SSE/HITL/持久化契约；引入真实浏览器会拉长本地门禁耗时 | 真实消费中是否出现纯协议/状态层 E2E 无法拦截的 Vue 组件渲染、流式滚动或下载交互回归 | 拟在独立夜间/发版前 CI 流水线接入，不拖慢本地秒级门禁 |
| **O4** | 其余子仓属性模糊测试扩面 | 已覆盖 4/8 仓（`safe-sql`、`agent-plugins`、`agent-web-core`、`agent-web-demo`），本轮已实测挖出 4 处真实安全/原型链边界 Bug | `agent-core` 状态机跃迁图、`agent-llm` 四协议转换器与 `agent-protocol` 往返编解码是否出现边界异常 | 在 `v1.2` 按故障分布优先为 `agent-core` 状态跃迁与 `agent-llm` converter 补充 `hypothesis` 属性测试 |
| **O5** | ~~`agent-web-demo` `dangerousUrlArb` 断言微收紧~~ | ✅ **已于 `v1.1.0-rc.2` 顺手闭合**（`tests/sanitizer.property.test.ts` 已收紧为 `expect(sanitized).toBe("")`） | 已验证通过 | 已闭合 |
| **O6** | 存量适配器兼容开关与契约测试成对约束 | 内部工程规范 PR Checklist（采纳 `big-data-project` 审查建议） | 凡是在 `agent-runtime-sqlalchemy` 新增存量表兼容开关（如 `allow_legacy_*`），必须同步在 `agent-runtime.testing` 对应 `verify_*_contract` 中配对提供兼容选项并加集成单测 | 长期生效（防止兼容模式跑不过官方契约套件） |
