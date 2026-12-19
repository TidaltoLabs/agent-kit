import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { printTable, ROOT_DIR } from "./repos.mjs";

const args = process.argv.slice(2);

if (args.includes("--help") || args.includes("-h")) {
  console.log(`用法: node scripts/contract-check.mjs [选项]

基于 repos/agent-protocol/schema/protocol-v1.schema.json 单一事实源校验黄金契约夹具与生成投影同步性；
并对 Python (tidaltolabs-agent-protocol) 与 TypeScript (@tidaltolabs/agent-protocol) 执行
8 组核心常量对等、strict payload 比对与跨语言线缆交叉往返校验（TS->Py 与 Py->TS）。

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

function camelToSnake(name) {
  return name.replace(/([A-Z])/g, "_$1").toLowerCase();
}

function isPlainObject(val) {
  if (!val || typeof val !== "object" || Array.isArray(val)) return false;
  const proto = Object.getPrototypeOf(val);
  return proto === Object.prototype || proto === null;
}

function deepEqualStrict(a, b) {
  if (Object.is(a, b)) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, idx) => deepEqualStrict(item, b[idx]));
  }
  if (isPlainObject(a) && isPlainObject(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((k) => Object.hasOwn(b, k) && deepEqualStrict(a[k], b[k]));
  }
  return false;
}

function isLeapYear(year) {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

function daysInMonth(year, month) {
  if (month === 2) return isLeapYear(year) ? 29 : 28;
  if (month === 4 || month === 6 || month === 9 || month === 11) return 30;
  return 31;
}

function isValidIsoCalendarDateTime(raw, isoRe) {
  if (typeof raw !== "string" || raw.includes("\n") || raw.includes("\r")) return false;
  const m = isoRe.exec(raw);
  if (!m) return false;
  const year = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  if (year < 1 || year > 9999 || month < 1 || month > 12 || day < 1 || day > daysInMonth(year, month)) {
    return false;
  }
  if (m[4] !== undefined && m[5] !== undefined) {
    const hour = Number(m[4]);
    const minute = Number(m[5]);
    const second = m[6] !== undefined ? Number(m[6]) : 0;
    if (hour > 23 || minute > 59 || second > 59) return false;
  }
  if (m[8] !== undefined) {
    const tzHour = Number(m[9]);
    const tzMin = Number(m[10]);
    if (tzHour > 23 || tzMin > 59) return false;
  }
  return true;
}

function assertFiniteJson(val) {
  if (typeof val === "number") return Number.isFinite(val);
  if (val === null || typeof val === "string" || typeof val === "boolean") return true;
  if (Array.isArray(val)) return val.every((item) => assertFiniteJson(item));
  if (isPlainObject(val)) return Object.keys(val).every((k) => assertFiniteJson(val[k]));
  return false;
}

function isNullableSchema(schema, node, seenRefs = new Set()) {
  if (node.$ref) {
    const refName = node.$ref.slice("#/$defs/".length);
    if (seenRefs.has(refName)) return false;
    const target = schema.$defs?.[refName];
    if (!target) return false;
    const nextSeen = new Set(seenRefs);
    nextSeen.add(refName);
    if (!isNullableSchema(schema, target, nextSeen)) return false;
  }
  if (node.type !== undefined) {
    if (Array.isArray(node.type)) {
      if (!node.type.includes("null")) return false;
    } else if (node.type !== "null") {
      return false;
    }
  }
  if (Array.isArray(node.enum) && !node.enum.includes(null)) return false;
  if (Array.isArray(node.anyOf) && !node.anyOf.some((b) => isNullableSchema(schema, b, seenRefs))) {
    return false;
  }
  if (
    Array.isArray(node.oneOf) &&
    node.oneOf.filter((b) => isNullableSchema(schema, b, seenRefs)).length !== 1
  ) {
    return false;
  }
  if (Array.isArray(node.allOf) && !node.allOf.every((b) => isNullableSchema(schema, b, seenRefs))) {
    return false;
  }
  if (
    node.properties ||
    node.additionalProperties !== undefined ||
    node.items ||
    (Array.isArray(node.required) && node.required.length > 0)
  ) {
    return false;
  }
  return true;
}

/**
 * 基于单一事实源 JSON Schema 校验单值（不复制任何硬编码枚举）。
 *
 * @param {object} schema - 根 Schema 对象
 * @param {object} node - 当前字段 Schema 节点
 * @param {unknown} value - 待校验值
 * @param {RegExp} isoRe - Schema 中定义的 ISO 日期正则
 * @returns {boolean} 是否通过 Schema 校验
 */
function matchesSchemaNode(schema, node, value, isoRe) {
  const defs = schema.$defs;
  // 依次校验全部同级关键字（$ref / allOf / oneOf / anyOf / enum / type / object），不提前 return 跳过同级约束
  if (node.$ref) {
    const refName = node.$ref.slice("#/$defs/".length);
    const target = defs[refName];
    if (!target) return false;
    if (target["x-calendarDateTime"]) {
      if (!isValidIsoCalendarDateTime(value, isoRe)) return false;
    } else if (target.type === "object" && (target.properties || target.additionalProperties !== undefined)) {
      if (!matchesSchemaObject(schema, target, value, isoRe)) return false;
    } else if (Array.isArray(target.enum)) {
      if (typeof value !== "string") return false;
      const normalized = target["x-caseInsensitive"] ? value.trim().toLowerCase() : value;
      if (!target.enum.includes(normalized)) return false;
    } else if (!matchesSchemaNode(schema, target, value, isoRe)) {
      return false;
    }
  }
  if (Array.isArray(node.allOf)) {
    if (!node.allOf.every((branch) => matchesSchemaNode(schema, branch, value, isoRe))) {
      return false;
    }
  }
  if (Array.isArray(node.oneOf)) {
    let matchedCount = 0;
    for (const branch of node.oneOf) {
      if (branch.type === "null" ? value === null : matchesSchemaNode(schema, branch, value, isoRe)) {
        matchedCount += 1;
      }
    }
    if (matchedCount !== 1) return false;
  }
  if (Array.isArray(node.anyOf)) {
    const anyMatched = node.anyOf.some((branch) =>
      branch.type === "null" ? value === null : matchesSchemaNode(schema, branch, value, isoRe)
    );
    if (!anyMatched) return false;
  }
  if (Array.isArray(node.enum)) {
    if (value === null ? !node.enum.includes(null) : typeof value !== "string" || !node.enum.includes(value)) {
      return false;
    }
  }
  const types = node.type === undefined ? null : Array.isArray(node.type) ? node.type : [node.type];
  if (!types) {
    if (node.properties || node.additionalProperties !== undefined || Array.isArray(node.required)) {
      if (isPlainObject(value)) {
        return matchesSchemaObject(schema, node, value, isoRe, false);
      }
      return !node.properties && node.additionalProperties === undefined ? assertFiniteJson(value) : false;
    }
    return assertFiniteJson(value);
  }
  if (value === null) return types.includes("null");
  for (const t of types) {
    if (t === "string" && typeof value === "string") {
      return node.minLength === undefined || value.length >= node.minLength;
    }
    if (t === "integer" && typeof value === "number" && Number.isInteger(value)) {
      return (node.minimum === undefined || value >= node.minimum) && (node.maximum === undefined || value <= node.maximum);
    }
    if (t === "number" && typeof value === "number" && Number.isFinite(value)) {
      return (node.minimum === undefined || value >= node.minimum) && (node.maximum === undefined || value <= node.maximum);
    }
    if (t === "boolean" && typeof value === "boolean") return true;
    if (t === "object" && isPlainObject(value)) {
      return node.properties || node.additionalProperties !== undefined
        ? matchesSchemaObject(schema, node, value, isoRe, false)
        : assertFiniteJson(value);
    }
    if (t === "array" && Array.isArray(value)) {
      return !node.items || value.every((item) => matchesSchemaNode(schema, node.items, item, isoRe));
    }
  }
  return false;
}

function matchesSchemaObject(schema, objSchema, raw, isoRe, checkComposites = true) {
  if (!isPlainObject(raw)) return false;
  if (checkComposites) {
    if (Array.isArray(objSchema.allOf)) {
      if (!objSchema.allOf.every((branch) => matchesSchemaNode(schema, branch, raw, isoRe))) {
        return false;
      }
    }
    if (Array.isArray(objSchema.oneOf)) {
      let matchedCount = 0;
      for (const branch of objSchema.oneOf) {
        if (matchesSchemaNode(schema, branch, raw, isoRe)) matchedCount += 1;
      }
      if (matchedCount !== 1) return false;
    }
    if (Array.isArray(objSchema.anyOf)) {
      if (!objSchema.anyOf.some((branch) => matchesSchemaNode(schema, branch, raw, isoRe))) {
        return false;
      }
    }
  }
  const props = objSchema.properties ?? {};
  for (const key of Object.keys(props)) {
    const snake = camelToSnake(key);
    if (snake !== key && Object.hasOwn(raw, snake)) return false;
  }
  for (const req of objSchema.required ?? []) {
    if (!Object.hasOwn(raw, req) || raw[req] === undefined) return false;
  }
  if (objSchema.additionalProperties === false) {
    for (const key of Object.keys(raw)) {
      if (!Object.hasOwn(props, key)) return false;
    }
  } else if (isPlainObject(objSchema.additionalProperties)) {
    for (const key of Object.keys(raw)) {
      if (Object.hasOwn(props, key)) continue;
      if (!matchesSchemaNode(schema, objSchema.additionalProperties, raw[key], isoRe)) return false;
    }
  }
  for (const [key, propSchema] of Object.entries(props)) {
    if (!Object.hasOwn(raw, key) || raw[key] === undefined) continue;
    const val = raw[key];
    if (val === null) {
      if (!isNullableSchema(schema, propSchema)) return false;
      continue;
    }
    if (!matchesSchemaNode(schema, propSchema, val, isoRe)) return false;
  }
  return true;
}

/**
 * 依据 WHATWG §9.2.6 与单一事实源 Schema 校验原始 SSE 帧。
 *
 * @param {string} raw - 原始 SSE 文本帧
 * @param {object} schema - 根 JSON Schema 对象
 * @param {Set<string>} allowedEvents - 由 Schema 派生的合法事件名集合
 * @param {RegExp} isoRe - Schema 中的 ISO 日期正则
 * @returns {{ ok: boolean, event: string | null, seq: number | null, error: string | null }} 校验结果
 */
function validateFrameBySchema(raw, schema, allowedEvents, isoRe) {
  const cleaned = String(raw).startsWith("\ufeff") ? String(raw).slice(1) : String(raw);
  const normalized = cleaned.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  let eventName = "";
  let lastEventId = null;
  const dataLines = [];
  for (const line of normalized.split("\n")) {
    if (!line || line.startsWith(":")) continue;
    const idx = line.indexOf(":");
    const field = idx === -1 ? line : line.slice(0, idx);
    let value = idx === -1 ? "" : line.slice(idx + 1);
    if (idx !== -1 && value.startsWith(" ")) value = value.slice(1);
    if (field === "event") eventName = value;
    else if (field === "data") dataLines.push(value);
    else if (field === "id" && !value.includes("\u0000")) lastEventId = value;
  }
  if (!allowedEvents.has(eventName)) {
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
  if (!isPlainObject(payload) || !assertFiniteJson(payload)) {
    return { ok: false, event: eventName, seq: null, error: "INVALID_JSON_PAYLOAD" };
  }
  if (typeof payload.seq !== "number" || !Number.isInteger(payload.seq) || payload.seq < 1) {
    return { ok: false, event: eventName, seq: null, error: "MISSING_SEQ" };
  }
  if (lastEventId !== null && lastEventId !== String(payload.seq)) {
    return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
  }
  const eventSchema = schema.$defs.events[eventName];
  if (!matchesSchemaObject(schema, eventSchema, payload, isoRe)) {
    return { ok: false, event: eventName, seq: payload.seq, error: "INVALID_JSON_PAYLOAD" };
  }
  return { ok: true, event: eventName, seq: payload.seq, error: null };
}

const protoDir = path.join(ROOT_DIR, "repos/agent-protocol");
const schemaPath = path.join(protoDir, "schema/protocol-v1.schema.json");
const pySchemaPath = path.join(protoDir, "python/src/tidaltolabs/agent_protocol/_schema.json");
const tsSchemaPath = path.join(protoDir, "ts/src/_schema.generated.ts");

if (!existsSync(schemaPath)) {
  console.error(`缺少单一事实源 Schema 文件: ${schemaPath}`);
  process.exit(1);
}

// 第一阶段：校验 Python 与 TypeScript Schema 投影与单一事实源完全同步
const rawSchema = readFileSync(schemaPath, "utf8");
const canonicalSchema = JSON.parse(rawSchema);
const canonicalSchemaText = `${JSON.stringify(canonicalSchema, null, 2)}\n`;
const expectedTsSchemaText = [
  "// 本文件由 scripts/sync-schema.mjs 从 schema/protocol-v1.schema.json 自动生成，严禁手工修改。",
  `export const PROTOCOL_SCHEMA = ${JSON.stringify(canonicalSchema, null, 2)} as const;`,
  ""
].join("\n");

if (!existsSync(pySchemaPath) || readFileSync(pySchemaPath, "utf8") !== canonicalSchemaText) {
  console.error("Python _schema.json 与 schema/protocol-v1.schema.json 不同步，请先执行 node scripts/sync-schema.mjs。");
  process.exit(1);
}
if (!existsSync(tsSchemaPath) || readFileSync(tsSchemaPath, "utf8") !== expectedTsSchemaText) {
  console.error("TypeScript _schema.generated.ts 与 schema/protocol-v1.schema.json 不同步，请先执行 node scripts/sync-schema.mjs。");
  process.exit(1);
}

const schemaConst = {
  allowedEvents: [...canonicalSchema.$defs.SseEventType.enum].sort(),
  turnPhases: [...canonicalSchema.$defs.TurnPhase.enum].sort(),
  terminalTurnPhases: [...canonicalSchema.$defs.TerminalTurnPhase.enum].sort(),
  allowedTransitions: Object.fromEntries(
    Object.entries(canonicalSchema["x-allowedTransitions"]).map(([k, v]) => [k, [...v].sort()])
  ),
  finishReasons: [...canonicalSchema.$defs.FinishReason.enum].sort(),
  taskStatuses: [...canonicalSchema.$defs.TaskStatus.enum].sort(),
  terminalTaskStatuses: [...canonicalSchema.$defs.TerminalTaskStatus.enum].sort(),
  guardSources: [...canonicalSchema.$defs.GuardSource.enum].sort()
};

const allowedEventSet = new Set(canonicalSchema.$defs.SseEventType.enum);
const isoDateTimeRe = new RegExp(canonicalSchema["x-isoDateTimePattern"]);

// 第二阶段：基于单一事实源 Schema 校验全部黄金夹具
const fixture = JSON.parse(readFileSync(casesPath, "utf8"));
const cases = fixture.cases ?? [];
const fixtureRows = [];
let hasMismatch = false;

for (const c of cases) {
  const res = validateFrameBySchema(c.frame, canonicalSchema, allowedEventSet, isoDateTimeRe);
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

console.log(`Schema 同步检查通过（v${canonicalSchema["x-protocolVersion"]}）。`);
console.log(`\nprotocol-v1 单一事实源 Schema 夹具校验（共 ${cases.length} 条用例）：\n`);
printTable(["用例 ID", "预期", "Schema 校验结果", "状态"], fixtureRows);

if (hasMismatch) {
  console.error("\n契约夹具 Schema 自检发现不一致！");
  process.exit(1);
}

// 第三阶段：驱动 Python + TS 双端实测比对与跨语言线缆交叉往返
const tsDir = existsSync(path.join(protoDir, "ts/package.json")) ? path.join(protoDir, "ts") : protoDir;
const pyDir = existsSync(path.join(protoDir, "python/pyproject.toml")) ? path.join(protoDir, "python") : protoDir;
const tsEntry = path.join(tsDir, "dist/index.js");

if (!existsSync(path.join(protoDir, ".git"))) {
  console.log("\n提示: repos/agent-protocol 尚未挂载，已完成单一事实源 Schema 夹具校验。");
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

const tsConst = {
  allowedEvents: Array.from(tsMod.ALLOWED_EVENTS).sort(),
  turnPhases: Array.from(tsMod.TURN_PHASES).sort(),
  terminalTurnPhases: Array.from(tsMod.TERMINAL_TURN_PHASES).sort(),
  allowedTransitions: Object.fromEntries(
    Object.entries(tsMod.ALLOWED_TRANSITIONS).map(([k, v]) => [k, Array.from(v).sort()])
  ),
  finishReasons: Array.from(tsMod.FINISH_REASONS).sort(),
  taskStatuses: Array.from(tsMod.TASK_STATUSES).sort(),
  terminalTaskStatuses: Array.from(tsMod.TERMINAL_TASK_STATUSES).sort(),
  guardSources: Array.from(tsMod.GUARD_SOURCES).sort()
};

// 先在 Node 侧完成全部用例解析与 TS->TS 往返，并收集 TS 输出帧供 Python 交叉解析
const tsResults = {};
const tsWireFrames = {};
for (const c of cases) {
  try {
    const ev = parseSseFrameTs(c.frame);
    const wire = formatSseFrameTs(ev.event, ev.payload);
    const roundEv = parseSseFrameTs(wire);
    const roundtripOk =
      roundEv.event === ev.event &&
      roundEv.seq === ev.seq &&
      deepEqualStrict(roundEv.payload, ev.payload);
    tsResults[c.id] = { ok: true, event: ev.event, seq: ev.seq, payload: ev.payload, wire, roundtripOk, error: null };
    tsWireFrames[c.id] = wire;
  } catch (err) {
    tsResults[c.id] = {
      ok: false,
      event: null,
      seq: null,
      payload: null,
      wire: null,
      roundtripOk: false,
      error: err?.errorCode ?? err?.code ?? "ERROR"
    };
  }
}

const pyScript = `
import json, sys
from tidaltolabs.agent_protocol import (
    ALLOWED_EVENTS,
    ALLOWED_TRANSITIONS,
    FINISH_REASONS,
    GUARD_SOURCES,
    TASK_STATUSES,
    TERMINAL_TASK_STATUSES,
    TERMINAL_TURN_PHASES,
    TURN_PHASES,
    ProtocolValidationError,
    format_sse_frame,
    parse_sse_frame,
)

def extract_wire_payload(sse_text: str) -> dict:
    for line in sse_text.splitlines():
        if line.startswith("data: "):
            return json.loads(line[6:])
    raise ValueError("公开 SSE 帧缺少 data 行")

req = json.loads(sys.stdin.read())
cases = req["cases"]
ts_wires = req["tsWires"]
out = {}
for c in cases:
    cid = c["id"]
    try:
        ev = parse_sse_frame(c["frame"])
        py_wire = format_sse_frame(ev.event, ev.payload)
        round_ev = parse_sse_frame(py_wire)
        payload_dict = extract_wire_payload(py_wire)
        round_dict = extract_wire_payload(round_ev.to_sse())
        ts_to_py = None
        if cid in ts_wires:
            cross_ev = parse_sse_frame(ts_wires[cid])
            cross_dict = extract_wire_payload(cross_ev.to_sse())
            ts_to_py = {
                "ok": True,
                "event": cross_ev.event,
                "seq": cross_ev.seq,
                "payload": cross_dict,
                "error": None,
            }
        out[cid] = {
            "ok": True,
            "event": ev.event,
            "seq": ev.seq,
            "payload": payload_dict,
            "wire": py_wire,
            "roundtripOk": round_ev.event == ev.event and round_ev.seq == ev.seq and round_dict == payload_dict,
            "tsToPy": ts_to_py,
            "error": None,
        }
    except ProtocolValidationError as exc:
        out[cid] = {
            "ok": False,
            "event": None,
            "seq": None,
            "payload": None,
            "wire": None,
            "roundtripOk": False,
            "tsToPy": None,
            "error": exc.error_code,
        }

constants = {
    "allowedEvents": sorted(ALLOWED_EVENTS),
    "turnPhases": sorted(TURN_PHASES),
    "terminalTurnPhases": sorted(TERMINAL_TURN_PHASES),
    "allowedTransitions": {k: sorted(v) for k, v in ALLOWED_TRANSITIONS.items()},
    "finishReasons": sorted(FINISH_REASONS),
    "taskStatuses": sorted(TASK_STATUSES),
    "terminalTaskStatuses": sorted(TERMINAL_TASK_STATUSES),
    "guardSources": sorted(GUARD_SOURCES),
}
print(json.dumps({"cases": out, "constants": constants}, ensure_ascii=False))
`;

const pySrcDir = path.join(pyDir, "src");
const pyEnv = {
  ...process.env,
  PYTHONPATH: [pySrcDir, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter)
};
const pyProc = spawnSync(uvBin, ["run", "--no-sync", "python", "-c", pyScript], {
  cwd: pyDir,
  env: pyEnv,
  input: JSON.stringify({ cases, tsWires: tsWireFrames }),
  encoding: "utf8"
});
if (pyProc.status !== 0) {
  console.error("Python 端契约校验失败：", pyProc.stderr);
  process.exit(pyProc.status ?? 1);
}

const pyBundle = JSON.parse(pyProc.stdout);
const pyResults = pyBundle.cases;
const pyConst = pyBundle.constants;

// 校验 8 组核心常量：schemaConst === pyConst === tsConst
if (!deepEqualStrict(schemaConst, pyConst) || !deepEqualStrict(schemaConst, tsConst)) {
  console.error("\n单一事实源 Schema ↔ Python ↔ TypeScript 8 组核心常量不一致！");
  console.error("Schema:", JSON.stringify(schemaConst));
  console.error("Python:", JSON.stringify(pyConst));
  console.error("TypeScript:", JSON.stringify(tsConst));
  process.exit(1);
}

const crossRows = [];
for (const c of cases) {
  const tsRes = tsResults[c.id];
  const pyRes = pyResults[c.id];
  let crossOk = true;
  let crossNote = "";

  if (tsRes.ok && pyRes.ok) {
    const strictAligned = deepEqualStrict(tsRes.payload, pyRes.payload);
    // 交叉往返 1：TS format -> Py parse
    const tsToPyOk =
      Boolean(pyRes.tsToPy?.ok) &&
      pyRes.tsToPy.event === tsRes.event &&
      pyRes.tsToPy.seq === tsRes.seq &&
      deepEqualStrict(pyRes.tsToPy.payload, tsRes.payload);
    // 交叉往返 2：Py format -> TS parse
    let pyToTsOk = false;
    try {
      const parsedFromPy = parseSseFrameTs(pyRes.wire);
      pyToTsOk =
        parsedFromPy.event === pyRes.event &&
        parsedFromPy.seq === pyRes.seq &&
        deepEqualStrict(parsedFromPy.payload, pyRes.payload);
    } catch {
      pyToTsOk = false;
    }
    crossOk = strictAligned && tsToPyOk && pyToTsOk && tsRes.roundtripOk && pyRes.roundtripOk;
    if (!strictAligned) crossNote = "(载荷差异)";
    else if (!tsToPyOk) crossNote = "(TS->Py失败)";
    else if (!pyToTsOk) crossNote = "(Py->TS失败)";
  }

  const expectedErrorMatch = c.expectValid || !c.expectedError || tsRes.error === c.expectedError;
  const aligned =
    tsRes.ok === pyRes.ok &&
    tsRes.ok === Boolean(c.expectValid) &&
    tsRes.event === pyRes.event &&
    tsRes.seq === pyRes.seq &&
    tsRes.error === pyRes.error &&
    expectedErrorMatch &&
    crossOk;
  if (!aligned) hasMismatch = true;

  crossRows.push([
    c.id,
    tsRes.ok ? `${tsRes.event}#${tsRes.seq}${tsRes.roundtripOk ? "" : "(往返失败)"}` : `拒绝(${tsRes.error})`,
    pyRes.ok ? `${pyRes.event}#${pyRes.seq}${pyRes.roundtripOk ? "" : "(往返失败)"}` : `拒绝(${pyRes.error})`,
    aligned ? "一致" : `漂移${crossNote}`
  ]);
}

