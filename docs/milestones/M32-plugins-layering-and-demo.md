---
title: M32 · 插件分层去抽屉化、安全/Excel 根治与 Demo 标杆化
type: milestone
status: pending
milestone: M32
version_range: 1.1.0rc1 / 1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D32-safesql-purity-and-plugins-layering]]"
  - "[[D35-webcore-controller-cohesion-and-auth]]"
---

# M32 · 插件分层去抽屉化、安全/Excel 根治与 Demo 标杆化（`1.1.0rc1` / `1.1.0-rc.1`）

> **依赖**：`M32a`（`agent-plugins` + `agent-eval`）依赖 `M29`、`M30`、`M31a`；`M32b`（`agent-web-demo`）依赖 `M31b`。**并行批次**：`1.1 · Wave 3`（`M32a` 与 `M32b` 可并行）。

---

## 一、目标

把 `agent-plugins` 从“企业 ChatBI 杂物抽屉”重塑为清晰分层、标准可发现、强配置对象的插件生态，同时清零 Safety/Gateway 策略镜像反转、Excel 全局 `ORDER BY` 破坏/满额全表扫/公式注入、HITL `max_revisions` 竞态与敏感载荷泄漏、Report 7 遍重复解析等全部 P0/P1 缺陷；同步让 `agent-web-demo` 借 `M31b` 控制器联动删减 40%+ 胶水、落地真实 Blob PDF 下载、安全 HTML 净化、多轮历史渲染与远端错误态闭环。

---

## 二、非目标

- ❌ **不在 `v1.1.0` 将垂直交付插件拆为新 Git 子仓**：继续在 `repos/agent-plugins` 内部做好清晰物理子包分层与 `entry_points` 契约，为 `v2.0` 独立发仓做好零耦合准备（见 `D32`）；
- ❌ **不在 `agent-web-demo` 封装通用 UI 组件库或发 npm 包**：保持其不发包参考样板定位（见 `AGENTS.md` §1）；
- ❌ **不在本里程碑强行升级 `markdown-kit` 主版本**：继续正交消费已发布的 `markdown-kit@0.8.x` 公开包。

---

## 三、前置调研

### 3.1 内部调研（四问与源码证据）

| 问题 | 具体证据 |
| --- | --- |
| **复用哪些已有模块** | `repos/agent-plugins/src/tidaltolabs/agent_plugins/{__init__,hitl_confirm}.py` 及 `safety/`、`gateway/`、`excel/`、`report/`、`pdf/`、`im/`、`scheduler/`；`repos/agent-plugins/packages/agent-eval/src/tidaltolabs/agent_eval/{runner,async_runner,artifacts,boundary,coverage,compare,metrics,trace}.py`；<br>`repos/agent-web-demo/src/{composables/useAgentWorkbench.ts,components/{AgentWorkbench,StreamingMarkdownView,HitlPromptCard,ReportReaderDrawer}.vue,mock/mockFetch.ts}`、`tests/workbench.test.ts` |
| **哪些接口需增删调整** | 1. **`agent-plugins`**：删除 `eval` 兼容转发与 `hitl_confirm` 中的 `HitlDraft`/`RedisHitlDraftStore` 垫片；承接从 `M30` `agent-core` 迁出的 `egress` 插件（中文语种/时态出口守卫 + BI/运维中文兜底模板）与从 `M29` `safe-sql` 迁出的 `ExportIntentPolicy`；建立标准 `entry_points(group="tidaltolabs.agent_plugins")`；用 `ExcelExportConfig` / `ReportPipelineConfig` 取代 34/29 参构造；`excel/chunker.py` 新增 `SqlDialectAdapter`（ANSI/PG/MySQL/StarRocks）；移除 `pyproject.toml` 3 个空 extras，顶层 `__init__.py` 从 228 符号收敛为清晰插件目录与发现入口；<br>2. **`agent-eval`**：提取公共 SSE 解析与 401 重试模块消除 `runner.py`/`async_runner.py` 150 行重复、统一三处 P95 算法、移除未用 `openpyxl` extra、修复 `XlsxArtifactValidator` Zip Bomb 防护与公式注入 `lstrip`/`\n` 检查、路径模板 URL `quote`；<br>3. **`agent-web-demo`**：`ReportReaderDrawer` 改走 `AgentClient.request`/`requestBlob` 彻底消除裸 `fetch`，落地真实 `Blob`/`URL.createObjectURL` PDF 下载，替换为安全白名单 HTML/DOM 净化器，`AgentWorkbench.vue` 落地多轮历史 `historyTurns` 渲染。 |
| **与既有设计的冲突点** | 1. 遵循 `D29`/`D32` 替换 34/29 参旧构造与 228 扁平顶层导出，并删除 2 处历史兼容垫片；<br>2. 修正 `C26`/`C45`/`C51` 在实际落地中的 3 个偏差：Safety `fail_open` 反转、Gateway `fail_closed` 反转与 `excel/chunker` 满额拉整块未落实真 `+1` 行探测。 |
| **受哪些已落定决策约束** | `C15`、`C16`、`C18`、`C19`、`C26`、`C44`–`C48`、`C51`、`C52`、`C56`、`C75`、`D29`、`D32`、`D35`。 |

