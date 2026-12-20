## 变更摘要

<!-- 简要说明本 PR 的改动目标、影响包与关联里程碑/议题 -->

## 强制门禁自检（PR Checklist）

- [ ] **`O6` 存量兼容开关成对约束**：凡是在 `agent-runtime-sqlalchemy` 新增 `allow_legacy_*` 等存量表兼容开关，已同步在 `agent-runtime.testing` 对应 `verify_*_contract` 提供配对选项并新增集成单测。
- [ ] **极简依赖与零渗漏红线**：最小生产 5 包保持零 `sqlalchemy` / `fastapi` / `agent-eval` / `safe-sql` 硬依赖；`agent-plugins` 全部非 runtime 子包与 `agent-eval` 顶层导入零加载 `tidaltolabs.agent_runtime`；`src/tidaltolabs/` 下严禁放置 `__init__.py`（PEP 420）。
- [ ] **语种与方言 Profile 对齐**：新增默认文案或 SQL 方言参数支持 `LocaleProfile` / `SafeSqlProfile` / `PromptCatalog` 派生与覆盖，不硬编码单语种/单方言破坏显式配置优先级。
- [ ] **向后兼容与弃用窗口**：`1.x` minor 版本严禁硬删既有公开符号/模块路径/参数，确需演进须通过 PEP 562 `__getattr__` 或兼容参数保留 `DeprecationWarning` 过渡窗口。
- [ ] **跨仓契约与文档同步**：已核对并同步更新对应 `CHANGELOG.md`、`docs/COMPATIBILITY.md`、`docs/SEAMS.md` 及 Golden Fixtures。

## 验证证据

<!-- 粘贴本地/CI 关键测试命令与结果（pytest / ruff / mypy / vitest / contract-check / test:e2e） -->
