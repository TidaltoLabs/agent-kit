---
title: 决策记录索引
type: decision-index
status: active
updated: 2026-12-29
---

# 架构决策索引（ADR）

> 历史决策 `D01`–`D28` 的摘要索引维护在 [ROADMAP.md](../../ROADMAP.md) §二（`D41`–`D46` 详表归档于 [A11](../architecture/A11-v1-2-dx-and-hardening.md) 与 `ROADMAP.md` §二）；自 `v1.1.0-rc.1` 起，涉及显著取舍代价、Breaking Cleanup 或推翻既有策略的重大决策，统一按 `eng-decision` 七段结构独立成文并在此归档。

| 编号 | 决策主题 | 状态 | 关联架构 / 里程碑 | 入口 |
| --- | --- | --- | --- | --- |
| **D29** | `v1.1.0` 受控 Breaking Cleanup 与清零 `1.0` 四大垫片及冗余胶水 | `accepted` | `A09` / `M29`–`M33` | [D29-v1-1-breaking-cleanup-policy.md](D29-v1-1-breaking-cleanup-policy.md) |
| **D30** | `agent-protocol` 单一 JSON Schema 事实源、移除 `isEmptyDefault` 与 L0 去 BI 化 | `accepted` | `A09` (`C66`) / `M29` | [D30-protocol-single-schema-source.md](D30-protocol-single-schema-source.md) |
| **D31** | `agent-llm` 声明式模型数据目录外置与 `SystemOne` 降格为可插拔适配器 | `accepted` | `A09` (`C67`) / `M29` | [D31-llm-data-catalog-and-pluggable-systemone.md](D31-llm-data-catalog-and-pluggable-systemone.md) |
| **D32** | `safe-sql` 回归纯 SQL 安全原语与 `agent-plugins` 分层去抽屉化 | `accepted` | `A09` (`C68`/`C75`) / `M29`, `M32` | [D32-safesql-purity-and-plugins-layering.md](D32-safesql-purity-and-plugins-layering.md) |
| **D33** | `agent-core` 正交子状态收敛、`ExecutionProfile` 去开关汤与 `PromptCatalog` 国际化 | `accepted` | `A09` (`C69`–`C71`) / `M30` | [D33-core-substate-profile-and-i18n.md](D33-core-substate-profile-and-i18n.md) |
| **D34** | `agent-runtime` 两层正交收口（砍除 `AgentSessionService`）与显式窄端口 | `accepted` | `A09` (`C72`–`C73`) / `M31` | [D34-runtime-two-layer-and-explicit-ports.md](D34-runtime-two-layer-and-explicit-ports.md) |
| **D35** | `agent-web-core` 控制器自动联动、受鉴权通用请求与 `streamRun` 强边界容错 | `accepted` | `A09` (`C74`) / `M31`, `M32` | [D35-webcore-controller-cohesion-and-auth.md](D35-webcore-controller-cohesion-and-auth.md) |
| **D36** | 真实基础设施（Redis/Lua + PostgreSQL + 真 SQL）、4 协议 VCR 与对抗属性测试硬门禁 | `accepted` | `A09` (`C76`) / `M33` | [D36-real-infra-vcr-and-property-testing.md](D36-real-infra-vcr-and-property-testing.md) |
| **D37** | 执行方案 B：`v1.1.0-rc.1` 发版前一次性清零 `R03` 全部 7 项跨仓 P0 断链 | `accepted` | `A10` (`C77`–`C81`) / `M34`–`M37` | [D37-redteam-b-cross-repo-p0-closure.md](D37-redteam-b-cross-repo-p0-closure.md) |
| **D38** | 低价值代码清零、上帝文件拆分与 SQL 词法单一源策略 | `accepted` | `A10` (`C82`) / `M34`–`M36` | [D38-low-value-code-and-god-file-slimming.md](D38-low-value-code-and-god-file-slimming.md) |
| **D39** | 判别联合类型、不可变契约与安全优先执行序 | `accepted` | `A10` (`C80`/`C83`) / `M34`–`M35` | [D39-contract-discriminated-union-and-immutability.md](D39-contract-discriminated-union-and-immutability.md) |
| **D40** | 真跨仓 E2E 硬门禁与多 Pod 生产红线防护 | `accepted` | `A10` (`C83`–`C84`) / `M36`–`M37` | [D40-cross-repo-e2e-and-production-redlines.md](D40-cross-repo-e2e-and-production-redlines.md) |
| **D47** | Code Spine 与可存储 Checkpoint 分层及静态冷更新优先策略 | `accepted` | `A12` (`C85`/`C86`/`C88`) / `M44`–`M46`, `M49` | [D47-code-spine-vs-checkpoint-bundle-and-static-first.md](D47-code-spine-vs-checkpoint-bundle-and-static-first.md) |
| **D48** | 双 Git 物理隔离、工作 Git 按代归零与跨代经验库持久化 | `accepted` | `A12` (`C91`) / `M48`, `M50` | [D48-dual-git-epoch-reset-and-persistent-library.md](D48-dual-git-epoch-reset-and-persistent-library.md) |
| **D49** | 差分镜像同源部署、内部 REST 解耦与探针写副作用硬熔断 | `accepted` | `A12` (`C90`/`C94`) / `M45`, `M48`–`M50` | [D49-differential-image-rest-and-shadow-write-isolation.md](D49-differential-image-rest-and-shadow-write-isolation.md) |
| **D50** | 有限可读代码白名单与声明式资产静态校验门禁 | `accepted` | `A12` (`C86`/`C87`) / `M45`, `M47`, `M48` | [D50-bounded-read-surface-and-static-validator.md](D50-bounded-read-surface-and-static-validator.md) |
| **D51** | `tidaltolabs-agent-evolve` 独立子仓库（第 9 子仓）归属与无表端口设计 | `accepted` | `A12` (`C88`/`C93`) / `M46`–`M50` | [D51-agent-evolve-package-placement-and-tableless-ports.md](D51-agent-evolve-package-placement-and-tableless-ports.md) |
| **D52** | 三集防过拟合门禁、人工签批闭环与自包含可下载归档包 | `accepted` | `A12` (`C89`/`C92`/`C94`) / `M46`–`M50` | [D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md](D52-three-set-eval-gate-human-signoff-and-downloadable-archive.md) |