console.log("\nSchema ↔ Python ↔ TS 8 组常量对等校验通过；strict 比对与交叉往返结果（TS->Py / Py->TS）：\n");
printTable(["用例 ID", "TypeScript 端", "Python 端", "结论"], crossRows);

if (hasMismatch) {
  process.exit(1);
}

// 第四阶段：Schema additionalProperties: false / $ref / oneOf / allOf 校验自测 + 关键归约语义双端一致性验证
const strictSchemaRoot = {
  ...canonicalSchema,
  $defs: {
    ...canonicalSchema.$defs,
    StrictRefObj: {
      type: "object",
      additionalProperties: false,
      required: ["name"],
      properties: { name: { type: "string" } }
    },
    StrictMapOnly: {
      type: "object",
      additionalProperties: { type: "integer", minimum: 0 }
    }
  }
};
const strictRefOk = matchesSchemaNode(strictSchemaRoot, { $ref: "#/$defs/StrictRefObj" }, { name: "ok" }, isoDateTimeRe);
const strictRefRejectExtra = !matchesSchemaNode(
  strictSchemaRoot,
  { $ref: "#/$defs/StrictRefObj" },
  { name: "ok", extra: 1 },
  isoDateTimeRe
);
const strictMapOnlyOk = matchesSchemaNode(strictSchemaRoot, { $ref: "#/$defs/StrictMapOnly" }, { a: 1 }, isoDateTimeRe);
const strictMapOnlyRejectBad = !matchesSchemaNode(
  strictSchemaRoot,
  { $ref: "#/$defs/StrictMapOnly" },
  { a: -1 },
  isoDateTimeRe
);
const oneOfSchema = { oneOf: [{ type: "integer" }, { type: "string", minLength: 1 }] };
const oneOfOk =
  matchesSchemaNode(strictSchemaRoot, oneOfSchema, 1, isoDateTimeRe) &&
  matchesSchemaNode(strictSchemaRoot, oneOfSchema, "hi", isoDateTimeRe) &&
  !matchesSchemaNode(strictSchemaRoot, oneOfSchema, "", isoDateTimeRe);
