---
title: M29 · L0 协议单一源、模型目录外置与 SQL 沙箱封堵
type: milestone
status: completed
milestone: M29
version_range: 1.1.0rc1 / 1.1.0-rc.1
updated: 2026-12-19
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D29-v1-1-breaking-cleanup-policy]]"
  - "[[D30-protocol-single-schema-source]]"
  - "[[D31-llm-data-catalog-and-pluggable-systemone]]"
  - "[[D32-safesql-purity-and-plugins-layering]]"
---

# M29 · L0 协议单一源、模型目录外置与 SQL 沙箱封堵（`1.1.0rc1` / `1.1.0-rc.1`）

> **依赖**：`v1.0.0` GA 基线、`R01`、`A09`（`C66`–`C68`）。**并行批次**：`1.1 · Wave 1`（`agent-protocol` / `agent-llm` / `safe-sql` 三仓互不依赖，可完全并行开发与验收）。

---

## 一、目标

消除 L0 三仓的全部 `R01` P0/P1 缺陷与领域倒灌：落地 `agent-protocol` 单一 JSON Schema 事实源并清零 5 处双端漂移与 BI 硬字段；将 `agent-llm` 预设与能力表外置为声明式 JSON 数据目录、修复日期后缀模型 32K 塌陷 / `or True` / Responses / Anthropic / Google / 连接池竞态并将 `SystemOne` 降格为可插拔适配器；封堵 `safe-sql` 全部 3 处 AST 沙箱绕过与 `render_literal` 注入并移除数仓私有字段与中文 BI 意图正则。

---

## 二、非目标

- ❌ **不改动 `agent-core`/`agent-runtime`/`agent-web-core`/`agent-plugins` 业务代码**：保持 Wave 1 严格聚焦 L0，避免跨层混改难以定位；
- ❌ **不引入第三方厂商重型 SDK**：`agent-llm` 继续保持仅 `httpx` + `PyYAML` 依赖以守住轻量化红线（见 `A09` §七）；
- ❌ **不在本里程碑推送远端 Tag 或发包**：全部产物待 `M33` 真容器门禁与 `R02` 复审达标后统一按拓扑发布 `v1.1.0-rc.1`。

---

## 三、前置调研

### 3.1 内部调研（四问与源码证据）

| 问题 | 具体证据 |
| --- | --- |
| **复用哪些已有模块** | `repos/agent-protocol/{python/src/tidaltolabs/agent_protocol,ts/src}/{events,messages,phases,snapshot,tasks,placeholders}.{py,ts}`、`scripts/contract-check.mjs`、`fixtures/protocol-v1/sse-events.json`；<br>`repos/agent-llm/src/tidaltolabs/agent_llm/{presets,capabilities,assembly,handoff,router,retry,judgment,config}.py` 及 `adapters/{base,openai_completions,openai_responses,anthropic_messages,google_genai,systemone}.py`；<br>`repos/safe-sql/src/tidaltolabs/safe_sql/{ast_guard,template,limit_strip,schema,__init__}.py` |
| **哪些接口需增删调整** | 1. **`agent-protocol`**：新增 `schema/protocol-v1.schema.json`；`TurnFrameAccumulator.apply()` 强校 `is_allowed_transition`；`CanonicalMessage` 改继 `PersistedProtocolModel`；移除 `evidence_table.scopeCode`/`exportTicket`、`evidence_meta.sqlTrace` 顶层硬字段（归 `metadata`）；`parse_sse_frame`/`format_sse_frame` 强制 `allow_nan=False` 与 WHATWG 单空格/纯 `\r`/`id:` 对齐；<br>2. **`agent-llm`**：新增 `agent_llm/data/{presets,capabilities}.json` 与加载覆盖接口；`resolve_context_window` 增加去日期/预览后缀前缀匹配；`SystemOneAdapter` 移至可选注册路径（移除 `LlmRouter` 默认静默注册）；`handoff.py` 新增 `HandoffPolicy` 去中文硬编码；<br>3. **`safe-sql`**：以纯 SQL `AllowedTableSpec` 取代数仓 `SpaceTable`；移除 `limit_strip.strip_or_preserve_export_limit`（保留纯语法 `scan_top_level_order_and_limit` / `strip_top_level_limit`）；`render_literal` 增 `dialect` 参数与前置字符校验。 |
| **与既有设计的冲突点** | 1. `D30` 调整 `C39` 后的 L0 顶层 BI 字段至 `metadata`，并移除 `contract-check.mjs` `isEmptyDefault` 豁免；<br>2. `D31` 校准 `A03`/`C27`/`C32`：保持双正交表模型但将静态表外置为 JSON 并支持去日期后缀匹配，同时继续守住 `C21`（未知模型 32K 兜底与 Qwen 默认策略）；<br>3. `D32` 替代 `C22`/`C43` 中的 `SpaceTable` 签名，属于 `D29` 授权的 `1.1.0` Breaking Cleanup。 |
| **受哪些已落定决策约束** | `C01`、`C02`、`C04`、`C06`、`C07`、`C21`、`C27`–`C33`、`C66`–`C68`、`D29`–`D32`。 |

