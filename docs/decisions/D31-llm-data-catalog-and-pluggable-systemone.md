---
title: D31 · agent-llm 声明式模型数据目录外置与 SystemOne 插件化降格
type: decision
status: accepted
decision_id: D31
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
---

# D31 · `agent-llm` 声明式模型数据目录外置与 `SystemOne` 插件化降格

## 一、背景

`R01` 审计发现 `agent-llm` 将 16 个 `ProviderPreset`、63 条 `ModelCapability` 与 1,048 行装配逻辑全部硬编码在 Python 源码中（2,350 行），且因 `context_window` 仅 `exact` 匹配导致所有带日期后缀的真实主流模型（如 `claude-sonnet-4-5-20250929`、`gpt-4o-2024-11-20`）全部塌陷至 32K 窗口；同时把内部私有 `/v1/systemone` 协议升格为 `LlmRouter` 核心耦合的一等公民，污染了通用模型网关层的纯粹性。

## 二、选项

| 选项 | 优点 | 缺点 |
| --- | --- | --- |
| **A. 继续在 Python 文件中维护静态模型表与内置 `SystemOneAdapter`** | 无需数据文件加载器与注册变更 | 每次模型发新版本都得改源码发包；私有协议永久绑死通用 L0 模型库 |
| **B. 抽离声明式 JSON 数据目录（内嵌包数据 + 外部热覆盖 + 去日期后缀前缀匹配），并将 `SystemOneAdapter` 降格为经 `WireApiRegistry` 显式注册的可插拔适配器** | 数据与代码解耦、宿主可零发包热更新模型表、主流带日期模型精准命中窗口、L0 恢复纯四协议通用定位 | 需维护 JSON Schema 校验与打包 `package-data`；使用 `systemone` 的宿主需显式注册适配器 |

## 三、决定

采用**选项 B**：将内置预设与模型能力抽离为 `agent_llm/data/{presets,capabilities}.json` 声明式目录并支持精确名 + 日期后缀规范化前缀匹配与外部覆盖文件；`SystemOneAdapter` 从默认硬耦合中解耦为独立可选模块 `tidaltolabs.agent_llm.extras.systemone`（或经 `WireApiRegistry.register_decision(...)` 显式挂载），`handoff.py` 清除硬编码中文降级文案改走可配置 `HandoffPolicy`。

## 四、理由

1. 对标 `pi-ai` 的成功经验，模型目录是高频变化的数据资产，不应与请求装配管线代码缠在一起；
2. 模型厂商普遍使用带日期/预览后缀的真实 Model ID，仅靠 `exact` 匹配在真实生产环境等同于功能失效；
3. 通用开源 L0 模型库不应把单一组织的私有 `/v1/systemone` 协议强绑定在核心路由的默认初始化路径里。

## 五、放弃的代价

| 放弃的 | 代价 |
| --- | --- |
| `LlmRouter` 开箱默认静默注册私有 `systemone` 协议 | 依赖私有 SystemOne 服务的宿主需在初始化 `LlmRouter` 时多写一行注册调用 |
| 全 Python 常量静态字面量编写模型条目 | 需通过单测校验 JSON 目录文件字段合法性并确保 wheel 正确打包数据文件 |

## 六、何时可能推翻

| 条件 | 推翻什么 |
| --- | --- |
| 外部开源模型元数据标准（如 models.dev / OpenRouter catalogue）稳定且需全自动拉取 | 在 `data/` 上层增加离线同步脚本自动生成 `capabilities.json` |

## 七、对文档的影响

| 文档 | 变更 |
| --- | --- |
| `docs/architecture/A09-*.md` | 固化为约束 `C67`（同步在 `A03` 追加 `v1.1` 校准说明或指针） |
| `docs/milestones/M29-l0-schema-llm-sql-purify.md` | 细化目录外置、前缀匹配与四协议 Bug 修复交付物 |
| `docs/MIGRATION.md` | 记录 `SystemOneAdapter` 显式注册迁移示例 |