const oneOfRejectAmbiguous = !matchesSchemaNode(
  strictSchemaRoot,
  { oneOf: [{ type: "integer" }, { type: "number" }] },
  1,
  isoDateTimeRe
);
const allOfSchema = {
  allOf: [
    { type: "object", required: ["a"], properties: { a: { type: "integer" } } },
    { type: "object", required: ["b"], properties: { b: { type: "string" } } }
  ]
};
const allOfOk =
  matchesSchemaNode(strictSchemaRoot, allOfSchema, { a: 1, b: "x" }, isoDateTimeRe) &&
  !matchesSchemaNode(strictSchemaRoot, allOfSchema, { a: 1 }, isoDateTimeRe);
// 组合 Schema 语义：isNullableSchema 支持 oneOf/allOf；$ref/anyOf 不跳过同级约束；matchesSchemaObject 支持同级组合
const nullableCompositeOk =
  isNullableSchema(strictSchemaRoot, { oneOf: [{ type: "string" }, { type: "null" }] }) &&
  !isNullableSchema(strictSchemaRoot, { oneOf: [{ type: "null" }, { type: "null" }] }) &&
  isNullableSchema(strictSchemaRoot, { allOf: [{ type: ["string", "null"] }, { type: ["integer", "null"] }] }) &&
  !isNullableSchema(strictSchemaRoot, { allOf: [{ type: ["string", "null"] }, { type: "string" }] });
