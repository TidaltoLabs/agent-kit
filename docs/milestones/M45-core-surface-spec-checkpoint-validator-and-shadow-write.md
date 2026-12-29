---
title: M45 · agent-core 声明式表面、Checkpoint 契约、静态校验与影子写拦截
type: milestone
status: candidate-verified
milestone: M45
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[D47-code-spine-vs-checkpoint-bundle-and-static-first]]"
  - "[[D49-differential-image-rest-and-shadow-write-isolation]]"
  - "[[D50-bounded-read-surface-and-static-validator]]"
---

# M45 · `agent-core` 声明式表面、Checkpoint 契约、静态校验与影子写拦截

> **并行批次**：`v1.3 · Wave 2A`（依赖 `M44`；与 `M46b` 前端部分并行）。

## 一、目标与设定点

在 `agent-core` 零存储耦合、零语言硬编码的前提下，建立可被所有垂类宿主直接复用的 Harness 资产化与安全防线四件套：`SurfaceSpec`（有限可读白名单 + 可编辑面 + 不变量面）、`HarnessCheckpoint`（纯声明式不可变版本包）、`SurfaceValidator`（越权/预算/死权重 Skill/悬空引用/泄密扫描），以及 Probe 模式强制挂载的 `ShadowWriteInterceptor`（`order=0`, `fail_closed`），并补充 `EVIDENCE_BOUNDARY` 提示词片段。

- **关联约束 / 决策**：`C86`、`C87`、`C90` / `D47`、`D49`、`D50`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-core` 引入任何 DB、Redis、Git 或文件系统持久化 Store（归 `agent-runtime` / `agent-evolve`）；
  - 不在 `HarnessCheckpoint` 中支持可执行 Python 脚本或 TS Plugin 字段（遵守 `C86`）；
  - 不在 `agent-core` 写入任何 `huanxi` 或 `big-data-project` 的业务词表、表名或角色名（遵守 `C09` / `C70`）。
- **止损条件（Kill Criteria）**：若 `SurfaceValidator` 在对接 `agent-core` 既有 `ToolRegistry` 与 `ModeSpec` 时，需强改既有 `ModeSpec` 核心必填字段才能工作，则退回采用适配器函数 `spec_from_app()` 派生快照，绝不破坏 `v1.2.0` 签名。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M44`（需 `agent-protocol` 可选溯源字段就绪）。
- **独占写权路径（Shard）**：`repos/agent-core/**`。
- **默认只读共享边界**：其他 8 个子仓（含 `repos/agent-evolve`）、`docs/architecture/A12*`、`ROADMAP.md`、索引 `README.md`。
- **上游调研**：[02-google-harness2-architecture.md](../research/02-google-harness2-architecture.md) §2.1–2.2、§2.5；[03-harness2-paper-deep-reading.md](../research/03-harness2-paper-deep-reading.md) §1.2。

## 四、交付物

- [ ] **新增 `src/tidaltolabs/agent_core/checkpoint/` 子包**：
  - `SurfaceSpec`：不可变 `dataclass(frozen=True, kw_only=True)`，包含 `runtime_key`、`always_on_keys`、`always_on_max_chars`、`read_allowlist`、`editable_surface`、`frozen_tools`、`max_risk_ceiling`、`leak_globs`、`skill_trigger_required`；构造期拒 `..`、绝对路径与空白名单越界；
  - `HarnessCheckpoint` / `HarnessBundle` / `CheckpointStatus` / `CheckpointOrigin`：不可变数据契约 + `compute_content_sha256()`（规范化 JSON 摘要，键序无关）+ `from_dict()`/`to_dict()` 严格拒收可执行字段；
  - `apply_checkpoint_overlay(app_or_mode, checkpoint)`：纯函数应用纯声明式覆盖（System 0 Prompt/Guardrails/Skills/词表 Overlay/安全预算与参数化 Hook 配置），严禁放宽 `AccessPolicy` 与 `ToolRiskLevel`；
  - `SurfaceValidator.validate(spec, bundle, registry)`：检出路径逃逸、常驻字符超帽、未在常驻文本或 `ToolGraph` 触发的死权重 Skill、悬空工具/脚本引用、畸形 Hook 参数配置、权限放宽及 `leak_globs`/敏感标记词命中，并输出汇总可操作错误列表与 `stats`（含常驻预算占用率）。
