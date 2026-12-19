---
title: R02 · v1.1.0-rc.1 架构纯化与真实故障淬火后独立复审报告
type: review-record
status: completed
updated: 2026-12-19
baseline_version: v1.0.0
target_version: v1.1.0-rc.1
baseline_score: 73/100
reaudit_score: 88/100
related:
  - "[[ROADMAP]]"
  - "[[R01-v1-ga-external-architecture-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[M33-real-infra-r02-and-rc1]]"
---

# R02 · `v1.1.0-rc.1` 架构纯化与真实故障淬火后独立复审报告

> 本文件为 `v1.1.0-rc.1` 架构纯化与真实故障淬火专项（`M29`–`M33`）全部完工后的**正式外部视角独立复审记录（`R02`）**，严格沿用 [R01](R01-v1-ga-external-architecture-audit.md) 的五维度评审标尺与 `pi-mono` 对照基准，逐项量化验证 **14 项 P0 缺陷清零、6 大结构性债务消除与真实基础设施测试覆盖**，并诚实披露仍待后续版本持续收敛的千行大文件与改进项。

---

## 一、复审范围、方法与最终裁决

| 项 | 内容 |
| --- | --- |
| **复审对象** | `TidaltoLabs/agent-kit` 全部 8 个子仓 / 12 个公开包（`v1.1.0-rc.1` 候选中，共 **227 个源码文件 / 75,200 LOC**，**111 个测试文件 / 53,411 LOC**） |
| **独立审计分工** | 3 路全新只读审计子代理按分层独立审查：<br>- **Lane 1（L0）**：`agent-protocol` / `agent-llm` / `safe-sql` / `scripts/contract-check.mjs` → **`PASS`**（0 P0 / 0 P1）<br>- **Lane 2（L1）**：`agent-core` / `agent-runtime`（3 包）/ `agent-web-core`（2 包）→ 首轮检出 1 P1（`embedded_audit.py` PG `with_variant(JSONB)`），修复并真 PG 16 实跑后复审 **`PASS`**<br>- **Lane 3（L2 + Demo + 跨仓接缝）**：`agent-plugins`（2 包）/ `agent-web-demo` / 全 8 仓废弃符号 grep → 首轮检出 2 P1（`[pdf]` 隐式依赖 `hitl_confirm`、`on_revise` 终轮 `allow_custom_input`），修复并隔离冒烟后复审 **`PASS`** |
| **验证手段** | ① 源码逐行复核 + 最小复现脚本；② 本机 Docker 真 **Redis 7**（`redis:7-alpine`）与真 **PostgreSQL 16**（`postgres:16-alpine`）实跑；③ `agent-llm` 4 协议 10 份 VCR 回放、`safe-sql` SQLite3/DuckDB/PG16 三引擎与 Hypothesis 属性模糊测试；④ `contract-check.mjs`（67/67 夹具 + 双向往返，零 `isEmptyDefault`）；⑤ 隔离 venv（`agent-eval` / `agent-plugins[pdf]` / 无表微内核 / 9 包共存）实测 |
| **最终裁决** | **全 3 路 `PASS`（0 P0 / 0 P1 阻断级遗留）**；**综合评分：88 / 100**（较 `R01` `73 / 100` 提升 **+15 分**，接近 `pi-mono` 参照基准 `89 / 100`） |

---

## 二、五维度横向评分对照（`R01` vs `R02` vs `pi-mono`）

