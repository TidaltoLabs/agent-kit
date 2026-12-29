---
title: 03 · Harness² 论文精读报告（arXiv:2610.14224）
type: research-report
status: completed
updated: 2026-12-29
related:
  - "[[02-google-harness2-architecture]]"
  - "[[ARCHITECTURE]]"
  - "[[ROADMAP]]"
---

# 03 · Harness² 论文精读报告（arXiv:2610.14224）

> 方法：完整精读原始论文 *Harness²: Recursive Agent Harnessing for an Open World*（[`arXiv:2610.14224v1`](https://arxiv.org/pdf/2610.14224)，37 页全文，含附录 A–H 与高清图表 Figure 6/7/8/10/11/12/13/14），并与前序开源仓源码调研 [02-google-harness2-architecture.md](02-google-harness2-architecture.md) 做交叉审计；数据快照日期 `2026-12-29`。

---

## 零、精读总评（30 秒核心结论）

- `[官方]` **论文元信息**：*Harness²: Recursive Agent Harnessing for an Open World*，作者 Ruiyao Xu（Northwestern University，Google Cloud AI Research 实习期间完成）、Yanfei Chen、Zhongying CuiZhu、Bhavana Dalvi Mishra、Yifei Ming、Han Yu、Rujun Han、Chen-Yu Lee、Tomas Pfister（p.1）；发布日期 `2026-10-09`（PDF 首页水印 `2026-10-12`），`arXiv:2610.14224v1 [cs.AI]`，共 37 页。
- **一句话穿透论文实质**：在**冻结模型权重**、**无 Ground-Truth Verifier** 的单趟任务流中，Harness² 通过**任务级对比递归（Propose–Probe–Compose）**与**元级经验库递归（Improvement Harness Library）**双层闭环，自动演化执行底座外围的 8 类文件化组件——本质上是把“资深工程师人工调优 Agent 脚手架”转化为受控的测试时/离线元搜索过程（§2, pp.3–7）。
- **四条最具工程含金量的核心发现**：
  1. **无真值盲改大概率是负优化**：无探针、无经验库直接改 Harness 时，WB-Code 分数从 `73.4` 暴跌至 `63.2`（`-10.2`，Figure 7 左，p.11）；单线试错的基线 Harness Scaling 在 12 组基准–配置组合中有 7 组低于 Base（§3.2, p.8）。必须靠「对比探针 + 职责分维 + 经验库」三件套兜底。
  2. **最值钱的组件是 `Skills (C6)` 与 `Scripts (C7)`，而非堆砌 `System Prompt`**：组件消融显示，从 `k=5` 终态 Harness（平均 `80.8`）中去掉 Skills 平均掉 `-5.3`（Web 掉 `-6.9`），去掉 Scripts 平均掉 `-3.7`（Office 暴跌 `-7.4`），而去掉整组 Prompt 组件仅掉 `-1.5`（Office 仅 `-0.3`）（Table 6, p.23）。
  3. **弱模型反超强模型暗含显著的强 Editor 蒸馏红利**：主表使用旗舰模型 Claude Opus 4.8 作为 Editor/Selector 时，GLM-5 在 WorkBuddy-Bench 平均暴涨 `+11.5`（`64.2 → 75.7`，Table 1, p.8），远高于同模型自举 `k=2` 时的 `+4.1`（`64.2 → 68.3`，Figure 8, p.11）。好消息是 Figure 12（p.24）证实**优化好的 Harness 具有强跨模型迁移性**：把为 Gemini 3.5 Flash 优化的 Harness 原样迁给 GLM-5，WB-Code 直接 `+17.3`（`58.5 → 75.8`）。
  4. **高算力开销与盲选尾部翻车划清了适用边界**：交付前全量 Token 消耗在 WB 达数百万至数千万、在 JobBench `k=5` 达约 100M+ 量级（Figure 6, p.10）；且匿名盲选在 9 个重点复盘的退化案例中最高单题暴跌 `-41` 分（Figure 14, p.26）。这进一步印证：**该范式只适合离线优化、强→弱蒸馏与异步高价值任务，绝不适合直接放进在线低延迟请求路径。**

---

## 一、问题定义与双层递归形式化（§1–§2）

### 1.1 开放世界 RSI 的两大痛点

- `[官方]` 论文指出，早期 Harness RSI 方法（如 Meta-Harness、AHE）依赖固定训练集、单元测试或验证反馈进行离线寻优，但部署到开放世界时面对两重障碍（§1, p.2）：
  1. **无真值验证器（No Ground-Truth Verifiers）**：新任务在设计阶段从未见过，测试时缺乏标注答案或可靠 Verifier 来判断某次 Harness 改动是对是错；
  2. **任务特化难以泛化（Poor Generalization Across Tasks）**：直接把上一题调优后的特化执行 Harness 滚雪球式继承给下一题，会在任务分布漂移时不断累积噪声。
- `[官方]` 因此论文提出核心命题：*Can recursive self-improvement improve both the current harness and how future harnesses are improved?*（p.2）。

### 1.2 八组件执行 Harness 模型

`[官方]` 论文在 AHE 的 7 组件分解基础上新增第 8 组件 `C8 Plugin`（循环内不可跳过），定义 $H = (c_1, \dots, c_8)$ 与冻结模型 $M$ 组合为 $A(\cdot; M, H)$（Figure 2, p.3；Table 5, p.22）：

| 所属分组 | 编号与组件 | 文件路径（OpenCode） | 激活时机 | 职责与核心约束 |
| --- | --- | --- | --- | --- |
| **Context construction**（上下文构造） | `C1 System prompt` | `systemprompt.md` | 每次调用（Always-On） | 角色与全局顶层流程 |
| **Context construction** | `C2 Guardrails` | `guardrails.md` | 每次调用（Always-On） | 与具体任务/工具无关的硬约束 |
| **Context construction** | `C3 Memory` | `LongTermMEMORY.md` | 每次调用（Always-On） | 跨任务可复用的领域持久事实（禁存单题事实） |
| **Context construction** | `C6 Skills` | `skills/<n>/SKILL.md` 及 `scripts/*` | 按需调用（`skill` 工具） | 专业多步流程，未调用时零上下文成本；必须有触发行 |
| **Tool interface**（工具接口） | `C4 Tool guidance` | `tool_descriptions/tool_guidance.md` | 每次调用（Always-On） | 何时及如何使用既有工具 |
| **Tool interface** | `C7 Scripts` | `scripts/<name>.py` | 按需经 Bash 运行 | 确定性提取、转换与校验逻辑，替代逐 Token 推理 |
| **Orchestration**（编排委派） | `C5 Subagents` | `sub_agents/<n>/AGENT.md` | 按需经 `task` 工具 | 独立上下文窗口的子代理（适合大输入小输出子任务） |
| **Middleware control**（中间件控制） | `C8 Plugin` | `plugin/<name>.ts` | 工具循环内（不可跳过） | 拦截工具调用与回合边界，强制执行而非靠提示词说教 |

### 1.3 双层递归数学形式化（Eq. 1–4）

```mermaid
flowchart TB
    Init["干净公共基线 H₀ (每道新题永远从 H₀ 启动)"] --> Ref["参考执行 e₀ ~ A(qₜ; M, H)"]
    Ref --> Prop["双维正交提案: INV (流程/工具) + DOM (领域/契约)"]
    Lib["元级经验库 Rₜ (分域完整树 + EXPERIENCE.md)"] -. "提供先例与教训" .-> Prop
    Prop --> Probe["同条件对照探针 (Probe)"]
    Probe --> Comp["证据合成 Composer (Eq. 1-3): agg 并行 / seq 串行"]
    Comp --> Sel["匿名盲选 (k>1) 得到 H★ₜ (k=1 跳过盲选)"]
    Sel --> Reflect["全池反思 Reflector: 四态归因 (helped/hurt/no effect/confounded)"]
    Reflect --> Update["更新 Rₜ₊₁ (Eq. 4) — 仅保留有对比证据支撑的经验"]
    Update -. "供下一题 qₜ₊₁ 参考" .-> Lib
```

- `[官方]` **单步对比改进操作（Eq. 1, p.4–5）**：令执行记录 $e = (\tau, y)$（轨迹 $\tau$ 与交付物 $y$），改进算子 $\Phi$ 接受任务 $q_t$、当前执行 Harness $H$、本地历史 $\mathcal{E}$ 与固定不变的元级改进 Harness $R_t$：

$$(H', e', \xi) = \Phi(q_t, H, \mathcal{E}; R_t)$$

  其中 $\xi$ 记录参考执行、候选 Harness 及探针、合成决策与新执行结果。
- `[官方]` **Parallel Recursion（并行广度，Eq. 2, p.5–6）**：采集 $k$ 次基线执行 $B$，独立提案并探测 $k$ 个 `INV` 与 $k$ 个 `DOM` 候选构成证据池 $P$，再由 $k$ 个独立 Composer 各自基于全池 $P$ 合成终态候选：

$$H'_j = \mathrm{Compose}_j(q_t, H, B, P; R_t), \quad j = 1, \dots, k$$

  （注：实现只做一代群体更新，$k$ 控制宽度而非代数。）
- `[官方]` **Sequential Recursion（串行深度，Eq. 3, p.6）**：从 $H^{(0)} = H_0$ 起串联 $k$ 轮对比改进，每轮可见累积历史 $\mathcal{E}^{(r-1)}$（允许回退至更早的检查点）：

$$(H^{(r)}, e^{(r)}, \xi^{(r)}) = \Phi(q_t, H^{(r-1)}, \mathcal{E}^{(r-1)}; R_t), \quad r = 1, \dots, k$$

- `[官方]` **Final Selection（p.6）**：$k > 1$ 时启动匿名 Selector 仅依据任务要求与原始材料比较渲染后交付物（不可见原 Harness、不可重新合成），$k = 1$ 时直接交付单步产物并跳过 Selector。
- `[官方]` **Harnessing-Level Recursion（元级经验更新，Eq. 4, p.6–7）**：对完整任务改进档案 $\mathcal{D}_t$ 进行反思后更新改进 Harness：

$$R_{t+1} = \mathrm{Update}(R_t, H_t^\star, \mathcal{D}_t)$$

  **关键不变量**：下一题 $q_{t+1}$ 依然从干净的公共基线 $H_0$ 开始，绝不自动继承 $H_t^\star$（p.4, p.7），彻底避免单题过拟合跨任务滚雪球污染。

### 1.4 在 28 个相关工作中的坐标定位（Table 4）

- `[官方]` 附录 A 与 Table 4（pp.17–19）按 `Object / Stage / Label / Streaming / Scaling / Improver Update` 六维对比了 28 个方法（含 DSPy、GEPA、ADAS、AFlow、Meta-Harness、AHE、DarwinX、HarnessX、ReasoningBank、Harness Scaling、TTHE、Evo-Harness、Adaptive AH、Continual Harness、HCL 等）。
- `[官方]` 在全部 28 个方法中，Harness² 是唯一同时满足 `Object=Harness`、`Stage=Online`、`Label=✗`（无即时/延迟外部正确率监督）、`Streaming=✓`（单趟流式且不重放历史已完成任务）、`Scaling=✓`、`Improver Update=✓` 的框架（p.19）。

---

## 二、实验设计与全景数据剖析（§3–§4 & Appendix B–E）

### 2.1 三大基准与实验设定

- `[官方]` 基准切分与评审模型（§3.1 & Appendix B, pp.7, 18–20）：
  - **WorkBuddy-Bench（WB）**：容器化执行，测试集取半量（Code 40 / Web 35 / Office 25），混合确定性隐藏测试与 LLM/VLM 评审（Gemini 3.5 Flash Judge）。
  - **JobBench（JB）**：65 个长流程职业任务，冻结 31/34 切分（报告 34 测试任务，7 职业域），由 Claude Opus 4.8 按加权 Rubric 判分。
  - **LAB（Harvey Legal Agent Benchmark）**：1,251 法律任务（24 执业域，含超 1M Token 案件），沿用 100 测试集 / 24 开发集切分，由 Claude Sonnet 4.6 判分，报告分项通过率 `Partial`。
- `[官方]` 执行与编辑角色（§3.1 & Appendix D.1–D.2, pp.7, 20–21）：冻结执行器为 Gemini 3.5 Flash 与 GLM-5（OpenCode 与 Codex）；默认 Editor/Selector 为 Claude Opus 4.8（OpenCode, high reasoning effort）。单次 rollout 上限 **200 轮模型调用 / 3,600 秒**。主表为 3 轮不同随机任务顺序的均值（括号内为 SD）；`Meta-Harness†` 唯一允许使用训练集/24 条 dev 集做离线搜索。

### 2.2 主实验全景数据（整理自 Table 1 & Table 2）

#### WorkBuddy-Bench 主结果（Table 1, p.8）

| 模型 / 底座 | 方法 | Code（#Steps） | Web（#Steps） | Office（#Steps） | Avg.（#Steps） |
| --- | --- | --- | --- | --- | --- |
| **Gemini 3.5 Flash / OpenCode** | Base | 73.4 ±3.6（29.6） | 69.9 ±4.2（19.2） | 74.0 ±2.2（27.3） | 72.4 ±0.9（25.4） |
| | ReasoningBank | 72.6 ±3.1（28.7） | 70.7 ±6.9（18.8） | 76.8 ±2.1（27.1） | 73.4 ±2.5（24.9） |
| | Meta-Harness† | 75.5 ±1.7（31.5） | 75.1 ±0.6（26.4） | 78.6 ±1.4（28.6） | 76.4 ±0.7（28.8） |
| | Harness Scaling | 74.0 ±1.1（26.1） | 74.0 ±1.9（16.6） | 77.9 ±1.3（24.3） | 75.3 ±0.7（22.3） |
| | **Harness² (`k=1`)** | **76.5** ±1.3（22.8） | **76.4** ±4.5（17.7） | **79.5** ±3.1（25.1） | **77.5** ±2.5（21.9） |
| | `+ Recursion (k=5)` | **+4.3**（-0.4） | **+1.9**（+0.4） | **+3.9**（-2.2） | **+3.3**（-0.8） |
| **Gemini 3.5 Flash / Codex** | Base | 74.0 ±1.7（31.8） | 72.5 ±1.2（22.6） | 77.0 ±2.2（30.6） | 74.5 ±1.6（28.3） |
| | Meta-Harness† | 74.6 ±3.3（33.5） | 67.8 ±1.5（22.1） | 77.6 ±1.6（30.1） | 73.3 ±0.8（28.6） |
| | Harness Scaling | 75.5 ±2.1（32.4） | 69.3 ±3.8（23.5） | 76.7 ±3.8（34.0） | 73.8 ±1.7（30.0） |
| | **Harness² (`k=1`)** | **79.4** ±3.6（26.6） | **74.7** ±3.8（19.5） | **78.5** ±2.4（25.6） | **77.5** ±2.0（23.9） |
| | `+ Recursion (k=5)` | **+1.6**（-2.0） | **+2.6**（0.0） | **+4.3**（+1.3） | **+2.9**（-0.2） |
| **GLM-5 / OpenCode** | Base | 58.4 ±5.2（19.2） | 59.2 ±6.9（9.2） | 75.1 ±3.2（12.0） | 64.2 ±1.4（13.5） |
| | ReasoningBank | 63.3 ±4.3（18.6） | 61.4 ±4.2（10.3） | 72.0 ±0.9（14.3） | 65.6 ±1.2（14.4） |
| | Meta-Harness† | 69.0 ±1.2（22.4） | 61.9 ±4.1（10.0） | 78.1 ±1.3（13.6） | 69.7 ±0.6（15.3） |
| | Harness Scaling | 60.3 ±2.6（16.0） | 63.4 ±2.2（9.0） | 79.8 ±3.0（12.8） | 67.8 ±1.3（12.6） |
| | **Harness² (`k=1`)** | **77.1** ±2.7（14.8） | **69.1** ±3.3（11.0） | **80.8** ±2.6（15.2） | **75.7** ±2.2（13.7） |
| | `+ Recursion (k=5)` | **+4.8**（-5.5） | **+5.3**（-0.2） | **+1.7**（-2.3） | **+3.9**（-2.7） |
| **GLM-5 / Codex** | Base | 56.8 ±2.7（28.5） | 59.6 ±1.0（18.0） | 76.9 ±2.4（23.4） | 64.4 ±1.2（23.3） |
| | Meta-Harness† | **76.8** ±1.9（33.0） | 67.8 ±4.1（24.7） | 77.9 ±2.8（31.4） | 74.2 ±1.6（29.7） |
| | **Harness² (`k=1`)** | 74.9 ±1.5（19.7） | **70.0** ±4.3（22.4） | **81.1** ±2.0（21.8） | **75.3** ±1.3（21.3） |
| | `+ Recursion (k=5)` | **+2.3**（-1.4） | **+3.3**（-2.5） | **+3.2**（+0.1） | **+3.0**（-1.3） |

#### JobBench 与 LAB 主结果（Table 2, p.9）

| 模型 / 底座 | 方法 | JobBench Score（#Steps） | LAB Partial（#Steps） |
| --- | --- | --- | --- |
| **Gemini 3.5 Flash / OpenCode** | Base | 31.5 ±1.1（63.6） | 79.9 ±0.6（29.0） |
| | ReasoningBank | 30.8 ±2.3（65.7） | 77.3 ±3.1（31.3） |
| | Meta-Harness† | 35.8 ±1.0（71.8） | 81.6 ±3.9（31.1） |
| | Harness Scaling | 32.9 ±3.1（64.5） | 78.9 ±4.3（31.4） |
| | **Harness² (`k=1`)** | **36.0** ±2.3（69.3） | **81.9** ±0.6（33.0） |
| | `+ Recursion (k=5)` | **+3.0**（-3.9） | **+2.6**（-1.7） |
| **Gemini 3.5 Flash / Codex** | Base | 33.9 ±2.6（53.6） | 71.6 ±1.3（49.8） |
| | Meta-Harness† | 34.8 ±1.6（57.4） | **76.5** ±2.1（56.7） |
| | Harness Scaling | 33.6 ±0.6（50.8） | 67.9 ±2.4（53.1） |
| | **Harness² (`k=1`)** | **35.3** ±3.5（54.5） | 75.6 ±4.5（44.2） |
| | `+ Recursion (k=5)` | **+4.2**（+1.2） | **+2.9**（+4.8） |
| **GLM-5 / OpenCode** | Base | 20.6 ±2.0（20.0） | 59.6 ±2.7（13.6） |
| | ReasoningBank | 20.7 ±1.2（21.4） | 71.3 ±1.3（15.3） |
| | Meta-Harness† | 20.9 ±2.3（20.1） | 60.0 ±1.1（14.0） |
| | Harness Scaling | 19.3 ±2.2（22.2） | 67.8 ±2.8（17.6） |
| | **Harness² (`k=1`)** | **24.2** ±0.9（23.6） | **71.4** ±2.9（15.8） |
| | `+ Recursion (k=5)` | **+4.2**（-0.5） | **+6.7**（+3.0） |
| **GLM-5 / Codex** | Base | 23.6 ±2.3（22.3） | 58.1 ±2.3（16.5） |
| | Meta-Harness† | 23.9 ±1.4（22.3） | 59.0 ±1.4（22.0） |
| | Harness Scaling | 17.5 ±3.3（22.8） | 63.7 ±2.8（24.3） |
| | **Harness² (`k=1`)** | **24.8** ±0.2（25.3） | **65.9** ±2.7（22.3） |
| | `+ Recursion (k=5)` | **+3.1**（+1.7） | **+4.8**（+4.4） |

> `[官方]` 注意：主表同时显示单步 `k=1` 时 `#Steps` 在 WB-Gemini 上反而下降（`25.4→21.9`），说明执行效率提高；而在 GLM-5 / JobBench / LAB 上往往小幅上升（增加盘点与自检动作）。

### 2.3 六大深度分析实证

#### ① Scaling 曲线：Parallel vs Sequential（Figure 5, pp.9–10）
- `[官方]` 在 WB-Code 与 WB-Office 上，`k=1 → 5` 期间 Parallel 与 Sequential 均单调提升；Parallel 从 `76.5 → 80.8`（Code）与 `79.5 → 83.4`（Office）。
- `[官方]` 两种递归在 `k=2` 时即已击败所有基线（ReasoningBank / Harness Scaling / Best-of-k）在 `k=5` 的成绩；`k=5` 时 Parallel 略优于 Sequential，而 `k=2` 时 Sequential 在 Code 略占优势。Harness Scaling 在 `k=2 → 3` 两个域均出现退化。

#### ② 算力-性能 Pareto 前沿（Figure 6, p.10）
- `[官方]` 统计交付前全部 Token（包含执行与改进阶段），Harness² 在 `k=1` 与 `k=5` 均落在经验 Pareto 前沿上；`Meta-Harness` 在两个基准上都消耗了比 Harness² `k=5` 更多的 Token 却拿到更低分数。
- `[推断]` 由 Figure 6 对数坐标轴目测数量级：**WorkBuddy-Bench** 单任务总算力在 `k=1` 约为 `3–4M tokens`、`k=5` 约为 `15–20M tokens`；**JobBench** 单任务总算力在 `k=1` 约为 `20–30M tokens`、`k=5` 高达约 `100–150M tokens`（约为 Base 单次执行算力的数十倍）。

#### ③ 双层消融：机制消融（Table 3）与组件消融（Table 6）

| 机制消融（`k=1`, Gemini 3.5 Flash / OpenCode，Table 3, p.10） | WorkBuddy Avg. | JobBench | 组件消融（`k=5`, 同样配置，Table 6, p.23） | Code | Web | Office | Avg. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Harness²（完整）** | **77.5** | **36.0** | **Harness²（完整）** | **80.8** | **78.3** | **83.4** | **80.8** |
| `w/o library` | 74.4（-3.1） | 34.2（-1.8） | `w/o prompt*`（合并 Prompt 组） | 78.8 | 76.0 | 83.1 | 79.3（-1.5） |
| `w/o scoping`（去掉 INV/DOM 分维） | 74.6（-2.9） | 32.3（-3.7） | `w/o skills`（`C6`） | 77.2 | 71.4 | 77.9 | 75.5（**-5.3**） |
| `w/o composition`（仅选优不合并） | 75.9（-1.6） | 34.1（-1.9） | `w/o scripts`（`C7`） | 79.3 | 76.0 | 76.0 | 77.1（**-3.7**） |

- `[官方]` 机制消融证明**经验库、分维提案、证据合成**缺一不可；尤其在长任务 JobBench 上去掉 `INV/DOM` 分维损失最大（`-3.7`）。
- `[官方]` 组件消融揭示了明确的 ROI 排序：**Skills 贡献最大（`-5.3`），Scripts 次之（`-3.7`，Office 单项 `-7.4`），Always-On Prompt 组最小（`-1.5`）**。不过作者亦严谨指出：该消融是从已优化树中移除组件复跑，不代表各组件增益严格可加。

#### ④ 元级经验库的无探针价值、跨基准迁移与复用形态（Figures 7, 10, 11）
- `[官方]` **无执行直接编辑（Figure 7 左, p.11）**：
  - 无库直改：WB-Code `73.4 → 63.2`（`-10.2`）、WB-Web `69.9 → 65.0`（`-4.9`）、WB-Office `74.0 → 77.1`；
  - 挂 `k=1` 经验库：`73.8 / 72.6 / 77.5`（恢复并略超 Base）；
  - 挂 `k=5` 经验库：`74.3 (+0.9) / 74.3 (+4.4) / 79.1 (+5.1)`——**哪怕完全省去测试时探针，高质量历史经验库本身就能直接带来净增益。**
- `[官方]` **跨基准迁移 JB → WB（Figure 7 右, p.11）**：将 JobBench 积累的库迁到 WB 的 `k=1` 流程，带来 Code `76.5 → 77.1 (+0.6)`、Web `76.4 → 76.9 (+0.5)`、Office `79.5 → 82.4 (+2.9)`。
- `[官方]` **留一法离线复跑 LOO（Figure 11, p.24）**：去掉每题自身入库条目后利用完整库复跑，WB `77.5 → 79.4 (+1.9)`、JB `36.0 → 37.7 (+1.7)`（注意作者声明其包含后续任务经验且含重复执行因素，不可视作在线增益估计）。
- `[官方]` **复用形态与修改落点（Figure 10, p.23–24）**：
  - 修改文件具备库溯源的比例：LAB 与 WB-office 为 `22%`，JobBench 为 `47%`；其中“原样复用 ≥50% 行”仅占 `2%–10%`（WB-code `6%`、WB-office `7%`、JobBench `10%`），绝大多数是 `5%–50%` 的适应性改编（adaptation）。
  - 修改落点集中于 **`C6 Skills` + `C7 Scripts`（合计占约半数）** 以及 `C2 Guardrails` / `C4 Tool guidance` / `C8 Plugin`：例如 `C6 Skills` 在五组上占比 `28%–38%`，`C7 Scripts` 最高 `27%`（JB），`C8 Plugin` 在 WB-web 达 `20%`、WB-code 达 `18%`。

#### ⑤ 同模型自举（Figure 8）与跨模型零修改迁移（Figure 12）

**Figure 8（p.11）：同模型同时担任 Executor 与 Editor（OpenCode, `k=2`）**：

| 执行器 = 编辑器 | WorkBuddy-Bench | JobBench | LAB |
| --- | --- | --- | --- |
| **GLM-5** | 64.2 → 68.3（**+4.1**） | 20.6 → 23.5（**+2.9**） | 59.6 → 73.3（**+13.7**） |
| **Gemini 3.5 Flash** | 72.4 → 78.3（**+5.9**） | 31.5 → 32.4（**+0.9**） | 79.9 → 81.6（**+1.7**） |
| **Gemini 3.7 Flash** | 78.3 → 80.4（**+2.1**） | 49.4 → 51.2（**+1.8**） | 85.5 → 89.1（**+3.6**） |
| **Claude Opus 4.8** | 76.6 → 80.7（**+4.1**） | 48.3 → 50.8（**+2.5**） | 81.2 → 85.6（**+4.4**） |
| **Claude Opus 5** | 78.9 → 82.2（**+3.3**） | 62.4 → 67.9（**+5.5**） | 86.7 → 89.7（**+3.0**） |

**Figure 12（p.24）：把 Gemini 3.5 Flash 优化好的 Harness 零修改迁移至其他模型（WB）**：
- `[官方]` **WB-code**：GLM-5 `58.5 → 75.8 (+17.3)`；Gemini 3.7 Flash `79.9 → 80.2 (+0.3)`；Claude Opus 4.8 `76.5 → 79.1 (+2.6)`。
- `[官方]` **WB-office**：GLM-5 `73.7 → 76.3 (+2.6)`；Gemini 3.7 Flash `78.8 → 85.2 (+6.4)`；Claude Opus 4.8 `83.4 → 84.5 (+1.1)`。

#### ⑥ 工具可靠性（Table 7）与商用固定 Harness 对比（Figure 13）
- `[官方]` **Table 7（p.25，`k=1`）**：工具报错率在三基准全部显著下降——WB `0.8% → 0.5%`（`↓37.5%`，调用 `20.0 → 17.8`）、JB `14.4% → 9.1%`（`↓36.8%`，调用 `27.4 → 32.8` ↑19.7%）、LAB `2.0% → 1.6%`（`↓20.0%`，调用 `20.8 → 25.2` ↑21.2%）。
- `[官方]` **Figure 13（p.25，WB，Gemini 3.5 Flash）**：没有一个商用固定 Harness 通吃三域——Code 上 Claude Code `76.2` > Codex `74.0` > OpenCode `73.4` > CodeBuddy `71.2`；Web 上 Codex `72.5` > Claude Code `71.2` > OpenCode `69.9` > CodeBuddy `68.7`；Office 上 Claude Code `78.5` > Codex `77.0` > OpenCode `74.0` > CodeBuddy `72.5`。Harness² 从 OpenCode 出发（`k=5`）达到 `80.8 / 78.3 / 83.4`，分别超出最强固定 Harness **`+4.6 / +5.8 / +4.9`** 分。

---

## 三、定性案例与九大失败模式解剖（§4 & Appendix E.6–E.7）

### 3.1 六个典型正向案例（“症状 → 最便宜有效组件杠杆”）

| 案例（图表/页码） | 基线失败症状 | 采纳的关键组件改动 | 分数跃迁 |
| --- | --- | --- | --- |
| **JB Producers**（Figure 9, p.12） | 跨文件未对账；写完未重开验收 | `C2 Guardrails` + `C6 Skill`（对账规则）+ `C7 verify_outputs.py`（检出公式空缓存）+ `C4 Tool guidance`（清理 `\$`/逗号） | `43.1 → 77.8`（**+34.7**） |
| **WB-Code Router**（Figure 15, p.27） | 把工具调用写成纯文本伪调用，回合空转结束 | 仅改 `C4 Tool guidance`（1,023 B）禁止伪调用文本 | `60.0 → 100.0`（**+40.0**） |
| **WB-Office Channel**（Figure 16, p.27） | 聚合粒度错；派生指标与路径不符 | `C6 Skill` 钉死粒度与公式 + `C2 Guardrails` 严守只读输入与输出形状 | `23.6 → 100.0`（**+76.4**） |
| **WB-Web Wizard**（Figure 17, p.28） | 首渲染后状态冻结；依赖外网资源 | `C6 Skill` 单源状态重算 + `C7 check_web_artifact.py` 检离线加载 + `C2 Guardrails` | `64.0 → 100.0`（**+36.0**） |
| **LAB Arbitration**（Figure 18, p.28） | 批注放在 Word 修订层，转纯文本后全丢 | `C6 Skill` 改用正文删除线/加粗内联标记 + `C2 Guardrails` 触发行 | `44.4 → 94.5`（**+50.1**） |
| **JB Social Science**（Figure 19, p.29） | Opus 5 自举：无限调研耗尽预算未落盘 | 全 8 组件，核心含 `C8 deliverable_watchdog.ts`（`tool.execute.after` 满 25 次未落盘即追加提醒）+ `C5 Subagent` + `C3 Memory` | `72.0 → 100.0`（**+28.0**） |

### 3.2 九大失败案例解剖（Figure 14, pp.25–26）

论文在附录 E.6 非常坦诚地复盘了 9 个退化案例，归为三大结构性根因：

| 根因类别 | 代表性案例与分数 | 暴露的系统性风险 |
| --- | --- | --- |
| **1. 盲选失灵**（`-28 ~ -41`） | WB-Code `blog_tags`（候选 `95/85/85/80/55`，盲选挑了看起来最简的 `55`，因引擎将列表占位符渲染为空：`96 → 55, -41`）；WB-Web `ui-state-rebuild`（4/5 候选满分，盲选挑中漏掉全局状态暴露规则的唯一失败者：`100 → 70, -30`）；LAB `transfer pricing`（盲选偏好局部全对的“高精度”候选，漏掉 57/77 条覆盖项：`54 → 26, -28`） | **无确定性测试护航的纯 LLM 盲选，容易被“表面简洁 / 局部无错”迷惑，系统性低估功能完整性与覆盖度。** |
| **2. 错误先验锁池与自证回音室**（`-2 ~ -11`） | WB-Code `header injection`（错把大小写敏感规则写成“禁止修复”，全 4 候选一起踩坑：`50 → 42, -8`）；WB-Code `validator cache`（错认 `id()` 缓存足够，且 **Skill 自带的检查脚本 3 次全报 PASS**：`75 → 64, -11`）；LAB `notice of deficiency`（写入“不建议主张额外 \$106,153”错置结论：`83 → 81, -2`） | **Editor 自写检验脚本无法推翻 Editor 自己的错误假设**（典型自证回音室）；错误先验一旦固化为规则就会锁死整个候选池。 |
| **3. 努力错配与外部噪声**（`-7 ~ -34`） | JB `court clerks`（花 85/132 步完美校验 33/33 个 PDF 表单字段，但评测不看该 PDF：`16 → 8, -8`）；WB-Web `particle boundary`（3 个 Judge 会话未返回判决被记为 0 分：`44 → 10, -34`）；JB `web administrators`（双峰二值条目采样波动：`31 → 24, -7`） | 缺乏优先级锚点时会陷入“做对了但没人要”；评测器崩溃若被计为 0 分将严重污染归因统计。 |

---

## 四、批判性审视：论文叙事 vs 源码实况交叉审计

结合前序 [02-google-harness2-architecture.md](02-google-harness2-architecture.md) 的源码直读，以下 5 个关键差异最易在只读论文时被忽略：

1. **Online Streaming 不等于在线低延迟服务**：论文将设置称作 `Online + Streaming`（Table 4, p.19），但附录 D.1（p.21）与源码 `core/spec.py:44` 显示单任务允许多达 `4k` 次重跑、单次超时 3,600 秒。真实含义是**按单趟任务流顺序异步自优化（不回头重跑历史题）**，绝不能误解为实时用户请求的在线 Serving 架构。
2. **主表存在强 Editor 蒸馏红利，不可全部归功于算法框架**：主表用 Claude Opus 4.8 当 Editor 优化 GLM-5（Table 1 WB `+11.5`），而 GLM-5 自举 `k=2` 仅 `+4.1`（Figure 8）。论文确实证明了无强 Editor 仍为正增益（Figure 8 全 15 格全绿），但主表最炸裂的涨幅明显叠加了“强 Editor → 弱 Executor”的能力迁移。
3. **Token 账本与实际成本还有隐藏尾巴**：Figure 6 暴露 JobBench `k=5` 达约 100M+ tokens/task；源码 `core/ledger.py:15-19` 明确只统计 `R=4k` Rollouts 与 `P=3k` 编辑会话，Selector 与 Reflector 的高成本会话记在账本之外（这在阅读论文算力陈述时必须留足余量）。
4. **自证回音室恰恰反证外部确定性 Eval 不可替代**：Figure 14 的 `validator cache` 案例（自写脚本连过 3 次依然错 4/11 隐藏测试）直接证明了无独立 Verifier 时的结构性天花板——正如论文 Appendix F（p.29）承认：*behavioral contrasts and model judgment do not guarantee correctness*。
5. **开源代码比论文正文多出几处极务实的防坑补丁**：源码中的 `tree.py:autotrigger()`（自动修补漏写触发行的 Skill）、`runmark.py`（`harness + inputs` 双 SHA-1 指纹续跑）、`judge.py:has_grade()`（`None != 0`，正是针对 Figure 14 中 WB-Web 判分器崩溃记 0 的工程修复），以及 `spec.py:163-167`（硬断言 `obs_trunc >= 10_000` 防截断伪缺陷），在论文正文中几乎没有着墨，却是最具落地复用价值的工程细节。

---

## 五、对 `agent-kit` 的二次印证与启示校准（对前序的修订）

本精读报告**未推翻** [02-google-harness2-architecture.md](02-google-harness2-architecture.md) 与 `A01`–`A11` / `D01`–`D46` 的任何结论，并在定量数据支撑下新增 **3 项关键优先级校准**：

1. **组件投资 ROI 优先级校准（来自 Table 6 & Figure 10）**：后续在 `agent-kit` 生态建设业务资产包或离线演进器时，优先顺序应明确为 **`可触发领域 Skill（配合 ToolGraph） > 确定性校验/转换 Script > 循环内防守型 Hook/Plugin > 常驻 System Prompt`**。把宝贵的上下文预算留给按需加载和代码级确定性检查，而不是无限拉长 `system_prefix`。
2. **强模型离线铸造 Harness → 轻量模型生产执行的高性价比蒸馏范式（来自 Table 1 & Figure 12）**：相比每轮都烧旗舰模型，企业级更有 ROI 的用法是用旗舰模型（配合 `agent-eval` 确定性测试集）离线打磨某个业务域（SQL/BI/报表/审批）的 Skill、校验脚本与 Guardrails，经审核上线后交给高性价比快模型（Flash / GLM 等）以低延迟、低单价稳定跑生产。
3. **防盲选翻车与防自证回音室的硬闸门（来自 Figure 14）**：未来若在 `agent-eval` 落地 `BlindComparator` 或建设 `tidaltolabs-agent-evolve`，必须坚持两条红线：① **确定性单测/Schema/覆盖度清单前置**于 LLM 盲选之前，杜绝“简洁空壳胜过完整答案”；② **严禁优化器自写自审的校验脚本充当上线门禁**，上线前必须通过独立的 `agent-eval` 套件与人工 PR/HITL 签批。

---

## 六、待确认（对接 PoC Eval 探针）

沿用 [02-google-harness2-architecture.md](02-google-harness2-architecture.md) 的 `Q1`–`Q3`，并基于论文 Table 1 & Figure 12 增补 `Q4`：

| 编号 | `[待确认]` 断言 | 转化为 `eng-eval` PoC 探针的验证方式与时点 |
| --- | --- | --- |
| **Q4** | 用旗舰模型离线为 `agent-kit` 业务宿主（如报表/SQL 场景）锻造领域 `Skill + 确定性校验 Script + Guardrails` 后，零修改迁移给轻量生产模型执行，能否复现类似 Figure 12 的显著提分并实现净成本下降？ | **验证方式**：在 `agent-eval` 中抽取 15–20 条真实业务宿主任务（保留完整脱敏输入与确定性验收脚本），对比“轻量模型 + 原生 Prompt” vs “轻量模型 + 旗舰模型离线迭代并经人工核验的 Skill/Script”的通过率、工具报错率、平均步数与单次请求成本。**时点**：`v1.3.0` Phase A 落地后、`agent-evolve` 正式立项前。 |