### 3.2 外部调研判定

- **不需要新增外部调研**。原因：四协议厂商细节已在 `docs/research/01-llm-provider-model-adaptation.md` 完成一手取证，本里程碑修复的 5 处协议漂移、Responses/Anthropic/Google 缺陷与 3 处 SQL 绕过均已在 `R01` 审计中完成源码级实证。

---

## 四、交付物

- [x] **`repos/agent-protocol`（Py + TS）**：
  - [x] 建立 `schema/protocol-v1.schema.json` 单一契约源，重构 `scripts/contract-check.mjs` 消费单一源并移除重复校验器、`isEmptyDefault` 与残留 `VALID_FINISH_REASONS`；
  - [x] 修复全部 5 处 Py/TS 漂移（`allow_nan=False`、TS 真日历校验拒绝 `2026-02-30`、统一 `options[].metadata: null`、双端默认值输出对称、同终态任务帧禁倒退 `progressPct`/`stage`、统一 `merge_task_record` 异常类型）；
  - [x] 修复 WHATWG SSE 解析（仅去单空格、支持 `\r`、校验 `id:` 与 `seq` 一致）、`TurnFrameAccumulator` 强制 `is_allowed_transition` 与重入 `step_start` 清理旧 `retries`/`subagent_steps`、`evidence_meta.citations` 增量合并、`CanonicalMessage` 切 `PersistedProtocolModel`、`placeholders` 不误伤无占位符首尾空白；
  - [x] 将 `evidence_table`/`evidence_meta` 的数仓私有属性收归 `metadata`，同步更新 `fixtures/protocol-v1/sse-events.json`；
  - [x] 接入 `hypothesis`（Py）+ `fast-check`（TS）双端属性往返测试。
- [x] **`repos/agent-llm`**：
  - [x] 将 16 个 `ProviderPreset` 与 63 条 `ModelCapability` 抽离为 `agent_llm/data/{presets,capabilities}.json`（带 JSON 完整性测试与外部覆盖加载），`resolve_context_window` 补齐去日期/预览后缀前缀回退（确保 `claude-sonnet-4-5-20250929`/`gpt-4o-2024-11-20`/`gemini-2.5-pro-preview-*` 准确命中真实窗口）；
  - [x] 修复 `adapters/base.py:137` 移除 `or True`（`insufficient_quota` 必须 `retryable=False`）；
  - [x] 修复四协议适配器：Responses 删除 `generationConfig` 拷贝错误、合并 `text` 字段、补 `reasoning.summary`、监听工具参数增量、检查 `complete()` `status="failed"`；Anthropic 逐块保留多 `thinking` 独立 `signature` 与 `redacted_thinking`、修复空 `TextBlock("")` 吞消息与 `budget+1024` 越界；OpenAI Completions 修复 `extract_mode` 吞 `<think>`、流式 `reasoning_fallback_into_content`、list `content` 解析、`ToolCallAccumulator` 重复 `name` 拼接与 `ThinkTagStreamParser` 多块解析；Google 检查 `promptFeedback.blockReason`、反查 `tool_result.name`、保留 `functionCall.id`；统一流式畸形 JSON 告警/报错；
  - [x] 修复 `_borrow_http_client` 锁空窗 TOCTOU、`switch_slot` 加锁、`_bg_close_tasks` 线程安全与 `aclose()` 优雅收口、RFC 7231 `Retry-After` HTTP-date 与放宽上限、`FileConfigSource.watch` 异步 IO 与告警日志、`RoutedDecisionClient`/`RoutedRerankClient` 接入 `retry_policy`、`run_judgment` 补白名单字段且不重试 `validate` 代码 Bug；
  - [x] `SystemOneAdapter` 降格为显式注册适配器（并发加信号量限流）；`handoff.py`/`probe.py`/`judgment.py`/`chat_decision.py` 清除硬编码中文文案。
