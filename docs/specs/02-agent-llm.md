# 02 · 多协议模型与统一决策路由层规范（`agent-llm`）

> 对应子仓：`TidaltoLabs/agent-llm`（层级 `L0`，纯 Python `>=3.10`）
> 发布包：PyPI `tidaltolabs-agent-llm`（导入命名空间 `tidaltolabs.agent_llm`）

## 一、设计理念：借鉴 `pi-ai` 的极简协议归一化

绝大多数 LLM、结构化决策模型、向量模型与精排模型在网络层均收敛于少数几个标准 **Wire API 协议族**。`agent-llm` 借鉴 `pi-ai` 的核心思想，以 **Wire API（底层协议） × Provider（供应商实例） × ModelSpec（模型能力与兼容档案） + Slot（逻辑槽位路由）** 四要素构建统一底座：

- **同一套架构纳管四类模型（`ModelKind`）**：`chat`（生成/工具调用）、`decision`（System 1 快速概率判定）、`embedding`（文本向量化）、`rerank`（检索/候选精排）。
- **零代码扩供应商与模型**：无论是桌面本地配置（JSON/YAML + 热监听）还是服务端后台配置（数据库/配置中心/环境变量），均通过声明式配置热注册与秒级切模型。
- **跨模型无损上下文切换**：通过 `CanonicalMessage` 双向转换，支持同一会话中途从 A 模型（如本地 Qwen vLLM）切到 B 模型（如 Anthropic Claude / Gemini），不丢失工具调用与思考块语义。
- **标准化的通用协议命名**：所有 Wire API 均采用引擎无关、厂商无关的通用协议命名（例如决策协议统一命名为 `systemone`，绝不使用特定厂商或单一模型名字作为协议前缀）。

---

## 二、总体分层架构

```mermaid
flowchart TB
    subgraph Facade["LlmRouter 强类型门面（面向 agent-core）"]
        C["router.chat(slot) -> ChatClient"]
        D["router.decision(slot) -> DecisionClient"]
        E["router.embedding(slot) -> EmbeddingClient"]
        R["router.rerank(slot) -> RerankClient"]
    end

    subgraph Routing["SlotBinding 与动态注册表"]
        Cfg["ConfigSource（文件热加载 / 服务端远程配置 / 代码构造）"]
        Reg["ProviderRegistry + ModelCatalog + SlotRouter（primary -> fallback -> fail_open）"]
    end

    subgraph Wire["WireApiAdapter 协议族"]
        WChat["chat:<br/>openai-completions · openai-responses<br/>anthropic-messages · google-genai"]
        WDec["decision:<br/>systemone · chat-structured-decision · noop"]
        WEmb["embedding:<br/>openai-embeddings"]
        WRerank["rerank:<br/>cohere-rerank · noop"]
    end

    C & D & E & R --> Reg
    Cfg --> Reg
    Reg --> WChat & WDec & WEmb & WRerank
```

---

## 三、核心数据契约（Python 模型定义）

### 3.1 四类模型与 Wire API 清单

```python
ModelKind = Literal["chat", "decision", "embedding", "rerank"]

ChatWireApi = Literal[
    "openai-completions",   # 标准 /v1/chat/completions（OpenAI / vLLM / Ollama / DeepSeek / 百炼 / OpenRouter）
    "openai-responses",     # OpenAI /v1/responses 协议
    "anthropic-messages",   # Anthropic /v1/messages（原生 thinking + cache_control）
    "google-genai",         # Google Gemini / Vertex generateContent 协议
]

DecisionWireApi = Literal[
    "systemone",                 # 标准 System One 协议（POST /v1/systemone，兼容 Jev / Decision 系列 / vLLM / 第三方实现）
    "chat-structured-decision",  # 元协议桥接：复用任意已注册 chat 模型执行 JSON 结构化模拟判定
    "noop",                      # 空操作（100% Fail-Open，用于无决策模型环境或单测）
]

EmbeddingWireApi = Literal[
    "openai-embeddings",    # 标准 /v1/embeddings（兼容 OpenAI / vLLM / Ollama / SiliconFlow / 百炼）
]

RerankWireApi = Literal[
    "cohere-rerank",        # 行业通用 /v1/rerank（兼容 Cohere / vLLM / BGE-Reranker / Jina / SiliconFlow）
    "noop",                 # 跳过重排，保持输入顺序原样返回
]
```