| 评审维度 | `R01` (`v1.0.0`) | `pi-mono` 参照 | `R02` (`v1.1.0-rc.1`) | 提升幅度 | 客观评分依据与剩余扣分点 |
| --- | :---: | :---: | :---: | :---: | --- |
| **1. 设计逻辑与复杂度控制** | 7.0 / 10 | 9.5 / 10 | **8.6 / 10** | +1.6 | `TurnState` 42→25、`ExecutionProfile` 消 7-flag、`Excel`/`Report` 彻底 Config 化、`useAgentWorkbench` 198 LOC、`agent-core`/`runtime`/`plugins` 实现 **`>1000 LOC = 0`**；扣分：`router.py`（1,521）、`assembly.py`（1,127）、`ast_guard.py`（1,512）、`client.ts`（1,043）仍超千行及部分 16–22 参辅助构造 |
| **2. 积木式拆分与边界纯洁度** | 7.2 / 10 | 9.2 / 10 | **8.9 / 10** | +1.7 | 单一 Schema 源、`safe-sql` 0 依赖且零 BI、`agent-core` `__all__` 184→74 且零硬编码中文、砍除 `AgentSessionService` 与 4 处垫片、`agent-plugins` 19 符号 + 9 `entry_points` + 零空 extras、`[pdf]` 与 `agent-eval` 均零 `agent-runtime` 依赖、全 8 仓废弃符号 0 残留；扣分：`ast_guard.py` 混装检查与投影改写、`sqlalchemy` 留 17 处元对象自省 `getattr()` |
| **3. 契约合理性与跨端一致性** | 7.5 / 10 | 8.5 / 10 | **9.1 / 10** | +1.6 | `protocol-v1.schema.json` 单一事实源 + 8 组常量三端对等 + 67/67 黄金夹具 + 双向往返（零 `isEmptyDefault`）、5 处 Py/TS 漂移清零、`circuit_breaker` / `revisionsExhausted` / `P95` / `ROUTER_CLOSED` 全链路一致；扣分：`contract-check.mjs` `matchesSchemaObject` 未校验 `additionalProperties: false` |
| **4. 源码健壮性与故障韧性** | 6.5 / 10 | 8.8 / 10 | **8.9 / 10** | +2.4 | **14/14 项 P0 缺陷 100% 实锤清零**；真 Redis 7 Lua/PubSub、真 PG 16 SAVEPOINT/`FOR UPDATE`/`pg_advisory_xact_lock`/`jsonb_typeof` 实测通过；`htmlSanitizer.ts` 统一 CSS §4.3.5 词法扫描与出口 fail-closed 哨兵；Zip Bomb 四重防御；扣分：重复表别名静态漏拦（真库均拒收）、MySQL 系统变量未限、未知工具审计回退标签略宽 |
| **5. 测试真实度与工程可维护性** | 7.5 / 10 | 8.6 / 10 | **8.5 / 10** | +1.0 | 落地真 Redis 7 + 真 PG 16 + 真 SQLite/DuckDB + Hypothesis/fast-check + 4 协议 VCR，**全仓 `>200 LOC` 测试函数 26 → 0**、裸 `await *.wait()` 清零、Demo 测试从 1 文件 12 用例增至 4 文件 33 用例；扣分：`agent-llm` 10 份 VCR 夹具系人工合成样本（非真实上游抓包）、9 个历史测试单文件仍 >1,000 LOC |
| **综合评分** | **73 / 100** | **89 / 100** | **88 / 100** | **+15** | **达到 `M33` 目标门槛（≥ 88 / 100），准予进入 `v1.1.0-rc.1` 锁步发版就绪态** |

> 说明：综合评分按五维度均权（×20 折算百分制）计算：`(8.6 + 8.9 + 9.1 + 8.9 + 8.5) / 5 * 10 = 88.0 / 100`。

---

## 三、全 8 仓代码规模与工程复杂度前后对照

| 仓库 | 层级 | 源码文件<br/>(`R01` → `R02`) | 源码 LOC<br/>(`R01` → `R02`) | 测试文件<br/>(`R01` → `R02`) | 测试 LOC<br/>(`R01` → `R02`) | `>1000 LOC` 源码<br/>(`R01` → `R02`) | 当前最大单文件（LOC） |
| --- | --- | :---: | :---: | :---: | :---: | :---: | --- |
| `agent-protocol` | L0 | 20 → 21 | 3,856 → 5,392 | 8 → 14 | 1,796 → 2,772 | 0 → 1\* | `ts/src/_schema.generated.ts` (1,345)\* |
| `agent-llm` | L0 | 25 → 24 | 8,764 → 9,452 | 9 → 11 | 5,482 → 7,459 | 3 → 2 | `src/tidaltolabs/agent_llm/router.py` (1,521) |
| `safe-sql` | L0 | 7 → 6 | 1,866 → 2,713 | 4 → 8 | 1,040 → 2,379 | 0 → 1 | `src/tidaltolabs/safe_sql/ast_guard.py` (1,512) |
| `agent-core` | L1 | 20 → 38 | 9,877 → 12,350 | 14 → 20 | 7,717 → 9,228 | **3 → 0** | `src/tidaltolabs/agent_core/compaction.py` (744) |
| `agent-runtime` | L1 | 28 → 48 | 12,907 → 15,433 | 14 → 20 | 8,134 → 12,395 | **4 → 0** | `src/tidaltolabs/agent_runtime/broker/redis_broker.py` (739) |
| `agent-web-core` | L1 | 16 → 16 | 4,943 → 6,250 | 6 → 7 | 3,666 → 5,136 | 1 → 1 | `packages/agent-client/src/client.ts` (1,043) |
| `agent-plugins` | L2 | 39 → 59 | 16,522 → 18,097 | 18 → 27 | 9,530 → 12,543 | **4 → 0** | `src/tidaltolabs/agent_plugins/excel/sql_parser.py` (792) |
| `agent-web-demo` | Demo | 14 → 15 | 4,249 → 5,513 | 1 → 4 | 655 → 1,499 | 1 → 1\* | `src/mock/mockFetch.ts` (1,491)\* |
| **合计** | **8 仓 / 12 包** | **169 → 227** | **62,984 → 75,200** | **74 → 111** | **38,020 → 53,411** | **16 → 6**（核心手工代码 **4**） | **全仓 `>200 LOC` 测试函数：26 → 0** |

