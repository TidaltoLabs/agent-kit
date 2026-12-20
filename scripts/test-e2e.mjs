import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readdirSync, rmSync, statSync } from "node:fs";
import { registerHooks } from "node:module";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { performance } from "node:perf_hooks";
import { pathToFileURL } from "node:url";
import { printTable, ROOT_DIR } from "./repos.mjs";

const args = process.argv.slice(2);
if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/test-e2e.mjs [--infra] [--fresh]

零 mockFetch 真跨仓端到端测试：
  真实 FastAPI 后端（scripts/e2e/server.py） ↔ 真实 Node @tidaltolabs/agent-client + @tidaltolabs/agent-state

选项：
  --infra        使用真实 Redis 7 + PostgreSQL 16（docker-compose.test.yml）运行全部 12+2 项用例
  --fresh        忽略预构建 wheels，强制从源码重新构建 9 个 Python wheels

环境变量：
  E2E_PYTHON        可选，指定已安装 9 个最新 wheels 与运行依赖的 Python 解释器
  E2E_WHEEL_DIR     可选，指定 wheels 目录（默认 /tmp/agent-kit-1.1rc2-dist）
  E2E_BACKEND_MODE  可选，memory（默认）或 infra
  E2E_REDIS_URL     可选，默认 redis://127.0.0.1:16379/0
  E2E_DATABASE_URL  可选，默认 postgresql+asyncpg://agent_test:agent_test@127.0.0.1:25432/agent_test`);
  process.exit(0);
}

const INFRA_MODE = args.includes("--infra") || process.env.E2E_BACKEND_MODE === "infra";
const E2E_REDIS_URL = process.env.E2E_REDIS_URL || "redis://127.0.0.1:16379/0";
const E2E_DATABASE_URL =
  process.env.E2E_DATABASE_URL || "postgresql+asyncpg://agent_test:agent_test@127.0.0.1:25432/agent_test";

const PROTOCOL_DIST = path.join(ROOT_DIR, "repos/agent-protocol/ts/dist/index.js");
const CLIENT_DIST = path.join(ROOT_DIR, "repos/agent-web-core/packages/agent-client/dist/index.js");
const STATE_DIST = path.join(ROOT_DIR, "repos/agent-web-core/packages/agent-state/dist/index.js");
const SERVER_SCRIPT = path.join(ROOT_DIR, "scripts/e2e/server.py");
const DEFAULT_WHEEL_DIR = "/tmp/agent-kit-1.1rc2-dist";

/**
 * 扫描各 Python 子仓源码与 pyproject.toml 的最新修改时间戳，用于判断预构建 wheel 是否过期。
 *
 * @returns {number} 最新修改时间（毫秒）
 */
function findNewestPythonSrcMs() {
  let latest = 0;
  const walk = (dir) => {
    if (!existsSync(dir)) return;
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (entry.name === "__pycache__" || entry.name === ".venv" || entry.name === "node_modules") continue;
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith(".py") || entry.name === "pyproject.toml") {
        const ms = statSync(full).mtimeMs;
        if (ms > latest) latest = ms;
      }
    }
  };
  for (const rel of [
    "repos/agent-protocol/python/src",
    "repos/agent-llm/src",
    "repos/safe-sql/src",
    "repos/agent-core/src",
    "repos/agent-runtime/src",
    "repos/agent-runtime/packages",
    "repos/agent-plugins/src",
    "repos/agent-plugins/packages",
  ]) {
    walk(path.join(ROOT_DIR, rel));
  }
  return latest;
}

for (const distPath of [PROTOCOL_DIST, CLIENT_DIST, STATE_DIST, SERVER_SCRIPT]) {
  if (!existsSync(distPath)) {
    throw new Error(`缺少必需产物或脚本: ${distPath}`);
  }
}

// 通过 Node 原生 registerHooks 将 bare specifier 映射至本地子仓 dist，零外部依赖且零污染总仓 node_modules
const PROTOCOL_DIST_URL = pathToFileURL(PROTOCOL_DIST).href;
registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier === "@tidaltolabs/agent-protocol") {
      return { url: PROTOCOL_DIST_URL, shortCircuit: true };
    }
    return nextResolve(specifier, context);
  },
});

const { AgentClient } = await import(pathToFileURL(CLIENT_DIST).href);
const { ConversationSessionController, TurnController, buildSafeHitlResolution } = await import(pathToFileURL(STATE_DIST).href);

/**
 * 解析本机可用的 uv 命令路径。
 *
 * @returns {string} uv 命令名或绝对路径
 */
function resolveUvBin() {
  const probe = spawnSync("uv", ["--version"], { stdio: "ignore" });
  if (probe.status === 0) return "uv";
  const localUv = path.join(os.homedir(), ".local", "bin", "uv");
  return existsSync(localUv) ? localUv : "uv";
}

const PYTHON_PACKAGE_DIRS = [
  "repos/agent-protocol/python",
  "repos/agent-llm",
  "repos/safe-sql",
  "repos/agent-core",
  "repos/agent-runtime",
  "repos/agent-runtime/packages/agent-runtime-fastapi",
  "repos/agent-runtime/packages/agent-runtime-sqlalchemy",
  "repos/agent-plugins",
  "repos/agent-plugins/packages/agent-eval",
];

