---
title: R07 · v1.2.0 GA 发版前终局深度自审、修复与三轮红队复审报告
type: review
status: completed
review_id: R07
version_target: v1.2.0-rc.3
updated: 2026-12-21
related:
  - "[[R06-v1-2-redteam-reverification]]"
  - "[[A11-v1-2-dx-and-hardening]]"
  - "[[COMPATIBILITY]]"
---

# R07 · `v1.2.0 GA` 发版前终局深度自审、修复与三轮红队复审报告

> **审计时间**：2026-12-21
> **审计起点**：`v1.2.0-rc.2` 全 8 仓（总仓 `3c9e907`，双宿主已签字 `Go for v1.2.0 GA`）
> **修复方案**：方案 A（一次性根治全部 `1 P0 + 13 P1` + 精选高价值 P2 + 复审补充修复）→ 先发 **`v1.2.0-rc.3`**
> **终局结论**：**`PASS（0 P0 / 0 P1）`**（路 1 与路 2 双独立只读红队三轮确认全绿，真 Redis 7 + 真 PostgreSQL 16 `16/16` 全过，真跨仓 E2E 内存 `12/12` + 真基建 `14/14` 全过）。

---

## 一、首轮四路盲审评分与检出概览（基于 `v1.2.0-rc.2`）

| 审查路 | 覆盖仓库 | 首轮评分 | P0 | P1 | 高价值 P2 | 核心拦截成果 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **红队 1 · L0** | `agent-protocol` (`96`) / `agent-llm` (`87`) / `safe-sql` (`89`) | **90.7** | 0 | **2** | 10 | `KeyedRouterPool` 命中活跃键永久泄漏过期路由器；`safe-sql` 嵌套结构体点号列 Fail-Open 绕过 |
| **红队 2 · Core** | `agent-core` | **91** | 0 | **1** | 4 | `register_progressive_disclosure` 未同步 `kernel._cfg` 致子代理 `with_pipeline` 击穿 `frozen_prefix_guard` KV 前缀 |
| **红队 3 · Runtime** | `runtime` (`87`) / `sqlalchemy` (`81`) / `fastapi` (`88`) | **85** | **1** | **5** | 5 | `ObjectStorageSqlArtifactStore` 读删绕过 `owner_codec`（P0）、`base_where`/`metadata`/跨用户覆写/TOCTOU；FastAPI 首字超 0.3s 断连取消失效；终态超时分裂与 `_flush_task` 漏管 |
| **红队 4 · Web/Plugins/GA** | `web-core` (`91`) / `plugins+eval` (`87`) / `demo` (`94`) / `GA流水线` (`88`) | **90** | 0 | **5** | 9 | 7 仓 `release_check` 正则误匹配预发布节；`mergeLegacyMetadata` 键序退化；`hydrateTurnState` 遗漏 `customArtifacts`；`SingleAsyncDispatchPerTurnHook` 死锁；`AsyncTaskDeliveryCardBridge` 并发双卡与终态回滚 |
| **合计** | **全 8 仓 + 总仓** | **89.2** | **1** | **13** | **28**（去重收敛后约 16 项） | 全部阻断项已于 `v1.2.0-rc.3` 清零 |

---

## 二、`1 P0 + 13 P1` 及二轮增补修复核销台账

### P0（1/1 已根治）
- **`R07-P0-1`**（`agent-runtime-sqlalchemy/adapters/artifact.py`）：`_load_checked` 与 `delete` 改走对称 `_normalize_expected_owner()`（优先 `try_encode_owner`，失败 Fail-Closed 抛 `ArtifactSecurityError`），写路径 `_encode_owner_for_write()` 同步 Fail-Closed，并全覆盖变换型 `owner_codec`、`int`（含 `0` 与 `"007"`）及 `None`。