> \* 注：`ts/src/_schema.generated.ts` 为自动生成文件，`src/mock/mockFetch.ts` 为 Demo 离线参考剧本 mock；实际仍超千行的人工生产源码仅剩 4 个（`agent-llm/router.py`、`agent-llm/assembly.py`、`safe-sql/ast_guard.py`、`agent-web-core/client.ts`）。

---

## 四、`R01` 14 项 P0 缺陷清零实证表（14 / 14 = 100%）

| # | 子仓 | 缺陷摘要 | 解决里程碑 | 复审验证结果 |
| --- | --- | --- | :---: | --- |
| **P0-1** | `agent-core` | `plain_text()` 丢弃工具调用/结果 | `M30` | ✅ `src/` 0 命中 `plain_text(`；统一 `extract_message_text()` |
| **P0-2** | `agent-core` | 作用域级熔断器 `scope_key` 失效 | `M30` | ✅ `before_tool` / `after_tool` 通过 `resolve_effective_scope` 对齐 |
| **P0-3** | `agent-core` | 高风险审批门禁三连破防 | `M30` | ✅ `require_approval` 强制原子令牌、`fail_closed`、`action="revise"` 阻断执行 |
| **P0-4** | `agent-runtime` | `save_file(move=True)` 取消竞态双删 | `M31` | ✅ 两阶段提交，仅阶段 1 提交成功后才 `unlink(src)` |
| **P0-5** | `agent-runtime` / `fastapi` | SSE 客户端断连确定性泄漏 | `M31` | ✅ 全链路 `aclosing(...)` + 有界队列（`maxsize=256`）+ `pump_task` 取消收敛 |
| **P0-6** | `agent-runtime` | Redis `xread` 空转 + 跨 Worker 无法取消 + 漏关连接 | `M31` | ✅ 指数退避 + Pub/Sub 取消中断 + `finally` 关 `_url_client`（真 Redis 7 实测通过） |
| **P0-7** | `agent-runtime-sqlalchemy` | PG 缺 SAVEPOINT + 方言误判 + `upgrade_schema` 忽略 `include` | `M31` + `M33` | ✅ `begin_nested()` + 动态方言探测 + `jsonb_typeof` 变体解包（真 PG 16 `4 passed`） |
| **P0-8** | `agent-web-core` | `streamRun` `onFrame` 异常无限重连 | `M31` | ✅ `UserCallbackError` 直抛不重试，`cursor` 仅在回调成功后推进 |
| **P0-9** | `agent-llm` | 内联错误 `or True` + 带日期模型窗口塌陷 32K | `M29` | ✅ `insufficient_quota` 映射 `402`/`retryable=False`；多模型带日期版本准确命中窗口 |
| **P0-10** | `agent-llm` | Responses `generationConfig` + Anthropic 多 thinking 毁签名 + 锁空窗 | `M29` | ✅ 装配隔离、按 `index` 聚合多块签名、`RLock` 临界区原子递增 `_inflight_counts` |
| **P0-11** | `safe-sql` | 3 处 AST 沙箱绕过 + `render_literal` MySQL 反斜杠注入 | `M29` + `M33` | ✅ 真 SQLite3 / DuckDB / PG 16 三引擎实测拦截通过 |
| **P0-12** | `agent-plugins` | Safety `fail_open` 与 Gateway `fail_closed` 双边策略反转 | `M32` | ✅ 全路径透传 `failure_policy`，多批并发 `fail_open` 不早停取消违规批 |
| **P0-13** | `agent-plugins` | Excel `ORDER BY` 破坏 / 满额全表扫 / 公式注入 / 阻塞 loop | `M32` + `M33` | ✅ 降级单流、`SELECT 1 ... LIMIT 1`、外层硬 `LIMIT`、不可见前缀公式拦截、线程分批（真 PG 16 实测） |
| **P0-14** | `agent-plugins` | HITL `max_revisions` 竞态 + 敏感载荷漏脱敏 | `M32` + `M33` | ✅ 校验前置于 `consume()`、终轮 `allow_custom_input=False`、`_sanitize.py` 独立零依赖递归脱敏与环检测 |

