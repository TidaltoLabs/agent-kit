---
title: R08 · v1.3.0 本地候选 4 路红队盲审、修复与二轮复审报告
type: review
status: completed
review_id: R08
version_target: v1.3.0-rc.1
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[COMPATIBILITY]]"
  - "[[RELEASING]]"
  - "[[SEAMS]]"
  - "[[M50-v1-3-e2e-redteam-r08-and-rc1-closure]]"
---

# R08 · `v1.3.0` 本地候选 4 路红队盲审、修复与二轮复审报告

> **审计时间**：2026-12-29
> **审计对象**：`v1.3.0` 本地候选全 9 个子仓库（含新建第 9 独立子仓 `agent-evolve`）+ `agent-kit` 总仓治理脚本与 E2E
> **第一轮结论**：**`FAIL（P0 = 0, P1 = 14 + P1-15 发版依赖下界, P2 = 27）`**（触发 M50 止损条件，冻结发版窗口并按仓完成修复）
> **第二轮结论**：**`PASS（P0 = 0, P1 = 0）`**（14 项 P1 + 关键 P2 全部实跑探针通过，治理门禁与真跨仓 E2E 全 exit 0）

> [!NOTE]
> 本报告仅代表**本地候选态**通过红队发版前门槛。所有子仓当前均为本地未 `git push` / 未打 Tag / 未发布状态；线上生产稳定基线仍为 **`v1.2.0` GA**。

---

## 一、第一轮 4 路只读红队盲审概览

| 审查路 | 覆盖范围 | 首轮结论 | P0 | P1 | P2 | 核心拦截成果 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **R08-1 · 协议/鉴权/Pin** | `agent-protocol`、`agent-runtime`、`agent-web-core` | FAIL | 0 | **4** | 7 | 非超管 `runtimeKey` 越权、HITL 静默换版与未校 SHA、`CanaryRoutingRule` 前后端字段错位、`body.metadata` 伪造溯源三元组 |
| **R08-2 · 安全/边界/SSRF** | `agent-core`、`agent-plugins`/`agent-eval`、`agent-evolve` | FAIL | 0 | **5** | 8 | `LeakageTripwire` `ignore_fields` 跳过子树、`RestTraceSource` SSRF 外泄凭据、`checkpoint_id` 路径穿越、`SurfaceSpec` 占位符绕过与 `leak_globs` 边界漏洞 |
| **R08-3 · 归档/Git/预算** | `agent-evolve`、`agent-runtime`、`agent-llm` | FAIL | 0 | **3**（+1 同源） | 9 | `checkpoint_id` 误删 `persistent/`、双端 `CheckpointArchiver` 压缩炸弹 DoS（20 MB PAX / 50k 空目录）、`EpochGitWorkspace` `epoch_id` 逃逸 `archives_dir` |
| **R08-4 · 评测/依赖/文档** | `agent-eval`、`agent-plugins`、`agent-evolve`、`agent-web-demo`、`docs/` | FAIL | 0 | **3**（含 P1-15） | 7 | `ThreeSetGate` 非有限容差与缩水/空基线绕过、`compare.py` `None != 0` 分母泄漏、`agent-evolve` 依赖下界滞留 `>=1.2.0,<2.0`（P1-15） |
| **去重合计** | **全 9 子仓 + 总仓** | **FAIL** | **0** | **14 + P1-15** | **27** | 全部 14 项 P1 及 P1-15 自动门禁已清零；高价值 P2 已同步加固 |

---

## 二、修复后全 10 仓本地基线 Commit SHA

