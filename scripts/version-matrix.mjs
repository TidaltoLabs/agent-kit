import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { detectOptionalRepos, getRepoDir, isRepoInitialized, parseRepoFilter, printTable, REPOS, ROOT_DIR } from "./repos.mjs";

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
const hasExplicitFilter = args.some(
  (arg) =>
    arg === "--repo" ||
    arg.startsWith("--repo=") ||
    arg === "--runtime" ||
    arg.startsWith("--runtime=")
);

/**
 * 解析两段式或三段式语义化版本号及可选预发布段（如 `2.0` / `1.0.0-beta.6` / `1.0.0b6` / `1.0.0rc1`）。
 *
 * @param {string} ver - 原始版本号字符串（支持 ^ / ~ / >= / < / == 前缀）
 * @returns {{ major: number, minor: number, patch: number, preType: number, preNum: number, key: string } | null} 解析结果
 */
function parseSemver(ver) {
  const clean = String(ver).trim().replace(/^[\^~>=<\s]+/, "");
  const match = /^(\d+)\.(\d+)(?:\.(\d+))?(?:(?:-?(alpha|a|beta|b|rc))\.?(\d+))?/i.exec(clean);
  if (!match) return null;
  const patch = match[3] ? Number(match[3]) : 0;
  const tagRaw = (match[4] || "").toLowerCase();
  const preTypeMap = { alpha: 1, a: 1, beta: 2, b: 2, rc: 3 };
  const preType = tagRaw ? (preTypeMap[tagRaw] ?? 0) : 4;
  const preNum = match[5] ? Number(match[5]) : 0;
  return {
    major: Number(match[1]),
    minor: Number(match[2]),
    patch,
    preType,
    preNum,
    key: `${match[1]}.${match[2]}.${patch}-${preType}.${preNum}`
  };
}

/**
 * 比较两个解析后版本号的大小：a < b 返回 -1，相等返回 0，a > b 返回 1。
 */
function compareParsedSemver(a, b) {
  for (const k of ["major", "minor", "patch", "preType", "preNum"]) {
    if (a[k] !== b[k]) return a[k] < b[k] ? -1 : 1;
  }
  return 0;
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

  const cmp = compareParsedSemver(curVer, reqVer);
  if (!spec.startsWith("^") && !spec.startsWith("~")) {
    return cmp === 0 ? "对齐" : "版本滞后";
  }

  if (spec.startsWith("^")) {
    const sameMajor = reqVer.major === curVer.major && (reqVer.major > 0 || reqVer.minor === curVer.minor);
    if (!sameMajor || cmp < 0) return "版本滞后";
    return cmp === 0 ? "对齐" : "兼容但非最新";
  }

  if (reqVer.major !== curVer.major || reqVer.minor !== curVer.minor || cmp < 0) {
    return "版本滞后";
  }
  return cmp === 0 ? "对齐" : "兼容但非最新";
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
 * 收集 Python（或 dual）子仓库内全部 pyproject.toml 路径（含根目录、python/ 与 packages/*）。
 *
 * @param {string} repoDir - 子仓库根目录
 * @returns {string[]} pyproject.toml 路径数组
 */
function collectPyprojectFiles(repoDir) {
  const files = [];
  for (const candidate of [path.join(repoDir, "pyproject.toml"), path.join(repoDir, "python/pyproject.toml")]) {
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
      const pyFile = path.join(packagesDir, entry.name, "pyproject.toml");
      if (existsSync(pyFile)) {
        files.push(pyFile);
      }
    }
  }
  return files;
}

