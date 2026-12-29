---
title: 研究索引
type: research-index
status: active
updated: 2026-12-29
---

# 调研索引

本目录沉淀 `TidaltoLabs/agent-kit` 的外部开源与官方平台一手调研结论，遵循四档来源标注（`[官方]` / `[推断]` / `[待确认]` / `[未找到]`），为架构决策（`D<NN>`）与架构规格（`A<N>`）提供可追溯的证据输入。

| 编号 | 文档 | 阶段 | 状态 | 一句话结论 |
| --- | --- | --- | --- | --- |
| `01` | [01-llm-provider-model-adaptation.md](01-llm-provider-model-adaptation.md) | `v1.0.0-beta.5` (`M10`) | `completed` | 收敛 `pi-ai` 原子 `Compat` 画像、`zcode` 网关预设、`DSH` 重放校验与 `LiteLLM` 参数白名单/微钩子，建立「双正交注册表 + 4 层叠加 + 统一五步装配 + 协议原生兜底」方案 |
| `02` | [02-google-harness2-architecture.md](02-google-harness2-architecture.md) | `v1.2.0 GA` 后专项调研（`v1.3.0+` 预研） | `completed` | `harness2` 实为架设在冻结执行底座之上的元层递归 Harness 离线优化引擎（与 `agent-kit` 上下互补）；短期高 ROI 借鉴落于 `agent-eval` 五件套与 `SurfaceSpec` 静态校验，中长期独立建设 `agent-evolve` 并严禁在线递归与零沙箱执行 |
| `03` | [03-harness2-paper-deep-reading.md](03-harness2-paper-deep-reading.md) | `v1.2.0 GA` 后论文精读（与 `02` 配套） | `completed` | 精读 `arXiv:2610.14224v1` 全文 37 页并与源码交叉审计：证实 `Skills (C6)`/`Scripts (C7)` 收益远高于堆 `Prompt`、强模型离线锻造 Harness 迁给弱模型极具 ROI，同时暴露无真值盲选尾部翻车（最高 `-41`）、自证回音室与百兆 Token 算力墙 |
