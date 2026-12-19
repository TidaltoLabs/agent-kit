---
title: A03 · agent-llm 多模型/多协议适配组装与无损切换架构规格
type: design-spec
status: active
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[01-llm-provider-model-adaptation]]"
  - "[[M10-llm-model-adaptation-and-assembly]]"
---

# A03 · `agent-llm` 多模型/多协议适配组装与无损切换架构规格

> 本文回答：**作为 `TidaltoLabs/agent-kit` 的零上游协议依赖底层，如何以极简正交架构吸收 `pi-ai`/`zcode`/`DSH`/`LiteLLM` 的多模型适配经验，让消费方仅面对统一输入与标准化输出，并在「命中特化走特化组装，未命中走协议原生兜底」的前提下安全完成跨模型与跨协议切换。**
> 决策依据见 [演进路线图](../../ROADMAP.md)（`D07`–`D09`）与 [01 调研报告](../research/01-llm-provider-model-adaptation.md)；本规格延续 `C01`–`C26` 约束并顺延定义 `C27`–`C33`。

---

## 一、设计约束（`C27`–`C33`）

| # | 约束 | 类型 | 来源 | 对架构的强制影响 |
| --- | --- | --- | --- | --- |
| **C27** | **双正交注册表与四层确定性叠加**：仅保留 `ProviderPresetRegistry`（网关接入）与演进后的 `ModelCapabilityRegistry`（唯一模型画像真相源），按 `① Wire 协议基线 → ② 通用模型规则 (exact > prefix) → ③ 网关×模型特化规则 (exact > prefix > wildcard) → ④ ModelSpec 显式覆写` 叠加，`resolved.matched` 记录完整命中链。 | 工程 | `D07` + `01-research` | 严禁新增第三套平行模型配置表；避免能力表与请求发送逻辑双轨漂移。 |
| **C28** | **声明式 Compat 主干与纯协议兜底边界**：95% 协议/参数差异由强类型声明式 `compat` 画像驱动，剩余 5% 结构性特例通过可插拔纯函数 `RequestTransform` 微钩子实现；未命中任何特化的未知/私有微调模型自动落入对应 `model.api` 的纯标准协议组装，严禁注入任何厂商私有字段。 | 工程 | `D07` + `01-research` | 禁止写十几个重型适配器子类；保证任意自定义模型零报错调用，不发猜错的私有体导致 HTTP 400。 |
| **C29** | **分级参数治理与禁止静默吞没**：统一支持 `unsupported_param_policy: Literal["warn", "drop", "raise"] = "warn"`；兼容/采样参数（如 `max_tokens -> max_completion_tokens`、官方 OpenAI `top_k`、Claude 互斥 `top_p`、GLM/MiniMax `min_temperature`）按策略改写或裁剪并写入 `diagnostics`；强业务契约参数（`tools`、`response_format`、`tool_choice`）优先等价翻译，严禁静默丢弃。 | 客观 / 工程 | `D08` + `01-research` | 彻底消灭参数被暗中吞没导致结构化输出或工具约束失效的线上暗坑。 |
| **C30** | **主流协议双向标准化与健康容错拉齐**：四大主流 Wire API（`openai-completions`、`openai-responses`、`anthropic-messages`、`google-genai`）全部接入统一五步装配管线，双向归一化输入（`ChatOptions`/`response_format`/`tool_choice`/`thinking`/`stop`）与输出（`ChatResponse` / `ChatStreamChunk` 的 `normalized_finish_reason`、`thinking_signature`、`thought_signatures`、`TokenUsage.reasoning_tokens`、`api`、`diagnostics`），并统一 `httpx.StreamError` / `JSONDecodeError` 转换。 | 客观 / 工程 | `D09` | 消费方仅消费统一 `LlmMessage` / `ChatOptions` / `ChatResponse` / `ChatStreamChunk`，不感知底层协议与网关差异。 |
| **C31** | **内建跨模型切换心智与签名重放保护**：装配管线自动对比历史消息 `metadata["source_model"]`/`metadata["source_api"]` 与目标模型：同模型+同协议无损回放 `thinking.signature`（Anthropic）、`thoughtSignature`（Gemini）与当前 tool-calling 回合内 `reasoning_content`（DeepSeek/Kimi/GLM）；跨最新 `user` 回合或跨异构模型切换时自动安全剥离过期签名与思考正文、归一化 `call_id` 并按目标模态降级附件。 | 客观 / 工程 | `D09` + DSH `replay.ts` | 修复 `LlmRouter` 降级切换或跨模型多轮对话因透传异构签名导致的 400 崩溃；保留 `ChatResponse.to_assistant_message()` 一等便捷构造。 |
| **C32** | **国内外主流模型与网关内置矩阵（严守 `C21`）**：内置覆盖国际（OpenAI GPT-4o/4.1/5 & o1/o3/o4、Anthropic Claude 3.7–4.6、Google Gemini 2.5/3、OpenRouter、Azure OpenAI、Ollama）与国内（DeepSeek V3/R1、Qwen[区分自托管 vLLM/SGLang 与阿里云百炼 DashScope]、智谱 GLM 4.5–5、Moonshot Kimi K2/K2.5/K3、MiniMax M1/M2、火山 Doubao Ark、硅基流动），且 **通用 `qwen` 必须坚守 `qwen_chat_template` + `reasoning_content` 与未知模型保守 32K 窗口（`C21`）**。 | 客观 / 工程 | `C21` + `01-research` | 同一个 `qwen3` 模型在自托管 vLLM 与 DashScope 百炼上自动切换精确参数，而既有 `C21` 行为零破坏。 |
| **C33** | **干跑组装与排障自证**：`agent-llm` 暴露纯函数 `assemble_chat_request(...)` 与 `LlmRouter.explain_model(...)` / `LlmRouter.assemble_chat_request(...)`，不触发网络请求即可返回最终 URL、Headers、Query Params、JSON Body、命中规则链与参数改写诊断。 | 工程 | 工程定位 | 下游宿主接入新模型或排查网关 400 时可一键本地自证，彻底告别线上盲调。 |

