import { existsSync } from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** 总仓根目录绝对路径 */
export const ROOT_DIR = path.resolve(__dirname, "..");

/**
 * 按依赖拓扑（L0 -> L1 -> L2 -> Demo）排序的子仓库清单。
 *
 * @typedef {Object} RepoMeta
 * @property {string} name - 仓库名称与目录名
 * @property {string} path - 相对总仓根目录的子模块路径
 * @property {"L0"|"L1"|"L2"|"Demo"} layer - 依赖拓扑层级
 * @property {"python"|"node"|"dual"} runtime - 子仓库运行时生态
 * @property {"pytest"|"verify"|"check"} verifyScript - 标准完整门禁脚本名
 * @property {boolean} publishable - 是否向 PyPI / npm 发包
 * @property {string} description - 仓库职责简述
 */

/** @type {RepoMeta[]} */
export const REPOS = [
  {
    name: "agent-protocol",
    path: "repos/agent-protocol",
    layer: "L0",
    runtime: "dual",
    verifyScript: "verify",
    publishable: true,
    description: "SSE v1 事件帧、Canonical 消息块与 Task/HITL/Telemetry 跨语言同源契约（PyPI + npm）"
  },
  {
    name: "agent-llm",
    path: "repos/agent-llm",
    layer: "L0",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    description: "类 pi-ai 的 Wire API × Provider × Model × Slot 统一对接层（Chat/Decision/Embedding/Rerank）"
  },
  {
    name: "safe-sql",
    path: "repos/safe-sql",
    layer: "L0",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    description: "多方言只读 SQL AST 守卫、自愈提示与标识符安全引用的零业务状态基础库（PyPI tidaltolabs-safe-sql）"
  },
  {
    name: "agent-core",
    path: "repos/agent-core",
    layer: "L1",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    description: "System 0/1/2 三层控制平面内核、Loop 预算治理、3 层压缩、Subagent 与工具适配器"
  },
  {
    name: "agent-runtime",
    path: "repos/agent-runtime",
    layer: "L1",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    description: "无表运行时微内核（Redis Stream/内存）、可选 SQLAlchemy 同构适配与 FastAPI 路由（单仓 3 包）"
  },
  {
    name: "agent-web-core",
    path: "repos/agent-web-core",
    layer: "L1",
    runtime: "node",
    verifyScript: "check",
    publishable: true,
    description: "框架无关 SSE 续流客户端、TurnViewModel 状态归约机与 TaskBoardController"
  },
  {
    name: "agent-plugins",
    path: "repos/agent-plugins",
    layer: "L2",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    pyExtras: ["report", "excel", "pdf", "scheduler", "im", "gateway", "safety"],
    description: "可插拔官方能力包：[report] / [excel] / [pdf] / [scheduler] / [im] / [gateway] / [safety]，同仓产出独立 tidaltolabs-agent-eval"
  },
  {
    name: "agent-evolve",
    path: "repos/agent-evolve",
    layer: "L2",
    runtime: "python",
    verifyScript: "pytest",
    publishable: true,
    pyExtras: ["server", "runtime"],
    description: "离线 Harness² 自进化引擎（Epoch 0 历史工作 Git、跨代经验库、归档打包与后台 Worker，PyPI tidaltolabs-agent-evolve）"
  },
  {
    name: "agent-web-demo",
    path: "repos/agent-web-demo",
    layer: "Demo",
    runtime: "node",
    verifyScript: "check",
    publishable: false,
    description: "Vue 3 交互样板参考工程（SSE 断流续流、事件卡片折叠、HITL 与 markdown-kit 联动，不发包）"
  }
];

/**
 * 尚未注册到 `.gitmodules` 的可选第 9+ 独立子仓库清单。
 *
 * 说明：待 `TidaltoLabs/agent-evolve` 远端仓库创建并加入 `.gitmodules` 后，
 * 将该条目迁入上方 `REPOS`（位于 `agent-plugins` 之后、`agent-web-demo` 之前），
 * 即可正式纳入全生态 9 子仓 / 13 公开包（10 PyPI + 3 npm）锁步治理与 `--strict` 校验。
 *
 * @type {RepoMeta[]}
 */
export const OPTIONAL_REPOS = [];

/**
 * 返回本地已检出初始化的可选未注册独立子仓库列表（不改动既有 8 个 submodule 行为）。
 *
 * @returns {RepoMeta[]} 本地已存在且初始化的可选子仓库数组
 */
export function detectOptionalRepos() {
  return OPTIONAL_REPOS.filter((repo) => isRepoInitialized(repo));
}

/**
 * 获取子仓库绝对路径。
 *
 * @param {RepoMeta} repo - 子仓库元信息
 * @returns {string} 子仓库目录绝对路径
 */
export function getRepoDir(repo) {
  return path.join(ROOT_DIR, repo.path);
}