### 3.2 外部调研判定

- **不需要新增外部调研**。原因：Excel/CSV 公式注入 OWASP 防护、HTML DOM 净化与 Python `importlib.metadata.entry_points` 均为既有成熟标准，所有源码缺陷已在 `R01` 精确复核。

---

## 四、交付物

### M32a · `repos/agent-plugins`（2 包）
- [ ] **插件分层去抽屉化与 `1.1.0` Breaking Cleanup（`C75`）**：
  - [ ] 清晰划分为 **通用控制面插件**（`hitl`/`safety`/`gateway`/`scheduler`/`egress`）与 **垂直交付能力**（`excel`/`report`/`pdf`/`im`）；承接从 `agent-core` 迁出的 `egress` 与从 `safe-sql` 迁出的 `ExportIntentPolicy`；
  - [ ] 移除 `agent_plugins.eval` 与 `hitl_confirm` 草案存储两处 `1.0` 垫片；移除 `pyproject.toml` 中 `im`/`gateway`/`safety` 空依赖 extras 声明；建立 `entry_points(group="tidaltolabs.agent_plugins")` 与 `discover_plugins()` 契约；收窄 `__init__.py`（消除 751 行 / 228 内部符号扁平倾倒）；
  - [ ] 以 `ExcelExportConfig` / `ReportPipelineConfig` 替代 34/29 参巨无霸构造；拆分 `exporter.py`(1,938) 与 `chunker.py`(1,461) 超千行文件。
- [ ] **全部 P0/P1 安全、正确性与性能缺陷清零（`C75`）**：
  - [ ] **P0-12（双边策略反转）**：`SemanticSafetyRechecker` 与 `TwoStageSafetyGuardHook` 统一遵从 `failure_policy`（`fail_open` 时 LLM 超时/异常放行并记诊断，默认仍 `fail_closed`）；`DailyTurnQuotaGuard.charge` 支持 `fail_closed`（向上抛错供 `GatewayQuotaReconciler` 真拦截，不再吞错返回 `over=False`）；
  - [ ] **P0-13（Excel 硬伤）**：`excel/chunker.py` 抽象 `SqlDialectAdapter`（剥离 Doris/StarRocks 硬编码）、含 `ORDER BY` 禁分块或显式降级保全局排序、满额截断探测改用 `limit_cap + 1` 或 `SELECT 1 FROM (...) LIMIT 1` 零全表扫、非 PlainSelect 补外层硬 `LIMIT` 包装、首块无列头流式有界化；`sanitize_spreadsheet_cell` 与 `XlsxArtifactValidator` 补齐 `lstrip()` 与 `\n` 封堵公式注入；同步迭代下沉线程防阻塞 loop；
  - [ ] **P0-14（HITL 竞态与脱敏）**：将 `max_revisions` 检查前移至 `consume()` 之前消除并发丢草案与 60s 无限续命；修补 `on_before_confirm` 返 `RouteHitlPause`、`before_tool` 递归剥离嵌套敏感键、`report/pipeline.py:958` 无 store 脱敏与 `pdf/client.py:483` 避免把整篇 Markdown 原文塞入 SSE 与 `ToolResult.data`；
  - [ ] **Safety / Gateway / Report / PDF / IM / Scheduler P1**：`safety` 补 `\u3164`/`\uffa0` 过滤、AC 自动机 output-link $O(N)$ 建图、多批语义复核受控并发、修复 `_extract_turn_texts` 倒序；`gateway` 分离 `marker_key` 与 `counter_key` LRU 池防挤出清零、修复 `InMemoryQuotaStore`/`SessionDebounceBatcher` 跨 loop 锁、补 `run_id` 为空防护、优化 `BoundedTtlCache` 懒淘汰与 `InFlightRegistry` 上限；`report` 合并阶段 4 7 遍解析为单趟管线、修 `_is_zero_series_echarts_spec` 重复执行与 `fix_mermaid_fences` 异常回落原文与表格跨空行吞段；`pdf` 修 `list_themes` 异常映射；`im` 修二次步骤抹错与终态主动 patch；`scheduler` 修会话无限追加、异常占位、`allow_hitl=False` 与增补 delete/update/配额。
- [ ] **`tidaltolabs-agent-eval` 清理与对齐**：
  - [ ] 抽取共用 SSE/401 传输基类消除 `runner.py`/`async_runner.py` 150 行重复；统一三处 P95 计算公式；移除未用 `openpyxl` extra 与过时错误文案；`XlsxArtifactValidator` 增解压大小/Zip Bomb 上限；`DecisionTraceCollector` 仅淘汰已完成 run；路径模板 URL `quote`；`coverage.py` 兼容多对象名。

