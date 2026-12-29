---
title: M48 · tidaltolabs-agent-evolve 引擎、按代归零 Git、跨代经验库与差分镜像模板
type: milestone
status: candidate-verified
milestone: M48
version_range: v1.3.0-rc.1
base_commit: 084dde84644087d7300a3b8a2f88c745741c02b9
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
  - "[[03-harness2-paper-deep-reading]]"
  - "[[D48-dual-git-epoch-reset-and-persistent-library]]"
  - "[[D49-differential-image-rest-and-shadow-write-isolation]]"
  - "[[D51-agent-evolve-package-placement-and-tableless-ports]]"
  - "[[D52-three-set-eval-gate-human-signoff-and-downloadable-archive]]"
---

# M48 · `tidaltolabs-agent-evolve` 引擎、按代归零 Git、跨代经验库与差分镜像模板

> **并行批次**：`v1.3 · Wave 3B`（依赖 `M44`、`M45`、`M46a`、`M47` 契约；因独立成仓 `repos/agent-evolve`，与 `M47` 无同仓写权冲突，编码阶段可并行或顺序推进，联调与 `eval-manifest` 验收依赖 `M47` 产物）。

## 一、目标与设定点

在独立第 9 个子仓库 `TidaltoLabs/agent-evolve`（本地路径 **`repos/agent-evolve`**）交付第 10 个公开 PyPI 包 **`tidaltolabs-agent-evolve`**（严格 PEP 420 零 `__init__.py`、无表微内核；PyPI OIDC 发布信息待远端仓库建立后由用户添加），完整实现 Harness² 离线自进化闭环引擎：`EvolveTarget` 协议、`RestTraceSource`（内部受鉴权 REST 只读拉取脱敏 Trace）、`EpochGitWorkspace`（发版换代归档后归零为 **0 历史 Initial Commit**）、跨代持久化 `ExperienceLibrary`（含四态因果反思与人工驳回批注回流）、`INV × DOM` 双维探索与对比合成（受 `read_allowlist` + `ShadowWriteInterceptor` + `EvolveBudgetGuard` 三重防护），以及 `EvolveWorker`、可选管理 API 与 `Dockerfile.evolve` 差分镜像参考模板。

- **关联约束 / 决策**：`C86`、`C87`、`C90`、`C91`、`C92`、`C93`、`C94` / `D48`、`D49`、`D51`、`D52`
- **基准 Commit（`base_commit`）**：`084dde84644087d7300a3b8a2f88c745741c02b9`

## 二、非目标与止损条件

- **非目标**：
  - 不在 `agent-evolve` 内置 ORM/DB 表绑定（仅通过窄端口消费，默认文件系统/内存实现）；
  - 不允许直连业务主仓 Git 进行写操作，也不允许在 Probe 阶段跳过 `ShadowWriteInterceptor`；
  - 不支持在线同步请求路径调用，也不耦合 OpenCode / Codex 等外部编码 CLI 进程；
  - 不在默认核心依赖中包含 `fastapi` / `uvicorn`（放入可选 `[server]` extra）。
- **止损条件（Kill Criteria）**：若发版前依赖扫描发现 `tidaltolabs-agent-evolve` 将 `sqlalchemy`、`fastapi` 或重型 ML 依赖泄露至最小生产包，立即阻断发版并回退修正依赖声明；若 `EpochGitWorkspace` 在真实 Git 测试中无法保证无冲突 `git apply` 到同基线仓，暂停交付直至修复 diff 规范化生成逻辑。

## 三、前置探查、依赖与写权 Shard

- **前置依赖**：`M44`、`M45`、`M46a`、`M47`（`M48` 与 `M47` 分属 `repos/agent-evolve` 与 `repos/agent-plugins`，无同仓写权冲突，可并行或顺序推进；仅在联调验收与 `agent-eval` wheel 依赖锁定阶段汇合）。
- **独占写权路径（Shard）**：
  - `repos/agent-evolve/**`（含独立 `pyproject.toml`、`src/tidaltolabs/agent_evolve/`、`tests/`、`.github/` 构建与 OIDC 发布流水线配置；PyPI OIDC Trusted Publisher 待远端仓库建立后由用户添加）
- **默认只读共享边界**：`repos/agent-plugins/**`（含 `agent-eval`）、其他 7 个既有子仓、`docs/architecture/A12*`、`ROADMAP.md`。

## 四、交付物

- [ ] **独立仓库与发行包骨架**：`repos/agent-evolve/pyproject.toml`（`tidaltolabs-agent-evolve`，PEP 420 `src/tidaltolabs/agent_evolve/` 零 `__init__.py`、`py.typed` 齐备、核心仅依赖 `httpx`/`agent-protocol`/`agent-llm`/`agent-core`/`agent-eval`，可选 `[server]` extra），附带 `.github/workflows` CI 与 PyPI OIDC 发布模板（待远端仓库建立后由用户绑定 Trusted Publisher）。
- [ ] **`target.py` & `trace_source.py`**：
  - `EvolveTarget` 协议：提供 `SurfaceSpec`、工具契约摘要、只读本地 Probe 执行入口（强制挂载 `ShadowWriteInterceptor`）与三集 Eval 入口；
  - `RestTraceSource`：受 Bearer/HMAC 鉴权的只读分页 REST 拉取器（支持退避重试、游标断点续拉与 `LeakageTripwire` 入站清洗）。
- [ ] **`epoch_git.py`（`EpochGitWorkspace`）**：
  - 锚定 `app_version` + `app_base_commit`；检测到换代时自动打包归档旧工作 Git 至 `archives/<runtime_key>/<old_epoch>/`，然后初始化 **0 历史 Initial Commit**（仅含当代基线 `surface/` 与 `manifest.yaml`）；
  - 收敛通过后原子提交干净 Checkpoint Commit + Tag（`ckpt/<id>`），可选附带基于 `app_base_commit` 校验可 `git apply --check` 的 `.patch` 守卫代码建议。
