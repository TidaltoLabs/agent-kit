import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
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

const VALID_TASK_STATUSES = new Set([
  "queued",
  "running",
  "succeeded",
  "failed",
  "cancelled",
  "interrupted",
  "expired"
]);

const VALID_FINISH_REASONS = new Set([
  "stop",
  "length",
  "max_steps",
  "hitl_paused",
  "disambiguation_required",
  "refused",
  "cancelled",
  "circuit_breaker",
  "error"
]);

const ARTIFACT_FORBIDDEN_SNAKE_KEYS = new Set([
  "artifact_uid",
  "mime_type",
  "size_bytes",
  "storage_key",
  "expires_at",
  "download_url"
]);

const HITL_FIELD_FORBIDDEN_SNAKE_KEYS = new Set(["field_type", "allow_custom"]);

/**
 * 解析标准 SSE 帧并做基线结构校验。
 *
 * @param {string} raw - 原始 SSE 文本块
 * @returns {{ ok: boolean, event: string | null, seq: number | null, rawPayload: Record<string, unknown> | null, error: string | null }} 校验结果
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
    return { ok: false, event: eventName || null, seq: null, rawPayload: null, error: "UNKNOWN_EVENT_TYPE" };
  }
  if (dataLines.length === 0) {
    return { ok: false, event: eventName, seq: null, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
  }
  let payload;
  try {
    payload = JSON.parse(dataLines.join("\n"));
  } catch {
    return { ok: false, event: eventName, seq: null, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return { ok: false, event: eventName, seq: null, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (typeof payload.seq !== "number" || !Number.isInteger(payload.seq) || payload.seq < 1) {
    return { ok: false, event: eventName, seq: null, rawPayload: null, error: "MISSING_SEQ" };
  }
  if (eventName === "phase_changed") {
    if (!TURN_PHASES.has(payload.fromPhase) || !TURN_PHASES.has(payload.toPhase)) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (
      payload.step !== undefined &&
      (typeof payload.step !== "number" || !Number.isInteger(payload.step) || payload.step < 0)
    ) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (payload.isSubagent !== undefined && typeof payload.isSubagent !== "boolean") {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
  }
  if (eventName === "step_start") {
    for (const flagKey of ["hidden", "isMeta"]) {
      if (payload[flagKey] !== undefined && typeof payload[flagKey] !== "boolean") {
        return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
      }
    }
  }
  if (eventName === "subagent_step") {
    if ("step_index" in payload || "result_summary" in payload) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (
      payload.stepIndex !== undefined &&
      payload.stepIndex !== null &&
      (typeof payload.stepIndex !== "number" || !Number.isInteger(payload.stepIndex) || payload.stepIndex < 0)
    ) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
  }
  if (eventName === "step_retry") {
    if (typeof payload.attempt !== "number" || !Number.isInteger(payload.attempt) || payload.attempt < 1) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
  }
  if (eventName === "done") {
    if (!VALID_FINISH_REASONS.has(payload.finishReason)) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
  }
  if (eventName === "async_task_created" || eventName === "async_task_updated") {
    if (!VALID_TASK_STATUSES.has(payload.status)) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (
      payload.progressPct !== undefined &&
      (typeof payload.progressPct !== "number" ||
        !Number.isInteger(payload.progressPct) ||
        payload.progressPct < 0 ||
        payload.progressPct > 100)
    ) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (payload.artifact && typeof payload.artifact === "object" && !Array.isArray(payload.artifact)) {
      if (Object.keys(payload.artifact).some((k) => ARTIFACT_FORBIDDEN_SNAKE_KEYS.has(k))) {
        return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
      }
    }
  }
  if (eventName === "error" && payload.retryable !== undefined && typeof payload.retryable !== "boolean") {
    return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (eventName === "hitl_request") {
    if (typeof payload.requestId !== "string" || payload.requestId.trim() === "") {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (payload.options !== undefined && !Array.isArray(payload.options)) {
      return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
    }
    if (Array.isArray(payload.fields)) {
      for (const f of payload.fields) {
        if (f && typeof f === "object" && Object.keys(f).some((k) => HITL_FIELD_FORBIDDEN_SNAKE_KEYS.has(k))) {
          return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
        }
      }
    }
    for (const flagKey of ["allowCustomInput", "multiSelect"]) {
      if (payload[flagKey] !== undefined && typeof payload[flagKey] !== "boolean") {
        return { ok: false, event: eventName, seq: payload.seq, rawPayload: null, error: "INVALID_JSON_PAYLOAD" };
      }
    }
  }
  return { ok: true, event: eventName, seq: payload.seq, rawPayload: payload, error: null };
}

/** 递归收集目录下所有 `.ts` 文件的最新修改时间戳（毫秒）。 */
function getLatestTsSourceMtime(dir) {
  let maxMtime = 0;
  if (!existsSync(dir)) return 0;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      maxMtime = Math.max(maxMtime, getLatestTsSourceMtime(full));
    } else if (entry.name.endsWith(".ts")) {
      maxMtime = Math.max(maxMtime, statSync(full).mtimeMs);
    }
  }
  return maxMtime;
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
const parsedRawPayloads = new Map();
let hasMismatch = false;