### P1（13/13 + 二轮 2/2 + 跨包前提 1/1 已根治）
1. **`agent-llm` `keyed_pool.py`**：`get_or_create()` 首次持锁命中活跃键时立即将 `evicted_routers` 并入 `_pending_close`，杜绝 TTL 过期路由器永久泄漏。
2. **`safe-sql` `column_scope.py` + `ast_guard.py`**：补齐 2/3/4 段（及深层）结构体点号访问解析与 `root_columns` 收集，同步封堵 `blocked_columns` 与 `columns` 白名单 Fail-Open 绕过；二轮复审进一步抓出并封堵存量遗留死角 **`EXISTS / COUNT (<struct>.*)`**（引入 `exact_table_match` 区分表级通配符与结构体列级通配符，37/37 专项实测全通零误杀）。
3. **`agent-core` `app.py` + `kernel.py`**：`register_progressive_disclosure(disclosure_mode=...)` 同步更新 `self.kernel._cfg`，且 `with_pipeline` 克隆时保留当前生效 `_visibility_reconciler._disclosure_mode`，确保 `SubagentSpec(preserve_tool_prefix=True)` KV 前缀字节级一致。
4. **`agent-runtime-fastapi` `_helpers.py`**：在 `closing_async_iter(raw_stream)` 内围绕 `await pending_first_task` 增设内层 `try...finally`，确保先 cancel 并等待 `pending_first_task` 退出再调用 `raw_stream.aclose()`，根治 `RuntimeError: aclose(): asynchronous generator is already running` 并保障 `on_disconnect()` 取消生效。
5. **`agent-runtime` `coordinator.py` / `turn_runner.py` / `session.py` / `_audit_helper.py`**：增加 `not saw_terminal` / `not session._saw_terminal_frame` 保护、先写 `_final_audit` 再标记 `"written"`、保留宽限期内自然完成的 `salvaged_terminal` 终态帧，确保 DB 审计、终态帧与 Outcome 三者一致。
6. **`agent-runtime` `turn_runner.py` / `coordinator.py`**：统一封装 `_cancel_and_track_flush_task()` 覆盖全部 5 条外部取消与 `aclose()` 超时路径，彻底消除 `session._flush_task` 孤儿任务泄漏。
7. **`agent-runtime-sqlalchemy` `adapters/artifact.py`**：全路径（`SELECT`/`UPDATE`/`DELETE`/`purge_expired`）统一叠加 `*self._spec.base_where`；`metadata` 仅在 `INSERT` 且不在 `fixed_values` 时默认 `{}`，`UPDATE` 严禁带默认 `metadata: {}`。
8. **`agent-runtime-sqlalchemy` `adapters/artifact.py`**：`save`/`save_file` 写前 `_load_existing_owner()` 拦阻跨用户/无主覆写劫持，`_upsert_metadata` 的 `UPDATE` 与 `IntegrityError` 并发分支同步属主约束；`_compensate_delete_object()` 删对象前复查 `_key_exists()` 防止并发新建 TOCTOU 误删已提交健康对象。
9. **全 7 个发包仓 `release_check*` 正则边界**：收紧 CHANGELOG 节标题边界（杜绝 `1.2.0` 误匹配 `## [1.2.0-rc.2]` 与畸形 `## [1.2.0]-rc.2`），6 个 Python 仓同步通过 AST 校验各自 `__init__.__version__`（`agent-core` 另校 `migration_map.json`）。
10. **`agent-web-core` `turn-snapshot.ts`**：`mergeLegacyMetadata` 拆分为三档确定性写入（`原键 > 显式 alias > 通用 camelize`），与键序无关且拦截原型污染键。
11. **`agent-web-core` `turn-snapshot.ts` + `persisted-hydrate.ts`**：`hydrateTurnState` 的 `customArtifacts` 复用导出常量并贯通 `itemOptions`，跳过空 `artifactId`。
12. **`agent-plugins` `dispatch.py` + `agent-core` `context.py` / `loop_steps.py` / `kernel.py`**：执行期实查发现 `AgentContext` 缺少 `step: int` 字段，最小化补齐 `AgentContext.step: int = 0`（`stream_spec` 入口复位为 `0`、`loop_steps.py` 每步递增同步），配合 `SingleAsyncDispatchPerTurnHook` 步号感知清理机制，真实消除后续 Hook 短路或同批 `ToolPauseHitl` 导致的跨步死锁。
13. **`agent-plugins` `im/delivery.py`**：复用引用计数回收的 `_KeyedAsyncLockPool` 按 `task_uid` 序列化回调；二轮复审进一步升级终态单调守卫，同时阻断非终态回滚、跨终态互覆（`succeeded` ↔ `failed` ↔ `cancelled`）与 `failed` ↔ `expired` 互覆（同终态补充 `artifactUrl` 仍放行），并将 `on_task_created` 的 `_remember_view` 延后至发卡成功拿到有效 `msg_id` 后执行。

