---
title: M16 · L0/L1 流式零内存落盘、SQL 投影原语与 HITL 内核/前端接缝
type: milestone
status: active
milestone: M16
version_range: 1.0.0b7 / 1.0.0-beta.7
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A05-excel-report-hitl-pipeline-and-streaming]]"
---

# M16 · L0/L1 流式零内存落盘、SQL 投影原语与 HITL 内核/前端接缝（`1.0.0b7` / `1.0.0-beta.7`）

## 一、目标

围绕 [A05](../architecture/A05-excel-report-hitl-pipeline-and-streaming.md) 约束 `C41`、`C42`、`C43`、`C47`，打通 L0/L1 四仓核心基础设施：`safe-sql[ast]` 多方言 SQL 投影提取与安全隐式列注入原语、`agent-core` 文件流式 `ArtifactResult` 与 `emitted_task_uids`/`terminal_phase_override` 接缝、`agent-runtime` 原子双清理异步交付管线，以及 `agent-web-core` 零 0.x 垫片表单控制与并发子代理审计归组修复。

## 二、非目标

- ❌ 不更改 `agent-protocol` 与 `agent-llm` 协议与模型层契约（维持 `1.0.0b6` / `1.0.0-beta.6`）；
- ❌ 不包含 L2 业务插件扩展与 Demo UI（由 `M17`–`M19` 承接）；
- ❌ 下游 `pyproject.toml` / `package.json` 不硬写未发布上游版本下界，采用本地隔离产物验收，暂不推远端或发版。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `safe-sql` `ast_guard.py`（`parse_single_sql`、`_require_sqlglot`）；`agent-core` `app.py`（`ArtifactResult`）、`context.py`（`AgentContext`）、`hooks.py`（`TurnFinalizeOutcome`）、`phases.py`（`TurnRunContext.next_frame`、`FinalizePhaseHandler`）；`agent-runtime` `artifacts.py`（`ArtifactStore.save_file`、`LocalFsArtifactStore`、`InMemoryArtifactStore`）、`async_runner.py`（`AsyncJobManager._run_job`）；`agent-web-core` `packages/state/src/{index.ts,turnController.ts,hydrateTurnState.ts}` |
| 哪些接口需增删调整 | 1. `safe-sql`：新增导出 `extract_select_physical_columns`、`HiddenColumnSpec`、`HiddenColumnInjectionResult`、`inject_hidden_select_columns`。<br>2. `agent-core`：`ArtifactResult` 扩展互斥 `file_path` / `delete_source_after_save` 与 `is_file_backed`（保持前 4 字段顺序）；`AgentContext` 增 `emitted_task_uids: set[str]`；`TurnFinalizeOutcome` 增 `terminal_phase_override: TurnPhase \| None = None`。<br>3. `agent-runtime`：`AsyncJobManager._run_job` 接入 `save_file` 与 `finally` `asyncio.shield` 双清理；`LocalFsArtifactStore.save_file` 原子 `.part` 落盘与先校验后 `stat`；`InMemoryArtifactStore.save_file` 切至 `asyncio.to_thread`。<br>4. `agent-web-core`：`@tidaltolabs/agent-state` 新增导出 `hitl-form.ts`（9 个无头导出 + `TurnController.buildFormHitlResolution` 薄封装）与 `audit-steps.ts`（`groupSubagentAuditSteps`）。 |
| 冲突点与强约束 | `ArtifactResult` 必须允许 `content=b""` 作为合法非空字节产物；`inject_hidden_select_columns` 不得绕过 `blocked_columns` 与自连接/派生表拦截；`hitl-form.ts` 严格零 `snake_case` 线缆兼容垫片。 |
| 受哪些决策约束 | `C41`–`C43`、`C47`、`D17` 及总仓 `AGENTS.md` 零业务硬编码规范。 |

## 四、交付物

