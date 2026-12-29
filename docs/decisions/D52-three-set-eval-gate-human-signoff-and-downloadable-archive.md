---
title: D52 · 三集防过拟合门禁、人工签批闭环与自包含可下载归档包
type: decision
status: accepted
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
---

# D52 · 三集防过拟合门禁、人工签批闭环与自包含可下载归档包

## 一、背景

精读 Harness² 论文 [03-harness2-paper-deep-reading.md](../research/03-harness2-paper-deep-reading.md) 附录 E.6（Figure 14）揭示了无外部真值自优化的三大翻车模式：纯 LLM 盲选偏爱“表面简洁”导致单题暴跌 `-41` 分、自写校验脚本陷入自证回音室（连报 3 次 PASS 仍错 4/11 隐藏测试），以及判分器崩溃被误记 0 分污染归因。同时，真实生产系统要求每个收敛节点都能被人类直观判断是否收敛、可审计、可一键下载并安全应用到业务仓。

## 二、选项

- **选项 A：沿用论文原版无真值盲选直接晋升**（不设隐藏 Holdout 与人工签批）。
- **选项 B：只跑针对当前 Bad Case 的诊断集，通过即晋升**。
- **选项 C：强确定性三集门禁（诊断集 + 全量历史回归集 0 退化 + 隐藏 Holdout 集）+ 失败语义 `None != 0` + 人工核验签批 + 自包含 `.tar.gz` 归档包**。

## 三、决定

选择 **选项 C**：所有候选 Checkpoint 必须依次通过 `SurfaceValidator` 与 `ThreeSetGate`（诊断集达标、回归集 0 退化、Holdout 不低于基线容差），并保持 `None != 0` 评审失败隔离与双指纹续跑；达标后生成统一规范的 `.tar.gz` 可下载归档包，推入后台可观测台等待人工签批（Approve/Reject 均留痕，驳回批注回流经验库）。

## 四、理由

1. **量化区分真收敛与过拟合**：诊断集、回归集、Holdout 三线同图展示，能一眼揪出“修好了特例却弄坏老能力或泛化失效”的过拟合候选。
2. **终结自证回音室**：外部确定性规则与黄金集前置在 LLM 盲选（`BlindComparator`）之前，禁止优化器自写的检查脚本充当最终上线门禁。
3. **打通冷/热双交付路径**：统一的自包含 `.tar.gz` 归档包（含 `manifest.json`、`surface/`、`patches/`、`eval_report.json`、`EVIDENCE.md`、`checksums.sha256`）同时满足冷更新下载应用（`git apply`）、离线审计归档和未来热更导入。

## 五、放弃的代价

1. 每次演进周期需额外维护并消耗算力运行回归集与 Holdout 集，单次后台演进耗时增加。
2. 人工签批节点意味着从“机器收敛完成”到“真正影响线上用户”之间存在人工评审延迟（与 `D47` 一致，属于换取企业安全性的合理取舍）。

## 六、推翻与止损条件

- **技术推翻条件**：若 `M49` 中 `Q2` 探针测出 `BlindComparator` 两次反序洗牌翻转率 `>= 10%` 或与人工一致率 `< 80%`，则禁止将 `BlindComparator` 用于自动筛选排序，仅保留确定性指标与人工盲审。
- **止损条件（Kill Criteria）**：若 Holdout 集长期无法与诊断集解耦（样本泄露或规模 `< 10` 条导致方差过大无法判别过拟合），必须在启用自动晋升建议前暂停 `ThreeSetGate` 自动放行并补充脱敏独立样本至阈值以上。

## 七、对文档与 Eval 的影响

- 架构规格：`A12`（约束 `C89`、`C92`、`C94`）
- 里程碑：`M46`、`M47`、`M48`、`M49`、`M50`
- Eval 守卫：三集门禁阻断回归/过拟合单测、`None != 0` 隔离单测、`BlindComparator` 一致性探针与 `.tar.gz` TarSlip/SHA-256/`git apply` 回归