/**
 * 在临时目录中从全部 9 个 Python 子包执行 `uv build --wheel`，用作缺省回退。
 *
 * @param {string} uvBin uv 可执行路径
 * @param {string} outDir 临时 wheel 输出目录
 * @returns {string[]} 构建出的 wheel 文件路径列表
 */
function buildWheelsFromSource(uvBin, outDir) {
  console.log(`==> 未命中完整预构建 wheels，临时从源码构建 9 个 Python wheels 至 ${outDir}...`);
  for (const relDir of PYTHON_PACKAGE_DIRS) {
    const pkgDir = path.join(ROOT_DIR, relDir);
    if (!existsSync(path.join(pkgDir, "pyproject.toml"))) {
      throw new Error(`缺失子包 pyproject.toml: ${pkgDir}`);
    }
    const buildRes = spawnSync(
      uvBin,
      ["build", "--wheel", "--no-sources", "--out-dir", outDir],
      { cwd: pkgDir, stdio: "inherit" },
    );
    if (buildRes.status !== 0) {
      // 兼容不支持 --no-sources 的旧版 uv 或默认参数重试
      const retryRes = spawnSync(uvBin, ["build", "--wheel", "--out-dir", outDir], {
        cwd: pkgDir,
        stdio: "inherit",
      });
      if (retryRes.status !== 0) {
        throw new Error(`uv build --wheel 失败: ${relDir}（exit=${retryRes.status}）`);
      }
    }
  }
  const built = readdirSync(outDir)
    .filter((f) => f.endsWith(".whl"))
    .sort()
    .map((f) => path.join(outDir, f));
  if (built.length < 9) {
    throw new Error(`源码临时构建仅产出 ${built.length} 个 .whl（预期至少 9 个）`);
  }
  return built;
}

/**
 * 准备 Python 运行环境：若指定 E2E_PYTHON 则直接复用，否则在临时目录创建隔离 venv 并安装 wheels。
 * 若预构建 wheel 目录不存在或不足 9 个，自动临时调用 `uv build --wheel` 并在 finally 清理。
 *
 * @param {string} tmpRoot 临时根目录
 * @returns {string} Python 解释器绝对路径
 */
function preparePythonEnv(tmpRoot) {
  const customPython = process.env.E2E_PYTHON;
  if (customPython) {
    if (!existsSync(customPython)) {
      throw new Error(`E2E_PYTHON 不存在: ${customPython}`);
    }
    return customPython;
  }

  const uvBin = resolveUvBin();
  const forceFresh = process.env.E2E_FRESH_BUILD === "1" || process.argv.includes("--fresh");
  const wheelDir = process.env.E2E_WHEEL_DIR || DEFAULT_WHEEL_DIR;
  let wheels = [];
  if (!forceFresh && existsSync(wheelDir)) {
    wheels = readdirSync(wheelDir)
      .filter((f) => f.endsWith(".whl"))
      .sort()
      .map((f) => path.join(wheelDir, f));
    // 校验预构建 wheel 新鲜度：若旧于任意子仓 pyproject/src 则提示并自动从源码重建，防假绿
    if (wheels.length >= 9) {
      const oldestWheelMs = Math.min(...wheels.map((w) => statSync(w).mtimeMs));
      const newestSrcMs = findNewestPythonSrcMs();
      if (newestSrcMs > oldestWheelMs + 1000) {
        console.log("[test-e2e] 检测到源码较预构建 wheel 更新，改为从源码构建最新 wheels...");
        wheels = [];
      }
    }
  }
  if (wheels.length < 9) {
    const tmpWheelDir = path.join(tmpRoot, "wheels");
    wheels = buildWheelsFromSource(uvBin, tmpWheelDir);
  }

  const venvDir = path.join(tmpRoot, "venv");
  const createRes = spawnSync(uvBin, ["venv", "--quiet", venvDir, "--python", "3.12"], {
    stdio: "inherit",
  });
  if (createRes.status !== 0) {
    throw new Error(`uv venv 创建失败（exit=${createRes.status}）`);
  }
  const pyBin = path.join(venvDir, "bin", "python");
  const extraDeps = INFRA_MODE
    ? ["fastapi", "uvicorn", "pydantic", "httpx", "redis>=5", "asyncpg", "sqlalchemy>=2"]
    : ["fastapi", "uvicorn", "pydantic", "httpx"];
  const installRes = spawnSync(
    uvBin,
    ["pip", "install", "--quiet", "--python", pyBin, ...wheels, ...extraDeps],
    { stdio: "inherit" },
  );
  if (installRes.status !== 0) {
    throw new Error(`uv pip install 安装失败（exit=${installRes.status}）`);
  }
  return pyBin;
}

/**
 * 在 --infra 模式下探测目标 TCP 端口连通性（不静默跳过假绿）。
 *
 * @param {string} label 服务标签
 * @param {string} urlStr 连接串
 * @param {number} defaultPort 默认端口
 */
