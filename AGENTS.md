# AGENTS.md

本文件规定 `TidaltoLabs/agent-kit` 总仓的协作边界、跨仓更新流程与开发约定。

## 1. 总仓定位与边界

- **只聚合，不合并**：下辖子仓库（`repos/*`，涵盖 Python PyPI 生态与 Node.js npm 生态）各自保留独立的 Git 历史、CI/CD、版本号与发布流水线。禁止将总仓改造成直接耦合源码的 Monorepo。
- **不直接发包**：根目录 `package.json` 保持 `private: true`，零外部运行依赖；协同脚本全部使用原生 Node.js ESM（`>=22`），并在执行 Python 子仓检查时调用本机 `uv`。
- **下游纯包管理消费**：下游业务宿主（含服务端后台、桌面端 Server-Driven 后端、前端工程）通过锁文件消费已发布的 `tidaltolabs-*`（PyPI）或 `@tidaltolabs/*`（npm）包，禁止生产构建直接引用本地子模块源码目录。
- **前端样式解耦原则**：`agent-web-core` 只发框架无关无头 SDK（通信 + 状态归约），UI 展现统一不在总仓封装通用 Vue/React 组件包，交互样板沉淀在独立的 `agent-web-demo` 参考仓。

## 2. 语言与代码规范

- 所有文档、提交说明、进度记录与代码注释统一使用 **简体中文**（标识符、命令、提交前缀及英文 i18n 词条除外）。
- Mermaid 图表中的中文节点或标题文字必须使用英文双引号包裹。
- 协同脚本（`scripts/*.mjs`）遵循 `.editorconfig`（UTF-8、LF、2 空格缩进、无尾随空格）；Python 源码遵循 4 空格缩进、`ruff`、`mypy` 与 `pytest >= 85%` 覆盖率标准。
- Python 子仓必须采用 **PEP 420 原生命名空间包**（`src/tidaltolabs/` 下严禁放置 `__init__.py`），确保与 `TidaltoLabs/markdown-kit`（`tidaltolabs-markdown-*` / `tidaltolabs-morphdoc`）及各 `tidaltolabs-*` 包共存安装互不遮蔽。

## 3. 依赖拓扑与发布顺序

跨仓改动与发版必须严格遵循由底层向高层的拓扑顺序（`L0 -> L1 -> L2 -> Demo`）：

1. **L0（协议、模型与 SQL 安全基座）**：`agent-protocol`、`agent-llm`、`safe-sql`
   - 若涉及 SSE v1 事件帧、Canonical 消息块、`TurnPhase`/`TransitionRecord`/`TurnSnapshot` 或 HITL/Task/Audit 契约变更，须保持 `agent-protocol` 的 Python 与 TypeScript 双端结构与黄金夹具同步更新。
   - **全 8 仓严格锁步统一版本纪律（自 `v1.0.0-beta.8` 起生效）**：每次 `agent-kit` 发布版本（预发布 `vX.Y.Z-beta.N`、`vX.Y.Z-rc.N` 或正式版 `vX.Y.Z`）时，**全部 7 个发包子仓（9 个 PyPI 包 + 3 个 npm 包）及 `agent-web-demo` 必须锁步统一升版、刷新 `CHANGELOG.md`、对齐跨仓依赖边界（`>=X.Y.Z,<2.0` / `^X.Y.Z`）并同步推送 Tag 发布**（即使个别子仓当轮无功能代码修改也须同步发版，严禁再保留参差不齐的混用版本号）。
   - 推送语义化正式 tag `vX.Y.Z`（如 `v1.0.0`）或预发布 tag `vX.Y.Z-beta.N` / `vX.Y.Z-rc.N` 触发 GitHub Actions OIDC 发布：
     - Python 全部 9 个分发包（6 仓，含单仓多包的 `agent-runtime` 3 包与 `agent-plugins` 2 包）由 tag `vX.Y.Z` 映射为 PEP 440 版本（正式版直接 `1.0.0`，预发布如 `v1.0.0-rc.3` → `1.0.0rc3`、`v1.0.0-beta.8` → `1.0.0b8`）。
     - Node 仓（`agent-protocol`、`agent-web-core`）正式 tag 自动写入 npm `latest` dist-tag；带 `-` 的 pre-release tag 自动写入对应 `beta`/`rc` dist-tag，避免覆盖 `latest` 稳定线。
2. **L1（水平触发控制平面、运行时与前端无头核心）**：`agent-core`、`agent-runtime`、`agent-web-core`
   - `agent-core` 严禁耦合具体 Web 框架（如 FastAPI）、ORM 模型或特定云厂商存储。
   - 渲染、ECharts、Mermaid、主题与 PDF 能力消费 `TidaltoLabs/markdown-kit` 公开包，不在 `agent-kit` 内重复造轮子。
3. **L2（官方能力插件层）**：`agent-plugins`（单仓双包：`tidaltolabs-agent-plugins` 含 8 个业务 extras `[report,excel,pdf,scheduler,eval,im,gateway,safety]` 及聚合 `[all]`，与零 `agent-runtime` 硬依赖的独立评测包 `tidaltolabs-agent-eval`）
4. **Demo（参考样板层，不发包）**：`agent-web-demo`
5. **总仓指针收口**：上游子仓改动/发版后，在总仓更新对应 `repos/*` 指针、`docs/COMPATIBILITY.md` 与 `docs/SEAMS.md`。

严禁跳过上游发版直接在下游硬写未验证的版本引用。

## 4. 协同工作流

1. **只读巡检**：开工前先运行 `pnpm run status` 与 `pnpm run matrix`，确认各子仓指针状态及跨仓依赖漂移情况。
2. **子仓独立提交**：涉及具体组件修改时，进入对应 `repos/<name>` 目录切分支开发、提交、通过本仓验证并推至该子仓远端，不要直接在总仓提交游离修改。
3. **跨仓本地联调**：如需在发版前跨仓验证未发布改动，Python 子仓使用 `uv build` 生成 wheel，Node 子仓使用 `pnpm pack` 生成 tarball 进行隔离验测，验证完成后恢复干净状态再推进正式发版。
4. **总仓基线对齐**：子仓合并到 `main` 并稳定后，使用 `pnpm run sync:remote` 更新指针，运行 `pnpm run check`（或按 `--repo` / `--runtime` 分仓检查）与 `pnpm run contract` 后，在总仓一次提交更新指针与 `docs/COMPATIBILITY.md`。

## 5. 验证清单

在向 `agent-kit` 推送提交前，至少确认：

- `node scripts/status.mjs` 无异常或意外游离脏状态；
- `node scripts/version-matrix.mjs` 输出准确（正式发版时须附带 `--strict` 校验零漂移）；
- `node scripts/contract-check.mjs` 契约夹具与跨端校验通过；
- `git diff --check` 无空白错误；
- 若新增或修改存量适配器兼容开关（如 `allow_legacy_*`），已遵守 `O6` 成对约束（同步在 `agent-runtime.testing` 对应 `verify_*_contract` 提供配对选项与集成单测）；
- 若改动 `agent-plugins` 非 runtime 子包或 `agent-eval`，已验证干净环境顶层导入零加载 `tidaltolabs.agent_runtime` 与 `tidaltolabs.safe_sql`（且 `src/tidaltolabs/` 下无 `__init__.py`）；
- 若更新了基线指针或跨包接缝契约，`docs/COMPATIBILITY.md` 与 `docs/SEAMS.md` 均与对应子仓实际 commit/tag 完全一致。