---
title: M44 · L0 Checkpoint 遥测字段、演进预算熔断与匿名判别辅助
type: milestone
status: candidate-verified
milestone: M44
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[D47-code-spine-vs-checkpoint-bundle-and-static-first]]"
  - "[[D49-differential-image-rest-and-shadow-write-isolation]]"
---

# M44 · L0 Checkpoint 遥测字段、演进预算熔断与匿名判别辅助

> **并行批次**：`v1.3 · Wave 1`（`agent-protocol`、`agent-llm`、`safe-sql` 三仓内部完全正交并行）。

## 一、目标与设定点

在不破坏 `v1.2.0` 任何公开契约与黄金夹具字节级输出的前提下，完成 L0 三仓对 `v1.3.0` 的最小基座扩展：在 `agent-protocol` 透传可选的 `runtimeKey`/`checkpointId`/`checkpointSha` 溯源字段，在 `agent-llm` 提供 `EvolveBudgetGuard` 硬预算熔断原语与匿名成对判别辅助函数，并校验 `safe-sql` 纯净兼容与零耦合基线。

- **关联约束 / 决策**：`C85`、`C94` / `D47`、`D49`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-protocol` 新增重型 Evolve 专属事件流（演进可观测走独立管理 REST，避免膨胀 19 类核心对话 SSE）；
  - 不在 `agent-llm` 引入任何外部代理或 CLI 封装（如 `litellm[proxy]` / OpenCode CLI）；
  - 不在 `safe-sql` 混入任何 Checkpoint、Evolve 或业务词表逻辑（保持 `D32` 纯净边界）。
- **止损条件（Kill Criteria）**：若双端 `protocol-v1.schema.json` 新增可选字段导致 `v1.2.0` 任一黄金夹具在 `exclude_none=True` 下出现非零 diff，立即回滚 Schema 变更并重新核对默认值策略。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`v1.2.0` GA 基线（无前置 `v1.3` 里程碑）。
- **独占写权路径（Shard）**：
  - `M44a`：`repos/agent-protocol/**`
  - `M44b`：`repos/agent-llm/**`
  - `M44c`：`repos/safe-sql/**`
- **默认只读共享边界**：其他 5 个子仓、`docs/architecture/A12*`、`ROADMAP.md`、目录索引 `README.md`（并行期间变更暂存 `.eng-pending/M44-*.md`）。
- **上游调研**：无需新增外部调研，依据见 [02-google-harness2-architecture.md](../research/02-google-harness2-architecture.md) 与 [A12](../architecture/A12-v1-3-harness-checkpoint-and-evolve-architecture.md)。

## 四、交付物

- [ ] **`agent-protocol`（Py + TS + JSON Schema）**：
  - `schema/protocol-v1.schema.json`、Python 模型、TS 类型与双端归约/快照结构新增可选 `runtimeKey`、`checkpointId`、`checkpointSha`（均默认 `None` / `undefined`）；
  - 扩展双端测试校验未传三字段时 `exclude_none=True` 零 diff，传入时正确往返序列化并写入 `TurnSnapshot`；
  - 同步 `package.json`/`pyproject.toml` 锁步版本至 `1.3.0-rc.1` / `1.3.0rc1`（仅在统一发版窗口执行）。
- [ ] **`agent-llm`**：
  - 新增 `EvolveBudgetGuard`（`max_tokens`、`max_usd`、`max_calls` 硬上限，`record(usage)` 超限即抛 `BudgetExceededError`，线程/协程安全）；
  - 新增匿名选项洗牌辅助（`deterministic_shuffle_candidates`）与 `JudgmentSpec` 低成本判别适配辅助，严守 `C06`（零依赖 `agent-protocol`）；
  - 补充边界单测与 `hypothesis` 属性测试（累加单调性与并发超限熔断）。
- [ ] **`safe-sql`**：
  - 确认现有 `SafeSqlProfile` / `AllowedTableSpec` / `StaticCheckErrorCode` 满足 `agent-core` `SurfaceValidator` 与 `agent-evolve` 只读校验调用，补充零回归基线确认与必要导出说明。

## 五、机验 Eval 契约（核心门禁）

- **L1（确定性单测 / 类型 / Lint）**：Py `pytest`、`ruff`、`mypy` 与 TS `verify` 全绿；
- **L2（跨端契约与隔离打包）**：`node scripts/contract-check.mjs` 双端黄金夹具与 Schema 校验全绿，构建 3 个 wheel + 1 个 `.tgz` 至 `/tmp/agent-kit-1.3rc1-dist/` 并验证零依赖越界。

```eval-manifest
version: 1
milestone: M44
checks:
  - id: m44-protocol-py
    level: L1
    cmd: "uv run --directory repos/agent-protocol pytest && uv run --directory repos/agent-protocol ruff check src tests && uv run --directory repos/agent-protocol mypy src"
    expect_exit: 0
  - id: m44-protocol-ts
    level: L1
    cmd: "pnpm --dir repos/agent-protocol run verify"
    expect_exit: 0
  - id: m44-llm
    level: L1
    cmd: "uv run --directory repos/agent-llm pytest && uv run --directory repos/agent-llm ruff check src tests && uv run --directory repos/agent-llm mypy src"
    expect_exit: 0
  - id: m44-safesql
    level: L1
    cmd: "uv run --directory repos/safe-sql pytest && uv run --directory repos/safe-sql ruff check src tests && uv run --directory repos/safe-sql mypy --strict src"
    expect_exit: 0
  - id: m44-contract-check
    level: L2
    cmd: "node scripts/contract-check.mjs"
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：仅在 `protocol-v1.schema.json` 增加 3 个可选字符串属性，无数据库 DDL 变更（兼容 `additionalProperties: false` 严格校验）。
- **已知风险**：`TurnSnapshot` 与 `TurnFrameAccumulator` 若遗漏转发新可选字段，会导致上层 `agent-runtime` Pin-on-Ingress 打标断链。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 检查失败 → 停机上报；
  2. 发现需要修改非独占 Shard（如 `agent-core`）或破坏 `v1.2.0` 公开签名 → 停机上报；
  3. 发现客观约束 `C85`（零 diff）在现有 Pydantic/Schema 机制下不成立 → 停机上报；
  4. 触及既定非目标（如试图在 `agent-llm` 塞入外部 CLI/代理依赖） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-protocol` `c19ddb3` / `agent-llm` `788145d` / `safe-sql` `8153cdd` | C85 缺省零 diff；`DecisionTelemetry` 三字段完整 | `contract-check.mjs` + `agent-llm` `pytest`/`ruff`/`mypy` | `0` | 73/73 夹具一致；`agent-llm` 145 passed（P2-9 已修复）；无 P1 | 待统一 RC1 升版与 `agent-protocol` Python 侧空白溯源加固（见 [R08](../reviews/R08-v1-3-redteam-audit.md)） |
