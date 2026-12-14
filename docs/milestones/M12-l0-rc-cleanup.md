---
title: M12 · L0 三仓 RC 预冻结清扫与能力升格
type: milestone
status: active
milestone: M12
version_range: 1.0.0b6 / 1.0.0-beta.6
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A04-rc-api-freeze-and-legacy-purge]]"
---

# M12 · L0 三仓 RC 预冻结清扫与能力升格（`1.0.0b6` / `1.0.0-beta.6`）

## 一、目标

围绕 [A04](../architecture/A04-rc-api-freeze-and-legacy-purge.md) 约束 `C35`、`C39`、`C40`，对 L0 基础三仓（`agent-protocol` Py+TS、`agent-llm`、`safe-sql`）执行彻底的 0.x 兼容清扫、跨包契约补齐与窗口/槽位能力一等化升格，并统一本地版本号至 `1.0.0b6` / `1.0.0-beta.6`。

## 二、非目标

- ❌ 本阶段不触碰 L1/L2/Demo 仓库代码；
- ❌ 依据决策 `5A`，暂不 `git push`、不打 `v1.0.0-beta.6` tag、不向 PyPI/npm 发版。

## 三、前置调研（内部四问 + 外部依据）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `agent-protocol` `events.py`/`tasks.py`/`snapshot.py`/`errors.py` 及对应 `ts/src/*.ts`；`agent-llm` `types.py`/`capabilities.py`/`config.py`/`assembly.py`/`router.py`/`streaming.py`；`safe-sql` `ast_guard.py` |
| 哪些接口需增删调整 | 1. `agent-protocol`：`SnapshotStepRecord` 双端补齐 `toolCallId`/`parentStepId`/`subagentId`/`subagentTitle`；`HitlResolution` 双端定义并导出；Python 补 `ProtocolErrorCode` 与 `StrictInt`/`StrictBool`；砍 `spaceCode`/`spaceName`/`tables`、`promote_hitl_fields`、`GuardSource` 8 旧别名、`TaskStatus="pending"`、TS 局部 `snake_case`。<br>2. `agent-llm`：`ModelSpec.context_window`/`max_output_tokens` 改 `Optional` 去魔数；`WindowSource` 增 `"explicit"`；`LlmRouter` 新增 `resolve_context_window()` 与 `list_slots()`；公开 `Routed*Client`；`complete` 参数 `_skip_retry` 升为 `disable_retry`；删 `*Compat` 僵尸类、`"qwen_vllm"`、`_build_body`、`_resolve_capability`、`timeout_sec` 反射与 `"__malformed_arguments__"`。<br>3. `safe-sql`：`check_query_static` 默认 `default_catalog: str | None = None`。 |
| 冲突点与强约束 | 必须同步更新总仓 `fixtures/protocol-v1/sse-events.json` 与 `scripts/contract-check.mjs`；严守 `C06`/`C07`/`C21`。 |
| 受哪些决策约束 | `D10`（零魔法键/去私有穿透）、`D13`（协议去旧兼容）、`D14`（去僵尸与 API 洁净度）。 |

## 四、交付物

- [x] `repos/agent-protocol`：完成 Py+TS 双端清理与对称补齐，同步总仓黄金夹具与 `contract-check.mjs`，升版 `1.0.0b6` / `1.0.0-beta.6`，并在本地隔离目录打出 wheel 与 npm tarball；
- [x] `repos/agent-llm`：落地 `resolve_context_window()`、`list_slots()`、去 `128_000` 魔数与公开 `Routed*Client`，清理全部僵尸类与过渡兼容，升版 `1.0.0b6` 并打出 wheel；
- [x] `repos/safe-sql`：`check_query_static` 默认 `default_catalog=None`，对齐 `README.md` 与 `1.0.0b6` 并打出 wheel。

## 五、数据模型变更

- `agent-protocol` `SnapshotStepRecord`（Py/TS）新增 4 个可选溯源字段；`HitlResolution` 在 `agent-protocol` 双端定型；
- `agent-llm` `ModelSpec.context_window`/`max_output_tokens` 默认值由 `128_000`/`16_384` 收敛为 `None`。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 | 严格拒收 `spaceCode`/`metadata.candidates`/8 旧 `GuardSource`/`pending`/TS `snake_case`；`ModelSpec(None)` + `WindowSource="explicit"` + `resolve_context_window()`；`safe-sql` 默认 `catalog=None` | 三仓既有 `tests/` 刷新 + 新增专项回归 |
| 集成测试 | Py↔TS 黄金夹具序列化/反序列化、`SnapshotStepRecord` 4 字段往返、`HitlResolution` 双端一致 | `agent-protocol` + `scripts/contract-check.mjs` |
| E2E & 故障注入 | 非法旧枚举报错、`timeout_sec` 直传、`LlmRouter.override_slot` + `resolve_context_window` 联动 | `agent-protocol` + `agent-llm` + `safe-sql` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] 三仓均通过 ruff / mypy / pytest --cov --cov-fail-under=85 与 TS build / typecheck / test
[x] agent-kit `node scripts/contract-check.mjs` 全绿
[x] 三仓本地版本号、CHANGELOG、uv.lock 已对齐 1.0.0b6 / 1.0.0-beta.6
```

## 八、风险与未决

- 同步砍除协议旧别名后，总仓夹具与三仓测试需同步切换到 1.0 规范形状（已在 `M13`–`M15` 排定全生态串联修复）。

## 九、验收记录

- `🧪 本地已实测通过（待 Wave 4 交叉复审与统一本地提交）`：
  - `agent-protocol/python`：`ruff check .`、`mypy src tests`、`pytest --cov --cov-fail-under=85` -> **20 passed，93.59% 覆盖率**；产出 `tidaltolabs_agent_protocol-1.0.0b6-py3-none-any.whl`。
  - `agent-protocol/ts`：`pnpm run build && pnpm run typecheck && pnpm test` -> **15 passed**；产出 `tidaltolabs-agent-protocol-1.0.0-beta.6.tgz`。
  - `node scripts/contract-check.mjs` -> **37/37 用例 Py/TS 100% 匹配通过**。
  - `safe-sql`：`ruff check .`、`mypy src tests`、`pytest --cov --cov-fail-under=85` -> **10 passed，93.53% 覆盖率**；产出 `tidaltolabs_safe_sql-1.0.0b6-py3-none-any.whl`。
  - `agent-llm`：`ruff check .`、`mypy src tests`、`pytest --cov --cov-fail-under=85` -> **47 passed，89.80% 覆盖率**；产出 `tidaltolabs_agent_llm-1.0.0b6-py3-none-any.whl`。