### 精选高价值 P2（全部一并修复）
- **`agent-protocol`**：`release.yml` npm 发布补齐 `npm view` 幂等跳过与 `--no-provenance` 回退；`TurnUsage.cache_hit_pct` 拒绝非 `int | float` 与 `bool`；`events.py` 外部自定义 `BaseModel` 走 wire 键名校验。
- **`agent-llm`**：`aclose_current_loop()` 防取消丢 `_pending_close`、`aclose()` 后置快照 `_bg_close_tasks`、删除死方法 `_track_bg_task` 并修正 `retired_count` docstring；`OpenAiEmbeddingsAdapter` 补 `raise_for_inline_error`。
- **`safe-sql`**：`StaticCheckIssue.details` 包装为只读 `MappingProxyType`。
- **`agent-core`**：`compat_check.py` 4 处修复（`AgentKitProfile`/`SubagentRunnerConfig` 豁免、`_merge_loop_envs` 双分支清理、`_has_non_none_kw`、`from tidaltolabs.agent_core import egress_guards`）；`AgentKitProfile.fallback_builder` 透传显式 `prompt_catalog` 至默认 `surface_guard`；Step 1 `step_options_resolver` 消除无变化双调并回填 `post_fp`；读侧兼容 camelCase `resultKind`。
- **`agent-runtime`**：`redis_codec.py` Lua 直传 `stream_maxlen` 与 `VAR_KEYWORD` 兼容；`redis_lua.py` 禁用 `SCRIPT` 回退 `eval` 并按客户端缓存（含 `TypeError` 兜底不可弱引用代理）；`session.py` 混合 `tool_result` 部分回退清脏标记与收窄 `placeholderCallIds`；`artifact.py` 新增 `wait_background_tasks()`。
- **`agent-plugins` + `agent-eval`**：`excel/granularity.py` 支持 `sql_profile`；`ReportFastRouteHook` 接入双语 `_i18n` 与 `bind_prompt_catalog`；`GoldenEvalRunner._run_one` 接入 `RichTelemetryBuffer`；`release_check.py` 仅在预发布 Tag 输出 `--prerelease=allow`。
- **`agent-kit` / `agent-web-demo`**：`scripts/test-e2e.mjs` 默认 wheel 目录去 `1.2rc1` 版本硬编码改为 `/tmp/agent-kit-wheels-dist`；Demo `mockFetch.ts` 版本对齐 `1.2.0-rc.3`。

---

## 三、验证矩阵与三轮独立只读红队复审结论

### 1. 真基础设施与真跨仓 E2E 实测（基于当前 `1.2.0rc3` 源码现构 9 wheels）
- **真 Docker 基础设施（Redis 7 + PostgreSQL 16，`@pytest.mark.infra`）**：**16 / 16 PASSED（0 skipped）**
  - `safe-sql`：5/5 passed（`0.23s`）
  - `agent-runtime`：2/2 passed（`0.36s`）
  - `agent-runtime-sqlalchemy`：6/6 passed（`0.85s`）
  - `agent-plugins`：3/3 passed（`0.42s`）
