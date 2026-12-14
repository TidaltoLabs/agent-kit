---
title: TidaltoLabs Agent Kit 演进路线图
type: roadmap
status: active
updated: 2026-12-14
---

# TidaltoLabs Agent Kit 演进路线图

本文档定义 `TidaltoLabs/agent-kit` 总仓从 `v1.0.0-beta.1` 到全仓统一 `v1.0.0-beta.2`，并最终切正至 `v1.0.0` GA 的演进节奏、已落定架构决策、里程碑总表及跨仓并行拓扑波次。

---

## 一、版本线与发版节奏

| 版本基线 | 定位与核心目标 | PyPI / npm 分布状态 | 当前状态 |
| --- | --- | --- | --- |
| **`v1.0.0-beta.1`** | 水平触发同构重构首版上线：引入 `ReconcileLoopKernel`、5 大步前协调器、`JudgmentSpec`/`RetryPolicy`、11 态 `TurnPhase`、8 大官方插件 extras | PyPI `1.0.0b1`（6 个 `agent-*` 核心仓）<br>npm `beta` tag `1.0.0-beta.1`（`latest` 保留 `0.5.x`）<br>`safe-sql` 维持 `v0.1.0` | ✅ 已发布基线 |
| **`v1.0.0-beta.2`** | **真 LT 状态机闭环与全生态版本统一加固**：重构内核为表驱动 `PhaseHandler` + `ALLOWED_TRANSITIONS`、打通 `phase_changed` 实时流式观测、完成 LT/接缝终局收口与 `safe-sql` 全仓统一版本至 `1.0.0b2`、对齐 `agent-web-demo` | PyPI `1.0.0b2`（全 6 包含 `safe-sql`）<br>npm `beta` tag `1.0.0-beta.2`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 升级对齐参考基线 | ✅ 已发布基线 |
| **`v1.0.0-beta.3`** | **PyPI Provenance 全量修复与 CI 烟雾防缓存加固**：全 6 Python 仓显式启用 `attestations: true`（消除 PyPI `Loss of provenance`），`Smoke test wheel` 增加 `--refresh`，全生态同步发布并完成 6 包 PEP 420 共存核验 | PyPI `1.0.0b3`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.3`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.3` | ✅ 已发布基线 |
| **`v1.0.0-beta.4`** | **全生态生产实证加固（12 P0 + 7 P1）、安全阀适配与可自定义输入多轮 HITL 确认底座**：反哺修补全 7 发包仓实证缺陷，新增通用 `hitl_confirm` 与 Excel/Report 多轮确认积木（强制自定义输入防卡死），补齐企业宿主扩展钩子并完成全仓终局交叉复审 | PyPI `1.0.0b4`（全 6 包 Provenance OK / HTTP 200）<br>npm `beta` tag `1.0.0-beta.4`（不覆写 `0.5.x` `latest`）<br>`agent-web-demo` 对齐 `1.0.0-beta.4` | ✅ 已发布基线（`M06`–`M09`） |
| **`v1.0.0-beta.5`** | **`agent-llm` 多模型适配组装（`M10`）+ `agent-core`/`agent-plugins` Subagent 前缀缓存复用与 Excel/HITL 扩展点（`M11`）**：建立 `ProviderPresetRegistry` × `ModelCapabilityRegistry` 双表四层叠加与四大协议双向标准化，并补齐子代理静态前缀复用/产物收集器及 Excel ET 捕获与 HITL LT 自纠偏扩展点 | PyPI `1.0.0b5`（`agent-llm` / `agent-core` / `agent-plugins`，Provenance HTTP 200；其余 3 包稳妥保持 `1.0.0b4`） | ✅ 已发布基线（`M10` / `M11`） |
| **`v1.0.0` GA** | 下游宿主（如 `big-data-project` `M14`、`huanxi-menagement`）完成 `beta.4` / `beta.5` 联合联调并移除兼容垫片后，全生态切正 | PyPI 正式版 `1.0.0`<br>npm `latest` tag 切正至 `1.0.0` | ⏳ 规划中（依赖 `M09` / `M10` 与下游验收） |

> 覆盖率门禁与代码规范以总仓及各子仓 [AGENTS.md](AGENTS.md) 为唯一权威标准，本路线图不重复定义数字阈值。

---

## 二、已落定核心架构决策（`D01`–`D09`）

以下决策由架构评审拍板固化，作为 [A01 真 LT 状态机架构规格](docs/architecture/A01-true-lt-state-machine.md)（`M01`–`M05`）、[A02 `v1.0.0-beta.4` 生产加固与多轮 HITL 规格](docs/architecture/A02-beta4-hardening-and-multi-round-hitl.md)（`M06`–`M09`）与 [A03 `agent-llm` 多模型/多协议适配组装规格](docs/architecture/A03-llm-model-adaptation-and-assembly.md)（`M10`）的上游强制输入：