const siblingRefOk =
  matchesSchemaNode(
    {
      ...strictSchemaRoot,
      $defs: {
        ...strictSchemaRoot.$defs,
        LooseBaseObj: { type: "object", properties: { name: { type: "string" } } }
      }
    },
    { $ref: "#/$defs/LooseBaseObj", required: ["name"] },
    { name: "ok" },
    isoDateTimeRe
  ) &&
  !matchesSchemaNode(
    {
      ...strictSchemaRoot,
      $defs: {
        ...strictSchemaRoot.$defs,
        LooseBaseObj: { type: "object", properties: { name: { type: "string" } } }
      }
    },
    { $ref: "#/$defs/LooseBaseObj", required: ["name"] },
    {},
    isoDateTimeRe
  );
const siblingAnyOfOk =
  matchesSchemaNode(
    strictSchemaRoot,
    {
      anyOf: [{ type: "object", properties: { a: { type: "string" } } }, { type: "null" }],
      required: ["a"]
    },
    { a: "ok" },
    isoDateTimeRe
  ) &&
  !matchesSchemaNode(
    strictSchemaRoot,
    {
      anyOf: [{ type: "object", properties: { a: { type: "string" } } }, { type: "null" }],
      required: ["a"]
    },
    {},
    isoDateTimeRe
  );
