import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { getRepoDir, isRepoInitialized, parseRepoFilter, printTable, REPOS } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/version-matrix.mjs [选项]

扫描子仓库全部 package.json 与 pyproject.toml，汇总公开 npm / PyPI 包版本并检查跨仓依赖是否漂移。

选项:
  --strict                     若检测到任何跨仓依赖版本滞后或漂移，返回非零退出码
  --json                       以 JSON 格式输出包清单与跨仓依赖分析
  --repo <name[,name]>         仅扫描指定子仓库（支持多次传入或逗号分隔）
  --runtime <python|node|dual> 仅扫描指定运行时生态的子仓库
  -h, --help                   显示帮助信息`);
  process.exit(0);
}

const strictMode = args.includes("--strict");
const jsonMode = args.includes("--json");
const repos = parseRepoFilter(args);

/**
 * 解析三段式语义化版本号（major.minor.patch）。
 *
 * @param {string} ver - 原始版本号字符串（支持 ^ / ~ 前缀）
 * @returns {[number, number, number] | null} 解析成功返回数字三元组
 */
function parseSemver(ver) {
  const clean = String(ver).trim().replace(/^[\^~>=<\s]+/, "");
  const match = /^(\d+)\.(\d+)\.(\d+)/.exec(clean);
  if (!match) return null;
  return [Number(match[1]), Number(match[2]), Number(match[3])];
}

/**
 * 比较声明的 npm 依赖范围是否已落后于生态当前版本。
 *
 * @param {string} spec - package.json 中声明的版本范围
 * @param {string | null} latest - 生态总仓内对应包的当前版本
 * @returns {"对齐"|"兼容但非最新"|"版本滞后"|"未在总仓找到"|"需人工核对"} 检查结论
 */
function evaluateSpec(spec, latest) {
  if (!latest) return "未在总仓找到";
  if (spec === latest) return "对齐";

  const reqVer = parseSemver(spec);
  const curVer = parseSemver(latest);
  if (!reqVer || !curVer) return "需人工核对";

  if (!spec.startsWith("^") && !spec.startsWith("~")) {
    return reqVer.join(".") === curVer.join(".") ? "对齐" : "版本滞后";
  }

  if (spec.startsWith("^")) {
    const sameMajor = reqVer[0] === curVer[0] && (reqVer[0] > 0 || reqVer[1] === curVer[1]);
    if (!sameMajor) return "版本滞后";
    return reqVer.join(".") === curVer.join(".") ? "对齐" : "兼容但非最新";
  }

  if (reqVer[0] !== curVer[0] || reqVer[1] !== curVer[1]) {
    return "版本滞后";
  }
  return reqVer[2] === curVer[2] ? "对齐" : "兼容但非最新";
}

/**
 * 收集 Node（或 dual）子仓库内全部 package.json 路径（含根目录、ts/ 与 packages/*）。
 *
 * @param {string} repoDir - 子仓库根目录
 * @returns {string[]} package.json 路径数组
 */
function collectPackageFiles(repoDir) {
  const files = [];
  for (const candidate of [path.join(repoDir, "package.json"), path.join(repoDir, "ts/package.json")]) {
    if (existsSync(candidate)) {
      files.push(candidate);
    }
  }
  const packagesDir = path.join(repoDir, "packages");
  if (existsSync(packagesDir)) {
    for (const entry of readdirSync(packagesDir, { withFileTypes: true }).sort((a, b) =>
      a.name.localeCompare(b.name)
    )) {
      if (!entry.isDirectory()) continue;
      const pkgFile = path.join(packagesDir, entry.name, "package.json");
      if (existsSync(pkgFile)) {
        files.push(pkgFile);
      }
    }
  }
  return files;
}

/**
 * 轻量解析 Python pyproject.toml 中 `[project]` 段的 name、version 与 tidaltolabs-* 依赖。
 *
 * @param {string} pyprojectPath - pyproject.toml 文件路径
 * @returns {{ name: string, version: string, dependencies: string[] } | null} 解析结果
 */
function parsePyprojectManifest(pyprojectPath) {
  if (!existsSync(pyprojectPath)) return null;
  const content = readFileSync(pyprojectPath, "utf8");
  const projectMatch = /(?:^|\n)\[project\]\s*\n([\s\S]*?)(?=\n\[|$)/.exec(content);
  if (!projectMatch) return null;
  const block = projectMatch[1];

  const nameMatch = /^name\s*=\s*["']([^"']+)["']/m.exec(block);
  const verMatch = /^version\s*=\s*["']([^"']+)["']/m.exec(block);
  if (!nameMatch || !verMatch) return null;

  const dependencies = [];
  const depsMatch = /^dependencies\s*=\s*\[([\s\S]*?)\]/m.exec(block);
  if (depsMatch) {
    for (const itemMatch of depsMatch[1].matchAll(/["']([^"']+)["']/g)) {
      dependencies.push(itemMatch[1].trim());
    }
  }

  return {
    name: nameMatch[1].trim(),
    version: verMatch[1].trim(),
    dependencies
  };
}

const selectedNames = new Set(repos.map((r) => r.name));
const publishedPackages = [];
const publishedPythonPackages = [];
const publishedMap = new Map();
const publishedPyMap = new Map();
const manifests = [];
const pyManifests = [];
let initializedCount = 0;

// 遍历全部已初始化子仓建立完整生态版本字典，再按筛选条件展示目标
for (const repo of REPOS) {
  if (!isRepoInitialized(repo)) {
    continue;
  }
  initializedCount += 1;
  const repoDir = getRepoDir(repo);

  if (repo.runtime === "python" || repo.runtime === "dual") {
    const pyToml = existsSync(path.join(repoDir, "pyproject.toml"))
      ? path.join(repoDir, "pyproject.toml")
      : path.join(repoDir, "python/pyproject.toml");
    const pyPkg = parsePyprojectManifest(pyToml);
    if (pyPkg) {
      publishedPyMap.set(pyPkg.name, pyPkg.version);
      if (selectedNames.has(repo.name)) {
        publishedPythonPackages.push({
          repo: repo.name,
          layer: repo.layer,
          name: pyPkg.name,
          version: pyPkg.version
        });
        pyManifests.push({ repo: repo.name, layer: repo.layer, pyPkg });
      }
    }
  }

  if (repo.runtime === "node" || repo.runtime === "dual") {
    for (const pkgFile of collectPackageFiles(repoDir)) {
      const pkg = JSON.parse(readFileSync(pkgFile, "utf8"));
      if (pkg.private !== true && pkg.name && pkg.version) {
        publishedMap.set(pkg.name, pkg.version);
        if (selectedNames.has(repo.name)) {
          publishedPackages.push({
            repo: repo.name,
            layer: repo.layer,
            name: pkg.name,
            version: pkg.version
          });
        }
      }
      if (selectedNames.has(repo.name)) {
        manifests.push({ repo: repo.name, layer: repo.layer, pkg });
      }
    }
  }
}

const crossRepoDeps = [];
const SIBLING_ECOSYSTEM_RE = /^(?:@tidaltolabs\/|tidaltolabs-)(?:(?:markdown|paging|table)-|morphdoc$)/;

function evaluatePySpec(spec, latest) {
  if (!latest) return "未在总仓找到";
  const cleanSpec = String(spec).trim();
  if (cleanSpec === "*" || cleanSpec === latest) return "对齐";
  const reqVer = parseSemver(cleanSpec);
  const curVer = parseSemver(latest);
  if (!reqVer || !curVer) return "需人工核对";
  if (cleanSpec.startsWith("==")) {
    return reqVer.join(".") === curVer.join(".") ? "对齐" : "版本滞后";
  }
  if (cleanSpec.startsWith(">=")) {
    const ge =
      curVer[0] > reqVer[0] ||
      (curVer[0] === reqVer[0] && (curVer[1] > reqVer[1] || (curVer[1] === reqVer[1] && curVer[2] >= reqVer[2])));
    if (!ge) return "版本滞后";
    return reqVer.join(".") === curVer.join(".") ? "对齐" : "兼容但非最新";
  }
  if (cleanSpec.startsWith("~=")) {
    const compat = curVer[0] === reqVer[0] && curVer[1] === reqVer[1] && curVer[2] >= reqVer[2];
    if (!compat) return "版本滞后";
    return reqVer.join(".") === curVer.join(".") ? "对齐" : "兼容但非最新";
  }
  return "需人工核对";
}

for (const { repo, pkg } of manifests) {
  for (const field of ["dependencies", "peerDependencies", "devDependencies"]) {
    for (const [depName, spec] of Object.entries(pkg[field] ?? {})) {
      if (!depName.startsWith("@tidaltolabs/")) continue;
      if (String(spec).startsWith("workspace:")) continue;
      const isSibling = SIBLING_ECOSYSTEM_RE.test(depName);
      const latest = publishedMap.get(depName) ?? null;
      const status = isSibling ? "跨生态(markdown-kit)" : evaluateSpec(String(spec), latest);
      crossRepoDeps.push({
        consumerRepo: repo,
        consumerPkg: pkg.name,
        field,
        targetPkg: depName,
        declaredSpec: String(spec),
        ecosystemVersion: isSibling ? "markdown-kit" : (latest ?? "-"),
        status
      });
    }
  }
}

for (const { repo, pyPkg } of pyManifests) {
  for (const depSpec of pyPkg.dependencies) {
    const m = /^(tidaltolabs-[a-z0-9-]+)\s*(.*)$/i.exec(depSpec);
    if (!m) continue;
    const depName = m[1];
    const spec = m[2].trim() || "*";
    const isSibling = SIBLING_ECOSYSTEM_RE.test(depName);
    const latest = publishedPyMap.get(depName) ?? null;
    const status = isSibling ? "跨生态(markdown-kit)" : evaluatePySpec(spec, latest);
    crossRepoDeps.push({
      consumerRepo: repo,
      consumerPkg: pyPkg.name,
      field: "dependencies",
      targetPkg: depName,
      declaredSpec: spec,
      ecosystemVersion: isSibling ? "markdown-kit" : (latest ?? "-"),
      status
    });
  }
}

const hasDrift = crossRepoDeps.some((d) => d.status !== "对齐" && d.status !== "跨生态(markdown-kit)");

if (jsonMode) {
  console.log(
    JSON.stringify(
      {
        initializedRepos: initializedCount,
        publishedPackages,
        publishedPythonPackages,
        crossRepoDeps,
        hasDrift
      },
      null,
      2
    )
  );
} else if (initializedCount === 0) {
  console.log("当前尚无已初始化的子仓库（Phase 0 规格定稿期）。规划包清单请见 docs/COMPATIBILITY.md。");
} else {
  console.log(`共发现 ${publishedPythonPackages.length} 个公开 PyPI 包：\n`);
  printTable(
    ["所属仓库", "层级", "PyPI 包名", "当前版本"],
    publishedPythonPackages.map((p) => [p.repo, p.layer, p.name, p.version])
  );

  console.log(`\n共发现 ${publishedPackages.length} 个公开 npm 包：\n`);
  printTable(
    ["所属仓库", "层级", "npm 包名", "当前版本"],
    publishedPackages.map((p) => [p.repo, p.layer, p.name, p.version])
  );

  console.log("\n跨仓 tidaltolabs-* 与 @tidaltolabs/* 依赖检查：\n");
  if (crossRepoDeps.length === 0) {
    console.log("无外部跨仓生态依赖引用。");
  } else {
    printTable(
      ["消费仓库", "消费包", "依赖类型", "目标包", "声明版本", "生态当前版本", "状态"],
      crossRepoDeps.map((d) => [
        d.consumerRepo,
        d.consumerPkg,
        d.field,
        d.targetPkg,
        d.declaredSpec,
        d.ecosystemVersion,
        d.status
      ])
    );
  }
}

if (strictMode && hasDrift) {
  process.exit(1);
}