- **真跨仓 E2E（`scripts/test-e2e.mjs`）**：
  - `mode=memory`（`--fresh`）：**12 / 12 PASS**（`4964.2ms`）
  - `mode=infra`（真 Redis 7 + 真 PG 16）：**14 / 14 PASS**（`5264.5ms`）

### 2. 三轮独立只读红队复审最终结论
- **路 1（`agent-protocol`、`agent-llm`、`safe-sql`、`agent-core`）**：二轮精准拦出 `safe-sql` `EXISTS / COUNT (<struct>.*)` 遗留死角并收紧 3 仓正则；三轮定点复测 37/37 专项全过 → **`PASS（0 P0 / 0 P1）`**。
- **路 2（`agent-runtime` 3 包、`agent-web-core`、`agent-plugins`/`agent-eval`、`agent-web-demo`、`scripts/test-e2e.mjs`）**：二轮精准拦出 `im/delivery.py` 跨终态互覆及首创发卡失败卡死重试；三轮定点复测确认闭环 → **`PASS（0 P0 / 0 P1）`**。

### 3. 本地单测与覆盖率快照（均 `>= 85%`、`ruff`/`mypy`/`tsc` 0 错误）
- `agent-protocol`：Py **50 passed（`96.33%`）** / TS **42 passed（Lines `87.23%`）**
- `agent-llm`：**137 passed（`90.38%`）**
- `safe-sql`：**116 passed（`93.81%`）**
- `agent-core`：**158 passed（`90.99%`）**
- `agent-web-core`：**13 文件 / 115 passed（Lines `95.06%`）**
- `agent-runtime`：主包 **103 passed（`87.96%`）**、`sqlalchemy` **53 passed（`90.29%`）**、`fastapi` **25 passed（`94.29%`）**
- `agent-plugins`：插件 **149 passed（`90.82%`）**、`agent-eval` **33 passed（`90.12%`）**（25 非 runtime 模块零渗漏）
- `agent-web-demo`：**6 文件 / 40 passed** + `vite build`（`123ms`）

---

## 四、保留至 `v1.2.1+` 的非阻断观察池

- `agent-runtime`：`coordinator.py` 宽限期 `next_task` 非 `StopAsyncIteration` 异常与重构 `DonePayload` 透传 `usage`/`telemetry`、`session.py` `dirty_key` 补 `"only_if_placeholder"`、`release_check.py` 冒号标题兼容。
- `agent-runtime-sqlalchemy`：`mapping.py` `try_encode_owner` 统一包装非 `ValueError/TypeError` 异常；无 CAS 后端双用户同键并发首写底层字节覆盖边界。
- `agent-web-core`：`conversation-session.ts`（`779 LOC`）自然拆分与透传 `normalizeOptions`；字典键原型防线强化。
- `agent-plugins` / `agent-eval`：`im/delivery.py` 非标准状态别名互斥扩展；`excel/hitl.py` 与 `policies.py` 方言透传；`RichTelemetryBuffer` 多条 `evidence_meta` 归并；`async_runner.py` 远端 HITL 续轮补传 `metadata`/`selectedOptionIds`。
- `safe-sql`：`StaticCheckIssue.details` 深层只读封装；`column_scope.py` 未命中表源的 2 段投影别名放宽评估。
- `agent-kit`：`version-matrix.mjs --strict` 增加全仓自身版本 `--lockstep` 检查；`AgentRuntimeHandlers` / `SingleAsyncDispatchPerTurnHook` 构造器后续 `2.0` 或可选 Config 演进（保持 `1.x` 兼容）。
- 各仓 `v1.2.0-rc.3` 最终公网 Commit / Tag 与全生态终验结果见 [版本兼容矩阵](../COMPATIBILITY.md)。