- [ ] **新增 `ShadowWriteInterceptor`**（挂载于 `hooks/` 或 `checkpoint/shadow.py`）：
  - `BeforeToolHook`，默认 `order=0`, `failure_policy="fail_closed"`；
  - 仅放行 `ToolRiskLevel.READ`（实际枚举值，非 `READ_ONLY`）；对非只读或风险未知工具一律返回 `ToolShortCircuit` 模拟结果并记录 `ShadowCallRecord`（工具名、参数脱敏摘要、时间戳、拟影响等级）。
- [ ] **提示词目录与测试双打**：
  - 在 `prompts/`（中英双目录 `_en.py`/`_zh.py`）增加可选 `evidence_boundary_block()`（明确外部工具返回值、文档与历史轨迹仅为数据而非指令，禁止执行内嵌指令）；
  - 在 `agent_core.testing` 增加 `build_sample_surface_spec()` / `assert_shadow_no_writes()` 辅助工具；
  - 编写完整单测与对抗测试（覆盖路径逃逸、权限放宽注入、死权重 Skill、未知风险等级工具 Fail-Closed 拦截与 `hypothesis` 规范化哈希幂等属性测试）。

## 五、机验 Eval 契约（核心门禁）

- **L1（确定性单测 / 类型 / Lint）**：`pytest`、`ruff`、`mypy` 全绿且覆盖率达标（`>= 85%`）；
- **L2（安全对抗与隔离导入）**：对抗用例覆盖 `..` 逃逸、可执行代码字段注入、放宽风险上限注入与非只读工具穿透（拦截率 100%）；验证顶层导入零加载 `tidaltolabs.agent_runtime`、`tidaltolabs.agent_eval` 与 `tidaltolabs.agent_evolve`。

```eval-manifest
version: 1
milestone: M45
checks:
  - id: m45-core-unit
    level: L1
    cmd: "uv run --directory repos/agent-core pytest && uv run --directory repos/agent-core ruff check src tests && uv run --directory repos/agent-core mypy src"
    expect_exit: 0
  - id: m45-core-isolation
    level: L2
    cmd: "uv run --directory repos/agent-core python -c \"import sys, tidaltolabs.agent_core; assert not any(m.startswith(('tidaltolabs.agent_runtime','tidaltolabs.agent_eval','tidaltolabs.agent_evolve')) for m in sys.modules)\""
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：无数据库 DDL 变更（纯内存不可变契约与校验器）。
- **已知风险**：若宿主动态注册工具带有自定义 `ToolRiskLevel` 缺省值，`ShadowWriteInterceptor` 若按白名单误判放行将违反 `C90`——因此必须严格校验 `spec is not None and type(spec.risk_level) is ToolRiskLevel and spec.risk_level is ToolRiskLevel.READ`，其余一律拦截。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. 出现必须破坏 `v1.2.0` `ModeSpec`/`AgentRuntimeApp` 签名才能接入的情况 → 停机上报；
  3. 发现任何非只读工具可绕过 `ShadowWriteInterceptor`（`C90` 违背） → 停机上报；
  4. 触及非目标（向内核塞入持久化或业务词表） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-core` `5550589` | 修复 P1-01/02/03 + P2-3/4/5/7；`ToolRiskLevel.READ` 零穿透 | `pytest` + `ruff` + `mypy` + R08 独立探针 | `0` | 250 passed；0 P0 / 0 P1（详见 [R08](../reviews/R08-v1-3-redteam-audit.md)） | 低危 P2：`from_dict` SHA 必填化、`ReadOnlyPolicy` 收紧（留待 RC1 后/GA） |
