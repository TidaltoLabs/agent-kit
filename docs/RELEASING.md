# TidaltoLabs Agent Kit 协同发版手册（PyPI & npm）

> 本文档定义 `agent-kit` 旗下 **9 个 PyPI 包**（6 个 Python 仓库，含单仓多包的 `agent-runtime` 3 包与 `agent-plugins` 2 包）与 **3 个 npm 包** 的 OIDC 凭据清单、拓扑发版顺序、Pre-release 预发布双端映射规范及正式版切正 SOP。
> 核心策略：与 `TidaltoLabs/markdown-kit` 一致，通过 GitHub Actions 在安全环境下自动完成构建、校验、`twine check` / tarball 隔离验证与公开发布。

---

## 一、OIDC Trusted Publishers 凭据清单

### 1.1 PyPI Trusted Publishers（OIDC 免密钥发布，共 9 个包）

所有 Python 发布仓库均在 [PyPI Publishing 管理页面](https://pypi.org/manage/account/publishing/) 与 GitHub `pypi` Environment 完成 OIDC 绑定：

| # | PyPI Project Name | GitHub Owner | Repository Name | Workflow Name | Environment Name |
| --- | --- | --- | --- | --- | --- |
| 1 | `tidaltolabs-agent-protocol` | `TidaltoLabs` | `agent-protocol` | `release.yml` | `pypi` |
| 2 | `tidaltolabs-agent-llm` | `TidaltoLabs` | `agent-llm` | `release.yml` | `pypi` |
| 3 | `tidaltolabs-safe-sql` | `TidaltoLabs` | `safe-sql` | `release.yml` | `pypi` |
| 4 | `tidaltolabs-agent-core` | `TidaltoLabs` | `agent-core` | `release.yml` | `pypi` |
| 5 | `tidaltolabs-agent-runtime` | `TidaltoLabs` | `agent-runtime` | `release.yml` | `pypi` |
| 6 | `tidaltolabs-agent-runtime-fastapi` | `TidaltoLabs` | `agent-runtime` | `release.yml` | `pypi` |
| 7 | `tidaltolabs-agent-runtime-sqlalchemy` | `TidaltoLabs` | `agent-runtime` | `release.yml` | `pypi` |
| 8 | `tidaltolabs-agent-plugins` | `TidaltoLabs` | `agent-plugins` | `release.yml` | `pypi` |
| 9 | `tidaltolabs-agent-eval` | `TidaltoLabs` | `agent-plugins` | `release.yml` | `pypi` |

### 1.2 npm Trusted Publishers（`@tidaltolabs` Scope，OIDC + Provenance）

所有 npm 包均已绑定 GitHub Actions OIDC Trusted Publishing（无需长期 npm Token，由 npm v11.5.1+ 自动换取短时凭据并生成 Provenance 签名；若遇到 Rekor 5xx 临时故障，`release.yml` 支持 `--no-provenance` 安全回退）：

- **`@tidaltolabs/agent-protocol`**：Owner `TidaltoLabs` · Repo `agent-protocol` · Workflow `release.yml` · Environment `npm`
- **`@tidaltolabs/agent-client`**：Owner `TidaltoLabs` · Repo `agent-web-core` · Workflow `release.yml` · Environment `npm`
- **`@tidaltolabs/agent-state`**：Owner `TidaltoLabs` · Repo `agent-web-core` · Workflow `release.yml` · Environment `npm`

---

## 二、拓扑发版顺序（`L0 -> L1 -> L2`）

因隔离 wheel / tarball 验证及公共依赖解析要求上游包已在 PyPI / npm 索引可见，任何跨层发版必须严格按以下拓扑波次推进（确认上一波 PyPI / npm CDN 刷新后，再推进下一波）；且**自 `v1.0.0-beta.8` 起，全 8 仓严格执行锁步统一版本号发版规则**——每次发版必须覆盖下方列表中的所有 7 个发包仓并同步对齐 `agent-web-demo`（即使单仓无功能改动也须同步更新版本号与 `CHANGELOG.md` 并推 Tag）：

### 2.1 CDN 传播轮询确认（禁止盲推下一波）

1. **PyPI Fastly CDN 传播验证**：上一波 Python 包 GitHub Actions 完成后，必须轮询 `https://pypi.org/pypi/<pkg>/json` 并以无缓存隔离解析实测通过，方可推下一波 Tag（防止下游 CI `Smoke test wheel` 因 Fastly 边缘延迟退回旧版本）：
   ```bash
   uv run --isolated --no-project --refresh --no-cache --default-index https://pypi.org/simple --with "<pkg>==<ver>" python -c "import tidaltolabs"
   ```
2. **npm Registry 传播验证**：上一波 npm 包发布后，轮询 `curl -sH "Cache-Control: no-cache" https://registry.npmjs.org/<encoded_pkg>` 确认 `dist-tags.beta`（或 `latest`）已指向目标版本后再推进 `agent-web-core` / `agent-web-demo`。

### 2.2 下游宿主升级：国内 PyPI 镜像滞后兜底指引

多包锁步推送至官方 PyPI 后，国内镜像源（清华 / 阿里 / 腾讯等）通常存在 **5–30 分钟** 的分包同步时间差（容易出现部分包已就绪、部分包临时 404）。下游宿主若在发版窗口内遇到依赖解析失败，可临时补充官方源作为兜底（同步完成后即可移除）：

- **`uv` 项目**：
  ```bash
  uv lock --refresh --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
  uv sync
  ```
- **`pip` 项目**：
  ```bash
  pip install --upgrade --extra-index-url https://pypi.org/simple "tidaltolabs-agent-runtime==<ver>"
  ```
- **GitHub Actions Release Notes 自动附注**：全部 6 个 Python 仓的 `.github/scripts/release_check.py` 会在生成的 Release Notes 末尾自动附加带精确版本号的国内 PyPI 镜像兜底折叠提示块。

| 波次 | 仓库 | 产出包 | 说明 |
| --- | --- | --- | --- |
| **Wave 1A** | `TidaltoLabs/agent-protocol` | PyPI: `tidaltolabs-agent-protocol`<br>npm: `@tidaltolabs/agent-protocol` | 所有下游 Python 与 Node 包的协议基座 |
| **Wave 1B** | `TidaltoLabs/agent-llm` | PyPI: `tidaltolabs-agent-llm` | 与 `agent-protocol` 正交，零上游内部依赖 |
| **Wave 1C** | `TidaltoLabs/safe-sql` | PyPI: `tidaltolabs-safe-sql` | 零强依赖，自 `v1.0.0-beta.2` 起并入全仓统一版本号（`release.yml` 已同步支持 `vX.Y.Z-*` 预发布 tag） |
| **Wave 2A** | `TidaltoLabs/agent-core` | PyPI: `tidaltolabs-agent-core` | 依赖 `agent-protocol` 与 `agent-llm` |
| **Wave 2B** | `TidaltoLabs/agent-web-core` | npm: `@tidaltolabs/agent-client`、`@tidaltolabs/agent-state` | 依赖 `@tidaltolabs/agent-protocol` |
| **Wave 2C** | `TidaltoLabs/agent-runtime` | PyPI: `tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-fastapi`、`tidaltolabs-agent-runtime-sqlalchemy` | 依赖 `agent-protocol` 与 `agent-core`（单仓 3 包） |
| **Wave 3** | `TidaltoLabs/agent-plugins` | PyPI: `tidaltolabs-agent-plugins`、`tidaltolabs-agent-eval` | 依赖全部 L0/L1 Python 包及 `markdown-kit` / `morphdoc`（单仓 2 包） |
| **收口** | `TidaltoLabs/agent-kit` | 总仓指针与文档基线 | 同步 `repos/*` 指针、`docs/COMPATIBILITY.md` 与 `docs/SEAMS.md` |

> 注：`agent-web-demo` 标记为 `"private": true`，仅作为参考样板源码仓库，**不打发布 tag、不发 npm 包**。

---

## 三、Pre-release 预发布双端映射与 `beta -> latest` 转正 SOP

### 3.1 Pre-release 版本与 Tag 规范（以 `v1.0.0-beta.1` 为例）

全部 6 个 Python 仓库（含 `safe-sql`）及 2 个 Node 发版仓库的 `.github/workflows/release.yml` 均监听 `'v[0-9]+.[0-9]+.[0-9]+'` 与 `'v[0-9]+.[0-9]+.[0-9]+-*'`：

1. **Git Tag 格式**：统一使用标准 SemVer 预发布 tag `vX.Y.Z-beta.N`（如 `v1.0.0-beta.1`），GitHub Release 通过 `prerelease: ${{ contains(github.ref_name, '-') }}` 自动标为 Pre-release。
2. **Python（PEP 440 映射）**：
   - `pyproject.toml` 与 `__init__.__version__` 必须写作 PEP 440 规范格式 **`1.0.0b1`**（由 `.github/scripts/release_check.py` 自动完成 SemVer ↔ PEP 440 校验）。
   - 下游包依赖下界对齐至 **`>=1.0.0b1`**；发版后执行 `uv lock --refresh --no-cache`（如遇 Fastly CDN 短暂缓存可轮询 `/simple/<pkg>/` 直至 `1.0.0b1` 出现）。
   - PyPI 会自动将该版本归类为 Pre-release，不影响现有 `pip install` 稳定线用户。
3. **Node / npm（dist-tag 频道隔离）**：
   - `package.json` 保持标准 SemVer **`1.0.0-beta.1`**。
   - `agent-protocol` 与 `agent-web-core` 的 `release.yml` 在检测到 `-` 预发布后缀时，自动提取主预发布渠道名并执行 `npm publish --tag beta --access public`，确保 **`latest` 安全保留原有 `0.5.x` 稳定版本**。

### 3.2 `v1.0.0` 正式版切正转版步骤（✅ 已完成）

1. 下游宿主已完成 `1.0.0rc3` 联合验收并签字确认 Go for `v1.0.0`。
2. 各仓库版本统一更新为 `1.0.0`（内部依赖约束为 `>=1.0.0,<2.0` / `^1.0.0`），通过本地门禁与 `release_check` 预检。
3. 严格按 Wave 1A/1B/1C → Wave 2A/2B/2C → Wave 3 推送正式 `v1.0.0` Tag：PyPI 9 包已发布稳定版 `1.0.0`，npm 3 包已切换 `latest` dist-tag 至 `1.0.0`。
4. 纯稳定版（不带 `--prerelease`）三矩阵隔离共存冒烟、`node scripts/version-matrix.mjs --strict` 与 `node scripts/contract-check.mjs` 已全部通过并收口 `agent-kit` 总仓基线文档。

> 后续 `1.0.x` / `1.x.0` 发版沿用本 SOP 执行，保持全 8 仓严格锁步与 `L0 -> L1 -> L2` 拓扑顺序。