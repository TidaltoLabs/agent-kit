import { existsSync, readFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { printTable, ROOT_DIR } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/contract-check.mjs [选项]

校验 protocol-v1 跨语言黄金契约夹具完整性；当 repos/agent-protocol 已初始化时，
同步对 Python (tidaltolabs-agent-protocol) 与 TypeScript (@tidaltolabs/agent-protocol) 执行双端解析一致性校验。

选项:
  --build       若 TS 子仓缺少 node_modules 或 dist/，自动执行 pnpm install --frozen-lockfile 与 pnpm run build
  --cases PATH  指定自定义契约用例 JSON 文件（默认 fixtures/protocol-v1/sse-events.json）
  -h, --help    显示帮助信息`);
  process.exit(0);
}

const autoBuild = args.includes("--build");
let casesPath = path.join(ROOT_DIR, "fixtures/protocol-v1/sse-events.json");
for (let i = 0; i < args.length; i += 1) {
  if (args[i] === "--cases" && args[i + 1]) {
    casesPath = path.resolve(ROOT_DIR, args[i + 1]);
    i += 1;
  } else if (args[i].startsWith("--cases=")) {
    casesPath = path.resolve(ROOT_DIR, args[i].slice("--cases=".length));
  }
}

const ALLOWED_EVENTS = new Set([
  "run_started",
  "thinking_delta",
  "content_delta",
  "content_reset",
  "context_compacted",
  "step_start",
  "step_retry",
  "step_end",
  "subagent_step",
  "chart",
  "evidence_table",
  "evidence_meta",
  "hitl_request",
  "custom_artifact",
  "async_task_created",
  "async_task_updated",
  "phase_changed",
  "done",
  "error"
]);

const TURN_PHASES = new Set([
  "ingress",
  "route",
  "reconcile",
  "call_llm",
  "act_tools",
  "exit_gate",
  "synthesis",
  "parked_hitl",
  "finalize",
  "done",
  "failed",
  "cancelled"
]);

/**
 * 解析标准 SSE 帧并做基线结构校验。
 *
 * @param {string} raw - 原始 SSE 文本块
 * @returns {{ ok: boolean, event: string | null, seq: number | null, error: string | null }} 校验结果
 */
function validateFixtureFrame(raw) {
  let eventName = "";
  const dataLines = [];
  for (const line of String(raw).replace(/\r\n/g, "\n").split("\n")) {
    if (line.startsWith("event:")) {
      eventName = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trimStart());
    }
  }
  if (!ALLOWED_EVENTS.has(eventName)) {
    return { ok: false, event: eventName || null, seq: null, error: "UNKNOWN_EVENT_TYPE" };
  }
  if (dataLines.length === 0) {
    return { ok: false, event: eventName, seq: null, error: "INVALID_JSON_PAYLOAD" };
  }
  let payload;
  try {
    payload = JSON.parse(dataLines.join("\n"));
  } catch {
    return { ok: false, event: eventName, seq: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return { ok: false, event: eventName, seq: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (typeof payload.seq !== "number" || !Number.isInteger(payload.seq) || payload.seq < 1) {
    return { ok: false, event: eventName, seq: null, error: "MISSING_SEQ" };
  }
  if (eventName === "phase_changed") {
    if (!TURN_PHASES.has(payload.fromPhase) || !TURN_PHASES.has(payload.toPhase)) {
      return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
    }
    if (
      payload.step !== undefined &&
      (typeof payload.step !== "number" || !Number.isInteger(payload.step) || payload.step < 0)
    ) {
      return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
    }
    if (payload.isSubagent !== undefined && typeof payload.isSubagent !== "boolean") {
      return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
    }
  }
  if (eventName === "step_start") {
    for (const flagKey of ["hidden", "isMeta"]) {
      if (payload[flagKey] !== undefined && typeof payload[flagKey] !== "boolean") {
        return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
      }
    }
  }
  if (eventName === "error" && payload.retryable !== undefined && typeof payload.retryable !== "boolean") {
    return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
  }
  if (eventName === "hitl_request") {
    if (typeof payload.requestId !== "string" || payload.requestId.trim() === "") {
      return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
    }
    if (payload.options !== undefined && !Array.isArray(payload.options)) {
      return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
    }
    for (const flagKey of ["allowCustomInput", "multiSelect"]) {
      if (payload[flagKey] !== undefined && typeof payload[flagKey] !== "boolean") {
        return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
      }
    }
  }
  return { ok: true, event: eventName, seq: payload.seq, error: null };
}

/**
 * 解析本机可用的 uv 命令路径。
 *
 * @returns {string} uv 可执行命令名或绝对路径
 */
function resolveUvBin() {
  const probe = spawnSync("uv", ["--version"], { stdio: "ignore" });
  if (probe.status === 0) return "uv";
  const localUv = path.join(os.homedir(), ".local", "bin", "uv");
  return existsSync(localUv) ? localUv : "uv";
}

const fixture = JSON.parse(readFileSync(casesPath, "utf8"));
const cases = fixture.cases ?? [];

// 第一阶段：夹具基线自检（在 Phase 0 未建子仓时也确保黄金用例自身无语法/契约瑕疵）
const fixtureRows = [];
let hasMismatch = false;

for (const c of cases) {
  const res = validateFixtureFrame(c.frame);
  let matched = res.ok === Boolean(c.expectValid);
  if (matched && c.expectValid) {
    matched = res.event === c.expectedEvent && res.seq === c.expectedSeq;
  } else if (matched && !c.expectValid && c.expectedError) {
    matched = res.error === c.expectedError;
  }
  if (!matched) hasMismatch = true;
  fixtureRows.push([
    c.id,
    c.expectValid ? "合法" : "拦截",
    res.ok ? `${res.event}#${res.seq}` : `拒绝(${res.error})`,
    matched ? "一致" : "漂移"
  ]);
}