| 仓库 | 分支 | 修复前 SHA | 修复后 SHA | 本轮修复内容归属 |
| --- | --- | --- | --- | --- |
| `agent-protocol` | `feat/v1.3-m44` | `c19ddb3` | `c19ddb3` | 本轮无 P1（C85 缺省零 diff 首轮已通过） |
| `agent-llm` | `feat/v1.3-m44` | `ff7b1fc` | `788145d` | P2-9（`EvolveBudgetGuard` `max(total_t, prompt_t + completion_t)` 与严格字段校验） |
| `safe-sql` | `feat/v1.3-m44` | `8153cdd` | `8153cdd` | 本轮无 P1 |
| `agent-core` | `feat/v1.3-m45` | `081e452` | `5550589` | P1-01 / P1-02 / P1-03 + P2-3 / P2-4 / P2-5 / P2-7 |
| `agent-web-core` | `feat/v1.3-m46b` | `682819a` | `de3995d` | P1-06（TS 侧对齐）+ P2-6 / P2-7 |
| `agent-runtime` | `feat/v1.3-m46a` | `d16620a` | `db7290b` | P1-04 / P1-05 / P1-06 / P1-07 / P1-08 + P2-1 / P2-2 / P2-3 / P2-4 / P2-5 / P2-8 |
| `agent-plugins` | `feat/v1.3-m47` | `1bbd0f8` | `eda73ab` | P1-09 / P1-10 / P1-11 + P2-4 / P2-6 / P2-8 |
| `agent-evolve` | `main` | `f770def` | `b71b723` | P1-12 / P1-13 / P1-14 + 同源 P1-08 + P2-1 / P2-4 / P2-5 / P2-6 / P2-7 / P2-8 |
| `agent-web-demo` | `feat/v1.3-m49-demo` | `0ce443f` | `5b3793a` | P2-9（`CanaryRoutingRule` 对齐、移除冗余 `triggerSource`、`gatePassed=false` 防误批警示） |
| `agent-kit` | `main` | `e061e2d` | `18f1915` | P1-15（`scripts/version-matrix.mjs` RC1 依赖下界门禁）+ E2E 新增 3 条回归断言 |

---

## 三、P1-01 至 P1-15 完整核销台账