### 3.2 `ProviderConfig`（Layer 2 · 供应商与鉴权）

```python
@dataclass(frozen=True)
class AuthConfig:
    type: Literal["none", "bearer", "header", "query"] = "bearer"
    token: str = ""                     # 支持 "${env:VAR_NAME}" 占位符，运行时解析，严禁序列化落日志
    header_name: str = "Authorization"  # 当 type="header" 时指定，如 "x-api-key"

@dataclass(frozen=True)
class ProviderConfig:
    id: str                             # 如 "local-vllm" / "systemone-svc" / "anthropic"
    base_url: str
    auth: AuthConfig = field(default_factory=AuthConfig)
    timeout_ms: int = 60_000
    max_retries: int = 1
    default_headers: dict[str, str] = field(default_factory=dict)
    proxy_url: str | None = None
```

### 3.3 `ModelSpec` 与 `Compat` 兼容矩阵（Layer 3）

每个模型通过 `compat` 声明厂商微差异，避免为每个模型写分支代码：

```python
@dataclass(frozen=True)
class ChatCompat:
    reasoning_extract: Literal["auto", "reasoning_content", "reasoning", "think_tag", "none"] = "auto"
    thinking_control: Literal["none", "qwen_vllm", "openai_effort", "anthropic_budget", "gemini_budget"] = "none"
    cache_strategy: Literal["none", "prefix_append_only", "anthropic_cache_control"] = "prefix_append_only"
    max_tokens_field: Literal["max_tokens", "max_completion_tokens"] = "max_tokens"
    supports_strict_tools: bool = True

@dataclass(frozen=True)
class DecisionCompat:
    endpoint_path: str = "/v1/systemone"        # 允许第三方定制路径覆盖
    max_questions: int = 64                   # 单请求最大并行题数
    default_min_label_mass: float = 0.90      # 可选质检阈值（仅上游返回诊断字段时生效）
    fail_open: bool = True                    # 异常/超时是否安全放行
    target_chat_model: str | None = None      # 当 api="chat-structured-decision" 时指向目标 chat 模型 ID
    enable_thinking: bool = False

@dataclass(frozen=True)
class EmbeddingCompat:
    dimensions: int | None = None
    max_batch_size: int = 64
    encoding_format: Literal["float", "base64"] = "float"

@dataclass(frozen=True)
class RerankCompat:
    endpoint_path: str = "/v1/rerank"
    return_documents: bool = False
    fail_open: bool = True

@dataclass(frozen=True)
class ModelSpec:
    id: str                    # 全局唯一标识 "<provider>/<model>"，如 "local-vllm/qwen3.8-flash-next"
    provider: str              # 关联 ProviderConfig.id
    model_name: str            # 发送给上游 API 的真实模型名
    kind: ModelKind
    api: str
    context_window: int = 128_000
    max_output_tokens: int = 16_384
    capabilities: dict[str, bool] = field(default_factory=dict)
    compat: dict[str, Any] = field(default_factory=dict)
    cost_per_million_input: float = 0.0
    cost_per_million_output: float = 0.0
```

### 3.4 `SlotBinding`（逻辑槽位、降级链与运行时热更新）

```python
@dataclass(frozen=True)
class SlotBinding:
    slot: str                               # 如 "chat.main" / "decision.guard" / "embedding.memory" / "rerank.default"
    kind: ModelKind
    primary: str                            # 首选 ModelSpec.id
    fallbacks: tuple[str, ...] = ()         # 按序降级备选模型 ID
    fail_open: bool = False                 # decision / rerank 推荐 True；chat 推荐 False
```

---

## 四、通用 `systemone` 决策接口契约

兼容 **Jev**、**Decision-1/2/3**、**vLLM `/v1/systemone`** 及任何第三方实现的 System One 端点，统一暴露三大评估原语：