console.log(`protocol-v1 黄金夹具校验（共 ${cases.length} 条用例）：\n`);
printTable(["用例 ID", "预期", "基线解析结果", "状态"], fixtureRows);

if (hasMismatch) {
  console.error("\n契约夹具自检发现不一致！");
  process.exit(1);
}

// 第二阶段：当 repos/agent-protocol 就绪时，驱动 Python + TS 双端实测比对
const protoDir = path.join(ROOT_DIR, "repos/agent-protocol");
const tsDir = existsSync(path.join(protoDir, "ts/package.json")) ? path.join(protoDir, "ts") : protoDir;
const pyDir = existsSync(path.join(protoDir, "python/pyproject.toml")) ? path.join(protoDir, "python") : protoDir;
const tsEntry = path.join(tsDir, "dist/index.js");

if (!existsSync(path.join(protoDir, ".git"))) {
  console.log("\n提示: repos/agent-protocol 尚未挂载，已完成黄金夹具基线校验（Phase 1 挂载后将自动启用双端解析比对）。");
  process.exit(0);
}

if (!existsSync(tsEntry)) {
  if (!autoBuild) {
    console.error("缺少 agent-protocol TS 产物 dist/index.js，请附加 --build 参数或在子仓先构建。");
    process.exit(1);
  }
  if (!existsSync(path.join(tsDir, "node_modules"))) {
    const inst = spawnSync("pnpm", ["install", "--frozen-lockfile"], { cwd: tsDir, stdio: "inherit" });
    if (inst.status !== 0) process.exit(inst.status ?? 1);
  }
  const bld = spawnSync("pnpm", ["run", "build"], { cwd: tsDir, stdio: "inherit" });
  if (bld.status !== 0) process.exit(bld.status ?? 1);
}

const tsMod = await import(pathToFileURL(tsEntry).href);
const parseSseFrameTs = tsMod.parseSseFrame;
const uvBin = resolveUvBin();
const pyScript = `
import json, sys
from tidaltolabs.agent_protocol import ProtocolValidationError, parse_sse_frame

fixture = json.loads(sys.stdin.read())
out = {}
for c in fixture["cases"]:
    try:
        ev = parse_sse_frame(c["frame"])
        out[c["id"]] = {
            "ok": True,
            "event": ev.event,
            "seq": ev.seq,
            "payload": ev.payload.model_dump(by_alias=True, exclude_none=True),
            "error": None,
        }
    except ProtocolValidationError as exc:
        out[c["id"]] = {"ok": False, "event": None, "seq": None, "payload": None, "error": exc.error_code}
print(json.dumps(out, ensure_ascii=False))
`;

function isEmptyDefault(val) {
  if (val === undefined || val === null || val === false || val === "" || val === 0) return true;
  if (Array.isArray(val)) return val.length === 0;
  if (typeof val === "object") return Object.keys(val).length === 0;
  return false;
}

function deepPayloadAligned(a, b) {
  if (Object.is(a, b)) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, idx) => deepPayloadAligned(item, b[idx]));
  }
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
    for (const k of keys) {
      const av = a[k];
      const bv = b[k];
      if (av === undefined && isEmptyDefault(bv)) continue;
      if (bv === undefined && isEmptyDefault(av)) continue;
      if (!deepPayloadAligned(av, bv)) return false;
    }
    return true;
  }
  return false;
}

function payloadsAligned(tsPayload, pyPayload) {
  if (!tsPayload || !pyPayload || typeof tsPayload !== "object" || typeof pyPayload !== "object") {
    return false;
  }
  return deepPayloadAligned(tsPayload, pyPayload);
}

const pyProc = spawnSync(uvBin, ["run", "python", "-c", pyScript], {
  cwd: pyDir,
  input: JSON.stringify(fixture),
  encoding: "utf8"
});
if (pyProc.status !== 0) {
  console.error("Python 端契约校验失败：", pyProc.stderr);
  process.exit(pyProc.status ?? 1);
}

const pyResults = JSON.parse(pyProc.stdout);
const crossRows = [];
for (const c of cases) {
  let tsRes;
  try {
    const ev = parseSseFrameTs(c.frame);
    tsRes = { ok: true, event: ev.event, seq: ev.seq, payload: ev.payload, error: null };
  } catch (err) {
    tsRes = { ok: false, event: null, seq: null, payload: null, error: err?.errorCode ?? err?.code ?? "ERROR" };
  }
  const pyRes = pyResults[c.id];
  const aligned =
    tsRes.ok === pyRes.ok &&
    tsRes.ok === Boolean(c.expectValid) &&
    tsRes.event === pyRes.event &&
    tsRes.seq === pyRes.seq &&
    tsRes.error === pyRes.error &&
    (!tsRes.ok || payloadsAligned(tsRes.payload, pyRes.payload));
  if (!aligned) hasMismatch = true;
  crossRows.push([
    c.id,
    tsRes.ok ? `${tsRes.event}#${tsRes.seq}` : `拒绝(${tsRes.error})`,
    pyRes.ok ? `${pyRes.event}#${pyRes.seq}` : `拒绝(${pyRes.error})`,
    aligned ? "一致" : "漂移"
  ]);
}

console.log("\nTS ↔ Python 双端契约比对结果：\n");
printTable(["用例 ID", "TypeScript 端", "Python 端", "结论"], crossRows);

if (hasMismatch) {
  process.exit(1);
}
