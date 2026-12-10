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

### 1.2 npm 发布凭据（`@tidaltolabs` Scope，纯 OIDC Trusted Publishing 零密钥方案）

鉴于 npm 已全面取消 Classic Token，且 **Bypass 2FA 的 Granular Token 已于 2026 年 7 月起禁止组织/包管理操作并将于 2027 年 1 月彻底禁发**，本生态统一采用 **GitHub Actions OIDC Trusted Publishing（零长期 Secret + 自动 Provenance 溯源签名）**。由于 npm 没有类似 PyPI 的 Pending Publisher，新包首次绑定按以下 2 步完成：

1. **本机交互式 2FA 极简占位（`0.0.0-bootstrap --tag bootstrap`）**：
   - 使用 `npm login` 登录并交互过 2FA 后，对 3 个极简占位清单分别执行 `npm publish --access public --tag bootstrap`（不占用 `latest` 标签，仅用于激活 `@tidaltolabs/agent-protocol`、`@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` 命名空间）。
2. **npm 后台绑定 Trusted Publisher 并于 2 天内跑通正式 `v0.1.0` OIDC 首验**：
   - 进入各包在 `npmjs.com` 的 **`Settings -> Trusted Publishing -> GitHub Actions`**（严格区分大小写，且 `release.yml` 升级 `npm >= 11.5.1` 且不设置 `registry-url` 与 `NODE_AUTH_TOKEN` 避免写入空 `.npmrc` 干扰 OIDC 握手）：
     - **`@tidaltolabs/agent-protocol`**：Owner `TidaltoLabs` · Repo `agent-protocol` · Workflow `release.yml` · Environment `npm`
     - **`@tidaltolabs/agent-client`**：Owner `TidaltoLabs` · Repo `agent-web-core` · Workflow `release.yml` · Environment `npm`
     - **`@tidaltolabs/agent-state`**：Owner `TidaltoLabs` · Repo `agent-web-core` · Workflow `release.yml` · Environment `npm`
   - ⚠️ **2 天首验约束**：npm 新建的 Trusted Publisher 必须在 **2 天内完成一次成功的 OIDC 发布**将其绑定至不可变仓库 ID，否则会自动过期。绑定完成后立即按 Wave 1 → Wave 2B 推送 `v0.1.0` Tag 即可正式上线并完成锁定。
   - **前置确认**：`TidaltoLabs/markdown-kit` 的 `@tidaltolabs/markdown-stream >= 0.1.0` 已在 npm 正式上线。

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
