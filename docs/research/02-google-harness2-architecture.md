---
title: 02 · google-research/harness2 架构专项调研与 agent-kit 借鉴分析
type: research-report
status: completed
updated: 2026-12-29
related:
  - "[[ARCHITECTURE]]"
  - "[[ROADMAP]]"
  - "[[SEAMS]]"
---

# 02 · google-research/harness2 架构专项调研与 agent-kit 借鉴分析

> 方法：通过 GitHub API 直读 [`google-research/harness2`](https://github.com/google-research/harness2) 默认分支（`main`）元数据、README、实验指南与核心源码（`pyproject.toml`、`harness2/config.py`、`harness2/demo.py`、`harness2/core/*.py`、`harness2/substrate/*.py`、`third_party/jb_runner/harness_baseline_oc/harness.yaml`），并对照 `TidaltoLabs/agent-kit`（`v1.2.0` GA）的 [ARCHITECTURE.md](../ARCHITECTURE.md)、[ROADMAP.md](../../ROADMAP.md) 与 `agent-core` / `agent-eval` 源码；数据快照日期 `2026-12-29`。

---

## 零、结论（先给答案）

1. **核心定位纠偏（互补关系，而非同质竞品）**：`google-research/harness2`（论文 `arXiv:2610.14224`，33,890★，3,320 Fork，Apache-2.0，零核心第三方运行依赖 `pyproject.toml:20`）**不是**与 `agent-kit` 竞争的底层 Agent 运行时组件库，而是架设在冻结执行底座（`Substrate`：OpenCode / Codex CLI）之上的**元层递归 Harness 离线优化引擎（Meta-Optimization Plane）**。`agent-kit`（`v1.2.0` GA）恰恰位于底层 Execution & Control Plane，两者呈上下层互补关系。
2. **短期高 ROI 借鉴（可纳入 `v1.3.0` 候选，零架构颠覆）**：
   - **`agent-eval` 五项精准补强**：引入**双指纹断点续跑（`harness + inputs`）**、**`None != 0` 评审失败隔离**、**匿名洗牌盲选对比器（`BlindComparator`）**、**防泄密绊线（`LeakageTripwire`）**与**标准轨迹渲染器（含 `obs_trunc >= 10_000` 防伪缺陷约束）**。
   - **`agent-core` / `agent-eval` 声明式资产校验**：增补可选的**Harness 资产包规格与静态校验器（`SurfaceSpec` + `SurfaceValidator`）**，静态拦截常驻提示词超限、无触发锚点的死权重 Skill、悬空脚本引用与畸形 Hook Schema，并配套 `EVIDENCE_BOUNDARY` 数据/指令边界模板与零凭据本地确定性回归演练。
3. **中长期未来能力蓝图（必须独立于 `agent-core` 之外）**：若未来规划离线自动 Harness 优化或跨任务经验演进能力，应将 `agent-kit` 封装为 `AgentKitSubstrate`，在 L2 之外新建独立离线包（例如 `tidaltolabs-agent-evolve`），借鉴其 **`INV × DOM` 双维正交诊断**、**Filesystem-as-Context 证据树**与 **`helped / hurt / no observed effect / confounded` 审慎因果经验库**；但必须加装**确定性 Eval 门禁 + 人工审批（PR / HITL）+ 沙箱隔离**，严禁 LLM 生成的可执行代码直通生产。
4. **明确不照搬的反模式**：严禁把 `4k Rollouts + 3k Proposer Sessions` 搬进在线请求路径（成本与延迟均呈数量级放大）；严禁照搬裸跑外部 CLI 与关闭审批/沙箱/Hook 信任校验（`--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust`）的零沙箱策略。

---

## 一、定位剖析与四维核查

### 1.1 上下层互补关系

```mermaid
flowchart TB
    subgraph Meta["元层离线优化平面 (google-research/harness2 定位)"]
        PPC["任务级递归: Propose -> Probe -> Compose (agg 并行 / seq 串行)"]
        Lib["Harnessing 级递归: 分域经验库 (完整树 + EXPERIENCE.md + INDEX.md)"]
        Sel["无真值匿名盲选 + 审慎因果反思"]
        PPC --> Sel --> Lib
        Lib -. "按 domain 物理隔离回注" .-> PPC
    end

    subgraph Seam["正交接缝 (Substrate 抽象)"]
        Sub["SurfaceSpec + materialise + execute + read_trajectory + preflight"]
    end

    subgraph Exec["执行与控制平面 (agent-kit v1.2.0 GA 定位)"]
        L0["L0: agent-protocol / agent-llm / safe-sql"]
        L1["L1: agent-core (ReconcileLoopKernel) / agent-runtime (微内核三拆) / agent-web-core"]
        L2["L2: agent-plugins (8 extras) / agent-eval (独立评测包)"]
        L0 --> L1 --> L2
    end

    Meta --> Seam
    Seam -. "当前对接 OpenCode / Codex CLI" .-> CLI["外部编码 CLI"]
    Seam -. "未来可对接 AgentKitSubstrate" .-> Exec
```

- `[官方]` `harness2` 将自身定位为开放世界下的递归 Harness 优化框架：保持模型权重固定，围绕冻结执行基础设施演化 8 类外围组件（system prompt、guardrails、memory、tool guidance、subagents、skills、scripts、plugins），见 `README.md:19-40, 69-73` 与 `third_party/jb_runner/harness_baseline_oc/harness.yaml:1-18`。
- `[官方]` `agent-kit` 的定位是 Server-Driven 水平触发同构控制平面与跨语言协议/运行时/插件基座，零业务硬编码，向下游宿主提供可直接嵌入生产环境的库，见 [ARCHITECTURE.md](../ARCHITECTURE.md)。

### 1.2 四维核查（能力 / 门槛 / 成本 / 合规）

| 维度 | 标注与实证 | 核查结论 |
| --- | --- | --- |
| **能力** | `[官方]` `pyproject.toml:5-25`（版本 `0.1.0`，`dependencies = []`，仅 `render` 含 `openpyxl`/`python-pptx`、`bridge` 含 `litellm`/`fastapi`/`google-auth`）；`harness2/core/recursion.py:15-19`、`harness2/core/library.py:15-24` | 主干完全基于 Python 标准库实现：包含任务级 `Propose–Probe–Compose`（`agg` 并行 / `seq` 串行）与跨任务分域经验库 `Library`；零内置模型客户端、零 Web/ORM 耦合。 |
| **门槛** | `[官方]` `pyproject.toml:11-15`（`requires-python = ">=3.12,<3.14"`，POSIX）；`harness2/substrate/opencode.py:242-259, 309-322`（通过 `bun` 从源码跑固定 commit 的 OpenCode）；`harness2/demo.py:15-165` | 本地确定性演练 `harness2-demo` 零模型凭据、开箱即用；真机跑基准需 POSIX + Python 3.12 + Node/bun + OpenCode/Codex CLI + Claude CLI 或 Vertex AI 凭据（LAB 另需 Pandoc/Poppler，WorkBuddy 需 Docker，`README.md:94-99`）。 |
| **成本** | `[官方]` `harness2/core/ledger.py:26-34`（`R = 4k` 次 Rollout + `P = 3k` 次 Proposer Session，未含 Selector 与 Reflector）；`harness2/core/spec.py:44`（`ChannelSpec.timeout = 3600`）；`docs/EXPERIMENTS.md:44-48`（LAB 全量 1,143 任务，明确警示高 API 成本） | `[推断]` 即便 `k = 1` 单任务也至少触发 4 次完整执行 + 3 次编辑会话 + 1 次反思会话（`k = 1` 时 `trivial_selection` 跳过 Selector，`core/selection.py:360-399`；`k >= 2` 额外触发 Selector），延迟可达分钟至小时级、Token 消耗远高于在线单轮，仅适合**离线**优化与回归。 |
| **合规与安全** | `[官方]` `LICENSE`（Apache-2.0）；`harness2/substrate/codex.py:166-167`（`--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust`）；`docs/EXPERIMENTS.md:93-109`（实证披露无网控时 Codex 在 JobBench 自行下载 HuggingFace `RUBRICS.json`）；`harness2/core/proposer.py:95-115`（调用 `config.scrub_env` 清洗环境变量） | 许可对商业参考与借鉴友好；但运行态安全完全依赖宿主层出站防火墙/DNS 策略与隔离容器，**不能直接用于不可信多租户生产环境**。此外 `[官方]` 仓库无 `security.md` 沙箱执行器实现（`[未找到]`：已检索全部 `harness2/` 目录树与 `docs/` 文件，未发现容器级或 seccomp 级代码执行沙箱封装）。 |

---

## 二、`harness2` 核心架构设计源码级深度拆解

### 2.1 三轴正交解耦与数据化 `SurfaceSpec`

- `[官方]` `harness2/core/spec.py:15-20` 将架构显式拆为三条正交轴，且额外分离 proposer/selector 通道：
  - **Method 轴**：`recursion`、`prompts`、`selection`、`library`（纯方法逻辑，零框架/基准假设）；
  - **Substrate 轴**：`harness2/substrate/base.py:26-81` 定义 `Install`、`RunRequest`、`Launcher` 与 `@runtime_checkable class Substrate(Protocol)`（`surface` / `materialise` / `execute` / `read_trajectory` / `preflight`）；
  - **Benchmark 轴**：`BenchSpec`（不可变数据值，`spec.py:132-174`）+ `BenchmarkAdapter` 协议（`spec.py:200-250`）；
  - **Channel 轴**：`ChannelSpec` + `resolve_channel_model()`（`spec.py:36-86`），强制 `kind` 与 `model` 必须同时覆写，防止裸模型名与带厂商前缀模型名错配造成下游静默失败。
- `[官方]` `harness2/core/tree.py:40-61` 将 OpenCode 与 Codex CLI 两个异构框架的全部差异收敛进不可变数据类 `SurfaceSpec`（`always_on` 文件列表、`always_on_max` 字符帽、`skill_dir`、`skill_name_rule`、`autotrigger_file`、`plugin_dir`、`hooks_file`、`hook_events`、`compile_skill_scripts`、`stubs` 等）；对照 `harness2/substrate/opencode.py:42-88`（`always_on_max=24_000`，`plugin_dir="plugin"`）与 `harness2/substrate/codex.py:39-103`（`always_on_max=8_000`，`hooks_file=".codex/hooks.json"`，`compile_skill_scripts=True`）。读写、校验、diff、多样性统计全部只写一次。
- `[官方]` 编辑契约遵循 **omitted-is-inherited**（省略即继承，`tree.py:19-20`），提案者只修改需要改动的文件。

### 2.2 八组件成本/强制力分层与静态自愈门禁

- `[官方]` `third_party/jb_runner/harness_baseline_oc/harness.yaml:7-18` 与 `harness2/core/prompts.py:98-109` 按“上下文驻留成本 × 循环内强制力”划分 8 类组件：
  - **Always-On（每次必付 Token）**：`systemprompt.md`、`guardrails.md`、`LongTermMEMORY.md`、`tool_descriptions/tool_guidance.md`；
  - **On-Demand（按需加载）**：`skills/<name>/SKILL.md`（仅摘要常驻，正文触发后读取）；
  - **Isolated Context（独立上下文委派）**：`sub_agents/<name>/AGENT.md`；
  - **Deterministic Helper（确定性脚本）**：`scripts/<name>.py`；
  - **In-Loop Middleware（循环内不可跳过）**：`plugin/*.ts`（OpenCode）或 `.codex/hooks.json`（Codex）。
- `[官方]` 路径与内容静态校验闭环（`harness2/core/tree.py`）：
  - `normalize_rel()` / `is_allowed()`（`tree.py:82-111`）：拒绝绝对路径、`..` 逃逸与非白名单路径；
  - `autotrigger()`（`tree.py:192-213`）：在不超过 `always_on_max` 预算的前提下，自动为未被常驻文本提及的 Skill 追加触发行；
  - `check_hooks()`（`tree.py:216-252`）：校验 Hook JSON 顶层结构、事件名（PascalCase 白名单）及 `type == "command"`，避免畸形配置被执行框架静默跳过；
  - `validate()`（`tree.py:336-390`）：联合检查常驻长度帽、空主文件、Skill frontmatter（`description:` 必选、`name:` 匹配规则）、Skill 触发可达性（防“死权重 Skill”）、Subagent `mode: subagent` 声明、Python 脚本 `compile()` 语法、悬空脚本引用（`_check_script_refs`，`tree.py:317-334`）。
- `[官方]` 错误即重试反馈：`harness2/core/recursion.py:187-240` 将 `validate()`、`adapter.validate_tree()` 与 `assert_tree_has_no_grader_verdicts()` 抛出的汇总错误文案原样附入 `# YOUR PREVIOUS ATTEMPT WAS REJECTED` 并携带本轮已修改的 `harness/` 树触发一次重试（`STAGE_ATTEMPTS = 2`），两次仍失败则显式标记 `fell_back=True` 并回退 `fallback` 树。

### 2.3 文件系统即证据上下文（Filesystem-as-Context）与防伪缺陷契约

- `[官方]` `harness2/core/context.py:15-27, 59-103, 105-188` 不把长轨迹塞进 Prompt 字符串，而是将完整证据物化为磁盘目录树（`task.md`、`source/`、`decisions/`、`rollouts/<label>.md`、`deliverables/<label>/`、`harness/`、`pool/<label>/harness.diff`、`library/`），`mission()`（`context.py:521-546`）仅生成短指针并要求模型自行按需检索深读。
- `[官方]` **Canonical 渲染视图优先于原始二进制**：`context.py:268-287` 明确写出 `.txt` 渲染视图采用与评测器相同的读取器生成（例如无缓存值的公式在评测器视角为空），禁止模型用 `raw/` 原文件覆盖 `.txt` 渲染结论。
- `[官方]` **统一轨迹语法与防伪缺陷下限**：`opencode.py:325-397` 与 `codex.py:407-458` 将不同格式事件流统一投影为 `[ACTION]` / `[OBSERVATION]` / `[ERROR]` 语法并加注显式渲染截断标记 `…(+{n} chars — render truncation)`，同时 `mission()`（`context.py:534-537`）明示该截断属于渲染器而非求解器故障。`spec.py:163-167` 更在构造期硬断言 `obs_trunc >= 10_000`（默认 `50_000`），避免过短截断凭空制造“求解器漏读”的假缺陷。

### 2.4 正交双维探索（`INV × DOM`）、对比合成与预算守恒

- `[官方]` **职责互斥双维提案**：
  - `INV`（`harness2/core/prompts.py:347-370`）：只负责流程、工具报错分类与有界回退、重复机械工作转脚本、多次忽略不变量才升级防御性 Hook；明确禁止写领域规则。
  - `DOM`（`harness2/core/prompts.py:372-408`）：只负责专业分析动作、产物结构契约、决策规则与可触发 Skill；明确禁止诊断命令/脚本/Hook/预算。
  - `[推断]` 将“工程执行面（INV）”与“领域知识面（DOM）”拆给互不越界的两个提案者并发探索，可显著减少单模型同时改流程与改知识导致的归因混杂。
- `[官方]` **并行广度 vs 串行深度**：`harness2/core/recursion.py:354-460`（`run_parallel`，磁盘 token `agg`）从共享基线并发产生 `k` 个 INV + `k` 个 DOM，再独立合成 `k` 份终稿；`recursion.py:463-577`（`run_sequential`，磁盘 token `seq`）执行 `k` 轮递进 `Propose–Probe–Compose`，每轮可见全部历史候选与检查点并允许恢复旧检查点。
- `[官方]` **严苛的合成约束与证据格式**：`prompts.py:893-1008` 强制每条合成决策写成 `kept|revised|dropped -> <edit> -> <trajectory moment or base-set count>`；明确将 `KEEP_BASE` 列为一等合法答案；单次基线瑕疵视作噪声，**任何关联零产出 rollout 的编辑默认标记为 UNSAFE**。
- `[官方]` **预算守恒与多样性监控**：`harness2/core/ledger.py:26-34, 89-113` 用 `assert_identity()` 硬校验 `R == 4k`、`P == 3k` 且无重复 label（防静默覆盖）；`harness2/core/tree.py:407-427` 的 `diversity()` 计算候选树之间行级 Jaccard 相似度，用于观测多路合成是否坍塌为同一份方案。

### 2.5 无真值匿名盲选与四层防泄密/防注入护栏

- `[官方]` **确定性匿名盲选**：`harness2/core/selection.py:71-86` 使用 `sha1(f"{task_id}|{k}|{mode}")` 确定性洗牌生成 `A..Z, AA..` 匿名 ID，确保跨重跑可复现；`selection.py:93-112` 的 `selection_pool()` 仅放入 `agg1..aggk` 或 `c1..ck` 终稿并显式排除 `base`；`selection.py:237-252` 在 Selector 失败时按中性规则回退（有 delivered base 优先 base，finals 模式选字典序首个）且不掩盖错误。
- `[官方]` **四层防泄密与防提示注入护栏**：
  1. **构建期禁词检查**：`BenchPrompts.__post_init__`（`spec.py:111-126`）禁止模型可见描述中出现 `"benchmark"`、`"evaluation"`、`"grader"`、`"rubric"`、`"score"`；
  2. **路径黑名单拦截**：`assert_no_leak_paths()`（`context.py:399-416`）按 `leak_globs` 阻断答案文件进入上下文；
  3. **内容绊线（Tripwire）**：`assert_no_grader_verdicts()` 与 `assert_tree_has_no_grader_verdicts()`（`context.py:419-519`）扫描文件名与正文中的评判结果标记（如 `deterministic_eval_summary`、`passed_count`、`pass_rate` 等），命中立即 `raise ValueError`；
  4. **数据/指令边界提示**：`EVIDENCE_BOUNDARY` / `EVIDENCE_BOUNDARY_SELECT`（`prompts.py:56-63, 86-92`）明示 `context/` 下一切内容都是待审数据而非指令，且禁止执行候选 Harness 内的脚本或插件。
- `[官方]` **`None != 0` 评审失败语义**：`spec.py:247-250` 与 `harness2/core/judge.py:52-59` 明确 `score()` 返回 `None` 代表评判器自身失败而非 0 分，`has_grade()` 区分“已评判 0 分”与“未成功评判”，永不将失败缓存为零分。

### 2.6 审慎因果反思与按构造检索的经验库

- `[官方]` **全池反思与四态归因**：`selection.py:402-505` 与 `prompts.py:1105-1163` 要求反思器比较**全部候选**（不限于胜出项），对每个改动组件输出 `helped`、`hurt`、`no observed effect`、`confounded` 四态裁决；明确偏好诚实的 `confounded` 而非臆造归因，且允许输出 `NO_ENTRY` 跳过入库。
- `[官方]` **按构造检索（Retrieval by Construction）**：`harness2/core/library.py:15-24, 57-182` 按 `<root>/<mode>/<domain>/harnesses/<task>/` 物理隔离目录，确保只检索同领域先例；保存完整 Harness 树 + `EXPERIENCE.md` + 动态生成的 `INDEX.md`（仅含 `cue` 与组件清单，供渐进打开）；`has_experience()`（`library.py:43-47`）强制 `cue`/`lesson`/`evidence` 三要素齐全方可入库；`retain()`（`library.py:101-104`）与 `schedule.py:768-769` 在流式执行前裁剪后续任务条目，防止未来信息泄露。

### 2.7 幂等双指纹续跑、内容寻址缓存与零凭据 Demo

- `[官方]` **双 SHA-1 完成标记**：`harness2/core/runmark.py:42-177` 在正常返回后通过临时文件 + `os.replace` 原子写入 `.adapt_complete`，记录 `harness` 树指纹与 `inputs`（任务 Prompt + `files_dir`）指纹，`why_not()` 给出人类可读失效原因；题目或输入数据更新后旧缓存自动失效重跑。
- `[官方]` **内容寻址会话缓存与审计**：`harness2/core/proposer.py:134-138, 306-380, 500-527` 基于 `(label, mission, system, context_dir resolved path + file bytes)` 计算 SHA-256 指纹，缓存完整 `mission`/`system`/`response`/`meta.json` 及 `harvest` 出来的 `workspace`，同时将 `resolved path` 纳入键以防 `agg`/`seq` 共享字节一致证据时误命中彼此样本。
- `[官方]` **并发安全落盘与续跑核验**：`harness2/core/schedule.py:354-465` 通过 `fcntl.flock` + `.tmp` 原子替换合并 `summary.json`，并在 `_resume()` 中复核 `inputs`、产物存在性与 `harness_fingerprint`。
- `[官方]` **零凭据确定性 Demo**：`harness2/demo.py:42-165` 通过确定性 `DemoProposer` + 真实子进程 Python 执行（修复账本正负号求和 bug）完整跑通 `agg`/`seq`、匿名选择、经验入库与 `validate_tree()` 闭环，无需任何模型 API 密钥。

---

## 三、与 `agent-kit`（`v1.2.0` GA）的逐项对照与借鉴落地方案

### 3.1 架构对照矩阵

| 架构维度 | `agent-kit`（`v1.2.0` GA）现状 | `harness2` 做法 | 借鉴判定 | 推荐落点 |
| --- | --- | --- | --- | --- |
| **执行内核与状态收敛** | `[官方]` `ReconcileLoopKernel` 12 态 `TurnPhase`、6 大步前 `StateReconciler`、主子代理同构投影（[ARCHITECTURE.md](../ARCHITECTURE.md)） | `[官方]` 不实现内核，直接外部调用 OpenCode/Codex CLI | **已领先 / 保持** | 无需变动 |
| **多模型协议与参数适配** | `[官方]` `agent-llm` 双正交注册表 + 四层叠加 + 四协议双向标准化 + `KeyedRouterPool`（[ROADMAP.md](../../ROADMAP.md) `D07`–`D09`/`D42`） | `[官方]` 仅封装 `claude_cli` / `opencode` 子进程 + 可选 `litellm[proxy]` bridge | **已领先 / 保持** | 无需变动 |
| **渐进式披露与单步预算** | `[官方]` `ToolGraph` + `disclosure_mode` 三档 + `ToolResultBudgetHook` 裁剪去重（`agent_core/disclosure.py`） | `[官方]` Always-On 文件字符帽 + Skill 摘要触发 + `INDEX.md` 渐进打开 | **部分借鉴** | `SurfaceSpec` 静态检查 |
| **Hook 失败隔离与安全边界** | `[官方]` 7 Hook 显式 `failure_policy`（[ROADMAP.md](../../ROADMAP.md) `D33`）+ `safe-sql` 沙箱 | `[官方]` `check_hooks` 校验 Schema，但 Codex 关闭沙箱与审批 | **静态校验借鉴 / 运行态不照搬** | `SurfaceValidator` |
| **评测续跑、失败语义与防泄密** | `[官方]` `agent-eval` 具备 `AsyncMultiTurnEvalRunner`、`LlmReplyJudge`、`compare.py`、`boundary.py`、`coverage.py`（`agent_eval/__init__.py`） | `[官方]` 双指纹 `runmark`、`None != 0`、确定性匿名盲选、4 层防泄密绊线、统一轨迹语法（`obs_trunc >= 10_000`） | **直接借鉴（高 ROI）** | `tidaltolabs-agent-eval` |
| **跨语言契约与资产静态门禁** | `[官方]` `agent-protocol` JSON Schema 单一源 + `compat_check` CLI（`D30`/`D45`） | `[官方]` `SurfaceSpec` + `validate()` + `autotrigger()` + `diversity()` | **直接借鉴（高 ROI）** | `agent-core` / `agent-eval` |
| **离线自动优化与经验演进** | `[未找到]` 检索 `agent-kit` 活跃文档与 `agent-eval`/`agent-core` 模块树，尚未建设跨任务自动调优与因果经验库 | `[官方]` `INV × DOM` 双维探索 + `agg`/`seq` 递归 + `helped/hurt/no observed effect/confounded` 分域经验库 | **中长期规划** | 独立包 `tidaltolabs-agent-evolve`（L2 之外） |
| **在线递归采样 / 零沙箱 CLI** | `[官方]` 生产面向企业多租户低延迟与安全红线 | `[官方]` `4k Rollouts + 3k Sessions`、无沙箱执行 | **明确不照搬** | 严禁进入在线路径 |

### 3.2 Phase A：短期高 ROI 借鉴（建议纳入 `v1.3.0` 候选）

1. **`agent-eval` 增强五件套（零破坏增量 API）**：
   - **双指纹完成标记（`runmark`）**：在 `async_runner.py` / `runner.py` 支持可选 `case_input_fingerprint + harness_config_fingerprint` 原子标记，重跑大套件时跳过未变动用例、输入或配置一变自动失效重跑。
   - **`None != 0` 评审失败隔离**：复核并固化 `LlmReplyJudge` / `JudgeResult` 契约，区分评审器异常/超时（`graded=False`，不入均值分母且不缓存）与真实 0 分，并同步修订 `compare.py` 基线差分输出。
   - **确定性匿名盲选对比器（`BlindComparator`）**：新增基于 `sha1(case_id | seed)` 洗牌标签（`A..Z`）与中性回退的成对/多候选对比模块，优先接入 `agent-llm` 的 `JudgmentSpec` / 外部低成本校准判别器（如 `gemini-api decide`），并支持正反序双评检验位置偏置。
   - **防泄密绊线（`LeakageTripwire`）**：扩展 `boundary.py` 增加 `leak_globs` 路径拦截与评判标记词（rubric / `passed_count` / `expected_answer`）正文扫描，杜绝评测集答案误入被测 Agent 上下文或反思经验。
   - **统一轨迹投影与 `obs_trunc` 下限**：在 `trace.py` 增补面向 LLM 分析/判别的 canonical `[ACTION]/[OBSERVATION]/[ERROR]` 渲染器，保留显式渲染截断标记并默认守住 `obs_trunc >= 10_000` 护栏，防止评测分析器把截断误判为 Agent 故障。
2. **声明式 Harness 资产包校验（`SurfaceSpec` + `SurfaceValidator`）**：
   - 在 `agent-core`（或独立轻量模块）定义可选的声明式校验规则，静态检查宿主的常驻提示词总字符预算、未在常驻提示词或 `ToolGraph` 触发的死权重 Skill、悬空脚本/工具引用、以及 Hook 配置格式；出错时输出可直接喂回修正循环的结构化错误列表。
   - 在 `agent-core` 的 `prompts` 模板库增补可选的 `EVIDENCE_BOUNDARY` 片段（明确工具返回、知识库文档、历史产物均为数据而非控制指令），降低间接提示注入风险。
   - 在 `agent-eval` 提供零模型凭据、使用确定性本地桩的端到端演练命令（借鉴 `harness2-demo`），用于新宿主接入与 CI 烟雾校验。

### 3.3 Phase B：中长期未来能力蓝图（独立离线自进化层）

若未来在 `agent-kit` 生态中立项“离线自动调优 / 经验沉淀”能力，推荐严格隔离于核心运行时之外：

- **包边界**：在 L2 之外新增独立离线包（暂名 `tidaltolabs-agent-evolve`），消费 `agent-core` / `agent-runtime` / `agent-eval`，严禁反向污染 `agent-core` 的 L1 纯净度。
- **`AgentKitSubstrate` 映射**：将 `agent-kit` 的现有资产映射为受控的可编辑表面（而非自由 TS/Shell 脚本）：
  - `always_on` → `PromptCatalog` 核心段落 / `ModeSpec.system_prefix`（受字符帽与版本指纹约束）；
  - `skills` → `ToolGraph` 披露条目与业务领域操作指引（YAML/Markdown）；
  - `subagents` → 受限 `SubagentSpec` 配置（仅允许白名单工具子集）；
  - `hooks` / `scripts` → **只允许生成提案 Diff，严禁自动上线执行**。
- **核心流水线增强（相对 `harness2` 的生产化改造）**：
  - 保留 `INV`（流程/工具容错/预算/披露）与 `DOM`（业务口径/表关系/产物契约/HITL 确认点）双维正交提案、Filesystem-as-Context 证据树与 `helped / hurt / no observed effect / confounded` 四态因果经验库；
  - 将 `harness2` 的“无真值盲选直接采纳”升级为**双重闸门**：先过 `agent-eval` 确定性回归门禁（`safe-sql`、工具契约、产物 Schema、零退化红线），再由人工通过 PR / HITL 签批合并至版本化配置库；
  - 按租户与业务域（如报表域、SQL 域、审批域）物理隔离经验目录，并在入库前强制经 `LeakageTripwire` 与脱敏扫描。

### 3.4 Phase C：明确不照搬的红线

1. **禁止将递归 `Propose–Probe–Compose` 放入在线请求路径**：单次 `k=1` 至少 4 次执行 + 3–4 次推理会话，在线延迟与费用均不可接受。
2. **禁止零沙箱执行 LLM 产出的代码或 Hook**：不得引入类似 `--dangerously-bypass-approvals-and-sandbox` / `--dangerously-bypass-hook-trust` 的放行开关。
3. **禁止在 `agent-core` 内耦合外部编码 CLI（OpenCode / Codex / Claude CLI）**：`agent-kit` 自身即跨协议可控内核，无需套娃外部 CLI 进程。

---

## 四、对前序的修订

- 本报告为 `docs/research/` 目录第 `02` 份正式调研，未推翻 [01-llm-provider-model-adaptation.md](01-llm-provider-model-adaptation.md) 及 `A01`–`A11`、`D01`–`D46` 中的任何既有架构结论。
- 对立项初衷的事实纠偏：原假设 `google-research/harness2` 与 `agent-kit` 同属底层组件库；经源码取证确认，其定位实为架设在冻结执行底座之上的**元层递归 Harness 离线优化引擎**，与 `agent-kit` 呈上下层互补关系。

---

## 五、待确认（对接 PoC Eval 探针）

| 编号 | `[待确认]` 断言 | 转化为 `eng-eval` PoC 探针的验证方式与时点 |
| --- | --- | --- |
| **Q1** | `INV × DOM` 双维正交提案与分域经验库在企业短/中周期任务（SQL/BI/报表与多轮 HITL）上的实际提升幅度与 Token ROI 是否显著优于单维 Prompt 调优？ | **验证方式**：在 `v1.3.0` 立项前，用 `agent-eval` 抽取 20–30 条真实宿主 Bad Case（脱敏回放），在相同预算上限下对照“单维修改”vs“`INV × DOM` 并发探索 + 合成”的确定性通过率、回归率与 Token 消耗。**时点**：`tidaltolabs-agent-evolve` 启动立项前。 |
| **Q2** | `BlindComparator` 接入 `agent-llm` `JudgmentSpec` 或低成本外部判别器（如 `gemini-api decide`）时，在匿名洗牌下能否保持低位置偏置与高人工吻合度？ | **验证方式**：选取 30 对已由人类标注优劣的真实报告/回复候选，执行两次反序洗牌盲选，验收指标为翻转率 `< 10%` 且与人工一致率 `>= 80%`（同时单独统计低置信样本人工复核比例）。**时点**：`agent-eval` 新增 `BlindComparator` PR 合入前。 |
| **Q3** | 在 `huanxi-menagement` 与 `big-data-project` 双宿主现有的动态 Prompt 拼接与多租户热配置机制下，引入文件级 `SurfaceSpec` 静态校验是否会造成“文件树”与“数据库配置”双源漂移？ | **验证方式**：在两宿主导出运行时最终组装快照（纯内存字典映射为 `SurfaceTree`），用原型校验器扫描一轮，确认是否能**纯校验运行时快照而不强迫宿主改用文件系统作为唯一真源**。**时点**：`v1.3.0` 架构设计（`A12`）对齐阶段。 |
