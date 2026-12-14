---
title: M14 · L2 官方插件生态 RC 预冻结适配与清旧
type: milestone
status: active
milestone: M14
version_range: 1.0.0b6
updated: 2026-12-14
related:
  - "[[ROADMAP]]"
  - "[[A04-rc-api-freeze-and-legacy-purge]]"
---

# M14 · L2 官方插件生态 RC 预冻结适配与清旧（`1.0.0b6`）

## 一、目标

将 `agent-plugins` 全 8 个官方业务扩展模块全面切换至 `M12`/`M13` 定型的强类型 `AgentContext` 与单一 `camelCase` 遥测契约，并清除遗留的 `allow_fallback_on_error`、鸭子回退、无效猜测键与死代码，统一收口至 `1.0.0b6`。

## 二、非目标

- ❌ 不改写 `markdown-kit`（`agent-kit` 仅消费既有导出）；
- ❌ 暂不写死未发版上游依赖下界、暂不 `git push` 或发版。

## 三、前置调研（内部四问）

| 问题 | 具体证据 |
| --- | --- |
| 复用哪些已有模块 | `excel/exporter.py`、`report/pipeline.py`、`safety/guard.py`、`scheduler/capability.py`、`eval/runner.py`、`eval/trace.py`、`eval/rules.py`、`pdf/client.py`、`hitl_confirm.py` |
| 哪些接口需增删调整 | 1. 切换 `ctx.turn_id`、`ctx.latest_user_text`、`await ctx.is_cancelled()`、`state.ctx.subagent_id`，删除 `_turn_id`/`_is_cancelled`/`_latest_user_text`/`_last_user_message`/`user_message` 等魔法/猜测键；`eval/rules.py` 改为顶层 `from tidaltolabs.agent_core import ...`。<br>2. 删除 `report/pipeline.py` 旧 `allow_fallback_on_error` 参数与冗余 `getattr(ctx, "extras", None)`、删除 `safety/guard.py` 死方法 `_extract_hit_windows`、删除 `scheduler/capability.py` 旧 `ScheduleStore` 鸭子回退、删除 `eval/runner.py` 旧 `evaluate_with_timeout` / `HitlRequestPayload` 分支 / 旧 `name`/`type` 键。<br>3. `safety/guard.py` 与 `eval` 对齐 `camelCase` 遥测；`excel/exporter.py` `summary_style="profile"` 跳过冗余 `RichCoverageProfiler`；新增 `_version.py` 消除 5 处硬编码版本号；补齐 `report` 3 个公共回调类型别名导出并刷新 `README.md`。 |
| 冲突点与强约束 | 测试中通过本地隔离构建的 L0+L1 `1.0.0b6` wheel 挂载验证全插件栈，不在 `pyproject.toml` 写死未发版下界。 |
| 受哪些决策约束 | `C34`–`C40`、`D10`–`D14`。 |

## 四、交付物

- [x] `repos/agent-plugins`：完成全部插件清理与强类型迁移，通过全量 8 extras 测试并升版 `1.0.0b6`（`CHANGELOG.md` 标 `Unreleased`）。

## 五、数据模型变更

- 无数据库与持久化变更，仅清理运行期魔法键访问与遗留构造参数 `allow_fallback_on_error`。

## 六、测试套件（四层齐备）

| 测试层 | 验证内容 | 落盘位置 |
| --- | --- | --- |
| 单元测试 & 集成 | 强类型 `ctx.turn_id`/`ctx.latest_user_text`/`ctx.is_cancelled()`、`ScheduleStore` 直调、`camelCase` 安全遥测、`RichCoverageProfiler` 按需跳过、统一版本号一致性 | `agent-plugins/tests/` |
| E2E & 故障注入 | 搭配 `M12`+`M13` `1.0.0b6` wheel 运行全插件装配、异步报告/Excel 取消中断、HITL 多轮确认与 Eval 追踪测试 | `agent-plugins/tests/` |

## 七、验收门禁

```
—— 文档阶段 ——
[x] 九段结构与四问完整

—— 编码阶段 ——
[x] ruff check . / mypy src tests 零错通过
[x] pytest --cov=tidaltolabs.agent_plugins --cov-fail-under=85 全绿
[x] 版本号、_version.py、README.md、CHANGELOG 对齐 1.0.0b6
```

## 八、风险与未决

- 移除 `allow_fallback_on_error` 属于 1.0 RC 前清理，需在 `CHANGELOG.md` 明确标注破坏性变更说明。

## 九、验收记录

> 状态：`🧪 编码与隔离验证已全绿（待交叉复审与统一发版）`

- **`agent-plugins` (`1.0.0b6`)**：搭配本地隔离 L0+L1 全部 5 个 `1.0.0b6` wheel 运行 `ruff check . && mypy src tests && pytest --cov=tidaltolabs.agent_plugins --cov-fail-under=85 -q` -> **ruff 0 error、mypy 44 files 0 error、62 passed，覆盖率 92.27%**；已构建 `tidaltolabs_agent_plugins-1.0.0b6-py3-none-any.whl`。