- [x] **`repos/safe-sql`**：
  - [x] 封堵 3 处实证 AST 沙箱绕过（PG 别名碰撞绕过整行 PII、DuckDB `COLUMNS(...)`、标量危险函数 `pg_read_file`/`pg_ls_dir`/`dblink*`/`query_to_xml`/`table_to_xml`/`LOAD_FILE` 等及派生表/CTE 混查绕过与 3 段 `catalog.schema.table` 桶碰撞）；
  - [x] 修复公开 `render_literal` 前置字符校验（阻断 MySQL 反斜杠注入）并支持按方言渲染布尔值（PG `TRUE`/`FALSE`）；
  - [x] 修复 `limit_strip.py` 识别 PG `OFFSET N ROWS LIMIT M`、`FETCH FIRST N ROWS ONLY` 与 ANSI 单引号尾部反斜杠及独立 `\r`/PG 反引号/MySQL `$$`/嵌套块注释/括号 `FETCH`；
  - [x] 重塑纯 SQL `AllowedTableSpec`（移除 `SpaceTable` 数仓私有字段与中文产品报错），移除 `strip_or_preserve_export_limit`（中文 BI 意图正则移交 `M32` `agent-plugins`）；
  - [x] 接入 `hypothesis` 词法/AST 对抗属性测试。

---

## 五、数据模型变更

- `agent-protocol`：`evidence_table` / `evidence_meta` 移除顶层 BI 私有字段改入 `metadata`；`CanonicalMessage` 改为 `PersistedProtocolModel(extra="ignore")`；新增 `schema/protocol-v1.schema.json`。
- `agent-llm`：新增 `agent_llm/data/presets.json` 与 `agent_llm/data/capabilities.json` 数据模型。
- `safe-sql`：`SpaceTable` 重构为纯 SQL 级 `AllowedTableSpec`。

---

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| **单元** | `protocol` 5 处漂移回归与 `TurnFrameAccumulator` 状态守卫；`llm` 目录加载、日期后缀窗口匹配、`or True` 回归、4 协议装配与解析边界；`safe-sql` `render_literal` 注入与 `limit_strip` PG/ANSI 语法 | `repos/{agent-protocol,agent-llm,safe-sql}/tests/` |
| **集成** | `scripts/contract-check.mjs` 驱动 Py + TS 基于单一 Schema 严格比对（零 `isEmptyDefault`）；`LlmRouter` 多线程/多 loop 并发 `reload()` + 借用真实 `ThreadingHTTPServer` 验测 | `scripts/contract-check.mjs`、`repos/agent-llm/tests/` |
| **E2E** | 4 协议跨模型 Handoff（Anthropic 多 thinking -> OpenAI Responses -> Google GenAI）端到端往返；`safe-sql` 在真实 SQLite / DuckDB 引擎验证静态沙箱拦截与渲染执行 | `repos/agent-llm/tests/`、`repos/safe-sql/tests/` |
| **故障注入** | `agent-protocol` `hypothesis` + `fast-check` 随机畸形/乱序/NaN/日期模糊测试；`agent-llm` 并发 `reload`+连接断开+HTTP 200 内联永久错+429 `Retry-After`+流截断注入；`safe-sql` 3 类对抗绕过与反斜杠 SQL 注入用例 | 同上 |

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
[x] 覆盖率达标（阈值以 AGENTS.md 为唯一权威）
[x] 测试四层齐备：单元 / 集成 / E2E / 故障注入（含 hypothesis / fast-check 与真 SQLite/DuckDB）
[x] scripts/contract-check.mjs 零 isEmptyDefault 全绿通过（67/67）
[x] R01 清单 P0-9、P0-10、P0-11 及全部 L0 P1 均具备回归断言且 100% 通过
[x] 三仓构建本地 wheel/tarball 供 Wave 2 隔离验测；CHANGELOG 记录 ### 破坏性变更
[x] 独立审查（2 P0 + 10 P1）→ 修复 → 复审 PASS（0 阻断遗留）；遗留 5 项非阻断 P2 观察已登记至 §九待 M33 复核
```

---

## 八、风险与未决

| 风险 / 未决项 | 处理方式 |
| --- | --- |
| 移除 `isEmptyDefault` 后可能暴露出此前被掩盖的额外 Py/TS 序列化差异 | 在 `M29` 初期优先移除 `isEmptyDefault` 跑通全量夹具，把所有暴露出的隐性差异一次收口对齐 |
| `safe-sql` 移出 `strip_or_preserve_export_limit` 与 `SpaceTable` 后，Wave 3 的 `agent-plugins` 在 `M32` 前暂无法对接新版 `safe-sql` | 遵循 `AGENTS.md` §4，Wave 1 产物输出至临时本地目录做隔离验测，待 `M32` 完成同步适配后再统一收口总仓基线 |

---

## 九、验收记录

- **本地提交（未 push、未打 tag，包版本暂保持 `1.0.0`，变更记录于 `## [Unreleased]` + `### 破坏性变更`）**：
  - `repos/agent-protocol`: `151cac1`
  - `repos/agent-llm`: `1c41b5e`
  - `repos/safe-sql`: `35fab8d`
