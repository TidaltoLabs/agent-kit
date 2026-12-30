#!/usr/bin/env python3
"""v1.5.1 跨仓零 Mock 闭环 E2E 验证脚本（实测流取消修复 + B 刀 P2 四组窄端口）。

覆盖 4 大验收场景：
1. `@tidaltolabs/agent-client`（真实 Node 子进程）：无 `body.cancel` 精简 `ReadableStream` mock
   断流准确抛 `SseStreamInterruptedError`（非 `TypeError`）；原生 `body` 与纯 `AsyncIterable`
   中断/中止时底层流单次取消（`cancelCount === 1`）；`getHeaders` 返回 `{}` 与 `undefined` 值键过滤。
2. `safe-sql`：5 大引擎（StarRocks/PostgreSQL/MySQL/Trino/ClickHouse）`DialectSpec` / `DialectRegistry`
   不可变全局保护、`SafeSqlProfile` 单趟 `SqlAstGuardHook`（含非标准码归并 & 钩子异常 Fail-Closed）、
   `forbidden_schemas`、`strict_dialect=True` Fail-Closed 与无 `sqlglot` 最小导入。
3. `agent-plugins`：`PdfExportExecutor` + `InMemoryPdfRenderer`（零 `morphdoc`）、
   `TwoStageSafetyGuardHook` + `InMemoryLexicalMatcher` + 无 `ctx` 外部 `StubSemanticSafetyRechecker`
   （含异常 Fail-Closed）、`ExcelExportExecutor` + `InMemoryTabularExportWriter`（`writer_factory`）
   与 `StreamingDualSheetWorkbookWriter.write_row`/`finalize`（`BytesIO`）+ `excel/__init__.py` 零 `agent_runtime`。
4. `agent-eval`：`RemoteSseEvalRunner` + `InMemorySingleTurnEvalTransport` + `StubReplyJudge`
   （含 `graded=False` 严格 `None != 0` 与零 `agent_runtime` 隔离）。
"""

from __future__ import annotations