for (const c of cases) {
  const res = validateFixtureFrame(c.frame);
  if (res.rawPayload) {
    parsedRawPayloads.set(c.id, res.rawPayload);
  }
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

const tsSrcMaxMtime = getLatestTsSourceMtime(path.join(tsDir, "src"));
const tsStale = existsSync(tsEntry) && tsSrcMaxMtime > statSync(tsEntry).mtimeMs;

if (!existsSync(tsEntry) || tsStale) {
  if (!autoBuild) {
    console.error(
      tsStale
        ? "检测到 agent-protocol ts/src 源码已更新，但 ts/dist/index.js 尚未重新构建；请执行 pnpm run build 或附加 --build。"
        : "缺少 agent-protocol TS 产物 dist/index.js，请附加 --build 参数或在子仓先构建。"
    );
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
const formatSseFrameTs = tsMod.formatSseFrame;
const uvBin = resolveUvBin();
const pyScript = `
import json, sys
from tidaltolabs.agent_protocol import (
    ALLOWED_EVENTS,
    ALLOWED_TRANSITIONS,
    TURN_PHASES,
    ProtocolValidationError,
    format_sse_frame,
    parse_sse_frame,
)

fixture = json.loads(sys.stdin.read())
out = {}
for c in fixture["cases"]:
    try:
        ev = parse_sse_frame(c["frame"])
        round_ev = parse_sse_frame(format_sse_frame(ev.event, ev.payload))
        out[c["id"]] = {
            "ok": True,
            "event": ev.event,
            "seq": ev.seq,
            "payload": ev.payload.model_dump(by_alias=True, exclude_none=True),
            "roundtripOk": round_ev.event == ev.event
            and round_ev.seq == ev.seq
            and round_ev.payload.model_dump(by_alias=True, exclude_none=True)
            == ev.payload.model_dump(by_alias=True, exclude_none=True),
            "error": None,
        }
    except ProtocolValidationError as exc:
        out[c["id"]] = {
            "ok": False,
            "event": None,
            "seq": None,
            "payload": None,
            "roundtripOk": False,
            "error": exc.error_code,
        }

constants = {
    "allowedEvents": sorted(ALLOWED_EVENTS),
    "turnPhases": sorted(TURN_PHASES),
    "allowedTransitions": {k: sorted(v) for k, v in ALLOWED_TRANSITIONS.items()},
}
print(json.dumps({"cases": out, "constants": constants}, ensure_ascii=False))
`;

/** 仅允许未在原始输入提供的省略默认值（false / 空数组 / 空对象），严禁将 0 / "" / null 与 undefined 混淆。 */
function isEmptyDefault(val) {
  if (val === false) return true;
  if (Array.isArray(val)) return val.length === 0;
  if (val && typeof val === "object") return Object.keys(val).length === 0;
  return false;
}

function deepPayloadAligned(a, b, rawVal) {
  if (Object.is(a, b)) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    const rawArr = Array.isArray(rawVal) ? rawVal : null;
    return a.length === b.length && a.every((item, idx) => deepPayloadAligned(item, b[idx], rawArr?.[idx]));
  }
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const rawObj = rawVal && typeof rawVal === "object" && !Array.isArray(rawVal) ? rawVal : {};
    const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
    for (const k of keys) {
      const av = a[k];
      const bv = b[k];
      const explicitlyPresent = Object.prototype.hasOwnProperty.call(rawObj, k);
      if (!explicitlyPresent) {
        if (av === undefined && isEmptyDefault(bv)) continue;
        if (bv === undefined && isEmptyDefault(av)) continue;
      }
      if (!deepPayloadAligned(av, bv, rawObj[k])) return false;
    }
    return true;
  }
  return false;
}

function deepEqualStrict(a, b) {
  if (Object.is(a, b)) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, idx) => deepEqualStrict(item, b[idx]));
  }
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((k) => Object.prototype.hasOwnProperty.call(b, k) && deepEqualStrict(a[k], b[k]));
  }
  return false;
}