/**
 * 轻量解析 Python pyproject.toml 中 `[project]` 与 `[project.optional-dependencies]` 的包名、版本与依赖。
 *
 * @param {string} pyprojectPath - pyproject.toml 文件路径
 * @returns {{ name: string, version: string, dependencies: string[], optionalDependencies: Array<{ group: string, deps: string[] }> } | null} 解析结果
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

  const optionalDependencies = [];
  const optSectionMatch = /(?:^|\n)\[project\.optional-dependencies\]\s*\n([\s\S]*?)(?=\n\[|$)/.exec(content);
  if (optSectionMatch) {
    const optBlock = optSectionMatch[1];
    for (const grpMatch of optBlock.matchAll(/^([a-zA-Z0-9_-]+)\s*=\s*\[([\s\S]*?)\]/gm)) {
      const group = grpMatch[1].trim();
      const deps = [];
      for (const itemMatch of grpMatch[2].matchAll(/["']([^"']+)["']/g)) {
        deps.push(itemMatch[1].trim());
      }
      optionalDependencies.push({ group, deps });
    }
  }

  return {
    name: nameMatch[1].trim(),
    version: verMatch[1].trim(),
    dependencies,
    optionalDependencies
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
    for (const pyToml of collectPyprojectFiles(repoDir)) {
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
  const curVer = parseSemver(latest);
  if (!curVer) return "需人工核对";

  const clauses = cleanSpec.split(",").map((s) => s.trim()).filter(Boolean);
  if (clauses.length === 0) return "需人工核对";

  let exactMatch = false;
  let lowerExact = false;

  for (const clause of clauses) {
    const opMatch = /^(>=|<=|==|!=|~=|>|<)\s*(.+)$/.exec(clause);
    const op = opMatch ? opMatch[1] : "==";
    const rawVer = opMatch ? opMatch[2].trim() : clause;
    const reqVer = parseSemver(rawVer);
    if (!reqVer) return "需人工核对";

    const cmp = compareParsedSemver(curVer, reqVer);
    if (op === "==") {
      if (cmp !== 0) return "版本滞后";
      exactMatch = true;
    } else if (op === "!=") {
      if (cmp === 0) return "版本滞后";
    } else if (op === ">=") {
      if (cmp < 0) return "版本滞后";
      if (cmp === 0) lowerExact = true;
    } else if (op === ">") {
      if (cmp <= 0) return "版本滞后";
    } else if (op === "<=") {
      if (cmp > 0) return "版本滞后";
    } else if (op === "<") {
      if (cmp >= 0) return "版本滞后";
    } else if (op === "~=") {
      const compat = curVer.major === reqVer.major && curVer.minor === reqVer.minor && cmp >= 0;
      if (!compat) return "版本滞后";
      if (cmp === 0) lowerExact = true;
    }
  }

  if (exactMatch || lowerExact) return "对齐";
  return "兼容但非最新";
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
  const groups = [
    { field: "dependencies", deps: pyPkg.dependencies },
    ...pyPkg.optionalDependencies.map((opt) => ({
      field: `optional-dependencies.${opt.group}`,
      deps: opt.deps
    }))
  ];
  for (const { field, deps } of groups) {
    for (const depSpec of deps) {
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
        field,
        targetPkg: depName,
        declaredSpec: spec,
        ecosystemVersion: isSibling ? "markdown-kit" : (latest ?? "-"),
        status
      });
    }
  }
}

const hasDrift = crossRepoDeps.some((d) => d.status !== "对齐" && d.status !== "跨生态(markdown-kit)");

// P1-15：RC1 锁步依赖下界校验门禁（当全部发包 Python 子仓均进入 >=1.3.0rc1 时，强制卡住 agent-evolve 的 5 个上游依赖下界）
const EVOLVE_RC1_THRESHOLD = "1.3.0rc1";
const EVOLVE_LOCKSTEP_TARGET_DEPS = [
  "tidaltolabs-agent-protocol",
  "tidaltolabs-agent-llm",
  "tidaltolabs-agent-core",
  "tidaltolabs-agent-eval",
  "tidaltolabs-agent-runtime"
];

/**
 * 从 PEP 440 依赖约束字符串中提取显式版本下界（支持 `>=`、`~=`、`==`）。
 *
 * @param {string} spec - 依赖版本范围字符串（如 `>=1.2.0,<2.0`）
 * @returns {string | null} 命中的下界版本号字符串，无有效下界时返回 null
 */
function extractPyLowerBound(spec) {
  const cleanSpec = String(spec).trim();
  if (!cleanSpec || cleanSpec === "*") return null;
  const clauses = cleanSpec.split(",").map((s) => s.trim()).filter(Boolean);
  for (const clause of clauses) {
    const opMatch = /^(>=|~=|==)\s*(.+)$/.exec(clause);
    if (opMatch) {
      return opMatch[2].trim();
    }
  }
  return null;
}

/**
 * 校验 P1-15 门禁：当仓内全部发包 Python 子仓版本均进入 `>=1.3.0rc1` 时，
 * 自动强制检查 `repos/agent-evolve/pyproject.toml` 中 5 个 `tidaltolabs-agent-*`
 * 依赖下界是否同步抬升至不低于目标版本（至少 `1.3.0rc1`）。
 */
