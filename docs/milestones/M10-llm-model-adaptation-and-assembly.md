---
title: M10 · agent-llm 多模型/多协议适配组装与无损切换升级
type: milestone
status: active
milestone: M10
version_range: 1.0.0-beta.5 / 1.0.0b5（本地开发，暂不发版）
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[01-llm-provider-model-adaptation]]"
  - "[[A03-llm-model-adaptation-and-assembly]]"
---

# M10 · `agent-llm` 多模型/多协议适配组装与无损切换升级

## 一、目标

围绕 [A03](../architecture/A03-llm-model-adaptation-and-assembly.md) 约束 `C27`–`C33`，完成 `agent-llm`（本地升版至 `1.0.0b5`，暂不发版）的模型/协议适配组装重构：消费方只需面向统一的输入/输出契约（`LlmMessage`、`ChatOptions`、`ChatResponse`、`ChatStreamChunk`），由底座通过「网关预设 × 能力画像四层叠加 × 五步统一装配 × 四大主流协议双向标准化」自动完成国内外主流模型的特化适配、未知模型的纯协议兜底，以及跨模型多轮切换/Fallback 时的无损安全迁移。

---

## 二、非目标（明确不做）

- ❌ 不引入第三方大模型厂商重 SDK（`openai`、`anthropic`、`google-genai`、`litellm`、`boto3`），避免依赖树膨胀与代理/连接池失控。
- ❌ 不写 10+ 个重型 `ModelAdapter` 子类或引入 `zcode` 式动态 CEL 表达式引擎，避免规则与代码再次漂移（依据 `D07`）。
- ❌ 不修改 `agent-core` / `agent-runtime` / `agent-plugins` 代码（仅用下游 `agent-core` 单测回归验证 100% 向后兼容）。
- ❌ **本阶段不执行 `git push`、不打 `v1.0.0-beta.5` tag、不向 PyPI/npm 发版**（等待后续 `beta.5` 其他变更齐备后统一按拓扑发布）。

---

## 三、前置调研（硬门禁）

### 3.1 内部四问（带具体模块名、接口名与编号证据）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `capabilities.py`（`ModelCapabilityRegistry`、`ModelCapability`、`ResolvedCapability`、`strip_thinking_keys`）、`handoff.py`（`prepare_handoff_messages`、`to_openai_*`/`to_anthropic_*`/`to_google_*`）、`types.py`（`ProviderConfig`、`ModelSpec`、`ChatCompat`、`ChatOptions`、`ChatResponse`、`ChatStreamChunk`、`LlmMessage`）、`router.py`（`LlmRouter`、`_RoutedChatClient`）、`adapters/` 下 4 个 Chat Wire Adapter |
| 哪些接口需增量扩展 | `ProviderConfig` 新增 `preset` 与 `from_preset()`；`ChatCompat`/`ChatOptions`/`TokenUsage` 增量扩展可选字段；`ChatResponse`/`ChatStreamChunk` 新增 `normalized_finish_reason`、`thinking_signature`、`thought_signatures` 与 `to_assistant_message()`；`ModelCapabilityRegistry.resolve()` 新增可选 `provider_preset`/`model_compat`/`api`；`LlmRouter` 新增 `explain_model()` 与 `assemble_chat_request()` |
| 与既有设计的冲突点 | `openai_completions.py:106-130` 当前硬编码 `if/elif` 思考分支，迁移至 `assembly.py`；必须严守 `C06`（零 `agent-protocol` 依赖）、`C07`（流式非 2xx 先 `aread()`）与 `C21`（通用 `qwen` 保持 `qwen_chat_template` + `reasoning_content` 与 `reasoning_extract="auto"`，未命中精确窗口行保守 `32_000`） |
| 受哪些已落定决策约束 | `D07`（双正交注册表 + 四层叠加 + 纯函数微钩子）、`D08`（分级参数裁剪默认 `"warn"`、强契约不静默吞没）、`D09`（四大主流协议双向标准化与内建跨模型重放安全） |

### 3.2 外部调研

- 已完成并落盘 [01-llm-provider-model-adaptation.md](../research/01-llm-provider-model-adaptation.md)，对 `zai-org/zcode`、`deepseek-ai/deepseek-harness`、`badlogic/pi-mono`（`pi-ai`）与 `BerriAI/litellm` 的源码结构、配置叠加与真实适配规则完成四档标注取证。

---

## 四、交付物

1. **文档体系（`agent-kit` 总仓）**：
   - [x] [01-llm-provider-model-adaptation.md](../research/01-llm-provider-model-adaptation.md) 与 [docs/research/README.md](../research/README.md)
   - [x] [A03-llm-model-adaptation-and-assembly.md](../architecture/A03-llm-model-adaptation-and-assembly.md) 与 [docs/architecture/README.md](../architecture/README.md)
   - [x] 本文档与 [docs/milestones/README.md](README.md) 及 [ROADMAP.md](../../ROADMAP.md)
2. **网关预设与唯一能力画像演进（`agent-llm`）**：
   - [x] `src/tidaltolabs/agent_llm/presets.py`：内置国际（`openai`、`anthropic`、`google`、`openrouter`、`azure`、`ollama`、`vllm`、`sglang`、`generic`）与国内（`deepseek`、`dashscope`、`zhipu`、`moonshot`、`minimax`、`volcengine`、`siliconflow`）网关预设、URL 正则自动识别与 `ProviderPresetRegistry`。
   - [x] `src/tidaltolabs/agent_llm/capabilities.py`：支持 `provider_preset` 作用域、`compat` 字典与 `transform_names` 的四层确定性叠加，扩充国内外主流家族及精确型号行（严格坚守 `C21`）。