---

## 五、六大结构性架构债务消除对照表

| # | `R01` 架构债务 | `R02` 消除状态 | 关键量化指标 |
| --- | --- | :---: | --- |
| 1 | 三袋混装 + 7-flag 开关汤 + 184 扁平导出 | **已消除** | 92 → 71 字段（`TurnState` 42 → 25）；控制流零 `if is_subagent`；`__all__`: 184 → **74** |
| 2 | 领域与语言倒灌 L0/L1 | **已消除** | `safe-sql` 零 BI/`SpaceTable`；`agent-protocol` BI 字段全入 `metadata`；`SystemOne` 显式注册；`agent-core` 仅 `prompts_zh.py` 含中文 |
| 3 | 三份手写协议校验器漂移 | **已消除** | 单一 `schema/protocol-v1.schema.json` + 67/67 夹具 + 零 `isEmptyDefault` |
| 4 | `agent-runtime` 4 层包装与 4 处垫片 | **已消除** | 砍除 `AgentSessionService`、`def __getattr__` 归零、全 8 仓废弃符号 0 残留 |
| 5 | `agent-plugins` 杂物抽屉化 | **已消除** | 9 `entry_points`、零空 extras、`__init__`: 228 → **19** 符号、`Excel`/`Report` 全 Config 化 |
| 6 | 纯 Mock 孤岛与巨无霸测试 | **大幅消除** | 落地 `check:infra`（真 Redis 7 / PG 16 / SQL 三引擎）+ CI `services` + 4 协议 VCR + 属性测试；`>200 LOC` 测试 **26 → 0**；裸 `.wait()` 归零 |

---

## 六、剩余非阻断改进观察（留待 `v1.2+` 迭代）

1. **4 个千行级手工源码拆分**：`agent-llm/router.py`（1,521）、`agent-llm/assembly.py`（1,127）、`safe-sql/ast_guard.py`（1,512）、`agent-web-core/packages/agent-client/src/client.ts`（1,043，类本体 724 LOC）。
2. **真实上游脱敏 VCR 录制**：当前 `agent-llm/tests/fixtures/vcr/` 10 份 JSON 为完整回放适配器路径的合成协议样本，后续可在有测试账号环境下补充真实脱敏抓包。
3. **测试文件卫生**：9 个历史测试单文件仍 >1,000 LOC（虽已无 `>200 LOC` 单体测试函数）；`agent-protocol/ts` 与 `safe-sql` CI `infra-tests` 可将临时 `uv pip install asyncpg` 固定至 optional group。
4. **轻量安全与兼容性纵深**：`safe-sql` 重复别名静态 fail-closed 与 MySQL `@@datadir`/`user()` 限制；`contract-check.mjs` `matchesSchemaObject` 支持 `additionalProperties: false`；`agent-web-demo/htmlSanitizer.ts` 对 `toLowerCase()` 变长 Unicode 字符（如 `İ`）的索引保真；`agent-plugins` 残留 16–22 参辅助构造收敛与 `excel/chunker.py` 宿主自定义策略 `has_order_by` 兜底；`agent-runtime-sqlalchemy` `BoundSessionProvider` 未绑定默认方言提示；`agent-core` `subagent/runner.py:514` 显式套 `aclosing`。