function evaluateEvolveLowerBoundGate() {
  const evolvePyprojectPath = path.join(ROOT_DIR, "repos/agent-evolve/pyproject.toml");
  if (hasExplicitFilter || publishedPythonPackages.length === 0 || !existsSync(evolvePyprojectPath)) {
    return { skipped: true, triggered: false, passed: true, violations: [] };
  }

  const thresholdVer = parseSemver(EVOLVE_RC1_THRESHOLD);
  const parsedEcoVersions = publishedPythonPackages
    .map((p) => ({ raw: p.version, parsed: parseSemver(p.version) }))
    .filter((item) => item.parsed !== null);

  if (parsedEcoVersions.length !== publishedPythonPackages.length) {
    return { skipped: true, triggered: false, passed: true, violations: [] };
  }

  const allAtOrAboveRc1 = parsedEcoVersions.every(
    (item) => compareParsedSemver(item.parsed, thresholdVer) >= 0
  );
  const uniqueVersions = [...new Set(parsedEcoVersions.map((item) => item.raw))];

  if (!allAtOrAboveRc1) {
    return {
      skipped: false,
      triggered: false,
      passed: true,
      threshold: EVOLVE_RC1_THRESHOLD,
      currentPythonBaseline: uniqueVersions.join(", "),
      message: `当前发包 Python 子仓仍处于 ${uniqueVersions.join(", ")} 基线（< ${EVOLVE_RC1_THRESHOLD}）；待锁步升版至 >=${EVOLVE_RC1_THRESHOLD} 时，将自动严格校验 repos/agent-evolve/pyproject.toml 的 ${EVOLVE_LOCKSTEP_TARGET_DEPS.length} 个依赖下界。`,
      violations: []
    };
  }

  // 计算生态内发包 Python 包的最低版本作为统一目标下界（保证 >= 1.3.0rc1）
  let requiredFloor = parsedEcoVersions[0];
  for (const item of parsedEcoVersions.slice(1)) {
    if (compareParsedSemver(item.parsed, requiredFloor.parsed) < 0) {
      requiredFloor = item;
    }
  }
  const evolveManifest = parsePyprojectManifest(evolvePyprojectPath);
  if (!evolveManifest) {
    return {
      skipped: false,
      triggered: true,
      passed: false,
      threshold: EVOLVE_RC1_THRESHOLD,
      requiredFloor: requiredFloor.raw,
      violations: [{ depName: "*", declaredSpec: "(解析失败)", reason: "无法解析 repos/agent-evolve/pyproject.toml" }]
    };
  }

  const declaredMap = new Map();
  const depGroups = [
    { field: "dependencies", deps: evolveManifest.dependencies },
    ...evolveManifest.optionalDependencies.map((opt) => ({
      field: `optional-dependencies.${opt.group}`,
      deps: opt.deps
    }))
  ];
  for (const { field, deps } of depGroups) {
    for (const depSpec of deps) {
      const m = /^(tidaltolabs-[a-z0-9-]+)\s*(.*)$/i.exec(depSpec);
      if (!m) continue;
      declaredMap.set(m[1], { field, spec: m[2].trim() || "*" });
    }
  }

  const violations = [];
  for (const depName of EVOLVE_LOCKSTEP_TARGET_DEPS) {
    const entry = declaredMap.get(depName);
    if (!entry) {
      violations.push({
        depName,
        field: "-",
        declaredSpec: "(缺失)",
        requiredFloor: `>=${requiredFloor.raw}`,
        reason: `repos/agent-evolve/pyproject.toml 未声明依赖 ${depName}`
      });
      continue;
    }
    const lowerRaw = extractPyLowerBound(entry.spec);
    const lowerParsed = lowerRaw ? parseSemver(lowerRaw) : null;
    if (!lowerParsed || compareParsedSemver(lowerParsed, requiredFloor.parsed) < 0) {
      violations.push({
        depName,
        field: entry.field,
        declaredSpec: entry.spec,
        requiredFloor: `>=${requiredFloor.raw}`,
        reason: `依赖下界停留在 ${entry.spec}（低于目标版本 >=${requiredFloor.raw}）`
      });
    }
  }

  return {
    skipped: false,
    triggered: true,
    passed: violations.length === 0,
    threshold: EVOLVE_RC1_THRESHOLD,
    requiredFloor: requiredFloor.raw,
    violations
  };
}

const evolveLowerBoundGate = evaluateEvolveLowerBoundGate();
const hasEvolveGateError = evolveLowerBoundGate.triggered && !evolveLowerBoundGate.passed;