---

## 二、模块架构与五步装配管线

```mermaid
flowchart LR
    Call["调用方: LlmRouter / ChatClient<br/>(统一 LlmMessage + ChatOptions + Tools)"]
    Call --> Preset["1. ProviderPresetRegistry<br/>(显式 preset / URL 正则识别 / generic 兜底)"]
    Preset --> Cap["2. ModelCapabilityRegistry (四层叠加)<br/>协议基线 -> 通用模型 -> 网关×模型特化 -> ModelSpec覆写<br/>产出 ResolvedCapability (能力 + compat + transforms)"]
    Cap --> Pipe["3. 统一五步装配管线 assembly.py"]

    subgraph PipeBox["统一五步装配管线"]
        direction TB
        S1["① prepare_messages_for_target(): 同模保留签名与同轮 reasoning_content，异模安全剥离与模态降级"]
        S2["② build_protocol_body(): 按 target api 构造四大主流 Wire 协议标准请求骨架"]
        S3["③ apply_thinking_and_params(): 注入 thinking/budget/effort + 分级裁剪与钳制 (warn/drop/raise)"]
        S4["④ run_request_transforms(): 执行声明的纯函数微钩子 (Kimi/GLM/Azure 等 5% 特例)"]
        S5["⑤ 产出不可变 AssembledRequest (url/headers/params/body/matched_rules/diagnostics)"]
        S1 --> S2 --> S3 --> S4 --> S5
    end

    Pipe --> Wire["4. 四大标准 Wire Adapter (天然协议兜底)<br/>openai-completions / openai-responses / anthropic-messages / google-genai"]
    Wire --> Norm["5. 双向归一化输出<br/>ChatStreamChunk / ChatResponse (normalized_finish_reason + signature + reasoning_tokens)"]
```

---