3. **统一五步装配管线与协议标准化（`agent-llm`）**：
   - [x] `src/tidaltolabs/agent_llm/assembly.py`：实现 `assemble_chat_request()`、`prepare_messages_for_target()`、分级参数治理（`warn`/`drop`/`raise`）与内置微钩子（`kimi_named_tool_choice`、`glm_disable_thinking_fallback`、`azure_deployment_url`）。
   - [x] `src/tidaltolabs/agent_llm/types.py`、`config.py`、`handoff.py`、`router.py`、`__init__.py`：补齐 `NormalizedFinishReason`、`thinking_signature`/`thought_signatures`、同轮/跨轮推理块保真与剥离、`to_assistant_message()`、`explain_model()`、版本号升至 `1.0.0b5`。
   - [x] 重构 `openai_completions.py`、`openai_responses.py`、`anthropic_messages.py`、`google_genai.py` 全部接入统一装配管线，拉齐 `StreamError`、`JSONDecodeError`、`response_format`、`tool_choice` 与 `stop`。

---

## 五、数据模型变更

- 无数据库 DDL 变更；`types.py`、`presets.py`、`capabilities.py`、`assembly.py` 所有新增字段均提供向后兼容默认值（详见 `A03` §三）。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元测试** | `ProviderPresetRegistry`（显式/URL/generic 兜底）、4 层叠加优先序、`normalize_finish_reason`、参数分级（`warn`/`drop`/`raise`）、`to_assistant_message()` | `repos/agent-llm/tests/test_m10_model_adaptation.py` |
| **集成测试** | 国内外主流模型 × 网关 × 4 协议装配矩阵（含 Qwen vLLM vs DashScope 差异、Kimi 思考态 named tool_choice、GLM min_temp/禁关回退、Claude signature 往返、Gemini thoughtSignature 往返、OpenAI Responses/o3/GPT-5、未知私有模型 4 协议兜底） | `repos/agent-llm/tests/test_m10_model_adaptation.py` |
| **E2E 测试** | 同一消费方经 `LlmRouter` 在多轮 tool-calling 会话中跨 `Anthropic -> OpenAI Responses -> DeepSeek -> 未知私有模型` 无缝切换与故障 Fallback | `repos/agent-llm/tests/test_m10_model_adaptation.py` |
| **故障注入** | 4 大 Wire Adapter 注入 `httpx.StreamError`、损坏 JSON、非对象 JSON、流式非 2xx 错体、`unsupported_param_policy="raise"` | `repos/agent-llm/tests/test_m10_model_adaptation.py` |

---

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构完整
[x] 内部四问带具体模块名/接口名/编号
[x] 外部调研已落盘（01-llm-provider-model-adaptation.md）
[x] 交付物每条可验证
[x] 数据模型变更已明确
[x] 覆盖率门禁标为以 AGENTS.md 为准（N/A 于纯文档阶段）

—— 编码阶段 ——
[x] 覆盖率达标（以 AGENTS.md 约定为准，`pytest --cov=tidaltolabs.agent_llm --cov-fail-under=85`）
[x] ruff check . 与 mypy src tests 零错通过
[x] 测试四层齐备（单元 / 集成 / E2E / 故障注入全部通过）
[x] 下游 agent-core 搭配本地新 agent-llm 全量单测 100% 零回归通过
[x] 独立代码审查 -> 修复 -> 复审达成 0 阻塞 / 0 遗留
[x] ROADMAP + agent-llm/CHANGELOG 已同步至 1.0.0b5（仅本地提交，不打 tag、不发版）
```

---

## 八、风险与未决

| 风险 | 处理方式 |
| --- | --- |
| 下游 `agent-core` 或已有 27 条 `agent-llm` 单测依赖既有行为（如 `C21` `qwen` 语义、`finish_reason` 原值） | 保持既有 `finish_reason` 原值字段不变、另增只读 `normalized_finish_reason`；通用 `qwen` 维持 `qwen_chat_template` + `reasoning_content`；全量回归含 `agent-core` 联动测试 |
| 未知模型或非标准私有网关遇到陌生字段报 400 | 未命中特化规则时严格只发标准 Wire 字段，不猜任何私有键；提供 `explain_model()` 与 `ModelCapabilityRegistry.register()` 供宿主秒级扩展 |
| 厂商新模型参数口径变更（待真实 API 验证） | 在 `01-research` 标为 `[待确认]`，上线 `beta.5` 前结合 `big-data-project` 与 `probe_context_window()` 实测校准 |

---

## 九、验收记录

- `agent-llm` 本仓校验（2026-12-14）：`uv run --extra dev ruff check .` 通过、`uv run --extra dev mypy src tests`（33 个源文件）零错通过、`uv run --extra dev pytest --cov=tidaltolabs.agent_llm --cov-fail-under=85 -q` **46 passed**，总覆盖率 **89.86%**（`pyproject.toml`、`__init__.py`、`uv.lock`、`CHANGELOG.md` 已同步至 `1.0.0b5` / `Unreleased`）；
- 下游 `agent-core` 零退化回归：`cd repos/agent-core && uv run --with-editable /Volumes/Projects/agent-kit/repos/agent-llm --extra dev pytest -q` **53 passed** 零退化通过；
- 独立与深度代码审查及补全状态：先后完成两轮审查，最终针对深度审查指出的 **4 P1 + 5 P2**（URL 尾斜杠与 Anthropic `/v1` 消重、末尾 `thinking` 块跳过 `cache_control`、Gemini 文本级 `thoughtSignature` 往返闭环、动态 `override_slot` 诊断识别、无来源签名剥离、Azure 构造校验、网关硬约束、`map_httpx_errors` / `parse_json_object` 去重与流式盲区补测）全部修补并闭环验证，**0 P0 / 0 P1 / 0 遗留**（仅本地提交，暂不打 tag、不发版）。