// 可选检测本地已检出但尚未加入 .gitmodules 的独立子仓（例如 repos/agent-evolve），不影响既有 8 仓严格校验
const optionalPythonPackages = [];
const optionalCrossRepoDeps = [];
if (!hasExplicitFilter) {
  for (const repo of detectOptionalRepos()) {
    if (repo.runtime !== "python" && repo.runtime !== "dual") continue;
    const repoDir = getRepoDir(repo);
    for (const pyToml of collectPyprojectFiles(repoDir)) {
      const pyPkg = parsePyprojectManifest(pyToml);
      if (!pyPkg) continue;
      optionalPythonPackages.push({
        repo: repo.name,
        layer: repo.layer,
        name: pyPkg.name,
        version: pyPkg.version,
        note: "未入 .gitmodules（待建仓后纳入 9 仓 / 13 包锁步）"
      });
      const groups = [
        { field: "dependencies", deps: pyPkg.dependencies },
        ...pyPkg.optionalDependencies.map((opt) => ({
          field: `optional-dependencies.${opt.group}`,
          deps: opt.deps
        }))
      ];
      for (const { field, deps } of groups) {
        for (const depSpec of deps) {
          const m = /^(tidaltolabs-[a-z0-9-]+)\s*(.*)$/i.exec(depSpec);
          if (!m) continue;
          const depName = m[1];
          const spec = m[2].trim() || "*";
          const isSibling = SIBLING_ECOSYSTEM_RE.test(depName);
          const latest = publishedPyMap.get(depName) ?? null;
          const status = isSibling ? "跨生态(markdown-kit)" : evaluatePySpec(spec, latest);
          optionalCrossRepoDeps.push({
            consumerRepo: repo.name,
            consumerPkg: pyPkg.name,
            field,
            targetPkg: depName,
            declaredSpec: spec,
            ecosystemVersion: isSibling ? "markdown-kit" : (latest ?? "-"),
            status
          });
        }
      }
    }
  }
}

if (jsonMode) {
  const payload = {
    initializedRepos: initializedCount,
    publishedPackages,
    publishedPythonPackages,
    crossRepoDeps,
    hasDrift
  };
  if (optionalPythonPackages.length > 0) {
    payload.optionalPythonPackages = optionalPythonPackages;
    payload.optionalCrossRepoDeps = optionalCrossRepoDeps;
    payload.optionalNote = "检测到未注册到 .gitmodules 的本地独立子仓；待远端建仓加入 .gitmodules 后纳入全 9 仓 / 13 包锁步与 --strict 校验。";
  }
  if (!evolveLowerBoundGate.skipped) {
    payload.evolveLowerBoundGate = evolveLowerBoundGate;
  }
  console.log(JSON.stringify(payload, null, 2));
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

  if (optionalPythonPackages.length > 0) {
    console.log(`\n[可选预览] 检测到 ${optionalPythonPackages.length} 个未注册到 .gitmodules 的本地独立 PyPI 包（待建仓后纳入 9 仓 / 13 包锁步）：\n`);
    printTable(
      ["所属仓库", "层级", "PyPI 包名", "本地版本", "状态说明"],
      optionalPythonPackages.map((p) => [p.repo, p.layer, p.name, p.version, p.note])
    );
    if (optionalCrossRepoDeps.length > 0) {
      console.log("\n[可选预览] 未注册独立子仓的跨仓依赖兼容性（不计入既有 8 仓 --strict 判定）：\n");
      printTable(
        ["消费仓库", "消费包", "依赖类型", "目标包", "声明版本", "生态当前版本", "状态"],
        optionalCrossRepoDeps.map((d) => [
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

  if (!evolveLowerBoundGate.skipped) {
    if (!evolveLowerBoundGate.triggered) {
      console.log(`\n[P1-15 提示] ${evolveLowerBoundGate.message}`);
    } else if (evolveLowerBoundGate.passed) {
      console.log(
        `\n[P1-15 门禁通过] 全部发包 Python 子仓已进入 >=${evolveLowerBoundGate.requiredFloor}，repos/agent-evolve/pyproject.toml 的 ${EVOLVE_LOCKSTEP_TARGET_DEPS.length} 个依赖下界均已同步对齐。`
      );
    } else {
      console.error(
        `\n[P1-15 门禁失败] 全部发包 Python 子仓已进入 >=${evolveLowerBoundGate.requiredFloor}，但 repos/agent-evolve/pyproject.toml 存在滞后依赖下界：\n`
      );
      for (const v of evolveLowerBoundGate.violations) {
        console.error(`  - ${v.depName} (${v.field}): ${v.reason}`);
      }
    }
  }
}

if (strictMode && (hasDrift || hasEvolveGateError)) {
  process.exit(1);
}
