---
title: 01 · 多模型/多协议适配、组装与跨模型切换架构外部调研
type: research-report
status: completed
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A03-llm-model-adaptation-and-assembly]]"
  - "[[M10-llm-model-adaptation-and-assembly]]"
---

# 01 · 多模型/多协议适配、组装与跨模型切换架构外部调研

> 方法：通过 GitHub API 直读四个核心参考仓库（`zai-org/zcode`、`deepseek-ai/deepseek-harness`、`badlogic/pi-mono`、`BerriAI/litellm`）源码与内置配置规则；数据快照日期 `2026-12-14`。

---

## 零、结论（先给答案）

1. **最优整合架构不是四方重型子类拼接，而是「双正交注册表 + 4 层确定性叠加 + 统一五步装配管线 + 四大主流协议双向标准化 + 协议原生兜底」**（对应架构决策 `D07`、`D08`、`D09`）：
   - **以 `pi-ai` 原子声明式 `Compat` 画像为数据主干**：用正交字段覆盖 95% 的模型/网关差异，避免维护上百个继承子类；
   - **以 `zcode` 多层规则叠加思想做解析模型**：引入仅 2 套正交表（`ProviderPresetRegistry` × `ModelCapabilityRegistry`）实现 `协议默认 -> 通用模型 -> 网关×模型特化 -> ModelSpec 显式覆写` 四层透明叠加；
   - **以 `LiteLLM` 白名单裁剪/改写管线与实战胶水处理特例**：采用分级参数策略（默认 `"warn"` 告警裁剪兼容参数、绝不静默吞没强契约参数 `tools`/`response_format`/`tool_choice`），并用轻量纯函数 `RequestTransform` 微钩子消化剩余 5% 结构性改写（如 Kimi named `tool_choice` 改写、GLM 禁关思考回退 `low`、Azure Deployment URL）；
   - **以 `DSH` 重放校验与冻结配置心智守护跨模型切换与 KV 缓存**：在统一装配入口内建同模型无损签名回放（Anthropic `signature`、Gemini `thoughtSignature`、DeepSeek/Kimi/GLM 同轮 `reasoning_content`）与跨模型自动安全剥离防 400。
2. **协议兜底红线**：当任意未知新模型或私有微调模型未命中任何特化规则时，自动沿用对应 Wire API（`openai-completions` / `openai-responses` / `anthropic-messages` / `google-genai`）的纯标准协议组装，不猜不塞任何厂商私有参数。
3. **不照搬的反模式**：不引入 `zcode` 的受限 CEL 表达式编译引擎与“同时注入三套思考字段”的通用规则；不耦合 `DSH` 的 Cordis 运行时与私有 Files API；不复制 `LiteLLM` 的 170 供应商重继承树与默认静默 `drop_params=True`；不复制 `pi-ai` 数百份静态生成文件。

---

## 一、四仓一手源码对比取证

### 1.1 `zai-org/zcode`（编码智能体网关与 GLM 模型适配）

