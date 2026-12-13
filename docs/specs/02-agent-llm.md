# 02 · 多协议模型与统一决策路由层规范（`agent-llm`）

> 对应子仓：`TidaltoLabs/agent-llm`（层级 `L0`，纯 Python `>=3.10`）
> 发布包：PyPI `tidaltolabs-agent-llm`（导入命名空间 `tidaltolabs.agent_llm`）

## 一、设计理念：借鉴 `pi-ai` 的极简协议归一化

绝大多数 LLM、结构化决策模型、向量模型与精排模型在网络层均收敛于少数几个标准 **Wire API 协议族**。`agent-llm` 借鉴 `pi-ai` 的核心思想，以 **Wire API（底层协议） × Provider（供应商实例） × ModelSpec（模型能力与兼容档案） + Slot（逻辑槽位路由）** 四要素构建统一底座：

- **同一套架构纳管四类模型（`ModelKind`）**：`chat`（生成/工具调用）、`decision`（System 1 快速概率判定）、`embedding`（文本向量化）、`rerank`（检索/候选精排）。
- **零上游协议依赖 & 跨模型无损切换**：`agent-llm` **严禁导入 `agent-protocol`**，内部通过 `coerce_llm_message` 以鸭子类型兼容 `LlmMessage`、dict 与 `CanonicalMessage`；通过 `prepare_handoff_messages` 与 `LlmContentBlock`（`text`/`thinking`/`tool_call`/`tool_result`/`image`/`audio`/`file`）支持在 OpenAI / Anthropic / Gemini 间无损迁移。
- **零代码扩供应商与运行时热切换**：支持本地文件配置（桌面端单机）与回调/远程配置（服务端多实例），提供 `switch_slot()`、`override_slot()`（协程隔离）与 `ping()` 探活。
- **标准化的通用协议命名**：所有 Wire API 均采用引擎无关、厂商无关的通用协议命名（如 `systemone`）。

---

## 二、总体分层架构

```mermaid
flowchart TB
    subgraph Facade["LlmRouter & 判断重试层（面向 agent-core / agent-plugins）"]
        C["router.chat(slot) / chat_by_model(id) -> ChatClient"]
        D["router.decision(slot) -> DecisionClient"]
        E["router.embedding(slot) / rerank(slot)"]
        J["JudgmentSpec + run_judgment / RetryPolicy + is_truncated / probe_context_window"]
    end

    subgraph Routing["SlotBinding 与能力胶水层"]
        Cfg["ConfigSource（Static / File / Callback）"]
        Reg["ProviderRegistry + ModelCatalog + SlotRouter（primary -> fallbacks -> fail_open）"]
        Cap["ModelCapabilityRegistry（精确行 > 家族前缀 > 32K 兜底）"]
    end

    subgraph Wire["WireApiAdapter 协议族"]
        WChat["chat: openai-completions · openai-responses · anthropic-messages · google-genai"]
        WDec["decision: systemone · chat-structured-decision · noop"]
        WEmb["embedding: openai-embeddings"]
        WRerank["rerank: cohere-rerank · noop"]
    end

    C & D & E --> Reg
    J --> C
    Cfg --> Reg
    Cap --> Reg & WChat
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

EmbeddingWireApi = Literal["openai-embeddings"]
RerankWireApi = Literal["cohere-rerank", "noop"]
```

### 3.2 `ProviderConfig`（Layer 2 · 供应商与鉴权）

```python
@dataclass(frozen=True)
class AuthConfig:
    type: Literal["none", "bearer", "header", "query"] = "bearer"
    token: str = ""                     # 支持 "${env:VAR_NAME}" 占位符，运行时解析，严禁序列化落日志
    header_name: str = "Authorization"  # 当 type="header" 时指定，如 "x-api-key"
    query_param: str = "key"            # 当 type="query" 时指定，附带于 URL 查询串
    # 提供 build_headers() 与 build_query_params() 方法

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

```python
@dataclass(frozen=True)
class ChatCompat:
    reasoning_extract: Literal["auto", "reasoning_content", "reasoning", "think_tag", "none"] = "auto"
    thinking_control: Literal[
        "auto", "none", "deepseek_thinking", "qwen_vllm", "qwen_chat_template",
        "openai_effort", "anthropic_budget", "gemini_budget",
    ] = "auto"
    cache_strategy: Literal["none", "prefix_append_only", "anthropic_cache_control"] = "prefix_append_only"
    max_tokens_field: Literal["max_tokens", "max_completion_tokens"] = "max_tokens"
    supports_strict_tools: bool = True
    endpoint_path: str | None = None
    reasoning_fallback_into_content: bool | None = None
    strip_conflicting_thinking_keys: bool = True