## 三、数据模型与公共契约扩展

本里程碑不涉及数据库表结构，全部变更为 `tidaltolabs.agent_llm` 的向后兼容数据结构与扩展注册表：

| 模块 | 新增 / 扩展符号 | 职责说明 |
| --- | --- | --- |
| `types.py` | `ProviderConfig.preset`、`ProviderConfig.from_preset()` | 支持显式声明或预设构建供应商配置（保留原有直传参数兼容） |
| `types.py` | `ChatCompat`（扩展字段）、`ChatOptions.stop` / `unsupported_param_policy` / `clear_thinking`、`TokenUsage.reasoning_tokens` | 承载声明式跨协议兼容参数与推理 Token 统计 |
| `types.py` | `NormalizedFinishReason`、`normalize_finish_reason()`、`ChatResponse.to_assistant_message()`、`thinking_signature`、`thought_signatures` | 对齐主流协议的统一停顿原因、思考签名保真与多轮切换助手消息构建 |
| `presets.py` | `ProviderPreset`、`ProviderPresetRegistry`、`DEFAULT_PRESET_REGISTRY` | 管理 CN/Intl 主流网关预设与 `base_url` 自动识别 |
| `capabilities.py` | `ModelCapability.provider_preset` / `compat` / `transform_names`、`ResolvedCapability.compat` / `transform_names` / `provider_preset` | 将能力注册表升级为唯一模型画像真相源（4 层确定性叠加） |
| `assembly.py` | `AssembledRequest`、`RequestTransform`、`RequestTransformRegistry`、`assemble_chat_request()`、`prepare_messages_for_target()` | 统一五步装配引擎、分级参数策略、内置微钩子与干跑诊断 |
| `router.py` | `LlmRouter.explain_model()`、`LlmRouter.assemble_chat_request()` | 面向下游宿主的可观测性/排障入口与动态预设透传 |

---

## 四、核心流程图（多轮切换与 Fallback 自愈）

```mermaid
sequenceDiagram
    participant App as "下游宿主 / agent-core"
    participant Router as LlmRouter (primary -> fallbacks)
    participant Asm as assembly.assemble_chat_request
    participant Wire as Anthropic / Responses / Completions / Gemini

    App->>Router: stream(history, options=ChatOptions(...))
    Note over Router: "轮次 1 使用 Claude (anthropic-messages)"
    Router->>Asm: "prepare_messages + 组装 Anthropic 请求"
    Asm-->>Wire: "发射带 cache_control 与 thinking.budget 的请求"
    Wire-->>App: ChatStreamChunk(thinking_signature="sig_c1", normalized_finish_reason="tool_calls")
    App->>App: "resp.to_assistant_message() 记录 source_model/signature"

    Note over Router: "轮次 2 主模型失败或主动切至 DeepSeek / 未知模型"
    Router->>Asm: prepare_messages(source_model="claude-sonnet-4-5", target="deepseek-reasoner")
    Asm->>Asm: "检测到异构模型切换 -> 自动剥离 sig_c1 与 Claude 思考块，归一化 call_id，记录 diagnostics"
    Asm-->>Wire: "发射标准/DeepSeek 请求（零 400 签名冲突）"
    Wire-->>App: ChatResponse(normalized_finish_reason="stop", diagnostics=...)
```

---

## 五、明确不做的（架构边界）

- ❌ 不向 `agent-llm` 引入任何云厂商官方重型 SDK（`openai`、`anthropic`、`google-genai`、`boto3`），继续保持纯 `httpx` + `pyyaml` 零重依赖。
- ❌ 不在 `agent-llm` 内引入 `agent-protocol` 依赖（严守 `C06`）。
- ❌ 不实现类似 `zcode` 的动态 CEL 字符串脚本解析器（全部通过强类型 Python 字段与可静态类型检查的 `RequestTransform` 实现）。
- ❌ 本里程碑（`M10`）期间不切分新包、不修改 `decision`/`embedding`/`rerank` 既有接口契约。