function payloadsAligned(tsPayload, pyPayload, rawPayload) {
  if (!tsPayload || !pyPayload || typeof tsPayload !== "object" || typeof pyPayload !== "object") {
    return false;
  }
  return deepPayloadAligned(tsPayload, pyPayload, rawPayload);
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

const pyBundle = JSON.parse(pyProc.stdout);
const pyResults = pyBundle.cases;
const pyConst = pyBundle.constants;
const tsConst = {
  allowedEvents: Array.from(tsMod.ALLOWED_EVENTS).sort(),
  turnPhases: Array.from(tsMod.TURN_PHASES).sort(),
  allowedTransitions: Object.fromEntries(
    Object.entries(tsMod.ALLOWED_TRANSITIONS).map(([k, v]) => [k, Array.from(v).sort()])
  )
};
if (!deepEqualStrict(pyConst, tsConst)) {
  console.error("\n双端协议核心常量（ALLOWED_EVENTS / TURN_PHASES / ALLOWED_TRANSITIONS）不一致！");
  console.error("Python:", JSON.stringify(pyConst));
  console.error("TypeScript:", JSON.stringify(tsConst));
  process.exit(1);
}

const crossRows = [];
for (const c of cases) {
  let tsRes;
  try {
    const ev = parseSseFrameTs(c.frame);
    const roundEv = parseSseFrameTs(formatSseFrameTs(ev.event, ev.payload));
    const roundtripOk =
      roundEv.event === ev.event &&
      roundEv.seq === ev.seq &&
      deepEqualStrict(roundEv.payload, ev.payload);
    tsRes = { ok: true, event: ev.event, seq: ev.seq, payload: ev.payload, roundtripOk, error: null };
  } catch (err) {
    tsRes = {
      ok: false,
      event: null,
      seq: null,
      payload: null,
      roundtripOk: false,
      error: err?.errorCode ?? err?.code ?? "ERROR"
    };
  }
  const pyRes = pyResults[c.id];
  const rawPayload = parsedRawPayloads.get(c.id) ?? null;
  const aligned =
    tsRes.ok === pyRes.ok &&
    tsRes.ok === Boolean(c.expectValid) &&
    tsRes.event === pyRes.event &&
    tsRes.seq === pyRes.seq &&
    tsRes.error === pyRes.error &&
    (!tsRes.ok || (tsRes.roundtripOk && pyRes.roundtripOk && payloadsAligned(tsRes.payload, pyRes.payload, rawPayload)));
  if (!aligned) hasMismatch = true;
  crossRows.push([
    c.id,
    tsRes.ok ? `${tsRes.event}#${tsRes.seq}${tsRes.roundtripOk ? "" : "(往返失败)"}` : `拒绝(${tsRes.error})`,
    pyRes.ok ? `${pyRes.event}#${pyRes.seq}${pyRes.roundtripOk ? "" : "(往返失败)"}` : `拒绝(${pyRes.error})`,
    aligned ? "一致" : "漂移"
  ]);
}

console.log("\nTS ↔ Python 常量集合对等（19 事件 / 12 态 / 跃迁表）与帧双端往返比对结果：\n");
printTable(["用例 ID", "TypeScript 端", "Python 端", "结论"], crossRows);

if (hasMismatch) {
  process.exit(1);
}