const objCompositesOk =
  matchesSchemaObject(
    strictSchemaRoot,
    {
      type: "object",
      allOf: [{ required: ["a"] }, { required: ["b"] }],
      oneOf: [{ properties: { c: { type: "integer" } }, required: ["c"] }, { properties: { d: { type: "string" } }, required: ["d"] }],
      anyOf: [{ properties: { e: { type: "boolean" } }, required: ["e"] }, { properties: { f: { type: "string" } }, required: ["f"] }],
      properties: {
        a: { type: "string" },
        b: { type: "integer" },
        c: { type: "integer" },
        d: { type: "string" },
        e: { type: "boolean" },
        f: { type: "string" }
      }
    },
    { a: "x", b: 1, c: 2, e: true },
    isoDateTimeRe
  ) &&
  !matchesSchemaObject(
    strictSchemaRoot,
    {
      type: "object",
      allOf: [{ required: ["a"] }, { required: ["b"] }],
      properties: { a: { type: "string" }, b: { type: "integer" } }
    },
    { a: "x" },
    isoDateTimeRe
  );
const schemaStrictSelfTestOk =
  strictRefOk &&
  strictRefRejectExtra &&
  strictMapOnlyOk &&
  strictMapOnlyRejectBad &&
  oneOfOk &&
  oneOfRejectAmbiguous &&
  allOfOk &&
  nullableCompositeOk &&
  siblingRefOk &&
  siblingAnyOfOk &&
  objCompositesOk;