1. **`noul`**（是/否命题）：返回校准后 `[0, 1]` 概率值 `noul`。
2. **`choice`**（无序单选分类）：传入 `criteria: dict[str, str]`，返回 `choice`、`probabilities` 与 `confidence`。
3. **`score`**（有序标尺打分）：传入 `criteria: list[str]`（从低到高），返回连续加权分 `score`、`legend`、`probabilities` 与 `confidence`。

### 通用兼容规则（不绑定特定模型实现）
- **可选诊断质检**：若上游在响应中返回 `diagnostics.label_mass` 与 `diagnostics.argmax_is_label`，客户端按 `min_label_mass` 计算 `healthy` 与 `uncertain`；若第三方端点不返回诊断字段，自动标记 `diagnostics_available=False`，仅依据 `confidence` 阈值判定，不触发误报错。
- **鉴权去耦合**：请求头完全由 `ProviderConfig.auth` 驱动（`Bearer` / `x-api-key` / 自定义头），严禁在适配器内写死特定服务的 Header。
- **单请求批量并行 + 100% Fail-Open**：单次 `decide(state, questions)` 自动切片上限（默认 `max_questions=64`），超时或非 2xx 响应直接返回 `DecisionResult(ok=False, error_code=...)`，绝不抛异常阻断上层控制流。

---

## 五、四强类型客户端门面接口（Python `Protocol`）

```python
class ChatClient(Protocol):
    @property
    def model(self) -> ModelSpec: ...
    def stream(
        self,
        messages: Sequence[CanonicalMessage],
        *,
        tools: Sequence[dict[str, Any]] = (),
        options: ChatOptions | None = None,
    ) -> AsyncIterator[ChatStreamChunk]: ...
    async def complete(
        self,
        messages: Sequence[CanonicalMessage],
        *,
        tools: Sequence[dict[str, Any]] = (),
        options: ChatOptions | None = None,
    ) -> ChatResponse: ...

class DecisionClient(Protocol):
    @property
    def is_ready(self) -> bool: ...
    async def decide(
        self,
        state: Mapping[str, Any] | str,
        questions: Mapping[str, DecisionQuestion],
        *,
        min_label_mass: float | None = None,
    ) -> DecisionResult: ...

class EmbeddingClient(Protocol):
    async def embed(
        self,
        texts: Sequence[str],
        *,
        dimensions: int | None = None,
    ) -> EmbeddingResult: ...

class RerankClient(Protocol):
    async def rerank(
        self,
        query: str,
        documents: Sequence[str],
        *,
        top_n: int | None = None,
    ) -> RerankResult: ...

class LlmRouter(Protocol):
    def chat(self, slot: str = "chat.main") -> ChatClient: ...
    def decision(self, slot: str = "decision.default") -> DecisionClient: ...
    def embedding(self, slot: str = "embedding.default") -> EmbeddingClient: ...
    def rerank(self, slot: str = "rerank.default") -> RerankClient: ...
    async def reload(self, config: LlmKitConfig) -> None: ...
    async def aclose(self) -> None: ...
```

### 双模配置源协议（`ConfigSource`）

```python
class ConfigSource(Protocol):
    async def load(self) -> LlmKitConfig: ...
    def watch(self, on_change: Callable[[LlmKitConfig], Awaitable[None]]) -> Callable[[], None]: ...
```
- 内置 `StaticConfigSource`、`FileConfigSource`（监听本地 JSON/YAML 文件变化，支持桌面 Server-Driven 后端热切模型）、`CallbackConfigSource`（供服务端挂接数据库/Nacos/K8s ConfigMap 轮询或推送刷新）。

---

## 六、标准声明式配置示例（YAML）