- [ ] `repos/safe-sql`（`1.0.0b7`）：新增 `extract_select_physical_columns` 与 `inject_hidden_select_columns`，含 4 方言单元测试并产出本地 wheel；
- [ ] `repos/agent-core`（`1.0.0b7`）：完成 `ArtifactResult` 文件产物扩展、`emitted_task_uids` 去重与 `terminal_phase_override` 终态覆写，产出本地 wheel；
- [ ] `repos/agent-runtime`（`1.0.0b7`）：完成 `AsyncJobManager` 流式落库与竞态原子双清理、`LocalFsArtifactStore`/`InMemoryArtifactStore` 加固，产出本地 wheel；
- [ ] `repos/agent-web-core`（`1.0.0-beta.7`）：新增 `hitl-form.ts` 与 `audit-steps.ts` 并通过测试，打包本地 tarball。

## 五、数据模型变更

- `ArtifactResult`：`content` 放宽为 `bytes | None = None`，追加 `file_path: Path | None = None` 与 `delete_source_after_save: bool = False`；
- `AgentContext` 新增 `emitted_task_uids: set[str]`；`TurnFinalizeOutcome` 新增 `terminal_phase_override: TurnPhase | None = None`；
- 无数据库 DDL 变更。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 | 4 方言（`starrocks`/`mysql`/`postgres`/`duckdb`）列提取与注入；`ArtifactResult` 互斥校验与 `b""` 边界；`hitl-form.ts` 布尔拒收、C18 剥离、`revisionsExhausted` 消死锁；`groupSubagentAuditSteps` 并发子代理归组 | 四仓各自 `tests/` |
| 集成测试 | `AgentContext.emitted_task_uids` + `FinalizePhaseHandler` 覆写 `parked_hitl`；`AsyncJobManager` 挂载 `ArtifactResult(file_path=...)` 全流程交付 | `agent-core` / `agent-runtime` |
| 故障注入 & 竞态测试 | `inject_hidden_select_columns` 拦截自连接/`SELECT *`/敏感列及二次解析回环；`AsyncJobManager` 执行期取消/上传中断/元数据写入失败时的临时文件与孤儿对象原子清理 | `safe-sql` / `agent-runtime` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] safe-sql / agent-core / agent-runtime 均满足 AGENTS.md ruff / mypy / pytest 覆盖率标准
[x] agent-web-core 通过 pnpm run check（build / typecheck / test）
[x] 波尾独立只读审查 -> 修复 -> 复审达成 0 P0 / 0 P1，4 仓均已在本地提交
```

## 八、风险与未决

- `TurnFinalizeOutcome.terminal_phase_override` 仅允许跃迁至 `ALLOWED_TRANSITIONS["finalize"]` 中声明的合法阶段（严禁绕过状态机白名单）；若与既有协议状态集冲突须暂停核对。

## 九、验收记录

- **Wave 1 独立审查（`050ce745`）**：复审确认 **0 P0 / 0 P1 PASS**。
- **各仓验证与公开发布提交（OIDC Release 全通，PEP 740 HTTP 200）**：
  - `safe-sql` (`5eb9a2aad73e99610d7b7b5bed24501b1de21c42`, tag `v1.0.0-beta.7`)：`ruff` 0 错、`mypy` 8 文件 0 错、`pytest` 23 passed，覆盖率 92.19%；
  - `agent-core` (`b3f2cda18cb05111d7a3df054f5dbc8f5122c3e5`, tag `v1.0.0-beta.7`)：`ruff` 0 错、`mypy` 33 文件 0 错、`pytest` 58 passed，覆盖率 91.45%；
  - `agent-runtime` (`bb76203a7e17aadd28f314df6be4f5a3aac74662`, tag `v1.0.0-beta.7`)：`agent-core>=1.0.0b7`、`ruff` 0 错、`mypy` 24 文件 0 错、`pytest` 40 passed，覆盖率 85.83%；
  - `agent-web-core` (`b392c6f81b8a7a710e34b32a98c23fdbf8574ae3`, tag `v1.0.0-beta.7`)：`pnpm run check` 6 文件 / 34 passed，语句覆盖率 90.19%，已发布 npm `beta` 频道（`latest` 维持 `0.5.0`）。
