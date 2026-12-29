import { detectOptionalRepos, getRepoDir, isRepoInitialized, parseRepoFilter, printTable, ROOT_DIR, runGit } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/status.mjs [选项]

查看全部或指定子仓库的层级、运行时、分支、标签、提交指针与工作区状态。

选项:
  --repo <name[,name]>         只查看指定子仓库（支持多次传入或逗号分隔）
  --runtime <python|node|dual> 只查看指定运行时的子仓库
  --json                       以 JSON 格式输出状态详情
  -h, --help                   显示帮助信息`);
  process.exit(0);
}

const jsonMode = args.includes("--json");
const repos = parseRepoFilter(args);
const hasExplicitFilter = args.some(
  (arg) =>
    arg === "--repo" ||
    arg.startsWith("--repo=") ||
    arg === "--runtime" ||
    arg.startsWith("--runtime=")
);

// 从总仓索引读取各子模块已记录的预期提交哈希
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

const results = [];

for (const repo of repos) {
  const expectedCommit = gitlinks.get(repo.path) ?? null;

  if (!isRepoInitialized(repo)) {
    results.push({
      name: repo.name,
      layer: repo.layer,
      runtime: repo.runtime,
      initialized: false,
      branch: "-",
      tag: "-",
      commit: expectedCommit ? expectedCommit.slice(0, 7) : "-",
      worktree: "未初始化",
      aheadBehind: "-",
      pointerSync: expectedCommit ? "未检出" : "待挂载"
    });
    continue;
  }

  const cwd = getRepoDir(repo);
  const headCommit = runGit(["rev-parse", "HEAD"], cwd).stdout;
  const shortCommit = headCommit.slice(0, 7);

  const branchRes = runGit(["symbolic-ref", "--short", "HEAD"], cwd);
  const branch = branchRes.ok ? branchRes.stdout : "detached";

  const describeRes = runGit(["describe", "--tags", "--always"], cwd);
  const tag = describeRes.ok ? describeRes.stdout : shortCommit;

  const statusRes = runGit(["status", "--porcelain"], cwd);
  const dirtyLines = statusRes.stdout ? statusRes.stdout.split("\n").filter(Boolean) : [];
  const worktree = dirtyLines.length === 0 ? "干净" : `${dirtyLines.length} 项变更`;

  // 统计相对于 origin/main 的领先/落后提交数（若本地存在该远程引用）
  let aheadBehind = "-";
  const hasOriginMain = runGit(["rev-parse", "--verify", "refs/remotes/origin/main"], cwd);
  if (hasOriginMain.ok) {
    const counts = runGit(["rev-list", "--left-right", "--count", "origin/main...HEAD"], cwd);
    if (counts.ok) {
      const [behind, ahead] = counts.stdout.split(/\s+/);
      aheadBehind = `+${ahead}/-${behind}`;
    }
  }

  let pointerSync = "-";
  if (expectedCommit) {
    pointerSync = headCommit === expectedCommit ? "一致" : `已偏移(${expectedCommit.slice(0, 7)})`;
  }

  results.push({
    name: repo.name,
    layer: repo.layer,
    runtime: repo.runtime,
    initialized: true,
    branch,
    tag,
    commit: shortCommit,
    worktree,
    aheadBehind,
    pointerSync
  });
}

if (jsonMode) {
  console.log(JSON.stringify(results, null, 2));
} else {
  printTable(
    ["仓库", "层级", "运行时", "分支", "标签/描述", "提交", "工作区", "vs origin/main", "总仓指针"],
    results.map((r) => [
      r.name,
      r.layer,
      r.runtime,
      r.branch,
      r.tag,
      r.commit,
      r.worktree,
      r.aheadBehind,
      r.pointerSync
    ])
  );

  // 未显式筛选子仓时，附加提示本地已存在但尚未注册到 .gitmodules 的可选独立仓（如 agent-evolve）
  if (!hasExplicitFilter) {
    const optionalRepos = detectOptionalRepos();
    if (optionalRepos.length > 0) {
      const optRows = optionalRepos.map((repo) => {
        const cwd = getRepoDir(repo);
        const headCommit = runGit(["rev-parse", "HEAD"], cwd).stdout;
        const shortCommit = headCommit ? headCommit.slice(0, 7) : "-";
        const branchRes = runGit(["symbolic-ref", "--short", "HEAD"], cwd);
        const branch = branchRes.ok ? branchRes.stdout : "detached";
        const describeRes = runGit(["describe", "--tags", "--always"], cwd);
        const tag = describeRes.ok ? describeRes.stdout : shortCommit;
        const statusRes = runGit(["status", "--porcelain"], cwd);
        const dirtyLines = statusRes.stdout ? statusRes.stdout.split("\n").filter(Boolean) : [];
        const worktree = dirtyLines.length === 0 ? "干净" : `${dirtyLines.length} 项变更`;
        return [repo.name, repo.layer, repo.runtime, branch, tag, shortCommit, worktree, "-", "未入 .gitmodules"];
      });
      console.log("\n检测到本地未注册到 .gitmodules 的可选独立子仓（建仓加入后纳入 9 仓 / 13 包锁步）：\n");
      printTable(
        ["仓库", "层级", "运行时", "分支", "标签/描述", "提交", "工作区", "vs origin/main", "总仓指针"],
        optRows
      );
    }
  }
}