@dataclass(frozen=True)
class DecisionCompat:
    endpoint_path: str = "/v1/systemone"
    max_questions: int = 64
    default_min_label_mass: float = 0.90
    fail_open: bool = True
    require_diagnostics: bool = False
    include_model_in_body: bool = True
    target_chat_model: str | None = None
    enable_thinking: bool = False

@dataclass(frozen=True)
class EmbeddingCompat:
    endpoint_path: str = "/embeddings"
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
    id: str                    # 全局唯一标识 "<provider>/<model>"
    provider: str
    model_name: str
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
    slot: str
    kind: ModelKind
    primary: str
    fallbacks: tuple[str, ...] = ()
    fail_open: bool = False
```

---

## 四、通用 `systemone` 决策接口契约

兼容 **Jev**、**Decision-1/2/3**、**vLLM `/v1/systemone`** 及任何第三方实现的 System One 端点，统一暴露 `noul`（`[0, 1]` 命题概率）、`choice`（无序多分类）与 `score`（有序标尺加权分），支持可选 `diagnostics` 质检、自定义 `ProviderConfig.auth` Header 与单请求切片并行（`max_questions=64`，100% Fail-Open）。

---

## 五、客户端门面接口与 `LlmRouter`

```python
class ChatClient(Protocol):
    @property
    def model(self) -> ModelSpec: ...
    def stream(
        self,
        messages: Sequence[LlmMessage | Any],
        *,
        tools: Sequence[dict[str, Any]] = (),
        options: ChatOptions | None = None,
    ) -> AsyncIterator[ChatStreamChunk]: ...
    async def complete(
        self,
        messages: Sequence[LlmMessage | Any],
        *,
        tools: Sequence[dict[str, Any]] = (),
        options: ChatOptions | None = None,
    ) -> ChatResponse: ...
    async def ping(self, *, timeout_sec: float | None = None) -> PingResult: ...

class DecisionClient(Protocol):
    @property
    def is_ready(self) -> bool: ...
    async def decide(
        self,
        state: Mapping[str, Any] | str,
        questions: Mapping[str, DecisionQuestion],
        *,
        min_label_mass: float | None = None,
        timeout_sec: float | None = None,
    ) -> DecisionResult: ...
    async def ping(self, *, timeout_sec: float | None = None) -> PingResult: ...

class LlmRouter:
    retry_policy: RetryPolicy
    capability_registry: ModelCapabilityRegistry
    @classmethod
    def from_dict(cls, data: Mapping[str, Any], **kwargs: Any) -> LlmRouter: ...
    @classmethod
    def from_file(cls, path: str | Path, **kwargs: Any) -> LlmRouter: ...
    @classmethod
    async def from_source(cls, source: ConfigSource, **kwargs: Any) -> LlmRouter: ...
    def chat(self, slot: str = "chat.main") -> ChatClient: ...
    def chat_by_model(self, model_id: str) -> ChatClient: ...
    def decision(self, slot: str = "decision.default") -> DecisionClient: ...
    def embedding(self, slot: str = "embedding.default") -> EmbeddingClient: ...
    def rerank(self, slot: str = "rerank.default") -> RerankClient: ...
    def switch_slot(self, slot: str, primary: str, *, fallbacks: Sequence[str] | None = None, fail_open: bool | None = None) -> SlotBinding: ...
    def override_slot(self, slot: str, model_id: str) -> Iterator[None]: ...  # contextmanager
    def list_models(self, *, kind: ModelKind | None = None) -> dict[str, ModelSpec]: ...
    def list_slots(self, *, kind: ModelKind | None = None) -> dict[str, SlotBinding]: ...
    def resolve_capability(self, target: str, *, is_slot: bool = True) -> ResolvedCapability: ...
    async def ping(self, slot: str, *, is_slot: bool = True, timeout_sec: float | None = None) -> PingResult: ...
    async def reload(self, config: LlmKitConfig) -> None: ...
    async def aclose(self) -> None: ...