- **5 层配置叠加与 `providerSiteRules`**：
  - `[官方]` `config/provider/zcode-builtin.json` 在 `modelConfigRules` 下明确定义 5 层规则：`modelRules`（88 条，跨网关通用模型特征）→ `modelApiRules`（78 条，按 API 类型绑定参数映射）→ `providerSiteRules`（59 条，按 `modelMatch × apiTypeMatch × baseUrlMatch` 精确区隔同模型在不同站点的窗口与参数）→ `templateModelRules` → `builtinProviderModelRules`（见 [zcode-builtin.json](https://github.com/zai-org/zcode/blob/main/config/provider/zcode-builtin.json)）。
  - `[官方]` `templateRules` 内置 37 条国内外网关预设，包含 `zai-api`（`https://api.z.ai/api/anthropic`）、`zai-standard-api`（`https://api.z.ai/api/paas/v4`）、`bigmodel-api`、`bigmodel-standard-api`（`https://open.bigmodel.cn/api/paas/v4`）、`moonshot-kimi`、`kimi-code-cn`、`minimax`、`deepseek`、`qwen-alibaba-model-studio-cn/intl`、`qwen-coding-plan-cn`、`volcengine-ark`、`siliconflow-cn` 等。
- **参数表达式映射（`packages/model-option-map`）与潜在风险**：
  - `[官方]` `packages/model-option-map/src/option-maps.ts` 与 `types.ts` 通过受限 CEL 编译 `reasoningLevel` 与 `maxOutputTokens` 生成 JSON Merge Patch 写入请求体；但在 `modelApiRules` 的 `openai-chat-completions` 全局 `.*` 规则中同时写入 `thinking`、`enable_thinking`、`reasoning_effort` 三个字段（见 `zcode-builtin.json` `modelApiRules`）。
  - `[推断]` 在自控网关上多字段并存有效，但作为通用底座直接向严格校验参数名的端点（如官方 OpenAI / Azure / 严格 OpenAI 代理）一次发送 3 个思考字段极易引发 `HTTP 400 Unknown parameter`；因此 `agent-llm` 必须采用精准字段选择与兜底隔离，不能照搬全量并写。

### 1.2 `deepseek-ai/deepseek-harness`（DSH：一等适配器 + 兜底双轨与签名重放）

- **一等特化与通用兜底双轨架构**：
  - `[官方]` `packages/llm/` 将 `llm`（抽象 `LlmAdapter` 接口与统一 `StreamChunk`）与 `llm-deepseek`（针对 DeepSeek 原生端点与 Messages API 的特化适配器）及 `llm-pi-ai`（包装 `pi-ai` 覆盖广谱第三方供应商）正交隔离（见 [packages/llm](https://github.com/deepseek-ai/deepseek-harness/tree/main/packages/llm)）。
- **请求配置冻结与 KV 缓存意识（`llm/src/call-config.ts`）**：
  - `[官方]` `call-config.ts` L1-7 注释明确指出：`Provider routing, model, reasoning effort, and sampling values are request-header state that can affect cache reuse`；通过冻结轮次级配置避免每步静默漂移破坏前缀缓存。
- **签名重放安全契约（`llm-deepseek/src/replay.ts`）**：
  - `[官方]` `replay.ts` L48-64 `validateReplay()` 严格核验 `response.model === target_model`、`response.kind`、`blocks` 索引与类型对齐；跨模型或校验失败时安全丢弃原生 `replayState` 并触发 `onDegrade` 诊断回调，从根源避免切换模型后因透传异构签名而报错。

### 1.3 `badlogic/pi-mono`（`pi-ai`：声明式正交 Compat 画像）

- **声明式正交开关矩阵（`packages/ai/src/providers/compat-schema.ts`）**：
  - `[官方]` `OpenAICompletionsCompatSchema`（L202-374）用 20+ 个布尔/枚举字段把兼容网关的细微协议差异全部数据化：`supportsDeveloperRole`、`supportsReasoningEffort`、`supportsUsageInStreaming`、`supportsFinishReason`、`maxTokensField`（`max_tokens`/`max_completion_tokens`）、`requiresToolResultName`、`requiresAssistantAfterToolResult`、`requiresNonNullAssistantContent`、`requiresThinkingAsText`、`requiresReasoningContentOnAssistantMessages`、`thinkingFormat`（11 种枚举含 `openai`/`openrouter`/`deepseek`/`zai`/`qwen`/`qwen-chat-template` 等）、`thinkingTokenBudgetField`（`thinking_token_budget` for vLLM / `thinking_budget` for Qwen/DashScope/SGLang / `thinking_budget_tokens` for llama.cpp）、`zaiToolStream`、`cacheControlFormat` 等。
  - `[推断]` `pi-ai` 之所以能在消费端保持极简统一输入/输出，正是因为把厂商兼容复杂度全部吸收进了标准化请求构造器与声明式 `compat` 画像；将其吸收到 Python 强类型 dataclass 后，与 `agent-llm` 现有的 `ModelCapabilityRegistry` 天然同构。

### 1.4 `BerriAI/litellm`（参数白名单裁剪与真实生产胶水）

- **核心转换生命周期（`litellm/llms/base_llm/chat/transformation.py`）**：
  - `[官方]` `BaseConfig` 通过 `get_supported_openai_params(model)` + `map_openai_params(..., drop_params)` + `_transform_messages()` + `transform_request()` + `transform_response()` 构建完整双向标准化管道。
  - `[推断]` LiteLLM 默认需要用户显式开启 `drop_params=True`，否则报错；开启后则对所有不支持字段静默丢弃。对于底层 Agent 引擎而言，兼容参数（如 `top_k`、`presence_penalty`）静默裁剪可接受但应留下日志诊断，而强契约参数（`tools`、`response_format`、`tool_choice`）若被静默丢弃会造成结构化输出静默失效，因此必须改为**分级处理**。
- **各国产/国际厂商实战踩坑证据**：
  - `[官方]` **OpenAI 推理系**（`openai/chat/o_series_transformation.py` & `gpt_reasoning_transformation.py`）：强制 `max_tokens -> max_completion_tokens`，`system -> developer`（部分旧 o1-preview/mini 除外），激活推理时需裁剪 `temperature` / `top_p` / `presence_penalty`；
  - `[官方]` **DeepSeek**（`deepseek/chat/transformation.py`）：`_flattens_content_lists() -> True`，支持 `thinking` (`enabled`/`disabled`，无 budget)；
  - `[官方]` **DashScope / Qwen**（`dashscope/chat/transformation.py`）：保留消息与工具 `cache_control` 断点，OpenAI 兼容接口使用顶层 `enable_thinking` 与 `thinking_budget`（与 `pi-ai` `compat-schema.ts` L74 交叉印证）；
  - `[官方]` **Z.ai / BigModel GLM**（`zai/chat/transformation.py` & `bigmodel/chat/transformation.py`）：`max_completion_tokens -> max_tokens`，若型号禁止关闭思考（`is_unsupported_disabled_thinking`），自动改写为 `reasoning_effort="low"` + `thinking={"type":"enabled"}`；
  - `[官方]` **Moonshot Kimi**（`moonshot/chat/transformation.py` L23-68）：文本模型需扁平化内容列表（多模态如 `kimi-k2.5` 除外）；思考开启时 named `tool_choice` 会触发 HTTP 400 `"tool_choice 'specified' is incompatible with thinking enabled"`，必须筛选目标工具并改写为 `tool_choice="required"`；
  - `[官方]` **MiniMax**（`minimax/chat/transformation.py` L76-95）：支持 `reasoning_split`、`thinking`、`reasoning_effort`，保留消息与工具上的 `cache_control` 标记；
  - `[官方]` **Volcengine Ark Doubao**（`volcengine/chat/transformation.py` L47-95）：支持顶层 `thinking` 参数（`enabled`/`disabled`/`auto`）。

---

## 二、收敛设计方案（为什么这样整合最适合 `agent-llm`）

| 评估维度 | 原「四方直拼」思路 | 收敛方案（「双表 + 声明式画像 + 微钩子 + 原生兜底」） | 决策依据 |
|---|---|---|---|
| **维护复杂度** | 3 套注册表 + 12+ 重子类 | **2 套正交表**（`ProviderPresetRegistry` + `ModelCapabilityRegistry`）+ 纯函数 `RequestTransform` 微钩子 | `D07`，零子类膨胀，95% 差异全靠数据行扩展 |
| **参数安全** | `drop_params=True` 一刀切静默丢 | 分级策略（默认 `"warn"`，强契约参数禁止静默吞没） | `D08`，消除静默失效暗坑 |
| **协议抽象与切换** | 各自维护解析/容错 | 四大 Wire API（`openai-completions`/`openai-responses`/`anthropic-messages`/`google-genai`）全部接入统一五步装配与标准化输出 | `D09`，消费方零感知切模、零 400 撞墙 |
| **对既有红线兼容** | 需小心避免覆盖 `C21` | 完全沿用 `ModelCapabilityRegistry`，严守 `qwen -> reasoning_content` + `reasoning_extract="auto"` 与未知模型 32K 保守窗口 | `C06`, `C07`, `C21` |

---

## 三、对前序的修订

- 本报告为 `docs/research/` 首份独立调研文档（编号 `01`），未推翻 `A01`/`A02` 任何既有结论；对 `agent-llm` 原规划的“四方直拼多适配器层”在正式立项前主动收敛为**双正交表 + 声明式画像 + 纯函数微钩子**架构。

---

## 四、待确认

- `[待确认]` 部分厂商最新预览版模型（如 GLM-5.4 / Kimi-K3 / Gemini 3）的精确 `max_output_tokens` 上限与思考枚举，在实际宿主接入联调（真机 API 调用）时需结合 `probe_context_window()` 与真实响应头复核；当前代码与单测阶段通过四协议严格契约夹具与 Mock 覆盖验证，后续实测结果将按实回写精确能力行。