| 编号 | 归属仓库 | 问题摘要 | 修复方式 | 修复 Commit |
| --- | --- | --- | --- | --- |
| **P1-01** | `agent-core` | `SurfaceSpec._pattern_covered_by` 占位符替身绕过，使 `editable_surface` 越界 `read_allowlist`（违背 `C87`） | 改为保守的严格 glob 子集证明，无法证明时 Fail-Closed 拒收 | `5550589` |
| **P1-02** | `agent-core` | `SurfaceSpec.glob_matches` / `SurfaceValidator` 正则边界与 `leak_globs` 绕过（控制字符、`[b/c]` 跨 `/`、`[z-a]` 未捕获、`script_refs`/前导 `/` 漏扫） | 拒绝控制字符，启用 `re.DOTALL`，`[...]` 禁跨 `/` 并捕获 `re.error`；`script_refs` 无条件查 `leak_globs`；规范化前导 `/` 与无斜杠敏感文件名扫描 | `5550589` |
| **P1-03** | `agent-core` | `HarnessCheckpoint.checkpoint_id` 未防路径穿越（接受 `../../tmp/pwn`） | 新增并导出严格 `validate_checkpoint_id`，在 `HarnessCheckpoint.__post_init__` 强制校验 `checkpoint_id` 与 `runtime_key` | `5550589` |
| **P1-04** | `agent-runtime` | 普通用户可通过请求体 `runtimeKey` 越权切换并锁定其他运行时 Checkpoint | 在 `_checkpoint_helper.py` 限制非超管不得覆盖 `runtime_key`，不一致抛 `CheckpointAccessError`（HTTP 403） | `db7290b` |
| **P1-05** | `agent-runtime` | HITL 暂停恢复依赖易失 LRU（空正文卡不落库）、吞 `store.get` 异常且未校验 SHA-256，导致静默换版 | 空正文 HITL 暂停携 `pinnedCheckpoint` 强制持久化；属主校验前置；严格匹配 `request_id`；非 fallback 引用强制校验存在性与 SHA-256（失配抛 `CheckpointIntegrityError` HTTP 409）；恢复期禁中途换版 | `db7290b` |
| **P1-06** | `agent-runtime` + `agent-web-core` | `CanaryRoutingRule` 前后端契约字段不一致（`percentage`/`allowUsers`/`allowRoles` vs `percent`/`userIds`/`superadminOnly`），灰度静默失效 | 新增 Pydantic `CanaryRoutingRule`、`extract_user_roles` 与 `match_canary_rule`；`UpdateRoutingBody` 强类型校验；TS 端（含 `agent-web-demo`）补齐 `superadminOnly?` 并统一字段契约 | `db7290b` / `de3995d` / `5b3793a` |
| **P1-07** | `agent-runtime` | `body.metadata` 可伪造 `ctx.metadata` 中的溯源三元组（`runtimeKey`/`checkpointId`/`checkpointSha`） | 将 6 个 camel/snake 溯源键纳入 `RESERVED_METADATA_KEYS_FOLDED` 与 `strip_reserved_metadata_keys`；HTTP 入口返 422；`_capture_context` 改用强制覆盖写入 `ctx.metadata[k] = v` | `db7290b` |
| **P1-08** | `agent-runtime` + `agent-evolve` | 双端 `CheckpointArchiver._inspect_tar` 全量 `tf.getmembers()` 物化且 20 MB `pax_headers` 绕过体积上限（压缩炸弹 DoS） | 引入 `_BoundedRawStream` 累计解压字节上限 + `mode="r|"` 流式迭代逐项计数 + `pax_headers` 条目 `<= 64` 且字节 `<= 16,384 B`；禁止文件与目录同名冲突并改为临时目录原子 `extract()` | `db7290b` / `b71b723` |
| **P1-09** | `agent-plugins`（`agent-eval`） | `LeakageTripwire` 的 `ignore_fields` 命中时 `continue` 跳过整个子树且任意深度全局豁免 | 命中仅豁免键名本身，绝不跳过递归扫描容器子树或字符串值；含 `.` 按精确路径豁免、无 `.` 仅标量值豁免键名；补充 camelCase/kebab-case/下划线别名分词与非 UTF-8 告警扫描 | `eda73ab` |
| **P1-10** | `agent-plugins`（`agent-eval`） | `ThreeSetGate` 放行 `float("inf")` 容差、空基线 `(0.0, 0)` 与回归集样本缩水（100 → 1） | `__post_init__` 校验容差/目标非 `bool` 且 `math.isfinite`、`min_*_samples >= 1`；`evaluate()` 校验 6 组得分有限、阻断空基线与默认阻断回归集缩水（写入 `checks["regression_coverage"]`） | `eda73ab` |
| **P1-11** | `agent-plugins`（`agent-eval`） | `compare.py` `_is_graded_judge` 对 `scores={"relevance": None}` / `NaN` / `bool` 误计入已评均值分母（破坏 `None != 0`） | 仅当 `scores` 含至少 1 个有限实数维度时计为已评，其余一律计入 `ungraded_count` 且不入分母 | `eda73ab` |
| **P1-12** | `agent-evolve` | `EvolveEngine.run_round` / `EvolveWorker.run` 未前置校验 `checkpoint_id`，可越界 `shutil.rmtree` 误删 `persistent/` | 入口复用 `validate_checkpoint_id`，在任何删除或归档写入前拒绝软链并强制校验 `target_evidence_dir`/`staging_root`/`archive_path` 位于授权根目录内（`.resolve().relative_to(...)`） | `b71b723` |
| **P1-13** | `agent-evolve` | `EpochGitWorkspace._archive_current_repo` 信任未校验 `state.epoch_id`，篡改 `.epoch_state.json` 可逃逸 `archives_dir` | `EpochState.from_dict` 与 `_archive_current_repo` 严格校验 `epoch_id` 并强制 `relative_to(self.archives_dir.resolve())`；`sync_epoch` 校验 `repo_dir` 边界；同步加固 `git check-ref-format` 与拒收 `120000` 软链补丁 | `b71b723` |
| **P1-14** | `agent-evolve` | `RestTraceSource` / `RestStageReporter` 未校验 `base_url` 与相对 `endpoint_path`，存在 SSRF 与 Bearer/HMAC 凭据外泄 | 新增 `validate_internal_base_url` / `validate_endpoint_path` / `assert_same_origin`，默认仅允许 `https://` 或回环地址（拦截云元数据与 userinfo），拒绝绝对/协议相对/`?`/`#` 路径并断言同源；凭据 `repr=False` 且限制响应体 16 MiB | `b71b723` |
| **P1-15** | `agent-kit`（门禁守卫，待 RC1 升版执行） | `repos/agent-evolve/pyproject.toml` 声明 `1.3.0rc1` 但内部 5 条 `tidaltolabs-agent-*` 依赖下界仍停留在 `>=1.2.0,<2.0` | 在 `scripts/version-matrix.mjs` 落地 `evaluateEvolveLowerBoundGate()` 自动守门：当前 `1.2.0` 基线输出非阻塞 `[P1-15 提示]`，一旦全部发包 Python 子仓进入 `>=1.3.0rc1`，滞后即在 `--strict` 模式下报错 `exit 1`（已通过临时夹具正/负向仿真） | `18f1915` |

