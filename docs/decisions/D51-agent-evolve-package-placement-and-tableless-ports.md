---
title: D51 · tidaltolabs-agent-evolve 独立子仓库（第 9 子仓）归属与无表端口设计
type: decision
status: accepted
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
  - "[[ROADMAP]]"
---

# D51 · `tidaltolabs-agent-evolve` 独立子仓库（第 9 子仓）归属与无表端口设计

> **修订说明（2026-12-29）**：原初稿曾选定选项 C（置于 `agent-plugins/packages/agent-evolve` 作为单仓第三发行包）；经最新设定点拍板，修订为 **选项 A（新增第 9 个独立子仓库 `TidaltoLabs/agent-evolve`，本地路径 `repos/agent-evolve`）**。全生态同步升级为 **9 子仓 / 13 公开包（10 PyPI + 3 npm）**；PyPI OIDC Trusted Publisher 发布信息待远端仓库建立后由用户手动添加。无表微内核窄端口、PEP 420 零 `__init__.py` 与零反向污染约束保持不变。原文件名保留以避免既有链接失效。

## 一、背景

`agent-kit` 现有 8 个子仓、12 个公开包（9 PyPI + 3 npm），其中 `agent-plugins` 采用 `uv` workspace 单仓多发行包模式维护 `tidaltolabs-agent-plugins` 与独立零 runtime 依赖的 `tidaltolabs-agent-eval`。引入 Harness² 离线自进化引擎 `tidaltolabs-agent-evolve` 后，需决定是新增第 9 个独立 Git 子仓、并入 `agent-eval`，还是在 `agent-plugins` 内作为第 3 个独立发行包；同时决定存储层归属。

## 二、选项

- **选项 A：新增第 9 个独立 Git 子仓 `TidaltoLabs/agent-evolve`（本地路径 `repos/agent-evolve`，第 10 个 PyPI 包），且 `agent-runtime` 与 `agent-evolve` 全程维持无表窄端口**。
- **选项 B：将 Harness² 逻辑直接塞进 `agent-eval` 或 `agent-core`**（污染评测包轻量边界或污染 L1 生产内核）。
- **选项 C（已由修订说明替代）：在 `agent-plugins/packages/agent-evolve` 新增第 3 个独立发行包**（虽沿用 `agent-plugins` workspace，但会让离线演进引擎与业务插件/轻量评测包耦合在同一 Git 历史与 CI 矩阵中）。

## 三、决定

选择 **选项 A**：`tidaltolabs-agent-evolve` 作为第 9 个独立子仓库 `TidaltoLabs/agent-evolve`（本地路径 `repos/agent-evolve`）独立维护与发布，全生态升级为 **9 子仓 / 13 公开包（10 PyPI + 3 npm）**；严格遵守 PEP 420 原生命名空间（`src/tidaltolabs/` 下零 `__init__.py`）与零反向污染红线；`agent-runtime` 与 `agent-evolve` 均不内置 ORM 表绑定，全部存储通过无表 `Protocol` 窄端口由宿主按需实现。

## 四、理由

1. **物理边界与并发解耦**：`TidaltoLabs/agent-evolve` 独立成仓后，Git 历史、CI/CD、依赖锁文件与发布流水线均与 `agent-plugins` / `agent-eval` 完全隔离；`M47`（`agent-eval` + `agent-plugins`）与 `M48`（`repos/agent-evolve`）零同仓写权冲突，可并行或顺序推进。
2. **精准依赖隔离**：`agent-eval` 保持轻量纯评测定位（可单独在宿主 CI 运行，不背 Git/Worker/演进引擎依赖）；`agent-plugins` 保持业务插件纯洁度；最小生产 5 包（`protocol`/`llm`/`core`/`runtime`/`plugins`）顶层导入零加载 `agent_evolve` 与 `agent_eval`。
3. **高内聚低耦合**：不同宿主（`huanxi` 已有 PG/Redis 表、`big-data-project` 已有审计与 `mcp_eval_run` 表）可按自身表结构或纯文件/对象存储实现 `CheckpointStore` 与 `EvolveRunStore`，避免强推统一大表造成双套 Schema。
4. **独立演进空间**：离线自进化引擎天然具备更长的实验周期与独立镜像模板/演练入口，独立建仓便于长期治理、权限控制与后续独立扩容。

## 五、放弃的代价

1. 需新建第 9 个远端仓库 `TidaltoLabs/agent-evolve`，并待仓库建立后由用户配置 PyPI OIDC Trusted Publisher 与接入总仓协同脚本（`version-matrix.mjs` / `status.mjs` / `sync:remote` / 锁步清单）。
2. 总仓 submodule 管理与锁步发布清单从 8 子仓 / 12 包扩展为 **9 子仓 / 13 包（10 PyPI + 3 npm）**。
3. 需额外维护一份独立的 CI 工作流与发版 workflow（可复用既有 Python 子仓模板）。

## 六、推翻与止损条件

- **技术推翻条件**：若长期实践表明 `agent-evolve` 与 `agent-plugins` 几乎每次变更都强绑定同批修改、且独立仓库协作成本显著高于维护收益，再评估是否合并归位（不改变包名与公开接口）。
- **止损条件（Kill Criteria）**：若发版前干净虚拟环境共存验证发现 `agent-evolve` 意外带入任何 `sqlalchemy`/`fastapi` 或重型 ML 依赖至最小生产包，立即阻断发版并回退修正依赖声明。

## 七、对文档与 Eval 的影响

- 架构规格：`A12`（约束 `C88`、`C93`）
- 里程碑：`M46`、`M47`、`M48`、`M49`、`M50`
- 总仓协同：同步 `docs/RELEASING.md`、`docs/COMPATIBILITY.md`、`scripts/status.mjs`、`scripts/version-matrix.mjs` 与 submodule 列表（更新为 **9 子仓 / 13 公开包：10 PyPI + 3 npm**；PyPI OIDC 发布信息待仓库建立后由用户添加）