### M32b · `repos/agent-web-demo`
- [ ] **删减 40%+ 胶水并修复全部功能/安全缺陷（`C75`）**：
  - [ ] 升级对接 `M31b` 的 `ConversationSessionController` 自动联动与 `AgentClient.request`/`requestBlob`，删除 `useAgentWorkbench.ts` 中手工 `dehydrate->hydrate`、5 处手工 `bindConversation()` 与冗余转发代理；
  - [ ] 修复 `ReportReaderDrawer.vue:236` `exportPdf()` 创建真实 `Blob` / `URL.createObjectURL` 触发浏览器下载；移除脆弱 4 行正则 `sanitizePreviewFragment`，改为安全 DOM 白名单净化 + `sandbox=""` 双重防护；
  - [ ] `AgentWorkbench.vue` 真正渲染多轮历史 `historyTurns`（不再弃用已同步的历史状态）；移除 `HitlPromptCard.vue` 硬编码业务字段名 `locked_outline`/`topic`；`StreamingMarkdownView` 适配从 `metadata` 读取扩展属性；清理 `.catch(() => undefined)` 静默吞错并在 UI 明确呈现远端/401/500 错误态。

---

## 五、数据模型变更

- `agent-plugins`：新增 `ExcelExportConfig`、`ReportPipelineConfig`、`SqlDialectAdapter`、`ExportIntentPolicy`；移除 34/29 参位置/关键字散装参数与 2 处历史垫片。
- `agent-web-demo`：`StreamingMarkdownView` 与 `mockFetch.ts` 同步对齐 `M29` `agent-protocol` `metadata` 扩展字段约定。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元** | 公式注入 `" =CMD|..."` / `"\n=1+1"` 在 `exporter` 与 `XlsxArtifactValidator` 双拦截；`SqlDialectAdapter` 多方言 SQL 生成；Report 单趟解析计数断言；`agent-eval` P95 统一算法与 Zip Bomb 拦截；`entry_points` 发现 | `repos/agent-plugins/**/tests/` |
| **集成** | `TwoStageSafetyGuardHook(fail_open)` 真实 LLM 超时/报错放行 + `fail_closed` 拦截；`GatewayQuotaReconciler(fail_closed)` 真实存储故障阻断；`hitl_confirm` 嵌套敏感键全路径剥离；`excel/chunker` 含 `ORDER BY` 保持全局序与满额零全表扫 | `repos/agent-plugins/tests/` |
| **E2E** | `agent-web-demo` 多轮历史渲染、真实 Blob PDF 下载（断言 `createObjectURL` 与 `a.click()`）、`remote` 模式 401 刷新与 500 错误展示 | `repos/agent-web-demo/tests/` |
| **故障注入** | `hitl_confirm` 并发 confirm + revise 撞 `max_revisions` 不丢草案不续命；`InMemoryQuotaStore` 注入 10,000 次短期 marker 不挤出用户 `counter_key`；Demo HTML 净化对抗 `<svg/onload=alert(1)>` / `<scr<script>ipt>` / `java&#x09;script:` 向量 | 同上 |

---

## 七、验收门禁

```
—— 文档阶段（当前状态）——
[x] 九段结构完整
[x] 内部调研四问带具体模块路径/接口名/编号证据
[x] 外部调研已判定不需要并给出理由
[x] 交付物每条可客观验证
[x] 数据模型变更已明确
[x] 覆盖率门禁：N/A（尚未进入本里程碑编码阶段）

—— 编码阶段（开工后逐项打勾）——
[ ] 覆盖率达标（阈值以 AGENTS.md 为唯一权威），且 agent-eval 继续保持对 agent-runtime 零导入
[ ] 测试四层齐备：单元 / 集成 / E2E / 故障注入（全部 P0-12 ~ P0-14 均被真实故障用例覆盖，不再用错层 Mock 掩盖）
[ ] agent-plugins 零空 extras、零历史垫片、顶层 __init__.py 精简可维护；Demo useAgentWorkbench.ts 胶水显著瘦身且新增真实错误态/下载/安全测试
[ ] 生成本地 wheel/tarball 供 M33 全生态联调；CHANGELOG 完整记录 ### 破坏性变更
[ ] 无新增未记录技术债，ROADMAP 状态已同步并经用户确认验收
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| `agent-plugins` 重整导出与 Config 对象后，下游业务宿主迁移改动量相对集中 | 在 `M33` 的 `docs/MIGRATION.md` 提供 `1.0 -> 1.1` 逐类构造与导入路径一键对照表 |
| `excel/chunker.py` 剥离 Doris/StarRocks 方言后，须确保原有 StarRocks 业务场景通过 `StarRocksDialectAdapter` 100% 保持功能对等 | 在 `M32a` 为 `AnsiDialectAdapter`、`PostgresDialectAdapter`、`MySqlDialectAdapter`、`StarRocksDialectAdapter` 建立对称单测矩阵 |

---

## 九、验收记录

> 留待 `M32` 编码验收时由执行者如实填写。