async function assertTcpReachable(label, urlStr, defaultPort) {
  const normalized = urlStr.replace(/^postgresql\+asyncpg:\/\//, "postgresql://");
  const parsed = new URL(normalized);
  const host = parsed.hostname || "127.0.0.1";
  const port = parsed.port ? Number(parsed.port) : defaultPort;
  await new Promise((resolve, reject) => {
    const sock = net.createConnection({ host, port });
    const timer = setTimeout(() => {
      sock.destroy();
      reject(
        new Error(
          `${label} 不可达 (${host}:${port})，请先执行：docker compose -f docker-compose.test.yml up -d --wait`,
        ),
      );
    }, 3_000);
    sock.once("connect", () => {
      clearTimeout(timer);
      sock.end();
      resolve();
    });
    sock.once("error", (err) => {
      clearTimeout(timer);
      reject(
        new Error(
          `${label} 连接失败 (${host}:${port}): ${err.message}。请先执行：docker compose -f docker-compose.test.yml up -d --wait`,
        ),
      );
    });
  });
}

/**
 * 启动真实 FastAPI 子进程并等待 stdout 刷写 `READY <port>`。
 *
 * @param {string} pyBin Python 解释器路径
 * @param {string} artifactDir 临时产物落盘目录
 * @returns {Promise<{ proc: import("node:child_process").ChildProcess, baseUrl: string, stderrBuf: string[] }>}
 */
async function startServer(pyBin, artifactDir) {
  const proc = spawn(pyBin, [SERVER_SCRIPT], {
    env: {
      ...process.env,
      E2E_ARTIFACT_DIR: artifactDir,
      E2E_BACKEND_MODE: INFRA_MODE ? "infra" : "memory",
      E2E_REDIS_URL,
      E2E_DATABASE_URL,
      PYTHONUNBUFFERED: "1",
    },
    stdio: ["ignore", "pipe", "pipe"],
  });

  const stderrBuf = [];
  proc.stderr.on("data", (chunk) => {
    stderrBuf.push(chunk.toString("utf8"));
  });

  const port = await new Promise((resolve, reject) => {
    let stdoutBuf = "";
    const timer = setTimeout(() => {
      reject(new Error(`等待 E2E 服务端 READY 超时（15s）。stderr:\n${stderrBuf.join("")}`));
    }, 15_000);

    proc.stdout.on("data", (chunk) => {
      stdoutBuf += chunk.toString("utf8");
      const m = /READY\s+(\d+)/.exec(stdoutBuf);
      if (m) {
        clearTimeout(timer);
        resolve(Number(m[1]));
      }
    });

    proc.once("error", (err) => {
      clearTimeout(timer);
      reject(err);
    });

    proc.once("exit", (code, signal) => {
      clearTimeout(timer);
      reject(new Error(`E2E 服务端提前退出（code=${code}, signal=${signal}）。stderr:\n${stderrBuf.join("")}`));
    });
  });

  return { proc, baseUrl: `http://127.0.0.1:${port}`, stderrBuf };
}

/**
 * 优雅停止子进程并确保零孤儿残留。
 *
 * @param {import("node:child_process").ChildProcess | null} proc 子进程句柄
 */
async function stopServer(proc) {
  if (!proc || proc.exitCode !== null || proc.killed) {
    return;
  }
  await new Promise((resolve) => {
    const forceTimer = setTimeout(() => {
      if (proc.exitCode === null) {
        proc.kill("SIGKILL");
      }
    }, 5_000);
    proc.once("exit", () => {
      clearTimeout(forceTimer);
      resolve();
    });
    proc.kill("SIGTERM");
  });
}

/**
 * 记录并执行单项 E2E 断言用例。
 *
 * @param {Array<{ suite: string, name: string, status: string, ms: string }>} results 汇总数组
 * @param {string} suite 套件名
 * @param {string} name 用例名
 * @param {() => Promise<void>} fn 异步断言函数
 */
async function runCase(results, suite, name, fn) {
  const t0 = performance.now();
  await fn();
  const elapsed = (performance.now() - t0).toFixed(1);
  results.push({ suite, name, status: "PASS", ms: `${elapsed}ms` });
  console.log(`  [PASS] ${suite} :: ${name} (${elapsed}ms)`);
}

async function runSuite1(client, baseUrl, results) {
  await runCase(results, "Suite 1", "1. 普通对话流式 + reasoningTokens=42", async () => {
    const controller = new TurnController();
    const seenEvents = [];
    const started = await client.startTurn({
      message: "你好，请做一次普通端到端校验。",
      mode: "default",
    });
    assert.ok(started.conversationUid, "应返回 conversationUid");
    assert.ok(started.runId, "应返回 runId");

    await client.streamRun(started.runId, {
      onFrame(frame) {
        seenEvents.push(frame.event);
        controller.applyFrame(frame);
      },
    });

    assert.ok(seenEvents.includes("run_started"), `缺少 run_started，实际帧: ${seenEvents.join(",")}`);
    assert.ok(seenEvents.includes("phase_changed"), `缺少 phase_changed，实际帧: ${seenEvents.join(",")}`);
    assert.ok(seenEvents.includes("content_delta"), `缺少 content_delta，实际帧: ${seenEvents.join(",")}`);
    assert.ok(seenEvents.includes("done"), `缺少 done，实际帧: ${seenEvents.join(",")}`);

    const state = controller.getState();
    assert.equal(state.status, "completed", `预期 status=completed，实际=${state.status}`);
    assert.equal(state.usage.reasoningTokens, 42, `预期 reasoningTokens=42，实际=${state.usage.reasoningTokens}`);
    assert.equal(state.cleanContent, "你好，这是来自真实 FastAPI 后端的确定性回复。");
  });

  await runCase(results, "Suite 1", "2. P0-A 拒绝保留系统元数据键 (HTTP 422)", async () => {
    const resp = await fetch(`${baseUrl}/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: "尝试注入保留系统键",
        mode: "default",
        metadata: {
          system_prefix_override: "EVIL",
          GUARD_SYSTEM_PREFIX_APPEND: "EVIL2",
        },
      }),
    });
    assert.equal(resp.status, 422, `预期 HTTP 422，实际=${resp.status} body=${await resp.text()}`);
  });

  await runCase(results, "Suite 1", "3. P0-E 真实熔断终态三端一致 (SSE/审计/前端)", async () => {
    const controller = new TurnController();
    let doneFrame = null;
    const started = await client.startTurn({
      message: "trigger-circuit-breaker",
      mode: "default",
    });

    await client.streamRun(started.runId, {
      onFrame(frame) {
        if (frame.event === "done") {
          doneFrame = frame;
        }
        controller.applyFrame(frame);
      },
    });

    assert.ok(doneFrame, "熔断运行应产出 done 终态帧");
    assert.equal(doneFrame.payload.finishReason, "circuit_breaker", `预期 finishReason=circuit_breaker，实际=${doneFrame.payload.finishReason}`);

    const state = controller.getState();
    assert.equal(state.phase, "failed", `预期前端 phase=failed，实际=${state.phase}`);
    assert.equal(state.status, "error", `预期前端 status=error，实际=${state.status}`);

    const audits = await client.listTurnAudits({ conversationUid: started.conversationUid, limit: 10 });
    const match = audits.find((a) => a.runId === started.runId);
    assert.ok(match, `未在 /audits/turns 中找到 runId=${started.runId}`);
    assert.equal(match.status, "failed", `预期审计 status=failed，实际=${match.status}`);
    assert.equal(match.finishReason, "circuit_breaker", `预期审计 finishReason=circuit_breaker，实际=${match.finishReason}`);
  });

  await runCase(results, "Suite 1", "4. P0-G 长会话 130 条游标分页", async () => {
    const seedResp = await fetch(`${baseUrl}/__e2e__/seed-long-conversation`, { method: "POST" });
    assert.equal(seedResp.status, 200, `seed 接口返回异常 HTTP ${seedResp.status}`);
    const seeded = await seedResp.json();

    const latestDetail = await client.getConversationDetail(seeded.conversationUid);
    assert.equal(latestDetail.messages.length, 100, `无参拉取预期返回最新 100 条，实际=${latestDetail.messages.length}`);
    assert.equal(latestDetail.messages[0].metadata.seq, 31, `最新页首条预期 seq=31，实际=${latestDetail.messages[0].metadata.seq}`);
    assert.equal(latestDetail.messages[99].metadata.seq, 130, `最新页末条预期 seq=130，实际=${latestDetail.messages[99].metadata.seq}`);
    assert.equal(latestDetail.messages[99].blocks[0].text, "历史消息 #130");

    const prevPage = await client.getConversationDetail(seeded.conversationUid, {
      beforeSeq: 31,
      limit: 30,
    });
    assert.equal(prevPage.messages.length, 30, `beforeSeq=31&limit=30 预期返回 30 条，实际=${prevPage.messages.length}`);
    assert.equal(prevPage.messages[0].metadata.seq, 1, `前页首条预期 seq=1，实际=${prevPage.messages[0].metadata.seq}`);
    assert.equal(prevPage.messages[29].metadata.seq, 30, `前页末条预期 seq=30，实际=${prevPage.messages[29].metadata.seq}`);
  });
}

async function runSuite2(client, baseUrl, results) {
  await runCase(results, "Suite 2", "1. P0-B/P0-C 多轮 HITL revise 脱敏不丢草案 + confirm 闭环", async () => {
    const ctrl1 = new TurnController();
    const start1 = await client.startTurn({
      message: "trigger-hitl-draft",
      mode: "default",
    });
    await ctrl1.runStream(client, start1.runId);

    const state1 = ctrl1.getState();
    assert.equal(state1.status, "awaiting_hitl", `第 1 轮预期 awaiting_hitl，实际=${state1.status}`);
    assert.ok(state1.pendingHitl, "第 1 轮应下发 pendingHitl 草案卡片");
    assert.equal(state1.pendingHitl.kind, "form", `预期 kind=form，实际=${state1.pendingHitl.kind}`);
    assert.equal(state1.pendingHitl.metadata.roundNum, 1, "第 1 轮 roundNum 应为 1");

    const reviseResolution = buildSafeHitlResolution(state1.pendingHitl, {
      action: "revise",
      values: {
        sql: "DROP TABLE users",
        argumentsHash: "evil-hash",
        note: "改为按周",
      },
    });
    assert.equal(reviseResolution.approved, false, "action=revise 时 approved 必须为 false");
    assert.equal(reviseResolution.action, "revise");
    assert.equal("sql" in reviseResolution.payload, false, "顶层 payload 不得含脏键 sql");
    assert.equal("argumentsHash" in reviseResolution.payload, false, "顶层 payload 不得含脏键 argumentsHash");
    assert.equal(reviseResolution.payload.values?.sql, undefined, "values 不得含脏键 sql");
    assert.equal(reviseResolution.payload.values?.argumentsHash, undefined, "values 不得含脏键 argumentsHash");
    assert.equal(reviseResolution.payload.values?.note, "改为按周", "普通表单值应保留");

    // 显式走真实 HTTP POST /runs 断言 HTTP 200（绝非 422）
    const reviseResp = await fetch(`${baseUrl}/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conversationUid: start1.conversationUid,
        message: "修订草案",
        mode: "default",
        hitlResolution: reviseResolution,
      }),
    });
    const reviseText = await reviseResp.text();
    assert.equal(reviseResp.status, 200, `revise 提交预期 HTTP 200，实际=${reviseResp.status} body=${reviseText}`);
    const start2 = JSON.parse(reviseText);

    const ctrl2 = new TurnController();
    await ctrl2.runStream(client, start2.runId);
    const state2 = ctrl2.getState();
    assert.equal(state2.status, "awaiting_hitl", `第 2 轮预期继续 awaiting_hitl，实际=${state2.status}`);
    assert.ok(state2.pendingHitl, "第 2 轮应保留草案并返回新版卡片");
    assert.ok(
      Number(state2.pendingHitl.metadata.roundNum) >= 2,
      `第 2 轮 roundNum 应 >= 2，实际=${state2.pendingHitl.metadata.roundNum}`,
    );

    const confirmResolution = buildSafeHitlResolution(state2.pendingHitl, {
      action: "confirm",
      values: { note: "改为按周" },
    });
    assert.equal(confirmResolution.approved, true);
    const start3 = await client.submitHitl(start1.conversationUid, confirmResolution, {
      message: "确认执行",
      mode: "default",
    });
    const ctrl3 = new TurnController();
    await ctrl3.runStream(client, start3.runId);
    const state3 = ctrl3.getState();
    assert.equal(state3.status, "completed", `确认闭环预期 completed，实际=${state3.status}`);
    assert.ok(
      state3.cleanContent.includes("HITL_DRAFT_CONFIRMED:round=2:note=改为按周:sql_intact=true"),
      `确认闭环正文异常: ${state3.cleanContent}`,
    );
  });

  await runCase(results, "Suite 2", "2. 高风险工具 approval 审批放行闭环", async () => {
    const ctrl1 = new TurnController();
    const start1 = await client.startTurn({
      message: "trigger-risk-approval",
      mode: "default",
    });
    await ctrl1.runStream(client, start1.runId);

    const state1 = ctrl1.getState();
    assert.equal(state1.status, "awaiting_hitl", `审批首轮预期 awaiting_hitl，实际=${state1.status}`);
    assert.ok(state1.pendingHitl, "审批首轮应下发 pendingHitl");
    assert.equal(state1.pendingHitl.kind, "approval", `预期 kind=approval，实际=${state1.pendingHitl.kind}`);
    assert.equal(state1.pendingHitl.metadata.toolName, "dangerous_write_op");
    assert.ok(state1.pendingHitl.metadata.argumentsHash, "审批卡应携带 argumentsHash");

    const resolution = ctrl1.buildHitlResolution("approve", true, undefined, { action: "confirm" });
    assert.ok(resolution, "buildHitlResolution 应返回有效回执");
    assert.equal(resolution.payload.toolName, "dangerous_write_op");
    assert.equal(resolution.payload.argumentsHash, state1.pendingHitl.metadata.argumentsHash);

    const start2 = await client.submitHitl(start1.conversationUid, resolution, {
      message: "trigger-risk-approval",
      mode: "default",
    });
    const ctrl2 = new TurnController();
    await ctrl2.runStream(client, start2.runId);
    const state2 = ctrl2.getState();
    assert.equal(state2.status, "completed", `审批放行后预期 completed（未死循环），实际=${state2.status}`);
    assert.equal(state2.pendingHitl, null, "审批放行执行后不应再次挂起审批卡");
    assert.ok(
      state2.cleanContent.includes("DANGEROUS_OP_EXECUTED:prod_cache"),
      `预期正文含高风险工具执行标记，实际=${state2.cleanContent}`,
    );
  });

  await runCase(results, "Suite 2", "3. P0-F Artifacts 双路由下载一致性与 nosniff", async () => {
    const seedResp = await fetch(`${baseUrl}/__e2e__/seed-long-conversation`, { method: "POST" });
    assert.equal(seedResp.status, 200);
    const seeded = await seedResp.json();

    const artResp = await client.downloadArtifact(seeded.artifactUid);
    assert.equal(artResp.status, 200, `/artifacts/${seeded.artifactUid} 预期 HTTP 200，实际=${artResp.status}`);
    assert.equal(
      artResp.headers.get("x-content-type-options")?.toLowerCase(),
      "nosniff",
      "产物下载响应缺少 X-Content-Type-Options: nosniff",
    );
    const artBuf = Buffer.from(await artResp.arrayBuffer());

    const taskArtResp = await fetch(`${baseUrl}/tasks/${seeded.taskUid}/artifact/download`);
    assert.equal(
      taskArtResp.status,
      200,
      `/tasks/${seeded.taskUid}/artifact/download 预期 HTTP 200，实际=${taskArtResp.status}`,
    );
    assert.equal(
      taskArtResp.headers.get("x-content-type-options")?.toLowerCase(),
      "nosniff",
      "任务产物下载响应缺少 X-Content-Type-Options: nosniff",
    );
    const taskArtBuf = Buffer.from(await taskArtResp.arrayBuffer());

    assert.equal(artBuf.length, seeded.expectedBytesLen, "产物字节长度与种子不一致");
    assert.deepEqual(artBuf, taskArtBuf, "双路由下载字节流不完全一致");
    const actualSha = createHash("sha256").update(artBuf).digest("hex");
    assert.equal(actualSha, seeded.expectedSha256, "下载产物 SHA256 与种子不一致");
  });

  await runCase(results, "Suite 2", "4. 不存在的 SSE 流返回 HTTP 404", async () => {
    const resp = await fetch(`${baseUrl}/runs/nonexistent/stream`);
    assert.equal(resp.status, 404, `不存在的运行流预期 HTTP 404，实际=${resp.status}`);
  });

  await runCase(results, "Suite 2", "5. P0-C 高风险工具 approval 取消返回 HITL_REJECTED", async () => {
    const ctrl1 = new TurnController();
    const start1 = await client.startTurn({
      message: "trigger-risk-approval-cancel",
      mode: "default",
    });
    await ctrl1.runStream(client, start1.runId);

    const state1 = ctrl1.getState();
    assert.equal(state1.status, "awaiting_hitl", `取消首轮预期 awaiting_hitl，实际=${state1.status}`);
    assert.equal(state1.pendingHitl?.kind, "approval", "取消首轮应下发 approval 卡片");

    const cancelResolution = ctrl1.buildHitlResolution("reject", false, undefined, { action: "cancel" });
    assert.ok(cancelResolution, "buildHitlResolution(cancel) 应返回有效回执");
    assert.equal(cancelResolution.action, "cancel");
    assert.equal(cancelResolution.approved, false);
    assert.equal(cancelResolution.payload?.toolName, "dangerous_write_op", "cancel 回执必须携带受信 toolName");
    assert.equal("argumentsHash" in (cancelResolution.payload || {}), false, "cancel 回执不应携带 argumentsHash");

    const start2 = await client.submitHitl(start1.conversationUid, cancelResolution, {
      message: "trigger-risk-approval-cancel",
      mode: "default",
    });
    const ctrl2 = new TurnController();
    await ctrl2.runStream(client, start2.runId);
    const state2 = ctrl2.getState();
    assert.equal(state2.status, "completed", `取消审批后预期 completed（绝不重弹审批卡），实际=${state2.status}`);
    assert.equal(state2.pendingHitl, null, "取消审批后不应再次挂起审批卡");
    const blockedStep = state2.steps.find((s) => s.toolName === "dangerous_write_op");
    assert.ok(blockedStep, "应记录被拦截的 dangerous_write_op 工具步骤");
    assert.equal(blockedStep.errorCode, "HITL_REJECTED", `预期 errorCode=HITL_REJECTED，实际=${blockedStep.errorCode}`);
    assert.ok(!state2.cleanContent.includes("DANGEROUS_OP_EXECUTED:"), "被取消的高风险操作绝不应被执行");
  });

  await runCase(results, "Suite 2", "6. P0-G 无表模式 capabilities=false + 会话发送零 404", async () => {
    const observedRequests = [];
    const observedFetch = async (input, init) => {
      const resp = await globalThis.fetch(input, init);
      observedRequests.push({ url: String(input), status: resp.status });
      return resp;
    };
    const tablelessClient = new AgentClient({
      baseUrl: `${baseUrl}/tableless`,
      fetchImpl: observedFetch,
    });
    const caps = await tablelessClient.getCapabilities();
    assert.equal(
      caps.features.conversations,
      false,
      `无表模式预期 features.conversations=false，实际=${caps.features.conversations}`,
    );

    const session = new ConversationSessionController({
      client: tablelessClient,
      defaultMode: "default",
      conversationsEnabled: caps.features.conversations,
    });
    try {
      await session.sendMessage("你好，无表模式端到端校验。");
      const sState = session.getState();
      assert.equal(sState.error, null, `无表模式 sendMessage 不应报错，实际=${sState.error}`);
      assert.equal(sState.activeTurn.status, "completed", `无表模式预期 completed，实际=${sState.activeTurn.status}`);
      assert.equal(sState.activeTurn.cleanContent, "你好，这是来自真实 FastAPI 后端的确定性回复。");
      const notFoundHits = observedRequests.filter((r) => r.status === 404);
      assert.equal(notFoundHits.length, 0, `无表模式不应产生任何 404，实际=${JSON.stringify(notFoundHits)}`);
    } finally {
      session.dispose();
    }
  });

  await runCase(results, "Suite 2", "7. 嵌套与大小写变体脏键深度脱敏", async () => {
    const ctrl1 = new TurnController();
    const start1 = await client.startTurn({
      message: "trigger-hitl-draft",
      mode: "default",
    });
    await ctrl1.runStream(client, start1.runId);
    const state1 = ctrl1.getState();
    assert.ok(state1.pendingHitl, "应先获得 HITL 草案卡片");

    const dirtyResolution = buildSafeHitlResolution(state1.pendingHitl, {
      action: "revise",
      values: {
        filter: { SQL: "DROP TABLE prod", ticket_id: "t1", nestedOk: true },
        ok: "yes",
      },
    });
    assert.equal(dirtyResolution.approved, false);
    assert.equal(dirtyResolution.payload.values?.ok, "yes", "合法顶层字段 ok 应保留");
    assert.equal(dirtyResolution.payload.values?.filter?.nestedOk, true, "合法嵌套字段 nestedOk 应保留");
    assert.equal("SQL" in (dirtyResolution.payload.values?.filter || {}), false, "嵌套大写脏键 SQL 应剥离");
    assert.equal("ticket_id" in (dirtyResolution.payload.values?.filter || {}), false, "嵌套脏键 ticket_id 应剥离");

    // 经真实后端双重校验深度脱敏无残留并返回 roundNum >= 2
    const reviseResp = await fetch(`${baseUrl}/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conversationUid: start1.conversationUid,
        message: "嵌套脏键脱敏测试",
        mode: "default",
        hitlResolution: dirtyResolution,
      }),
    });
    const reviseText = await reviseResp.text();
    assert.equal(reviseResp.status, 200, `嵌套脏键脱敏 revise 预期 HTTP 200，实际=${reviseResp.status} body=${reviseText}`);
    const start2 = JSON.parse(reviseText);
    const ctrl2 = new TurnController();
    await ctrl2.runStream(client, start2.runId);
    const state2 = ctrl2.getState();
    assert.equal(state2.status, "awaiting_hitl");
    assert.ok(Number(state2.pendingHitl?.metadata?.roundNum) >= 2, "嵌套脏键修订后应进入第 2 轮");
  });

  await runCase(results, "Suite 2", "8. MK-1/MK-3 to_protocol_chart Mermaid 字段透传", async () => {
    const ctrl = new TurnController();
    const started = await client.startTurn({
      message: "trigger-mermaid-chart",
      mode: "default",
    });
    await ctrl.runStream(client, started.runId);

    const state = ctrl.getState();
    assert.equal(state.status, "completed", `预期 completed，实际=${state.status}`);
    const chart = state.chartsById.ch_mermaid_e2e;
    assert.ok(chart, `chartsById 缺少 ch_mermaid_e2e，实际键=${Object.keys(state.chartsById).join(",")}`);
    assert.equal(chart.diagramCode, "graph TD;A-->B", `diagramCode 透传不一致: ${chart.diagramCode}`);
    assert.equal(chart.echartsTheme, "tidalto-dark", `echartsTheme 透传不一致: ${chart.echartsTheme}`);
    assert.equal(chart.height, "360px", `height 透传不一致: ${chart.height}`);
    assert.equal(chart.aspectRatio, 1.6, `aspectRatio 透传不一致: ${chart.aspectRatio}`);
  });
}

/**
 * 解析一段 SSE 文本中的完整事件块（返回 id/event/data 三元组列表）。
 *
 * @param {string} chunk SSE 原始文本
 * @returns {Array<{ id: number, event: string, data: any }>}
 */
function parseSseBlocks(rawText) {
  const blocks = [];
  for (const part of rawText.split("\n\n")) {
    const trimmed = part.trim();
    if (!trimmed || trimmed.startsWith(":")) continue;
    let id = 0;
    let event = "";
    let dataLine = "";
    for (const line of trimmed.split("\n")) {
      if (line.startsWith("id:")) id = Number(line.slice(3).trim());
      else if (line.startsWith("event:")) event = line.slice(6).trim();
      else if (line.startsWith("data:")) dataLine += line.slice(5).trim();
    }
    if (event && dataLine) {
      blocks.push({ id, event, data: JSON.parse(dataLine) });
    }
  }
  return blocks;
}

async function runInfraSuite(client, baseUrl, results) {
  await runCase(results, "Infra", "1. 真 Redis Stream Last-Event-ID 断线续流回放", async () => {
    const started = await client.startTurn({
      message: "trigger-slow-stream",
      mode: "default",
    });

    // 首次订阅收到至少 2 帧（含至少 1 个 content_delta 或 phase_changed）后主动断连
    const ac = new AbortController();
    const firstResp = await fetch(`${baseUrl}/runs/${encodeURIComponent(started.runId)}/stream`, {
      signal: ac.signal,
    });
    assert.equal(firstResp.status, 200, `首次 SSE 预期 HTTP 200，实际=${firstResp.status}`);
    const reader = firstResp.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    const firstFrames = [];
    let resumeSeq = 0;

    try {
      while (firstFrames.length < 3 && !firstFrames.some((f) => f.event === "content_delta")) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lastSep = buf.lastIndexOf("\n\n");
        if (lastSep >= 0) {
          const parsed = parseSseBlocks(buf.slice(0, lastSep + 2));
          buf = buf.slice(lastSep + 2);
          for (const f of parsed) {
            firstFrames.push(f);
            if (f.id > resumeSeq) resumeSeq = f.id;
          }
        }
      }
    } finally {
      ac.abort();
      await reader.cancel().catch(() => {});
    }

    assert.ok(resumeSeq > 0, `首次读取未获取有效 SSE id，实际帧: ${firstFrames.map((f) => f.event).join(",")}`);
    assert.ok(
      !firstFrames.some((f) => f.event === "done"),
      "首次读取在断连前已收到 done，未能真正测试续流（请核对慢速分片流延迟）",
    );

    // 携带 Last-Event-ID 从真 Redis Streams 续接余下全部事件直至 done（附加超时保护防挂死）
    const resumeResp = await fetch(`${baseUrl}/runs/${encodeURIComponent(started.runId)}/stream`, {
      headers: { "Last-Event-ID": String(resumeSeq) },
      signal: AbortSignal.timeout(10_000),
    });
    assert.equal(resumeResp.status, 200, `续流 SSE 预期 HTTP 200，实际=${resumeResp.status}`);
    const tailText = await resumeResp.text();
    const tailFrames = parseSseBlocks(tailText);

    assert.ok(tailFrames.length > 0, "续流未返回任何帧");
    assert.ok(
      tailFrames.every((f) => f.id > resumeSeq),
      `续流帧序号未严格大于 Last-Event-ID=${resumeSeq}: ${tailFrames.map((f) => f.id).join(",")}`,
    );
    for (let i = 1; i < tailFrames.length; i += 1) {
      assert.ok(tailFrames[i].id > tailFrames[i - 1].id, "续流帧序号未严格单调递增");
    }
    assert.ok(tailFrames.some((f) => f.event === "done"), `续流缺少 done 终态，实际=${tailFrames.map((f) => f.event).join(",")}`);

    // 合并前后两段 content_delta，严格按契约字段 delta 断言正文零丢失且顺序完整
    const combinedText = [...firstFrames, ...tailFrames]
      .filter((f) => f.event === "content_delta")
      .map((f) => String(f.data?.delta ?? ""))
      .join("");
    assert.equal(combinedText, "分片1|分片2|分片3|分片4", `断点续流拼接正文不一致: ${combinedText}`);
  });

  await runCase(results, "Infra", "2. 真 Postgres 对话/消息/审计持久化回读", async () => {
    const started = await client.startTurn({
      message: "请验证 PostgreSQL 真实持久化落库。",
      mode: "default",
    });
    await client.streamRun(started.runId, { onFrame() {} });

    // 通过独立 HTTP 请求从真实 PostgreSQL 读取会话元信息、消息历史与审计记录
    const detail = await client.getConversationDetail(started.conversationUid);
    assert.equal(detail.conversation.conversationUid, started.conversationUid);
    assert.ok(detail.messages.length >= 2, `预期至少持久化 2 条消息（user+assistant），实际=${detail.messages.length}`);
    const userMsg = detail.messages.find((m) => m.role === "user");
    const assistantMsg = detail.messages.find((m) => m.role === "assistant");
    assert.ok(userMsg?.blocks?.[0]?.text?.includes("PostgreSQL"), "user 消息内容未正确落库");
    assert.equal(
      assistantMsg?.blocks?.[0]?.text,
      "你好，这是来自真实 FastAPI 后端的确定性回复。",
      "assistant 消息内容未正确落库",
    );

    const audits = await client.listTurnAudits({ conversationUid: started.conversationUid, limit: 10 });
    const match = audits.find((a) => a.runId === started.runId);
    assert.ok(match, `PostgreSQL 审计表中未找到 runId=${started.runId}`);
    assert.equal(match.status, "succeeded");
    assert.equal(match.reasoningTokens, 42, `预期落库审计 reasoningTokens=42，实际=${match.reasoningTokens}`);
  });
}

async function main() {
  const totalStart = performance.now();
  const tmpRoot = mkdtempSync(path.join(os.tmpdir(), "agent-kit-e2e-"));
  const artifactDir = path.join(tmpRoot, "artifacts");
  let serverProc = null;
  let serverStderr = [];
  const results = [];

  try {
    if (INFRA_MODE) {
      console.log(`==> [--infra] 校验真实基础设施连通性（Redis=${E2E_REDIS_URL}, PG=${E2E_DATABASE_URL}）...`);
      await assertTcpReachable("Redis", E2E_REDIS_URL, 6379);
      await assertTcpReachable("PostgreSQL", E2E_DATABASE_URL, 5432);
    }

    console.log("==> 准备隔离 Python 运行环境与临时目录...");
    const pyBin = preparePythonEnv(tmpRoot);

    console.log(`==> 启动真实 FastAPI E2E 服务端（mode=${INFRA_MODE ? "infra" : "memory"}）...`);
    const started = await startServer(pyBin, artifactDir);
    serverProc = started.proc;
    serverStderr = started.stderrBuf;
    const baseUrl = started.baseUrl;
    console.log(`==> 服务端已就绪: ${baseUrl}`);

    // 核验服务端实际运行模式，杜绝静默降级假绿
    const infoResp = await fetch(`${baseUrl}/__e2e__/info`);
    assert.equal(infoResp.status, 200);
    const info = await infoResp.json();
    assert.equal(info.backendMode, INFRA_MODE ? "infra" : "memory", `服务端模式不匹配: ${JSON.stringify(info)}`);

    const client = new AgentClient({ baseUrl });
    await runSuite1(client, baseUrl, results);
    await runSuite2(client, baseUrl, results);
    if (INFRA_MODE) {
      await runInfraSuite(client, baseUrl, results);
    }

    const totalMs = (performance.now() - totalStart).toFixed(1);
    console.log(`\n==> 真跨仓 E2E 验证汇总（mode=${INFRA_MODE ? "infra" : "memory"}）：`);
    printTable(
      ["套件", "断言项", "状态", "耗时"],
      results.map((r) => [r.suite, r.name, r.status, r.ms]),
    );
    console.log(`\n全部 ${results.length} 项真跨仓 E2E 断言通过，总耗时 ${totalMs}ms。`);
  } catch (err) {
    if (serverStderr.length > 0) {
      console.error("\n--- 服务端 stderr ---\n" + serverStderr.join(""));
    }
    throw err;
  } finally {
    await stopServer(serverProc);
    rmSync(tmpRoot, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error("\n[FAIL] 真跨仓 E2E 失败:", err);
  process.exit(1);
});