- **门禁与覆盖率实测（`ruff` / `mypy` / `tsc` / `pytest` / `vitest` 全绿）**：
  - `agent-protocol` Python：`34 passed`，覆盖率 **`95.14%`**，wheel/sdist 均含 `_schema.json`
  - `agent-protocol` TS：`6 files / 28 passed`，覆盖率 **Stmts `91.27%` / Branch `87.97%`**，零运行时依赖 + `"sideEffects": false`
  - 总仓 `scripts/contract-check.mjs`：`Schema v1.1.0` 同步一致、8 组常量三端对等、**67/67** 条黄金夹具 `deepEqualStrict` + `TS->Py` / `Py->TS` 交叉往返全一致（零 `isEmptyDefault`）
  - `agent-llm`：`70 passed`，覆盖率 **`88.63%`**，wheel/sdist 均含 `data/{presets,capabilities}.json`
  - `safe-sql`：`52 passed`，覆盖率 **`89.94%`**，真 `sqlite3` 与真 `duckdb` 端到端通过，保持 `dependencies = []`
- **本地隔离构建与 PEP 420 共存**：全部产物已构建至 `/tmp/agent-kit-1.1rc1-dist/`，独立 Python 3.12 venv 安装 3 个 wheel 烟雾断言全通过且零命名空间 `__init__.py` 违规。
- **审查 → 修复 → 复审闭环**：
  - 首轮独立审查 `4e7c688a`（`CHANGES_REQUESTED`）：检出 2 项 P0（`safe-sql` 派生表/CTE 混查绕过 `columns` 白名单、`agent-llm` Responses 流式 `item_id`/`call_id` 混用丢参数）与 10 项 P1 + 若干 P2；全部修复并补齐回归测试；
  - 复审 `c002b945`：**`PASS`**（12 项必核与 P2 抽查全绿，0 阻断级遗留）。
- **登记待 `M33` 顺手复核的非阻断 P2 观察（5 项）**：
  1. `agent-llm/adapters/openai_responses.py:174-187`：极端乱序在 `added` 前先后收到 `call_id` 和 `item_id` 两个孤儿 delta 时仅保留 `orphan` 片段；
  2. `agent-llm/router.py:271-276, 776-786`：`aclose()` 后 `decision`/`rerank` 将 `ROUTER_CLOSED` 包装为 `DECISION_ADAPTER_EXCEPTION`；`loop_isolated_clients=False` 工厂创建期间并发 `aclose()` 仍会 `yield` 一次后再关闭（无泄漏）；
  3. `agent-llm/adapters/anthropic_messages.py:217-238`：`event: error` 且 `payload={"error": "raw string"}` 时兜底丢失原始字符串详情；
  4. `safe-sql/ast_guard.py:611-613, 733-734`：物理表与派生表撞同名别名 `u` 时静态层放行（实际 SQL 引擎拒收无泄露风险）；
  5. `agent-protocol/snapshot.py:379-380, 409-419`：`phase_changed(ingress->failed)` 后在终态 `done`/`error` 到达前暂呈 `phase='failed', status='streaming'` 过渡态（迟到非终态帧已阻断，终态帧到来即收敛）。
