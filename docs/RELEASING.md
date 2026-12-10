# TidaltoLabs Agent Kit 协同发版手册（PyPI & npm）

> 本文档定义 `agent-kit` 旗下 **5 个 PyPI 包** 与 **3 个 npm 包** 的首次上线准备清单与拓扑发版 SOP。
> 核心策略：与 `TidaltoLabs/markdown-kit` 一致，通过 GitHub Actions 在安全环境下自动完成构建、校验、`twine check` / tarball 隔离验证与公开发布。

---

## 一、发布前置准备清单（需仓库管理员一次性配置）

### 1.1 PyPI Trusted Publishers（OIDC 免密钥发布，5 个包）

请登录 [PyPI Publishing 管理页面](https://pypi.org/manage/account/publishing/)（如暂需先测测试源，同步在 TestPyPI 添加），为以下 5 个项目逐一添加 **Pending Publisher**：

| # | PyPI Project Name | GitHub Owner | Repository Name | Workflow Name | Environment Name |
| --- | --- | --- | --- | --- | --- |
| 1 | `tidaltolabs-agent-protocol` | `TidaltoLabs` | `agent-protocol` | `release.yml` | `pypi` |
| 2 | `tidaltolabs-agent-llm` | `TidaltoLabs` | `agent-llm` | `release.yml` | `pypi` |
| 3 | `tidaltolabs-agent-core` | `TidaltoLabs` | `agent-core` | `release.yml` | `pypi` |
| 4 | `tidaltolabs-agent-runtime` | `TidaltoLabs` | `agent-runtime` | `release.yml` | `pypi` |
| 5 | `tidaltolabs-agent-plugins` | `TidaltoLabs` | `agent-plugins` | `release.yml` | `pypi` |

> 说明：如使用 GitHub Environment 保护规则，建议在各个仓库 Settings -> Environments 中预先创建 `pypi`（及可选 `testpypi`）环境，可按需开启 Required Reviewers。

### 1.2 npm 发布凭据（`@tidaltolabs` Scope，2 个双包/多包仓库）

由于 `@tidaltolabs/agent-protocol`、`@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 为首次发布，npm 官网在包尚未创建前暂不支持预先绑定 Package Trusted Publisher，请先采用以下标准流程：

1. **首次发版前（配置 `NPM_TOKEN` Secret）**：
   - 在 npm 后台生成一个 **Granular Access Token**（勾选 `Read and write` 权限，作用域覆盖 `@tidaltolabs` 组织下全部包，如账号开启了发布 2FA，请勾选 `Bypass 2FA`）；
   - 在 GitHub 的两个前端发版仓库（`TidaltoLabs/agent-protocol`、`TidaltoLabs/agent-web-core`）的 `Settings -> Secrets and variables -> Actions -> Environment secrets`（`npm` 环境）或 `Repository secrets` 中写入 **`NPM_TOKEN`**。
   - **前置确认**：确保 `TidaltoLabs/markdown-kit` 的两个 Python 依赖包 **`tidaltolabs-markdown-echarts >= 0.1.0`** 与 **`tidaltolabs-markdown-mermaid >= 0.1.0`** 已在 PyPI 上线，且 **`@tidaltolabs/markdown-stream >= 0.1.0`** 已在 npm 上线。
2. **首次发版完成后（可选升级 npm OIDC Trusted Publishing）**：
   - 进入 npm 各个已创建包的 Settings -> Trusted Publisher，绑定对应 GitHub 仓库与 `release.yml` + `npm` Environment 后，即可删除 `NPM_TOKEN` Secret，实现全生态无长期静态密钥的纯 OIDC 发布（现有 `release.yml` 已内置双模自适应逻辑：检测到 `NPM_TOKEN` 走 Token，否则走 OIDC）。

---

## 二、拓扑发版顺序（严格按依赖拓扑分 6 波推进）

因下游隔离 wheel / tarball 验证及公共依赖解析要求上游包已在 PyPI / npm 可见，首次发版必须严格按以下波次推送 Git Tag（如 `v0.1.0`）：

| 波次 | 仓库 | 触发方式 | 产出包 | 等待确认标志 |
| --- | --- | --- | --- | --- |
| **Wave 1** | `TidaltoLabs/agent-protocol` | 推送 `v0.1.0` tag | PyPI: `tidaltolabs-agent-protocol`<br>npm: `@tidaltolabs/agent-protocol` | Actions `Release` 全绿且 PyPI/npm 页面可见 `0.1.0` |
| **Wave 2A** | `TidaltoLabs/agent-llm` | 推送 `v0.1.0` tag | PyPI: `tidaltolabs-agent-llm` | `Release` 全绿且 PyPI 可见 `0.1.0` |
| **Wave 2B** | `TidaltoLabs/agent-web-core` | 推送 `v0.1.0` tag | npm: `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` | `Release` 全绿且 npm 可见两包 `0.1.0` |
| **Wave 3** | `TidaltoLabs/agent-core` | 推送 `v0.1.0` tag | PyPI: `tidaltolabs-agent-core` | `Release` 全绿且 PyPI 可见 `0.1.0` |
| **Wave 4** | `TidaltoLabs/agent-runtime` | 推送 `v0.1.0` tag | PyPI: `tidaltolabs-agent-runtime` | `Release` 全绿且 PyPI 可见 `0.1.0` |
| **Wave 5** | `TidaltoLabs/agent-plugins` | 推送 `v0.1.0` tag | PyPI: `tidaltolabs-agent-plugins` | `Release` 全绿且 PyPI 可见 `0.1.0` |
| **Wave 6** | 下游切换公共注册表源与总仓收口 | 提交到 `main` | 去掉 `agent-{core,runtime,plugins}` 中 `[tool.uv.sources]` 的 Git 覆盖；去掉 `agent-web-{core,demo}` `pnpm-workspace.yaml` 中的 Git `overrides` 并刷新锁文件 | 7 仓 CI 与总仓 `node scripts/check.mjs` 全绿，同步更新 `docs/COMPATIBILITY.md` |

> 注：`agent-web-demo` 标记为 `"private": true`，仅作为参考样板源码仓库，**不打发布 tag、不发 npm 包**。