if (!schemaStrictSelfTestOk) {
  console.error("\nmatchesSchemaObject/matchesSchemaNode 严格校验自检失败！", {
    strictRefOk,
    strictRefRejectExtra,
    strictMapOnlyOk,
    strictMapOnlyRejectBad,
    oneOfOk,
    oneOfRejectAmbiguous,
    allOfOk,
    nullableCompositeOk,
    siblingRefOk,
    siblingAnyOfOk,
    objCompositesOk
  });
  process.exit(1);
}

const tsCitations = tsMod.mergeCitations(
  [{ id: "c1", label: "A" }],
  [{ label: "A", id: "c1" }, { id: "c2", label: "B" }]
);

const reducerParityScript = `
import json
from tidaltolabs.agent_protocol import TurnFrameAccumulator, build_sse_frame

# 1. circuit_breaker 终态统一为 phase="failed" / status="error" 且运行中步骤标为 error
cb = TurnFrameAccumulator()
cb.apply(build_sse_frame(1, "run_started", {"runId": "cb1", "conversationUid": "c1", "mode": "default"}))
cb.apply(build_sse_frame(2, "step_start", {"stepId": "s1", "toolName": "sql", "title": "q"}))
cb.apply(build_sse_frame(3, "done", {"finishReason": "circuit_breaker", "usage": {"reasoningTokens": 12}}))
cb_snap = cb.to_snapshot()

# 2. evidence_meta.citations 去重追加（键序无关）
cit = TurnFrameAccumulator()
cit.apply(build_sse_frame(1, "evidence_meta", {"citations": [{"id": "c1", "label": "A"}]}))
cit.apply(build_sse_frame(2, "evidence_meta", {"citations": [{"label": "A", "id": "c1"}, {"id": "c2", "label": "B"}]}))
cit_snap = cit.to_snapshot()

# 3. 重复 step_start 保留既有 retries / subagent_steps / tool_call_id
dup = TurnFrameAccumulator()
dup.apply(build_sse_frame(1, "run_started", {"runId": "d1", "conversationUid": "c1", "mode": "default"}))
dup.apply(build_sse_frame(2, "step_start", {"stepId": "s1", "toolName": "sql", "title": "首次", "toolCallId": "tc_1"}))
dup.apply(build_sse_frame(3, "step_retry", {"stepId": "s1", "attempt": 1, "maxAttempts": 2, "reasonCode": "R"}))
dup.apply(build_sse_frame(4, "subagent_step", {"parentStepId": "s1", "subagentId": "sa", "subagentTitle": "T", "stepId": "ss", "status": "ok", "title": "sub"}))
dup.apply(build_sse_frame(5, "step_start", {"stepId": "s1", "toolName": "sql", "title": "重来"}))
dup_step = dup.to_snapshot().steps[0]

print(json.dumps({
    "cbPhase": cb_snap.phase,
    "cbStatus": cb_snap.status,
    "cbStepStatus": cb_snap.steps[0].status,
    "cbReasoningTokens": cb_snap.usage.get("reasoningTokens"),
    "citations": cit_snap.citations,
    "dupRetries": len(dup_step.retries),
    "dupSubSteps": len(dup_step.subagent_steps),
    "dupToolCallId": dup_step.tool_call_id,
    "dupStatus": dup_step.status,
    "dupLatencyMs": dup_step.latency_ms,
}, ensure_ascii=False))
`;