/**
 * 判断子仓库是否已在本地检出初始化。
 *
 * @param {RepoMeta} repo - 子仓库元信息
 * @returns {boolean} 已初始化返回 true
 */
export function isRepoInitialized(repo) {
  const dir = getRepoDir(repo);
  if (!existsSync(path.join(dir, ".git"))) {
    return false;
  }
  if (repo.runtime === "python") {
    return existsSync(path.join(dir, "pyproject.toml"));
  }
  if (repo.runtime === "node") {
    return existsSync(path.join(dir, "package.json"));
  }
  // dual 运行时支持根目录或 python/ts 子目录清单
  const hasPy = existsSync(path.join(dir, "pyproject.toml")) || existsSync(path.join(dir, "python/pyproject.toml"));
  const hasNode = existsSync(path.join(dir, "package.json")) || existsSync(path.join(dir, "ts/package.json"));
  return hasPy || hasNode;
}

/**
 * 同步执行 Git 命令并捕获标准输出。
 *
 * @param {string[]} args - Git 子命令及参数
 * @param {string} [cwd=ROOT_DIR] - 工作目录
 * @returns {{ ok: boolean, status: number, stdout: string, stderr: string }} 执行结果
 */
export function runGit(args, cwd = ROOT_DIR) {
  const res = spawnSync("git", args, {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"]
  });
  return {
    ok: res.status === 0,
    status: res.status ?? 1,
    stdout: (res.stdout ?? "").trimEnd(),
    stderr: (res.stderr ?? "").trimEnd()
  };
}

/**
 * 从命令行参数中解析 `--repo <name1,name2>` 与 `--runtime <python|node|dual>`，
 * 返回筛选后的拓扑序子仓库列表。若未传筛选条件，返回全部仓库。
 *
 * @param {string[]} argv - 命令行参数列表（不含 node 与脚本路径）
 * @returns {RepoMeta[]} 筛选后的子仓库数组
 */
export function parseRepoFilter(argv) {
  const requested = [];
  const runtimes = [];
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--repo" && argv[i + 1]) {
      requested.push(...argv[i + 1].split(",").map((s) => s.trim()).filter(Boolean));
      i += 1;
    } else if (arg.startsWith("--repo=")) {
      requested.push(...arg.slice("--repo=".length).split(",").map((s) => s.trim()).filter(Boolean));
    } else if (arg === "--runtime" && argv[i + 1]) {
      runtimes.push(...argv[i + 1].split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
      i += 1;
    } else if (arg.startsWith("--runtime=")) {
      runtimes.push(...arg.slice("--runtime=".length).split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
    }
  }

  if (runtimes.length > 0) {
    const validRuntimes = new Set(["python", "node", "dual"]);
    const unknownRt = runtimes.filter((rt) => !validRuntimes.has(rt));
    if (unknownRt.length > 0) {
      throw new Error(`未知运行时类型: ${unknownRt.join(", ")}。可选值: python, node, dual`);
    }
  }

  if (requested.length > 0) {
    const validNames = new Set(REPOS.map((r) => r.name));
    const unknown = requested.filter((name) => !validNames.has(name));
    if (unknown.length > 0) {
      throw new Error(`未知子仓库名: ${unknown.join(", ")}。可选值: ${REPOS.map((r) => r.name).join(", ")}`);
    }
  }

  const selectedSet = requested.length > 0 ? new Set(requested) : null;
  const runtimeSet = runtimes.length > 0 ? new Set(runtimes) : null;

  return REPOS.filter((r) => {
    if (selectedSet && !selectedSet.has(r.name)) return false;
    if (runtimeSet && !runtimeSet.has(r.runtime)) return false;
    return true;
  });
}

/**
 * 将字符串按等宽控制台习惯对齐输出简单表格。
 *
 * @param {string[]} headers - 表头列
 * @param {string[][]} rows - 数据行
 */
export function printTable(headers, rows) {
  // 计算文本显示宽度（宽字符按 2 列计算，便于中英文混排对齐）
  const displayWidth = (text) => {
    let width = 0;
    for (const ch of String(text)) {
      const code = ch.codePointAt(0) ?? 0;
      width += code > 0xff ? 2 : 1;
    }
    return width;
  };
  const padEndDisplay = (text, targetWidth) => {
    const str = String(text);
    const diff = Math.max(0, targetWidth - displayWidth(str));
    return str + " ".repeat(diff);
  };

  const widths = headers.map((h, col) =>
    Math.max(displayWidth(h), ...rows.map((r) => displayWidth(r[col] ?? "")))
  );

  const formatRow = (cols) => cols.map((c, i) => padEndDisplay(c ?? "", widths[i])).join("  ");
  console.log(formatRow(headers));
  console.log(widths.map((w) => "-".repeat(w)).join("  "));
  for (const row of rows) {
    console.log(formatRow(row));
  }
}
