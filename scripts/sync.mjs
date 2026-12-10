import { spawnSync } from "node:child_process";
import { getRepoDir, isRepoInitialized, parseRepoFilter, ROOT_DIR, runGit } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/sync.mjs [选项]

同步初始化全部或指定子仓库。默认将子仓库恢复到总仓锁定的提交指针。

选项:
  --remote                     从各子仓库远端跟踪分支（main）拉取最新提交
  --force                      配合 --remote 使用，允许在存在本地未提交变更时强制更新
  --repo <name[,name]>         仅同步指定子仓库（支持多次传入或逗号分隔）
  --runtime <python|node|dual> 仅同步指定运行时的子仓库
  -h, --help                   显示帮助信息`);
  process.exit(0);
}

const remoteMode = args.includes("--remote");
const forceMode = args.includes("--force");
const repos = parseRepoFilter(args);

// 仅处理已在 .gitmodules 登记或本地已检出的子仓路径
const gitlinks = new Map();
const lsTree = runGit(["ls-files", "--stage", "repos"], ROOT_DIR);
if (lsTree.ok && lsTree.stdout) {
  for (const line of lsTree.stdout.split("\n")) {
    const match = /^160000\s+([0-9a-f]+)\s+\d+\s+(.+)$/.exec(line);
    if (match) {
      gitlinks.set(match[2], match[1]);
    }
  }
}

const registeredRepos = repos.filter((r) => gitlinks.has(r.path) || isRepoInitialized(r));

if (registeredRepos.length === 0) {
  console.log("当前尚无已挂载的 submodule 子仓库（处于 Phase 0 规格定稿期）。");
  process.exit(0);
}

if (remoteMode && !forceMode) {
  // 拉取远端前先检查子仓是否存在未提交修改，避免误覆盖本地开发成果
  const dirtyRepos = [];
  for (const repo of registeredRepos) {
    if (!isRepoInitialized(repo)) continue;
    const status = runGit(["status", "--porcelain"], getRepoDir(repo));
    if (status.stdout) {
      dirtyRepos.push(repo.name);
    }
  }
  if (dirtyRepos.length > 0) {
    console.error(
      `以下子仓库存在未提交变更，已中止 --remote 同步（如需强制执行请附加 --force）:\n  - ${dirtyRepos.join("\n  - ")}`
    );
    process.exit(1);
  }
}

const gitArgs = ["submodule", "update", "--init"];
if (remoteMode) {
  gitArgs.push("--remote");
}
if (forceMode) {
  gitArgs.push("--force");
}
gitArgs.push("--", ...registeredRepos.map((r) => r.path));

console.log(`> git ${gitArgs.join(" ")}`);
const updateRes = spawnSync("git", gitArgs, {
  cwd: ROOT_DIR,
  stdio: "inherit"
});

if (updateRes.status !== 0) {
  process.exit(updateRes.status ?? 1);
}

console.log("\n当前子仓库状态：");
spawnSync(process.execPath, ["scripts/status.mjs", ...registeredRepos.flatMap((r) => ["--repo", r.name])], {
  cwd: ROOT_DIR,
  stdio: "inherit"
});

if (remoteMode) {
  const diffRes = runGit(["diff", "--submodule=short", "--", ...registeredRepos.map((r) => r.path)], ROOT_DIR);
  if (diffRes.stdout) {
    console.log("\n检测到子模块指针更新（尚未提交至总仓）：");
    console.log(diffRes.stdout);
  } else {
    console.log("\n所有子模块均已是远端最新提交，总仓指针无变化。");
  }
}