```yaml
providers:
  - id: primary-chat
    base_url: "http://192.168.10.200:18005/v1"
    auth: { type: bearer, token: "${env:LLM_API_KEY}" }
    timeout_ms: 120000

  - id: primary-decision
    base_url: "http://192.168.10.200:18010"
    auth: { type: header, header_name: "x-api-key", token: "${env:SYSTEMONE_API_KEY}" }
    timeout_ms: 3000

  - id: retrieval-svc
    base_url: "http://192.168.10.200:18020/v1"
    auth: { type: bearer, token: "${env:RETRIEVAL_API_KEY}" }
    timeout_ms: 15000

models:
  - id: primary-chat/reasoning-model
    provider: primary-chat
    model_name: "qwen3.8-flash-next"
    kind: chat
    api: openai-completions
    context_window: 131072
    max_output_tokens: 16384
    capabilities: { thinking: true, tools: true, prefix_cache: true }
    compat:
      reasoning_extract: auto
      thinking_control: qwen_vllm
      cache_strategy: prefix_append_only

  - id: primary-decision/systemone-default
    provider: primary-decision
    model_name: "systemone"
    kind: decision
    api: systemone
    compat:
      endpoint_path: "/v1/systemone"
      max_questions: 64
      default_min_label_mass: 0.90
      fail_open: true

  - id: fallback/chat-decision
    provider: primary-chat
    model_name: "qwen3.8-flash-next"
    kind: decision
    api: chat-structured-decision
    compat:
      target_chat_model: "primary-chat/reasoning-model"
      enable_thinking: false
      fail_open: true

  - id: retrieval-svc/bge-m3
    provider: retrieval-svc
    model_name: "bge-m3"
    kind: embedding
    api: openai-embeddings
    compat: { dimensions: 1024, max_batch_size: 64 }

  - id: retrieval-svc/bge-reranker
    provider: retrieval-svc
    model_name: "bge-reranker-v2-m3"
    kind: rerank
    api: cohere-rerank
    compat: { endpoint_path: "/v1/rerank", fail_open: true }

slots:
  chat.main:         { kind: chat,      primary: "primary-chat/reasoning-model" }
  chat.subagent:     { kind: chat,      primary: "primary-chat/reasoning-model" }
  chat.compactor:    { kind: chat,      primary: "primary-chat/reasoning-model" }
  decision.guard:    { kind: decision,  primary: "primary-decision/systemone-default", fallbacks: ["fallback/chat-decision"], fail_open: true }
  decision.router:   { kind: decision,  primary: "primary-decision/systemone-default", fallbacks: ["fallback/chat-decision"], fail_open: true }
  embedding.default: { kind: embedding, primary: "retrieval-svc/bge-m3" }
  rerank.default:    { kind: rerank,    primary: "retrieval-svc/bge-reranker", fail_open: true }
```

---

## 七、`v0.3.0` 校准：模型能力胶水层、多模态与跨模型切换契约

为进一步落实 `pi-ai` 式通用模型底座定位，`v0.3.0` 在不破坏既往配置的前提下补齐三项核心能力：

1. **声明式模型能力注册表（`ModelCapabilityRegistry`）**：
   - 按 `精确行（窗口/已知缺陷） > 更长家族前缀（思考开关/推理字段/空 content 兜底/多模态能力） > 保守默认值（32K 窗口、不附加未知思考参数、不开启推理兜底）` 解析。
   - 内置 `thinking_extra_body()` 与 `strip_thinking_keys()`，统一消除配置级 `extra_body` 与模型实际协议的漂移（如 `deepseek` `thinking.type` 与 `qwen` `chat_template_kwargs.enable_thinking`）。
   - `OpenAiCompletionsAdapter` 支持 `thinking_control="auto"` 自动查表，同时保留显式 `compat` 覆写优先权。
2. **全协议多模态内容块与跨模型无损切换（`prepare_handoff_messages`）**：
   - `LlmContentBlock` 支持 `text` / `thinking` / `tool_call` / `tool_result` / `image` / `audio` / `file`，并补全四大协议转换器的多模态投影。
   - 提供类 `pi-ai` 的 `prepare_handoff_messages`，处理跨供应商切换时的异构 `thinking` / `signature` 安全剥离、`tool_call_id` 合法化映射及不支持模态降级策略（`degrade_to_text` / `drop` / `raise`）。
3. **运行时模型切换一等公民原语（`LlmRouter`）**：
   - 提供 `switch_slot()`（进程内原子热切，适配服务端统控或桌面端用户选择）、`override_slot()`（基于 `ContextVar` 的并发隔离请求级覆写）、`list_models()`、`list_slots()` 与 `resolve_capability()`。