- [ ] **`library.py`（跨代 `ExperienceLibrary`）**：
  - 存放于独立 `persistent/<runtime_key>/library/<domain>/`，换代零丢失；
  - 实现四态因果反思记录（`helped`/`hurt`/`no_observed_effect`/`confounded`，严拒无证据臆造，支持 `NO_ENTRY`）；
  - 实现 `record_human_review(checkpoint_id, approved, note)`：将人工审批与驳回批注结构化写回对应领域经验库，并动态重建轻量 `INDEX.md`。
- [ ] **`engine.py`（`INV × DOM` 对比演进引擎）**：
  - 构建 Filesystem-as-Context 证据树（严格受 `SurfaceSpec.read_allowlist` 与 `LeakageTripwire` 约束）；
  - 实现 `INV`（流程/工具容错/预算）与 `DOM`（口径/结构契约/Skill）双维并发提案 → 本地 Probe（强制 `ShadowWriteInterceptor` + `EvolveBudgetGuard`）→ 证据合成（`KEEP_BASE` 一等合法，零产出编辑标 UNSAFE，`SurfaceValidator` 失败带错误重试一次）→ `ThreeSetGate` 硬过滤 → `CheckpointArchiver` 输出 `.tar.gz`。
- [ ] **`worker.py` + `templates/Dockerfile.evolve` + `demo.py`**：
  - 独立后台 `EvolveWorker` 入口与可观测上报（对接 `EvolveRunStore` 窄端口或内部 REST）；
  - 提供零凭据本地端到端演练 `python -m tidaltolabs.agent_evolve.demo`（跑通换代 0 历史 Git + `INV/DOM` 模拟提案 + 影子拦截 + 三集门禁 + 打包下载 + 人工驳回回流）；
  - 提供 `templates/Dockerfile.evolve`（`FROM ${BASE_APP_IMAGE}` 增量模板）与 `templates/k8s-evolve-worker.yaml` 参考清单。

## 五、机验 Eval 契约（核心门禁）

- **L1（确定性单测 / 类型 / Lint）**：`pytest`（覆盖率 `>= 85%`）、`ruff`、`mypy --strict` 全绿；
- **L2（真 Git 换代、写拦截与归档回归）**：
  - 真实 `git` 临时仓库测试 `EpochGitWorkspace`：换代后旧代完整归档、新代 `git rev-list --count HEAD == 1`、`persistent/library/` 字节级零丢失；
  - 真实 `git apply --check` 验证导出归档中的 `.patch` 可干净应用到同基线仓；
  - `EvolveWorker` 模拟 Probe 期间，任何 `WRITE`/`DESTRUCTIVE` 工具拦截率 100%，预算超限准确停机并记录 `budget_exceeded`；
  - `uv build` 成功打出 `tidaltolabs_agent_evolve` wheel，核验 `src/tidaltolabs/` 下无 `__init__.py`。

```eval-manifest
version: 1
milestone: M48
checks:
  - id: m48-evolve-unit
    level: L1
    cmd: "uv run --directory repos/agent-evolve pytest tests && uv run --directory repos/agent-evolve ruff check src tests && uv run --directory repos/agent-evolve mypy --strict src"
    expect_exit: 0
  - id: m48-evolve-demo
    level: L2
    cmd: "uv run --directory repos/agent-evolve python -m tidaltolabs.agent_evolve.demo"
    expect_exit: 0
  - id: m48-pep420-check
    level: L2
    cmd: "test ! -f repos/agent-evolve/src/tidaltolabs/__init__.py && uv build --directory repos/agent-evolve --out-dir /tmp/agent-kit-1.3rc1-dist"
    expect_exit: 0
```

## 六、风险、Schema 变更与熔断条件

- **Schema 变更**：无数据库 DDL 变更（可选管理 API 复用 `M46a` `EvolveRunStore` / `CheckpointStore` 窄端口）。
- **已知风险**：1）容器内缺少 `git` 或未设置 `user.name`/`user.email` 会导致首次提交失败（须在 `EpochGitWorkspace` 初始化时显式设置局部 commit identity 并做 `preflight()` 检查）；2）`ExperienceLibrary` 跨代长期增长后可能变肥（须在 `INDEX.md` 只输出摘要，正文按需读取）。
- **4 条标准熔断线**：
  1. 连续 3 轮修复后仍有 `eval-manifest` 失败 → 停机上报；
  2. 发现需要向最小生产 5 包添加 `agent-evolve` 或重依赖 → 停机上报；
  3. 发现任何路径可跳过 `ShadowWriteInterceptor` 或污染业务主仓 Git → 停机上报；
  4. 触及非目标（引入外部 CLI 或在线请求路径调用） → 停机上报。

## 七、独立 Verifier 验收记录

| 轮次 | 验证时间 | Commit | 契约基线 Diff 复核 | 实际命令 | 退出码 | 关键指标 | 遗留债 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R08 二轮复审 | 2026-12-29 | `agent-evolve` `b71b723` | 修复 P1-12/13/14 + 同源 P1-08 + P2-1/4/5/6/7/8；PEP 420 零反向依赖 | `pytest --cov` + `ruff` + `mypy --strict` + 隔离导入 + R08 探针 | `0` | 24 passed（覆盖率 `87.03%`），无 `uv.lock`，wheel `51K`；0 P0 / 0 P1 | 外部待办：建仓 `TidaltoLabs/agent-evolve`、写 `.gitmodules`、绑 PyPI OIDC；RC1 升版触发 P1-15 依赖下界校验（见 [R08](../reviews/R08-v1-3-redteam-audit.md)） |
