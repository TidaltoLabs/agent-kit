import { existsSync, readdirSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { getRepoDir, isRepoInitialized, parseRepoFilter, printTable } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/check.mjs [选项]

按依赖拓扑顺序（L0 -> L1 -> L2 -> Demo）批量执行各已初始化子仓库校验（支持 Python 与 Node.js 双生态）。

选项:
  --fast                       快速模式：Python 仅跑 mypy + pytest，Node 仅跑 typecheck + test
  --install                    若 Node 子仓库缺少 node_modules，自动先执行 pnpm install --frozen-lockfile
  --continue-on-error          某个子仓库失败后继续验证其余子仓库，并在末尾汇总结果
  --repo <name[,name]>         仅验证指定子仓库（支持多次传入或逗号分隔）
  --runtime <python|node|dual> 仅验证指定运行时生态的子仓库
  -h, --help                   显示帮助信息`);
  process.exit(0);
}

const fastMode = args.includes("--fast");
const autoInstall = args.includes("--install");
const continueOnError = args.includes("--continue-on-error");
const repos = parseRepoFilter(args);

/**
 * 解析本机可用的 uv 命令路径。
 *
 * @returns {string} uv 可执行命令名或绝对路径
 */
function resolveUvBin() {
  const probe = spawnSync("uv", ["--version"], { stdio: "ignore" });
  if (probe.status === 0) {
    return "uv";
  }
  const localUv = path.join(os.homedir(), ".local", "bin", "uv");
  if (existsSync(localUv)) {
    return localUv;
  }
  return "uv";
}

const uvBin = resolveUvBin();

/**
 * 在指定目录执行命令并将输出直接透传到终端。
 *
 * @param {string} cwd - 执行目录
 * @param {string} bin - 命令名
 * @param {string[]} cmdArgs - 命令参数
 * @param {string} [label] - 控制台打印前缀名
 * @returns {boolean} 退出码为 0 时返回 true
 */
function runCmd(cwd, bin, cmdArgs, label = bin) {
  console.log(`  $ ${label} ${cmdArgs.join(" ")}`);
  const res = spawnSync(bin, cmdArgs, {
    cwd,
    stdio: "inherit",
    shell: process.platform === "win32"
  });
  return res.status === 0;
}

/**
 * 收集 Python 仓库下的子包目录（packages/*）。
 *
 * @param {string} pyDir - Python 根目录
 * @returns {string[]} 子包目录路径列表
 */
function collectPythonSubpackages(pyDir) {
  const packagesDir = path.join(pyDir, "packages");
  if (!existsSync(packagesDir)) return [];
  const dirs = [];
  for (const entry of readdirSync(packagesDir, { withFileTypes: true }).sort((a, b) =>
    a.name.localeCompare(b.name)
  )) {
    if (!entry.isDirectory()) continue;
    const subDir = path.join(packagesDir, entry.name);
    if (existsSync(path.join(subDir, "pyproject.toml"))) {
      dirs.push(subDir);
    }
  }
  return dirs;
}

/**
 * 校验单个 Python 包目录（根目录或 packages/* 子包）。
 *
 * @param {string} pkgDir - 目标包目录
 * @returns {boolean} 通过返回 true
 */
function checkSinglePythonPkg(pkgDir) {
  if (fastMode) {
    return (
      runCmd(pkgDir, uvBin, ["run", "--extra", "dev", "mypy", "src", "tests"], "uv") &&
      runCmd(pkgDir, uvBin, ["run", "--extra", "dev", "pytest", "-q"], "uv")
    );
  }
  return (
    runCmd(pkgDir, uvBin, ["run", "--extra", "dev", "ruff", "check", "."], "uv") &&
    runCmd(pkgDir, uvBin, ["run", "--extra", "dev", "mypy", "src", "tests"], "uv") &&
    runCmd(pkgDir, uvBin, ["run", "--extra", "dev", "pytest", "-q"], "uv")
  );
}

/**
 * 校验 Python 工程（支持根目录、python/ 子目录及 packages/* 多包工作区）。
 *
 * @param {string} pyDir - Python 项目根目录
 * @returns {boolean} 通过返回 true
 */
function checkPythonDir(pyDir) {
  if (!checkSinglePythonPkg(pyDir)) {
    return false;
  }
  for (const subDir of collectPythonSubpackages(pyDir)) {
    console.log(`  -- 子包: ${path.relative(pyDir, subDir)} --`);
    if (!checkSinglePythonPkg(subDir)) {
      return false;
    }
  }
  return true;
}

/**
 * 校验 Node 工程（支持根目录或 ts/ 子目录）。
 *
 * @param {string} nodeDir - Node 项目根目录
 * @param {string} verifyScript - 完整门禁脚本名
 * @returns {{ ok: boolean, failReason: string | null }} 校验结果
 */
function checkNodeDir(nodeDir, verifyScript) {
  if (!existsSync(path.join(nodeDir, "node_modules"))) {
    if (autoInstall) {
      const installed = runCmd(nodeDir, "pnpm", ["install", "--frozen-lockfile"]);
      if (!installed) {
        return { ok: false, failReason: "失败(依赖安装)" };
      }
    } else {
      console.error(`缺少 node_modules，请先在 ${nodeDir} 安装依赖或附加 --install 参数`);
      return { ok: false, failReason: "失败(未装依赖)" };
    }
  }
  if (fastMode) {
    const ok = runCmd(nodeDir, "pnpm", ["run", "typecheck"]) && runCmd(nodeDir, "pnpm", ["test"]);
    return { ok, failReason: ok ? null : "失败" };
  }
  const ok = runCmd(nodeDir, "pnpm", ["run", verifyScript]);
  return { ok, failReason: ok ? null : "失败" };
}

const summary = [];

for (const repo of repos) {
  const startedAt = Date.now();
  const cwd = getRepoDir(repo);
  console.log(`\n=== [${repo.layer} · ${repo.runtime}] ${repo.name} ===`);

  if (!isRepoInitialized(repo)) {
    console.log("子仓库尚未初始化（规划中），已跳过。");
    summary.push({ name: repo.name, layer: repo.layer, runtime: repo.runtime, status: "跳过(未初始化)", seconds: "0.0s" });
    continue;
  }

  let ok = true;
  let failReason = "失败";

  if (repo.runtime === "python") {
    ok = checkPythonDir(cwd);
  } else if (repo.runtime === "node") {
    const res = checkNodeDir(cwd, repo.verifyScript);
    ok = res.ok;
    if (res.failReason) failReason = res.failReason;
  } else {
    // dual 运行时：按实际存在的 python / ts 目录分别执行门禁
    const pyDir = existsSync(path.join(cwd, "python/pyproject.toml")) ? path.join(cwd, "python") : cwd;
    const nodeDir = existsSync(path.join(cwd, "ts/package.json")) ? path.join(cwd, "ts") : cwd;
    if (existsSync(path.join(pyDir, "pyproject.toml"))) {
      ok = checkPythonDir(pyDir) && ok;
    }
    if (ok && existsSync(path.join(nodeDir, "package.json"))) {
      const res = checkNodeDir(nodeDir, repo.verifyScript);
      ok = res.ok;
      if (res.failReason) failReason = res.failReason;
    }
  }

  const seconds = `${((Date.now() - startedAt) / 1000).toFixed(1)}s`;
  summary.push({
    name: repo.name,
    layer: repo.layer,
    runtime: repo.runtime,
    status: ok ? "通过" : failReason,
    seconds
  });

  if (!ok && !continueOnError) {
    break;
  }
}

console.log("\n校验汇总：");
printTable(
  ["仓库", "层级", "运行时", "结果", "耗时"],
  summary.map((s) => [s.name, s.layer, s.runtime, s.status, s.seconds])
);

const hasFailure = summary.some((s) => s.status.startsWith("失败"));
process.exit(hasFailure ? 1 : 0);