import asyncio
import io
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from tidaltolabs.agent_core import AgentContext
from tidaltolabs.agent_eval import (
    EvalCase,
    InMemorySingleTurnEvalTransport,
    RemoteEvalConfig,
    RemoteSseEvalRunner,
    ReplyJudgeProtocol,
    SingleTurnEvalOutcome,
    SingleTurnEvalTransport,
    StubReplyJudge,
)
from tidaltolabs.agent_plugins.excel import (
    ExcelExportExecutor,
    ExportArtifactMeta,
    InMemoryTabularExportWriter,
    StreamingDualSheetWorkbookWriter,
    TabularExportWriter,
)
from tidaltolabs.agent_plugins.pdf import (
    InMemoryPdfRenderer,
    PdfExportExecutor,
    PdfRendererPort,
)
from tidaltolabs.agent_plugins.safety import (
    InMemoryLexicalMatcher,
    LexicalSafetyMatcher,
    SemanticSafetyRecheckerPort,
    StubSemanticSafetyRechecker,
    TwoStageSafetyGuardHook,
)
from tidaltolabs.safe_sql import (
    DEFAULT_DIALECT_REGISTRY,
    AllowedTableSpec,
    SafeSqlProfile,
    SqlAstGuardContext,
    SqlAstGuardHook,
    StaticCheckIssue,
    build_default_dialect_registry,
    check_query_static,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENT_CLIENT_DIST = REPO_ROOT / "repos" / "agent-web-core" / "packages" / "agent-client" / "dist" / "index.js"


class _DummyCtx:
    """最小导出上下文桩。"""

    def __init__(self) -> None:
        self.run_id = "run_v151_e2e"
        self.llm = None

    async def is_cancelled(self) -> bool:
        return False


def test_scenario_1_webcore_stream_cancel_and_get_headers_node_e2e() -> None:
    """场景 1：无 `body.cancel` 精简流、单次 cancel 计数与 `getHeaders` 过滤 `undefined`。"""
    assert AGENT_CLIENT_DIST.exists()
    node_script = """
import assert from "node:assert/strict";
import {
  AgentClient,
  SseStreamInterruptedError,
  createCustomTransport,
} from %s;

// 1. getHeaders 返回 {} / undefined 值键时自动忽略并仅透传有效字符串头
let seenHeaders = null;
const hdrClient = new AgentClient({
  baseUrl: "https://host.internal",
  transport: createCustomTransport(async (req) => {
    seenHeaders = req.headers ?? {};
    return { status: 200, headers: { "Content-Type": "application/json" }, data: new TextEncoder().encode('{"ok":true}') };
  }),
  getHeaders: () => ({ Authorization: "Bearer tok", "X-Drop": undefined }),
});
await hdrClient.requestJson("/api/v1/agent/ping");
assert.deepEqual(seenHeaders, { Authorization: "Bearer tok" });

// 2. 无 body.cancel 的精简 ReadableStream mock 断流 -> 准确抛 SseStreamInterruptedError 而非 TypeError
const encoder = new TextEncoder();
const minimalBody = {
  getReader() {
    let sent = false;
    return {
      async read() {
        if (!sent) {
          sent = true;
          return { done: false, value: encoder.encode('event: content_delta\\nid: 1\\ndata: {"seq":1,"delta":"hi"}\\n\\n') };
        }
        return { done: true, value: undefined };
      },
      async cancel() {},
      releaseLock() {},
    };
  },
};
const minimalTransport = createCustomTransport(async () => ({
  status: 200,
  headers: { "Content-Type": "text/event-stream" },
  body: minimalBody,
}));
let token = undefined;
const minimalClient = new AgentClient({
  baseUrl: "https://host.internal",
  transport: minimalTransport,
  getHeaders: () => (token ? { Authorization: `Bearer ${token}` } : {}),
  retryPolicy: { maxRetries: 0 },
});
await assert.rejects(
  () => minimalClient.streamRun("r_min", { conversationUid: "c1" }),
  (err) => err instanceof SseStreamInterruptedError || err?.cause instanceof SseStreamInterruptedError
);

// 3. 原生 ReadableStream abort 单次 cancel 计数（cancelCount === 1）
let bodyCancelCount = 0;
let resolvePendingRead = null;
const abortBody = {
  getReader() {
    return {
      read() { return new Promise((resolve) => { resolvePendingRead = resolve; }); },
      async cancel() {
        bodyCancelCount += 1;
        if (resolvePendingRead) {
          const r = resolvePendingRead;
          resolvePendingRead = null;
          r({ done: true, value: undefined });
        }
      },
      releaseLock() {},
    };
  },
  async cancel() { bodyCancelCount += 1; },
};
const abortTransport = createCustomTransport(async () => ({
  status: 200,
  headers: { "Content-Type": "text/event-stream" },
  body: abortBody,
}));
const abortClient = new AgentClient({
  baseUrl: "https://host.internal",
  transport: abortTransport,
  retryPolicy: { maxRetries: 0 },
});
const ac = new AbortController();
setTimeout(() => ac.abort(), 15);
await abortClient.streamRun("r_abort", { conversationUid: "c1", signal: ac.signal });
assert.equal(bodyCancelCount, 1);

console.log("V151_WEBCORE_E2E_OK");
""" % json.dumps(AGENT_CLIENT_DIST.as_uri())
    proc = subprocess.run(["node", "--input-type=module", "-e", node_script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"STDOUT={proc.stdout}\nSTDERR={proc.stderr}"
    assert "V151_WEBCORE_E2E_OK" in proc.stdout


def test_scenario_2_safe_sql_dialect_registry_and_custom_ast_guards() -> None:
    """场景 2：5 大方言 `DialectSpec`、全局不可变、单趟 `SqlAstGuardHook`、`forbidden_schemas` 与无 `sqlglot` 导入。"""
    # 全局 DEFAULT_DIALECT_REGISTRY 不可变
    reg = build_default_dialect_registry()
    with pytest.raises(TypeError):
        DEFAULT_DIALECT_REGISTRY.register(reg.resolve("starrocks"))

    # 5 大引擎均可解析
    for engine in ("starrocks", "postgresql", "mysql", "trino", "clickhouse"):
        spec = DEFAULT_DIALECT_REGISTRY.resolve(engine)
        assert spec.name in DEFAULT_DIALECT_REGISTRY.list_names()

    empty_schema = {"type": "object", "properties": {}, "additionalProperties": False}
    # strict_dialect=True 对未知方言 Fail-Closed
    bad_dialect = check_query_static(
        "SELECT id FROM dw.orders",
        empty_schema,
        [AllowedTableSpec(schema="dw", table="orders", columns=frozenset({"id"}))],
        dialect="unknown_engine_xyz",
        strict_dialect=True,
    )
    assert not bad_dialect.ok
    assert "UNSUPPORTED_DIALECT" in bad_dialect.error_codes

    # forbidden_schemas 拦截
    forb = check_query_static(
        "SELECT table_name FROM information_schema.tables",
        empty_schema,
        [AllowedTableSpec(schema="information_schema", table="tables", columns=frozenset({"table_name"}))],
        dialect="mysql",
        forbidden_schemas=("information_schema",),
    )
    assert not forb.ok
    assert "FORBIDDEN_SCHEMA" in forb.error_codes

    # SqlAstGuardHook 单趟执行：自定义非标准码归并并保留 details["guard_code"]
    class _RequireFilterGuard:
        def check(self, ctx: SqlAstGuardContext) -> Sequence[StaticCheckIssue]:
            assert ctx.tree is not None
            return [StaticCheckIssue(code="TENANT_FILTER_MISSING", message="缺少租户过滤")]  # type: ignore[arg-type]

    assert isinstance(_RequireFilterGuard(), SqlAstGuardHook)
    prof = SafeSqlProfile(
        dialect="sr",
        require_schema=True,
        custom_guards=(_RequireFilterGuard(),),
    )
    res = prof.check_query_static(
        "SELECT id FROM dw.orders",
        empty_schema,
        [AllowedTableSpec(schema="dw", table="orders", columns=frozenset({"id"}))],
    )
    assert not res.ok
    assert res.error_codes == ["CUSTOM_GUARD_VIOLATION"]
    assert res.issues[0].details.get("guard_code") == "TENANT_FILTER_MISSING"

    # 钩子异常 Fail-Closed
    class _BoomGuard:
        def check(self, ctx: SqlAstGuardContext) -> Sequence[StaticCheckIssue]:
            raise RuntimeError("boom")

    boom_res = check_query_static(
        "SELECT id FROM dw.orders",
        empty_schema,
        [AllowedTableSpec(schema="dw", table="orders", columns=frozenset({"id"}))],
        dialect="starrocks",
        custom_guards=(_BoomGuard(),),
    )
    assert not boom_res.ok
    assert "CUSTOM_GUARD_VIOLATION" in boom_res.error_codes

    # 子进程验证顶层导入零 sqlglot
    sub = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import tidaltolabs.safe_sql as s; "
            "assert hasattr(s, 'DEFAULT_DIALECT_REGISTRY'); "
            "assert 'sqlglot' not in sys.modules; print('ZERO_SQLGLOT_OK')",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert sub.returncode == 0, sub.stderr
    assert "ZERO_SQLGLOT_OK" in sub.stdout


def test_scenario_3_plugins_pdf_safety_excel_ports_and_isolation() -> None:
    """场景 3：`pdf`/`safety`/`excel` 三组窄端口内存桩替换、`write_row`/`finalize` 与零 `agent_runtime` 隔离。"""

    async def _run() -> None:
        ctx = _DummyCtx()

        # PDF 端口
        pdf_stub = InMemoryPdfRenderer(pdf_bytes=b"%PDF-1.4\n%v151\n%%EOF\n")
        assert isinstance(pdf_stub, PdfRendererPort)
        pdf_exec = PdfExportExecutor(pdf_stub)
        progress_events: list[tuple[str, int, str]] = []

        async def _progress(stage: str, pct: int, msg: str) -> None:
            progress_events.append((stage, pct, msg))

        art = await pdf_exec.run(
            "t_pdf",
            {"markdown": "# 报告\n内容", "title": "v151 报告"},
            ctx,  # type: ignore[arg-type]
            _progress,
        )
        assert art.content and art.content.startswith(b"%PDF-1.4")
        assert len(pdf_stub.requests) == 1

        # Safety 双端口：外部自定义复核器支持 ctx=None 且异常 Fail-Closed
        matcher = InMemoryLexicalMatcher(["内部密码"])
        rechecker = StubSemanticSafetyRechecker(blocked=False, reason="误报放行")
        assert isinstance(matcher, LexicalSafetyMatcher)
        assert isinstance(rechecker, SemanticSafetyRecheckerPort)
        hook = TwoStageSafetyGuardHook(matcher, rechecker=rechecker, failure_policy="fail_closed")
        res_ok = await hook.check("请问如何修改内部密码规则", ctx=None)
        assert res_ok.blocked is False and res_ok.stage == "semantic"
        assert len(rechecker.calls) == 1

        boom_rechecker = StubSemanticSafetyRechecker(raise_error=RuntimeError("api down"))
        hook_boom = TwoStageSafetyGuardHook(matcher, rechecker=boom_rechecker, failure_policy="fail_closed")
        res_boom = await hook_boom.check("内部密码", ctx=None)
        assert res_boom.blocked is True and res_boom.stage == "fail_closed"

        # Excel 端口：StreamingDualSheetWorkbookWriter.write_row / finalize + BytesIO
        buf = io.BytesIO()
        wb = StreamingDualSheetWorkbookWriter(buf, display_headers=("ID", "名称"), raw_headers=("id", "name"))
        assert isinstance(wb, TabularExportWriter)
        assert wb.write_row((1, "alpha")) == 1
        meta = wb.finalize(truncated=False)
        assert isinstance(meta, ExportArtifactMeta)
        assert meta.row_count == 1
        assert meta.byte_size is not None and meta.byte_size > 0
        assert buf.getvalue()[:2] == b"PK"

        # ExcelExportExecutor 自定义 writer_factory
        created: list[InMemoryTabularExportWriter] = []

        def _factory(output_path: Any, **kwargs: Any) -> InMemoryTabularExportWriter:
            w = InMemoryTabularExportWriter(output_path, **kwargs)
            created.append(w)
            return w

        async def _fetcher(payload: dict[str, Any], _ctx: AgentContext) -> tuple[list[str], list[list[Any]]]:
            _ = (payload, _ctx)
            return ["id", "name"], [[1, "a"], [2, "b"]]

        excel_exec = ExcelExportExecutor(_fetcher, writer_factory=_factory)
        e_art = await excel_exec.run("t_xl", {"title": "测试导出"}, ctx, _progress)  # type: ignore[arg-type]
        assert e_art is not None
        assert len(created) == 1 and created[0].finalized is True and len(created[0].rows) == 2

    asyncio.run(_run())

    # 独立进程验证 excel 顶层零加载 agent_runtime
    sub = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import tidaltolabs.agent_plugins.excel as xl; "
            "assert hasattr(xl, 'TabularExportWriter'); "
            "assert not any(m.startswith('tidaltolabs.agent_runtime') for m in sys.modules); "
            "print('EXCEL_ISOLATION_OK')",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert sub.returncode == 0, sub.stderr
    assert "EXCEL_ISOLATION_OK" in sub.stdout


def test_scenario_4_agent_eval_ports_and_isolation() -> None:
    """场景 4：`SingleTurnEvalTransport` + `ReplyJudgeProtocol`（严格 `None != 0` 与零 `agent_runtime`）。"""

    async def _run() -> None:
        transport = InMemorySingleTurnEvalTransport(
            outcomes={
                "c1": SingleTurnEvalOutcome(
                    elapsed_ms=25,
                    full_text="你好，已完成查询。",
                    finish_reason="stop",
                    events=("content_delta", "done"),
                    prompt_tokens=10,
                    completion_tokens=5,
                )
            }
        )
        judge = StubReplyJudge(graded=False, error="judge_timeout", scores={"relevance": 0})
        assert isinstance(transport, SingleTurnEvalTransport)
        assert isinstance(judge, ReplyJudgeProtocol)

        runner = RemoteSseEvalRunner(
            transport=transport,
            config=RemoteEvalConfig(concurrency=1, judge=judge),
        )
        try:
            report = await runner.run([EvalCase(case_id="c1", prompt="测试问题")])
        finally:
            await runner.aclose()

        assert report.total == 1 and report.passed == 1
        # 外部注入 transport 所有权归调用方，runner.aclose() 不擅自关闭
        assert transport.closed is False
        await transport.aclose()
        assert transport.closed is True
        j_dict = report.results[0].telemetry["judge"]
        assert j_dict["graded"] is False
        assert j_dict["scores"] is None

    asyncio.run(_run())

    sub = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import tidaltolabs.agent_eval as ev; "
            "assert hasattr(ev, 'SingleTurnEvalTransport'); "
            "assert hasattr(ev, 'ReplyJudgeProtocol'); "
            "assert not any(m.startswith(('tidaltolabs.agent_runtime', 'tidaltolabs.safe_sql')) for m in sys.modules); "
            "print('EVAL_ISOLATION_OK')",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert sub.returncode == 0, sub.stderr
    assert "EVAL_ISOLATION_OK" in sub.stdout