---

## 四、第二轮独立只读红队盲审结果：**`PASS（P0 = 0, P1 = 0）`**

### 4.1 全 14 项 P1 + 关键 P2 实跑探针通过要点

1. **P1-01 `SurfaceSpec._pattern_covered_by`**：`("surface/x*",)/("surface/?",)` 与 `("surface/__x__*.md",)/("surface/*.md",)` 均抛 `ValueError`；合法子集 `("surface/**",)/("surface/sub/*.md",)` 通过且不误配 `surface_other/a.md`。
2. **P1-02 `SurfaceSpec.glob_matches` / `SurfaceValidator`**：含 `\n`/`\r`/`\0` 路径与 glob、`[z-a]` 非法字符类均抛 `ValueError`；`surface/a/d` 不匹配 `surface/a[b/c]d`；`/secrets/oracle.json`、`.env`、`holdout.json`（含 `script_refs`）均 `ok=False`。
3. **P1-03 `HarnessCheckpoint.checkpoint_id`**：`../../tmp/pwn`、`ckpt:v1`、`ckpt.lock`、`ckpt.`、`a/b`、`a\nb` 全部抛 `ValueError`。
4. **P1-04 非超管 `runtimeKey` 越权**：真实 HTTP E2E 验证 `POST /runs` 与 `POST /runs/stream` 均返回 HTTP **403**。
5. **P1-05 HITL 暂停恢复**：空内存 `_hitl_pins` 下从持久化 `pinnedCheckpoint` 准确恢复 `ckpt-1`；记录缺失抛 `CheckpointNotFoundError`；SHA 失配抛 `CheckpointIntegrityError`；恢复期改传 `explicit_checkpoint_id` 被拒；属主校验已前置。
6. **P1-06 `CanaryRoutingRule` 对齐**：`agent-web-core` 与 `agent-web-demo` TS 接口与服务端完全一致；`DefaultCheckpointResolver` 对 `allow_users`、`allow_roles`、`superadmin_only`、`percentage`（`100`/`0`）全部准确命中/拦截。
7. **P1-07 `body.metadata` 溯源伪造**：`strip_reserved_metadata_keys` 精确剥离 6 个 camel/snake 溯源键并保留 `userNote`；HTTP 入口返回 **422**，纵深 `coordinator.start_turn` 剥离并覆盖为真实锁定值。
8. **P1-08（双端）压缩炸弹与归档加固**：`agent-runtime` 与 `agent-evolve` 双端 `CheckpointArchiver.verify()` 均快速拒绝 20 MB `pax_headers`、50,000 空目录与 `surface` 文件+目录冲突；双端 `pack()` 均拦截 `st_nlink > 1` 硬链接与 `.ENV`。
9. **P1-09 `LeakageTripwire`**：`ignore_fields=("pass_rate",)` 下容器子树泄密、嵌套字符串泄密及 `expectedAnswer`/`goldenAnswer`/`expected-answer`/`my_ground_truth` 别名全部抛 `LeakageError`。
10. **P1-10 `ThreeSetGate`**：`regression_tolerance=float("inf")` 抛 `ValueError`；`regression 100 -> 1` 缩水与空基线 `(0.0, 0)` 均返回 `passed=False`。
11. **P1-11 `compare.py` `None != 0`**：`scores={"relevance": None}`、`NaN`、`True` 全部输出 `ungraded_count=1, judge_denominator=0, judged_runs=0`。
12. **P1-12 `EvolveEngine.run_round` 路径穿越**：`checkpoint_id="../../persistent/demo_rt"` 被拒且哨兵文件 `keep.txt` 完好保留。
13. **P1-13 + P2-6/7 `EpochGitWorkspace`**：篡改 `epoch_id="../../persistent/demo_rt"` 被拒且零归档逃逸；`new file mode 120000` 补丁 `verify_patch_applies` 返回 `False`；`ckpt:v1`/`ckpt.lock`/`ckpt.` 在提交前被拒（commits 保持 `1`）。
14. **P1-14 + P2-1 `RestTraceSource` / `RestStageReporter`**：绝对 URL / 协议相对 / `?` / `#` `endpoint_path`、云元数据 `169.254.169.254` 及外部明文 `http://` 全部抛 `ValueError`；`repr(cfg)` 零明文凭据。
15. **P2-9 `EvolveBudgetGuard`**：`TokenUsage(prompt_tokens=1000, completion_tokens=500, total_tokens=1)` 触发 `max_tokens=100` 熔断且记录 `tokens_used=1500`。

