---
title: M47 · agent-eval 五件套增强与三集防过拟合门禁
type: milestone
status: candidate-verified
milestone: M47
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
  - "[[D50-bounded-read-surface-and-static-validator]]"
  - "[[D52-three-set-eval-gate-human-signoff-and-downloadable-archive]]"
---

# M47 · `agent-eval` 五件套增强与三集防过拟合门禁

> **并行批次**：`v1.3 · Wave 3A`（依赖 `M44`、`M45`、`M46a`；与 `M48` 分属 `repos/agent-plugins` 与独立第 9 子仓 `repos/agent-evolve`，无同仓写权冲突，可并行或顺序推进）。

## 一、目标与设定点

吸收 `google-research/harness2` 实战验证最扎实的 5 项评测工程护栏，在保持 `tidaltolabs-agent-eval` 零 `agent-runtime` 硬依赖的前提下，落地双指纹原子续跑 `runmark`、`None != 0` 评审失败隔离、`BlindComparator` 匿名洗牌盲选（含反序翻转率检查）、`LeakageTripwire` 防泄密绊线、标准轨迹投影器（`obs_trunc >= 10_000`），以及面向演进收敛的 `ThreeSetGate`（诊断集 / 全量回归集 / 隐藏 Holdout 集），同时在 `agent-plugins` 补充工具契约导出与参考适配器。

- **关联约束 / 决策**：`C87`、`C89`、`C93` / `D50`、`D52`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-eval` 内实现 Git 工作区、后台 Worker 或 Harness² 搜索循环（归 `M48` 的 `agent-evolve`）；
  - 不向 `agent-eval` 引入 `agent-runtime`、`sqlalchemy` 或 `fastapi` 硬依赖；
  - 不在未通过 `Q2` 一致性探针前将 `BlindComparator` 设为主门禁替代确定性规则判定。
- **止损条件（Kill Criteria）**：若 `BlindComparator` 在 `M49` 真实样本探针中反序洗牌翻转率 `>= 10%` 或人工一致率 `< 80%`，则锁定为仅辅助人工审阅提示，禁止接入自动淘汰分支（遵守 `D52`）。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M44`、`M45`、`M46a`。
- **独占写权路径（Shard）**：`repos/agent-plugins/packages/agent-eval/**`、`repos/agent-plugins/src/**`、`repos/agent-plugins/tests/**`。
- **默认只读共享边界**：`repos/agent-evolve/**`（`M48`）、其他 7 个既有子仓、`docs/architecture/A12*`、`ROADMAP.md`。
- **上游调研**：[02-google-harness2-architecture.md](../research/02-google-harness2-architecture.md) §2.3、§2.5、§2.7、§3.2。

## 四、交付物

- [ ] **`runmark.py` 双指纹完成标记**：
  - 记录 `checkpoint_sha256`、`case_inputs_sha256`、工具契约版本号，通过临时文件 + `os.replace` 原子写入；
  - 实现 `is_reusable()` 与可读诊断 `why_not()`；集成至 `runner.py` 与 `async_runner.py`（可选开启，默认向后兼容）。
- [ ] **`judge.py` `None != 0` 失败隔离**：
  - 固化 `JudgeResult.graded: bool`；评审超时/解析失败/异常一律记 `graded=False`、`score=None`，永不入均值分母、永不写入缓存；
  - 同步更新 `compare.py` 与 `metrics.py` 输出 `ungraded_count` 与有效样本分母。
- [ ] **`blind_comparator.py` 确定性匿名盲选对比器**：
  - 基于 `sha1(case_id | seed)` 确定性洗牌生成 `A..Z` 匿名标签；支持反序双评（检测位置偏置并输出 `flip_detected`）；
  - 可注入 `agent-llm` `JudgmentSpec` 或任意外部判别回调（如离线 `gemini-api decide` 适配），严格中性失败回退且绝不覆盖确定性门禁结果。
- [ ] **`leakage.py` 防泄密绊线（`LeakageTripwire`）**：
  - 扩展既有 `boundary.py`：提供 `assert_no_leak_paths(root, leak_globs)` 与 `assert_no_verdict_markers(tree_or_dir, extra_markers=())`，同时支持扫描 `expected_answer`、`rubric`、`deterministic_eval_summary`、`passed_count`、`pass_rate` 等标记词，命中硬抛 `LeakageError`（携带路径与偏移摘要，脱敏不回显敏感值）。
