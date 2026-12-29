import { existsSync, readdirSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { detectOptionalRepos, getRepoDir, isRepoInitialized, parseRepoFilter, printTable } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/check.mjs [选项]

按依赖拓扑顺序（L0 -> L1 -> L2 -> Demo）批量执行各已初始化子仓库校验（支持 Python 与 Node.js 双生态）。

选项:
  --fast                       快速模式：Python 仅跑 mypy + pytest，Node 仅跑 typecheck + test
  --e2e                        追加运行真跨仓端到端测试（node scripts/test-e2e.mjs）
  --e2e-infra                  追加运行真 Redis/Postgres 跨仓端到端测试（node scripts/test-e2e.mjs --infra）
  --infra                      基础设施集成模式：仅运行包含 @pytest.mark.infra 的真实容器测试
  --no-sync                    Python 命令附加 --no-sync（本地未发版联调时防 PyPI 旧版覆写 .venv）
  --docker                     配合 --infra 自动启停 docker-compose.test.yml（未显式传 URL 时启用）
  --redis-url <url>            指定真实 Redis 测试连接串（注入 TEST_REDIS_URL）
  --postgres-url <url>         指定真实 PostgreSQL 测试连接串（注入 TEST_POSTGRES_URL）
  --install                    若 Node 子仓库缺少 node_modules，自动先执行 pnpm install --frozen-lockfile
  --continue-on-error          某个子仓库失败后继续验证其余子仓库，并在末尾汇总结果
  --repo <name[,name]>         仅验证指定子仓库（支持多次传入或逗号分隔）
  --runtime <python|node|dual> 仅验证指定运行时生态的子仓库
  -h, --help                   显示帮助信息`);
  process.exit(0);
}

const fastMode = args.includes("--fast");
const e2eMode = args.includes("--e2e");
const e2eInfraMode = args.includes("--e2e-infra");
const infraMode = args.includes("--infra");
const noSyncMode = args.includes("--no-sync");
const dockerMode = args.includes("--docker");
const autoInstall = args.includes("--install");
const continueOnError = args.includes("--continue-on-error");
const repos = parseRepoFilter(args);

/**
 * 读取命令行成对参数值（如 `--redis-url redis://...` 或 `--redis-url=redis://...`）。
 *
 * @param {string} flag - 参数名
 * @returns {string | null} 参数值或 null
 */
function readFlagValue(flag) {
  for (let i = 0; i < args.length; i += 1) {
    const cur = args[i];
    if (cur === flag && i + 1 < args.length) return args[i + 1];
    if (cur.startsWith(`${flag}=`)) return cur.slice(flag.length + 1);
  }
  return null;
}

const DEFAULT_REDIS_URL = "redis://127.0.0.1:16379/0";
const DEFAULT_POSTGRES_URL = "postgresql+asyncpg://agent_test:agent_test@127.0.0.1:25432/agent_test";
const composeFile = path.resolve(import.meta.dirname, "..", "docker-compose.test.yml");
let redisUrl = readFlagValue("--redis-url") || process.env.TEST_REDIS_URL || "";
let postgresUrl = readFlagValue("--postgres-url") || process.env.TEST_POSTGRES_URL || "";
let dockerStarted = false;

const extraEnv = {};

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
    env: { ...process.env, ...extraEnv },
    shell: process.platform === "win32"
  });
  return res.status === 0;
}

/**
 * 判断指定 Python 包的 tests/ 目录中是否声明了 `@pytest.mark.infra` 用例。
 *
 * @param {string} pkgDir - 目标包目录
 * @returns {boolean} 若存在 infra 标记测试返回 true
 */
function hasInfraTests(pkgDir) {
  const testsDir = path.join(pkgDir, "tests");
  if (!existsSync(testsDir)) return false;
  const stack = [testsDir];
  while (stack.length > 0) {
    const cur = stack.pop();
    for (const entry of readdirSync(cur, { withFileTypes: true })) {
      const full = path.join(cur, entry.name);
      if (entry.isDirectory()) {
        if (entry.name !== "__pycache__") stack.push(full);
      } else if (entry.name.endsWith(".py")) {
        const probe = spawnSync("grep", ["-q", "mark\\.infra", full]);
        if (probe.status === 0) return true;
      }
    }
  }
  return false;
}

/**
 * 构造 `uv run` 前缀参数（尊重 `--no-sync` 选项）。
 *
 * @returns {string[]} uv run 基础参数
 */