```

---

## 六、标准声明式配置示例（YAML）

```yaml
providers:
  - id: primary-chat
    base_url: "https://llm-gateway.internal:18005/v1"
    auth: { type: bearer, token: "${env:LLM_API_KEY}" }
    timeout_ms: 120000

  - id: primary-decision
    base_url: "https://decision-gateway.internal:18010"
    auth: { type: header, header_name: "x-api-key", token: "${env:SYSTEMONE_API_KEY}" }
    timeout_ms: 3000

  - id: retrieval-svc
    base_url: "https://retrieval-gateway.internal:18020/v1"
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
      thinking_control: auto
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
    # base_url 已含 /v1，endpoint_path 设 "/rerank" 或省略（避免拼成 /v1/v1/rerank）
    compat: { endpoint_path: "/rerank", fail_open: true }

slots:
  chat.main:         { kind: chat,      primary: "primary-chat/reasoning-model" }
  chat.subagent:     { kind: chat,      primary: "primary-chat/reasoning-model" }
  chat.compactor:    { kind: chat,      primary: "primary-chat/reasoning-model" }
  decision.guard:    { kind: decision,  primary: "primary-decision/systemone-default", fail_open: true }
  embedding.default: { kind: embedding, primary: "retrieval-svc/bge-m3" }
  rerank.default:    { kind: rerank,    primary: "retrieval-svc/bge-reranker", fail_open: true }
```

---

## 七、`v0.3.0` ~ `v1.0.0-beta.2` 校准：能力胶水、单步判断、重试与窗口探针

1. **声明式模型能力注册表（`ModelCapabilityRegistry`）**：
   - 按 `精确行（实测窗口/已知缺陷） > 更长家族前缀（思考开关/推理字段/空 content 兜底/多模态能力） > 保守默认值（32K 窗口）` 解析；
   - 提供 `capability_for`、`context_window_for`、`has_window_row`、`thinking_extra_body`、`strip_thinking_keys`。
2. **全协议多模态内容块与跨模型无损切换（`coerce_llm_message` & `prepare_handoff_messages`）**：
   - 支持 `text` / `thinking` / `tool_call` / `tool_result` / `image` / `audio` / `file`，在 `beta.2` 中强化历史块结构解析、空消息过滤及异构 `signature` 安全剥离与多适配器流式错误读取（`raise_for_http_error_async`）。
3. **声明式单步判断契约（`judgment.py`，`v1.0.0-beta.1` / `beta.2` 加固）**：
   - **`JudgmentSpec`**：强制无默认 `failure_policy`（`"fail_open" | "fail_closed"`）与无默认 `max_tokens`，且声明为 `fail_closed` 时禁止设置 `fallback`；
   - **`build_judgment_messages`**：恒产 2 条消息（`system` 指令+具名只读材料，`user` 执行指令），隔离历史对话诱发接话；
   - **`run_judgment` & `pick_forced_tool_call`**：内置重试、截断翻倍（`tool_choice` 下若网关漏报也校验用量触顶）、`Verdict(ok, feedback)` 语义拒绝回喂与单工具名漂移容错（`tolerate_name_drift=True`）。
4. **传输瞬时退避与截断翻倍原语（`retry.py`，`v1.0.0-beta.1` / `beta.2` 加固）**：
   - **`RetryPolicy`**：仅重试超时/网络/429/5xx，支持请求级取消信号透传（绝不吞 `asyncio.CancelledError`）；`LlmRouter.stream()` 保证一旦吐出首个分片绝不静默切模型重拼。
   - **`is_truncated(resp, max_tokens=...)`**：同时结合 `TRUNCATED_FINISH_REASONS` 与 `completion_tokens >= max_tokens`，准确识别工具调用参数写一半被截断时网关误报为 `tool_calls` 的场景，配合 `complete_with_truncation_retry` 自动翻倍重试。
5. **真实上下文窗口探针与流式容错（`probe.py` & `streaming.py`）**：
   - `probe_context_window`（`WindowProbeReport` / `WindowProbeStep`）：阶梯式发出「开头口令 + 正中间口令」填充测试，识别网关静默截中间陷阱；
   - `ThinkTagStreamParser`、`split_think_content`、`ToolCallAccumulator` 与 `is_malformed_tool_args`（`MALFORMED_ARGS_KEYS`）。