### 4.2 治理命令与真跨仓 E2E 复跑结果（全部 exit 0）

| 验证命令 | 退出码 | 关键结果 |
| --- | :---: | --- |
| `node scripts/status.mjs` | `0` | 8 个既有 submodule 干净 + 可选第 9 子仓 `agent-evolve` (`b71b723`) 干净 |
| `node scripts/version-matrix.mjs --strict` | `0` | 全对齐 + `[P1-15 提示]`（进入 `>=1.3.0rc1` 时自动严格校验 `agent-evolve` 5 条依赖下界） |
| `node scripts/contract-check.mjs` | `0` | Schema `v1.1.0` 同步，73/73 黄金夹具一致 |
| `/tmp/agent-kit-1.3rc1-e2e-venv/bin/python scripts/e2e/test_v13_evolve_e2e.py --min5-venv <tmp>` | `0` | 最小 5 包 `namespace_file_is_none: true`、`leaked_modules: []`；全量 10 wheel 六大场景含新增 3 条回归断言全绿 |
| `agent-evolve` 隔离测试（`pytest --cov` / `ruff` / `mypy --strict`） | `0` | `24 passed`，覆盖率 `87.03%`，无 `uv.lock` 残留 |
| `agent-web-core` `check` / `agent-web-demo` `typecheck+test+build` | `0` | `agent-web-core` 125 passed（Lines `94.9%`）；`agent-web-demo` 46 passed + `vite build` 通过 |

> 注：此前 `v1.2.0` 基线 Docker Redis 7 + PostgreSQL 16 真基础设施与 E2E（`14/14 PASS`）见 [R07 报告](R07-v1-2-ga-pre-release-audit.md) 与 [COMPATIBILITY.md](../COMPATIBILITY.md)；`v1.3.0-rc.1` 正式推送 Tag 前建议复跑一次 `pnpm run test:e2e:infra` 确认无回归。

### 4.3 本地 13 个构建产物清单（`/tmp/agent-kit-1.3rc1-dist/`）

| 生态 | 文件名 | 大小 |
| --- | --- | ---: |
| PyPI (`.whl`, 1/10) | `tidaltolabs_agent_protocol-1.2.0-py3-none-any.whl` | 59K |
| PyPI (`.whl`, 2/10) | `tidaltolabs_safe_sql-1.2.0-py3-none-any.whl` | 56K |
| PyPI (`.whl`, 3/10) | `tidaltolabs_agent_llm-1.2.0-py3-none-any.whl` | 138K |
| PyPI (`.whl`, 4/10) | `tidaltolabs_agent_core-1.2.0-py3-none-any.whl` | 215K |
| PyPI (`.whl`, 5/10) | `tidaltolabs_agent_runtime-1.2.0-py3-none-any.whl` | 164K |
| PyPI (`.whl`, 6/10) | `tidaltolabs_agent_runtime_fastapi-1.2.0-py3-none-any.whl` | 22K |
| PyPI (`.whl`, 7/10) | `tidaltolabs_agent_runtime_sqlalchemy-1.2.0-py3-none-any.whl` | 70K |
| PyPI (`.whl`, 8/10) | `tidaltolabs_agent_plugins-1.2.0-py3-none-any.whl` | 202K |
| PyPI (`.whl`, 9/10) | `tidaltolabs_agent_eval-1.2.0-py3-none-any.whl` | 104K |
| PyPI (`.whl`, 10/10) | `tidaltolabs_agent_evolve-1.3.0rc1-py3-none-any.whl` | 51K |
| npm (`.tgz`, 1/3) | `tidaltolabs-agent-protocol-1.2.0.tgz` | 60K |
| npm (`.tgz`, 2/3) | `tidaltolabs-agent-client-1.2.0.tgz` | 49K |
| npm (`.tgz`, 3/3) | `tidaltolabs-agent-state-1.2.0.tgz` | 107K |