| 编号 | 决策事项 | 拍板决定 | 放弃的备选方案 | 承担的代价与约束 |
| --- | --- | --- | --- | --- |
| **D01** | SSE 流式实时状态机可观测性 | **新增第 19 类 SSE 事件 `phase_changed`**（含 `seq`/`fromPhase`/`toPhase`/`step`/`reason?`/`isSubagent?`/`subagentId?`/`timestampMs?`），同时保留 `done.telemetry` 兼容读取 | 保持 18 类事件不变，仅在 `done`/`error` 终态输出 `phase`/`transitions` | 每次合法阶段跃迁增加 1 帧轻量 SSE 推送，需同步升级黄金夹具与双端解析器 |
| **D02** | `TurnPhase` 状态集合扩展 | **增补 `synthesis` 为第 12 态**（完整 12 态：`ingress`/`route`/`reconcile`/`call_llm`/`act_tools`/`exit_gate`/`synthesis`/`parked_hitl`/`finalize`/`done`/`failed`/`cancelled`） | 维持 11 态不变，无工具收口复用 `call_llm` + `reason="synthesis"` | 需同步升级 `agent-protocol` 双端类型、状态跃迁白名单、前端归约与 SQL 表字段长度校验 |
| **D03** | `safe-sql` 安全修复与全仓版本策略 | **纳入 `M01` 修复 4 处实证 AST/方言绕过，并自 `v1.0.0-beta.2` 起并入全仓统一版本号 `1.0.0b2` / `v1.0.0-beta.2`** | 原曾规划维持 `0.1.x` 独立稳定线（已由 `beta.2` 统一版本决议取代） | 同步升级 `safe-sql` 发版流水线支持 `vX.Y.Z-beta.N` 预发布映射，保持 `0.1.0` 既有稳定用户不受预发布干扰 |
| **D04** | HITL 反馈防卡死自定义输入契约 | **所有需要反馈的 HITL 统一标配自定义输入出口**（`HitlRequestPayload.allow_custom_input=True` + `HitlFormField.allow_custom` + `HitlResolution.action/custom_input`） | 仅提供封闭预设选项，无匹配项时用户只能重新发问或被卡死 | 协议与双端夹具同步扩展，所有前端卡片需同时渲染预设项与自定义输入出口 |
| **D05** | Excel / Report 多轮 HITL 确认双层解耦 | **在 `agent-plugins` 抽象 `HitlDraftStore` + `MultiRoundHitlConfirmHook` + Excel/Report 专用确认 Spec，经 `BeforeToolHook`/`TurnRouterHook` 实现零新静态工具与签批直通 0 LLM 推理** | 新增独立规划工具导致主循环 `tools` Schema 膨胀或破坏宿主 KV 前缀缓存 | 宿主按需实现持久化草案 Store（如 Redis TTL）并严格隔离敏感 SQL/票据于服务端 |
| **D06** | 深度报告阶段容错解耦与签批大纲直通 | **`DeepReportExecutor` 拆分 `plan_fallback_on_error=True` 与 `draft_fallback_on_error=False`，支持 `locked_outline` 跳过 Stage A 与 `post_process_markdown`** | 单一 `allow_fallback_on_error` 绑死全流程，造成 Stage A 超时炸单或 Stage D 静默假报告 | 保留旧参数向后兼容，新增阶段级容错与后处理扩展点 |
| **D07** | `agent-llm` 多模型适配与网关差异收敛架构 | **采用「双正交注册表（`ProviderPresetRegistry` × `ModelCapabilityRegistry`）+ 四层确定性叠加 + 声明式 `Compat` 主干 + 纯函数 `RequestTransform` 微钩子」**，未命中特化自动走对应 Wire 协议原生兜底 | 照搬 LiteLLM 170 子类重继承树、新建第三套平行模型表，或引入 `zcode` CEL 表达式引擎 | 需将 `ModelCapabilityRegistry` 扩展支持 `provider_preset` 与 `compat`/`transform_names` 字段并保持旧 API 全兼容 |
| **D08** | 跨模型不兼容请求参数治理策略 | **分级处理 + 默认 `"warn"` 裁剪并记录 `diagnostics`**：传输/采样兼容参数可按 `warn`/`drop`/`raise` 裁剪或改写；强契约参数（`tools`/`response_format`/`tool_choice`）优先等价翻译，严禁静默丢弃 | 类似 LiteLLM 默认 `drop_params=True` 对所有字段静默吞没，或一律直接报 400 阻断切换 | 兼容所有消费方调用方式，日志与响应 `diagnostics` 明确记录每一次改写与裁剪 |
| **D09** | 主流协议双向标准化与切换心智 | **统一 `openai-completions`/`openai-responses`/`anthropic-messages`/`google-genai` 接入五步装配管线**，内建同模型签名/同轮 `reasoning_content` 重放与异构切换安全剥离，暴露 `normalized_finish_reason` 与 `to_assistant_message()` | 仅改造 `openai-completions` 而放任其余三协议各自为政，或把签名清洗完全推给消费方手工调用 | 保留旧 `finish_reason` 原值兼容现有测试，通过新增属性与便携方法渐进提供标准化语义 |

---

## 三、里程碑总表（`v1.0.0-beta.2`、`v1.0.0-beta.4` & `v1.0.0-beta.5`）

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

---

## 四、跨仓拓扑与可并行批次

```mermaid
flowchart LR
    subgraph W1["Wave 1 · L0 基座（可并行推进）"]
        M01P["M01a: agent-protocol"]
        M01L["M01b: agent-llm"]
        M01S["M01c: safe-sql (1.0.0b2)"]
    end

    subgraph W2["Wave 2 · L1 核心与无头前端"]
        M02["M02: agent-core (真 LT 内核)"]
        M04W["M04a: agent-web-core (可与 M02 并行)"]
        M03["M03: agent-runtime (依赖 M02)"]
    end

    subgraph W3["Wave 3 · L2 官方插件生态"]
        M04P["M04b: agent-plugins"]
    end

    subgraph W4["Wave 4 · 样板与总仓发版收口"]
        M05["M05: agent-web-demo & agent-kit beta.2"]
    end

    M01P --> M02
    M01L --> M02
    M01P --> M04W
    M01P --> M03
    M02 --> M03
    M01S --> M04P
    M01L --> M04P
    M02 --> M04P
    M03 --> M04P
    M03 --> M05
    M04W --> M05
    M04P --> M05
```

> 发版操作顺序与 PyPI/npm OIDC 校验细则严格遵循 [协同发版手册](docs/RELEASING.md)。
