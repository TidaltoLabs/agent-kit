---
title: D50 · 有限可读代码白名单与声明式资产静态校验门禁
type: decision
status: accepted
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
---

# D50 · 有限可读代码白名单与声明式资产静态校验门禁

## 一、背景

`google-research/harness2` 源码验证表明，放任优化器接触无关目录会导致 Token 浪费用在噪音上、产生越界编辑甚至误读答案文件；同时 LLM 在编辑多组件资产时极易出现三大高频失误：常驻提示词无限膨胀、新建 Skill 忘写触发锚点沦为死权重、以及幻觉引用不存在的工具或脚本。在 `huanxi-menagement` 与 `big-data-project` 这类数万至数十万行代码的工程中，必须收紧优化器的代码视野并建立上线前静态门禁。

## 二、选项

- **选项 A：开放整个业务仓库给优化器自由搜索读取**（依靠 Prompt 约束它不要乱看乱改）。
- **选项 B：完全不给任何代码视野，只喂对话日志**（盲猜工具签名与拦截条件）。
- **选项 C：三层受控视野（自动导出精简契约摘要 + `read_allowlist` 有限可读白名单 + `editable_surface` 可编辑面）配合 `SurfaceValidator` 与 `LeakageTripwire` 静态硬门禁**。

## 三、决定

选择 **选项 C**：通过不可变 `SurfaceSpec` 显式声明有限可读白名单与可编辑表面，优先提供由 `ToolRegistry` 自动生成的工具/模式契约摘要；任何进入优化器上下文的文件、待入库经验与候选 Checkpoint 都必须通过 `SurfaceValidator` 与 `LeakageTripwire` 硬校验。

## 四、理由

1. **大幅提升信噪比并压缩 Token 成本**：屏蔽前端、网关、迁移脚本与无关业务 CRUD 后，优化器只看到真正影响 Agent 决策的契约与少量守卫源码，诊断精准度更高、费用大幅降低。
2. **纵深防越权与防泄密**：路径逃逸拦截、只读白名单、不可放宽权限上限（`max_risk_ceiling`）与评判/敏感标记词扫描形成机器可验证的安全边界，不依赖 LLM 自觉遵守 Prompt。
3. **错误即自愈反馈**：复用 `harness2` 实战验证有效的“一次性汇总全部可操作校验错误喂回重试”机制，显著提升提案有效率。

## 五、放弃的代价

1. 宿主首次接入时需花少量时间盘点并声明 `read_allowlist`、`editable_surface` 与 `frozen_tools`。
2. 当某项问题根因恰好落在 `read_allowlist` 之外的底层服务 Bug 时，优化器无法直接定位该 Bug，只能报告“建议人工排查底层实现”（这反而是符合边界预期的安全行为）。

## 六、推翻与止损条件

- **技术推翻条件**：若连续 3 轮真实宿主诊断中，有 `>= 40%` 的有效根因因文件不在 `read_allowlist` 内而无法被定位，则应按需扩充该宿主白名单（严禁因此放开全仓无界读取或包含密钥/ORM/鉴权目录）。
- **止损条件（Kill Criteria）**：若某宿主 `SurfaceValidator` 误报率导致超过 `30%` 的合法提案被迫重试或失败，则须复核校验规则并放宽非安全类启发式警告（降级为 warning），保留安全/路径/预算/泄密四类硬阻断不变。

## 七、对文档与 Eval 的影响

- 架构规格：`A12`（约束 `C86`、`C87`）
- 里程碑：`M45`、`M47`、`M48`
- Eval 守卫：`SurfaceValidator` 越权/超预算/死权重 Skill/悬空引用单测与 `LeakageTripwire` 拦截单测