---

## 五、剩余低危 P2 跟踪项（RC1 之后 / GA 阶段按需收敛）

以下低危加固项不影响 `v1.3.0-rc.1` 安全边界或阻塞发版，登记留待 RC1 之后或 GA 阶段按实测需求收敛：

1. **`agent-eval/runmark.py`**：`from_dict` 改用显式键存在与类型/值校验（避免非法 `schema_version=0` 被强转为 `1`）；在 `RunMark` 增加可选 `report_sha256` 校验缓存完整性；对 callable validator 增加指纹/复用提示。
2. **`agent-eval/blind_comparator.py`**：哈希拼接 `f"{case_id}|{seed}|{label}"` 改为长度前缀或 JSON 序列化以彻底避免 `|` 分隔符碰撞；明确 `graded_count == 0` 时 `flip_rate` 语义（返回 `None` 或文档化说明）。
3. **`agent-runtime-fastapi/handlers.py`**：`archive_base_dir` 当前默认 `None`（已通过 [SEAMS.md](../SEAMS.md) 建议生产宿主显式配置受控目录），后续可评估在启用 `include_evolve_admin=True` 时改为强制必填或默认绑定；同时可优化 `verify()` 与读取间的 fd 复用。
4. **`agent-core/checkpoint/bundle.py`**：`HarnessCheckpoint.from_dict` 对缺失或空 `content_sha256` 默认静默重算，后续可改为默认必填（提供显式 `allow_missing_sha256=True` 兼容选项）并明确元数据覆盖范围。
5. **`agent-evolve/templates/Dockerfile.evolve`**：基础镜像固定 `@sha256` 摘要，并在生产模板示例中附带 `pip install --require-hashes` 加固指引。
6. **`agent-protocol/snapshot.py`**：Python 侧溯源三字段补空同步拒绝空串/空白，并按完整来源对象整体锁定 `(runtimeKey, checkpointId, checkpointSha)`（TS 侧 `agent-web-core` 已于 `de3995d` 收敛）。
7. **其余零星低危观察项**：`agent-core/policy.py` 存量 `ReadOnlyPolicy` 收紧为 `type(...) is ToolRiskLevel`；`agent-evolve/engine.py` 校验 `target.run_probe` 真实经过 `shadow_interceptor` 且防清空审计记录；`agent-core` 与 `agent-eval` 统一 `DEFAULT_VERDICT_MARKERS` 并在 `engine._validate_bundle` 联动 `LeakageTripwire`；`agent-runtime/checkpoint_stores.py` `resolve()` 阶段绑定租约、灰度缺失优先回退 `active_checkpoint_id` 与静态目录 symlink/`tenant_scope` 分域；`agent-web-demo` `buildCheckpointArchiveBlob` 对齐固定 6 项归档结构。

---

## 六、`v1.3.0-rc.1` 锁步发版收口状态（2026-12-29）

1. **已创建远端仓并纳入 `.gitmodules`**：`TidaltoLabs/agent-evolve` 已建仓、登记 `.gitmodules` 并正式迁入 `scripts/repos.mjs` 的 `REPOS`。
2. **已完成 PyPI OIDC Trusted Publisher 绑定**：`tidaltolabs-agent-evolve` 已绑定统一后的 `release.yml` 与 `pypi` Environment，首次发布 `1.3.0rc1` 一次通过（Actions `52440412369`）。
3. **已完成全 9 仓 / 13 包锁步 `v1.3.0-rc.1` 预发布并闭环 P1-15**：`agent-evolve/pyproject.toml` 的 5 条上游依赖下界已升至 `>=1.3.0rc1,<2.0`，`node scripts/version-matrix.mjs --strict` 校验全 9 仓 / 13 包 **0 漂移**；详细发版矩阵见 [COMPATIBILITY.md](../COMPATIBILITY.md)。
4. **后续待办（切正 `v1.3.0` GA 前）**：按需执行真模型 `Q1`–`Q4` PoC 探针，并由真实宿主完成 `v1.3.0-rc.1` 联调签字后启动 GA 切正。