- [ ] **`trajectory_render.py` 标准轨迹投影器**：
  - 将 `TurnSnapshot` / `EvalTrace` 投影为统一的 `[ACTION]` / `[OBSERVATION]` / `[ERROR]` Markdown 语法；
  - 构造期硬断言 `obs_trunc >= 10_000`（默认 `50_000`），截断处追加显式标记 `…(+{n} chars — render truncation)`，防止下游分析器误判为求解器故障。
- [ ] **`three_set_gate.py` 三集防过拟合门禁**：
  - 接收 `diag`（诊断集）、`regression`（全量黄金回归集）、`holdout`（隐藏留出集）三组评估汇总；
  - 强制规则：`diag` 较基线提升（或达目标）、`regression` 零退化（可配置容差，默认 `0.0`）、`holdout` 不低于基线（并检查样本量下限防小样本噪声），返回结构化 `ThreeSetGateVerdict`。
- [ ] **零凭据本地确定性演练入口**：新增 `agent_eval.demo`（参考 `harness2-demo`），使用本地确定性桩完整跑通双指纹续跑、崩溃隔离、`LeakageTripwire` 与 `ThreeSetGate`。
- [ ] **`agent-plugins` 薄适配辅助**：提供从 `AgentRuntimeApp` 导出精简 `tools_manifest.json` 的纯函数辅助，严守非 runtime 子包零加载 `agent_runtime`。

## 五、机验 Eval 契约（核心门禁）

- **L1（确定性单测 / 类型 / Lint）**：`agent-eval` 与 `agent-plugins` 全部 `pytest`、`ruff`、`mypy` 全绿；
- **L2（隔离依赖与对抗门禁）**：干净环境验证 `import tidaltolabs.agent_eval` 零加载 `agent_runtime` 与 `agent_evolve`；实测 `obs_trunc < 10_000` 抛 `ValueError`、Judge 异常返回 `graded=False` 不污染均值、三集门禁准确拦下回归与过拟合案例。

```eval-manifest
version: 1
milestone: M47
checks:
  - id: m47-agent-eval
    level: L1
    cmd: "uv run --directory repos/agent-plugins pytest packages/agent-eval/tests && uv run --directory repos/agent-plugins ruff check packages/agent-eval/src packages/agent-eval/tests && uv run --directory repos/agent-plugins mypy packages/agent-eval/src"
    expect_exit: 0
  - id: m47-agent-plugins
    level: L1
    cmd: "uv run --directory repos/agent-plugins pytest tests && uv run --directory repos/agent-plugins ruff check src tests && uv run --directory repos/agent-plugins mypy src"
    expect_exit: 0
  - id: m47-eval-demo
    level: L2
    cmd: "uv run --directory repos/agent-plugins python -m tidaltolabs.agent_eval.demo"
    expect_exit: 0
  - id: m47-eval-isolation
    level: L2
    cmd: "uv run --directory repos/agent-plugins python -c \"import sys, tidaltolabs.agent_eval; assert not any(m.startswith(('tidaltolabs.agent_runtime','tidaltolabs.agent_evolve')) for m in sys.modules)\""
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：无数据库 DDL 变更（仅本地 `runmark` JSON 原子文件与评测报告 JSON 契约增量）。
- **已知风险**：`LeakageTripwire` 若默认标记词过宽，可能误杀包含 `"pass_rate"` 等合法业务字段的 BI 报表轨迹——因此须支持按宿主配置 `ignore_fields` 仅限特定合法业务键，严禁直接关掉全局扫描。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. 出现必须改动 `agent-runtime` 或向 `agent-eval` 添加 runtime 硬依赖的情况 → 停机上报；
  3. 发现 `None != 0` 语义被破坏（异常被记为 `0` 分） → 停机上报；
  4. 触及非目标（塞入 Git/Worker 循环） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-plugins` `eda73ab` | 修复 P1-09/10/11 + P2-4/6/8；`agent-eval` 与 `tools_manifest` 隔离零渗漏 | `agent-eval` & `agent-plugins` `pytest`/`ruff`/`mypy` + R08 探针 | `0` | `agent-eval` 41 passed；`agent-plugins` 151 passed；0 P0 / 0 P1 | 低危 P2：`runmark.py` 缓存 SHA、`blind_comparator.py` 分隔符（详见 [R08](../reviews/R08-v1-3-redteam-audit.md)） |
