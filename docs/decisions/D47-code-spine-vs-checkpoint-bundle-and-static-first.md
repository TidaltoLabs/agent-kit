---
title: D47 · Code Spine 与可存储 Checkpoint 分层及静态冷更新优先策略
type: decision
status: accepted
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
---

# D47 · Code Spine 与可存储 Checkpoint 分层及静态冷更新优先策略

## 一、背景

在引入 Harness² 演进机制并筹划可存储 Checkpoint、超管灰度与热更能力时，需确定“哪些内容可以数据化热更、哪些必须留在代码仓冷更新”，并评估对 `huanxi-menagement` 与 `big-data-project` 两个真实垂类宿主的真实 ROI。盘点发现两宿主的核心工具集（封闭业务工具、权限硬隔离、审批流）几乎不变，而高频收敛点同时包含纯声明式资产（Prompt、Skill、词表、阈值）与大量确定性 Python 守卫代码（如 `ai_orchestrator_hooks.py`、`ai_intent_guard.py`、`tool_guard.py`）。

## 二、选项

- **选项 A：全量资产入库热更新**（连同生成的 Python 脚本与 Hook 一并存 DB 动态加载执行）。
- **选项 B：双层分离 + 无表接口 + 静态冷更新优先**（将系统切为不可热更的 Code Spine 与纯声明式 Data Bundle；`agent-runtime` 只定义无表端口并默认内置静态目录实现，先跑通冷更新闭环，按需再接宿主 DB 实现灰度热更）。
- **选项 C：维持现状，继续纯手工分散硬编码调优**（不建立 Checkpoint 版本契约与静态校验）。

## 三、决定

选择 **选项 B**：严守 Code Spine（工具实现、权限上限、Hook 代码）与 Data Bundle（Prompt、Guardrails、Skills、词表 Overlay、安全预算与参数化 Hook 配置）的硬边界；默认采用静态 Checkpoint 资产与代码级冷更新，同时预留无表端口供后续平滑切换热更与超管灰度。

## 四、理由

1. **避免双源漂移与高危热执行**：纯文本/阈值热更若与仍需发版的守卫代码割裂，会形成“一半在 Git、一半在 DB”的双源状态；动态加载 LLM 生成代码则会引入 RCE、死循环与多租户安全风险。
2. **覆盖 100% 真实收敛点**：静态冷更新模式下，同一份 Checkpoint 交付物既可包含声明式资产更新，也可附带代码级 `.patch` 守卫建议，经人工 Review 一次性原子合入发版。
3. **零返工演进路径**：将端口抽象先行落入无表微内核后，未来业务真出现“运营高频改词表/Prompt 或超管实时 A/B”诉求时，宿主只需替换 `CheckpointStore` 实现即可激活热更与灰度。

## 五、放弃的代价

1. 在宿主接入自定义持久化 `CheckpointStore` 之前，声明式 Prompt/Skill 改动仍需经过一次发版流程（冷更新），无法即时秒级生效。
2. 宿主需配合维护一份声明式资产映射与 `SurfaceSpec`，初期增加少量结构整理成本。

## 六、推翻与止损条件

- **技术推翻条件**：若未来在某垂类宿主连续 2 个月内纯声明式资产变更频率达到 `>= 5 次/周` 且发版审批成为明确瓶颈，则立即推进宿主接入 PG/Redis `CheckpointStore` 开启灰度热更（不改变 `D47` 的 Code Spine 硬边界）。
- **止损条件（Kill Criteria）**：在 `M49` 真实宿主 PoC 验证中，若收口静态 Checkpoint 契约带来的维护工时明显高于直接手工维护，且跨 15–20 条真实任务未带来可观测的协作效率或质量改善，则冻结热更路线，仅保留 `agent-eval` 门禁增强与 `SurfaceValidator` 静态检查。

## 七、对文档与 Eval 的影响

- 架构规格：`A12`（约束 `C85`、`C86`、`C88`）
- 里程碑：`M44`、`M45`、`M46`、`M49`
- Eval 守卫：黄金夹具零 diff 回归、`SurfaceValidator` 越权放宽拦截单测与 `M49` PoC ROI 评估