const reducerProc = spawnSync(uvBin, ["run", "--no-sync", "python", "-c", reducerParityScript], {
  cwd: pyDir,
  env: pyEnv,
  encoding: "utf8"
});
if (reducerProc.status !== 0) {
  console.error("\nPython 归约语义校验失败：", reducerProc.stderr);
  process.exit(reducerProc.status ?? 1);
}
const rp = JSON.parse(reducerProc.stdout);
const reducerChecks = [
  ["Schema 严格校验($ref/additionalProperties/oneOf/allOf)", schemaStrictSelfTestOk],
  ["circuit_breaker 终态 (failed/error)", rp.cbPhase === "failed" && rp.cbStatus === "error" && rp.cbStepStatus === "error"],
  ["done.usage.reasoningTokens 保留", rp.cbReasoningTokens === 12],
  ["citations 去重追加双端一致", deepEqualStrict(rp.citations, tsCitations)],
  ["重复 step_start 保留既有关系与历史", rp.dupRetries === 1 && rp.dupSubSteps === 1 && rp.dupToolCallId === "tc_1" && rp.dupStatus === "running" && rp.dupLatencyMs === 0]
];
const failedReducer = reducerChecks.filter(([, ok]) => !ok);
console.log("\nSchema 严格校验与归约语义双端一致性验证：\n");
printTable(["检查项", "结论"], reducerChecks.map(([label, ok]) => [label, ok ? "通过" : "失败"]));
if (failedReducer.length > 0) {
  console.error("\n发现归约语义或 Schema 校验失败：", rp);
  process.exit(1);
}