function uvRunPrefix() {
  return noSyncMode ? ["run", "--no-sync", "--extra", "dev"] : ["run", "--extra", "dev"];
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
  const prefix = uvRunPrefix();
  if (infraMode) {
    if (!hasInfraTests(pkgDir)) {
      console.log("  (无 @pytest.mark.infra 测试，已跳过)");
      return true;
    }
    return runCmd(pkgDir, uvBin, [...prefix, "pytest", "-m", "infra", "-v"], "uv");
  }
  if (fastMode) {
    return (
      runCmd(pkgDir, uvBin, [...prefix, "mypy", "src", "tests"], "uv") &&
      runCmd(pkgDir, uvBin, [...prefix, "pytest", "-m", "not infra", "-q"], "uv")
    );
  }
  return (
    runCmd(pkgDir, uvBin, [...prefix, "ruff", "check", "."], "uv") &&
    runCmd(pkgDir, uvBin, [...prefix, "mypy", "src", "tests"], "uv") &&
    runCmd(pkgDir, uvBin, [...prefix, "pytest", "-m", "not infra", "-q"], "uv")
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

if ((infraMode || e2eInfraMode) && dockerMode && (!redisUrl || !postgresUrl)) {
  console.log(`\n=== 启动本地测试容器（${composeFile}）===`);
  const up = spawnSync("docker", ["compose", "-f", composeFile, "up", "-d", "--wait"], {
    stdio: "inherit"
  });
  if (up.status !== 0) {
    console.error("启动 docker-compose.test.yml 失败");
    process.exit(1);
  }
  dockerStarted = true;
  if (!redisUrl) redisUrl = DEFAULT_REDIS_URL;
  if (!postgresUrl) postgresUrl = DEFAULT_POSTGRES_URL;
}
if (redisUrl) {
  extraEnv.TEST_REDIS_URL = redisUrl;
  extraEnv.E2E_REDIS_URL = redisUrl;
}
if (postgresUrl) {
  extraEnv.TEST_POSTGRES_URL = postgresUrl;
  extraEnv.E2E_DATABASE_URL = postgresUrl;
}

try {
  for (const repo of repos) {
    const startedAt = Date.now();
    const cwd = getRepoDir(repo);
    console.log(`\n=== [${repo.layer} · ${repo.runtime}] ${repo.name} ===`);

    if (!isRepoInitialized(repo)) {
      console.log("子仓库尚未初始化（规划中），已跳过。");
      summary.push({ name: repo.name, layer: repo.layer, runtime: repo.runtime, status: "跳过(未初始化)", seconds: "0.0s" });
      continue;
    }

    if (infraMode && repo.runtime === "node") {
      summary.push({ name: repo.name, layer: repo.layer, runtime: repo.runtime, status: "跳过(无 infra)", seconds: "0.0s" });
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
      if (!infraMode && ok && existsSync(path.join(nodeDir, "package.json"))) {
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

  const prevFailed = summary.some((s) => s.status.startsWith("失败"));
  if (e2eMode && (!prevFailed || continueOnError)) {
    const startedAt = Date.now();
    const rootDir = path.resolve(import.meta.dirname, "..");
    console.log("\n=== [E2E · dual] test-e2e.mjs ===");
    const ok = runCmd(rootDir, process.execPath, ["scripts/test-e2e.mjs"], "node");
    const seconds = `${((Date.now() - startedAt) / 1000).toFixed(1)}s`;
    summary.push({
      name: "test-e2e",
      layer: "E2E",
      runtime: "dual",
      status: ok ? "通过" : "失败(E2E)",
      seconds
    });
  }
  const prevFailedAfterE2e = summary.some((s) => s.status.startsWith("失败"));
  if (e2eInfraMode && (!prevFailedAfterE2e || continueOnError)) {
    const startedAt = Date.now();
    const rootDir = path.resolve(import.meta.dirname, "..");
    console.log("\n=== [E2E-INFRA · dual] test-e2e.mjs --infra ===");
    const ok = runCmd(rootDir, process.execPath, ["scripts/test-e2e.mjs", "--infra"], "node");
    const seconds = `${((Date.now() - startedAt) / 1000).toFixed(1)}s`;
    summary.push({
      name: "test-e2e:infra",
      layer: "E2E",
      runtime: "dual",
      status: ok ? "通过" : "失败(E2E-INFRA)",
      seconds
    });
  }
} finally {
  if (dockerStarted) {
    console.log(`\n=== 停止并清理本地测试容器（${composeFile}）===`);
    spawnSync("docker", ["compose", "-f", composeFile, "down", "-v"], { stdio: "inherit" });
  }
}

console.log("\n校验汇总：");
printTable(
  ["仓库", "层级", "运行时", "结果", "耗时"],
  summary.map((s) => [s.name, s.layer, s.runtime, s.status, s.seconds])
);

const optionalRepos = detectOptionalRepos();
if (optionalRepos.length > 0) {
  console.log(
    `\n提示: 检测到本地未注册到 .gitmodules 的可选独立子仓（${optionalRepos.map((r) => r.name).join(", ")}），未纳入当前 8 仓默认批量门禁；待远端建仓并加入 .gitmodules 后将迁入 REPOS 纳入 9 仓 / 13 包锁步。`
  );
}

const hasFailure = summary.some((s) => s.status.startsWith("失败"));
process.exit(hasFailure ? 1 : 0);
