#!/usr/bin/env python3
"""v1.5.0 跨仓全链路零 Mock 闭环 E2E 验证脚本（G1–G4 + B 刀 P0/P1）。

覆盖全部 5 大验收场景：
1. G1 Epoch Guard：`DefaultCheckpointResolver` 跨世代 `canary`/`active` 自动熔断回落
   `builtin_fallback`（含 `fallback_reason="epoch_mismatch"`, `stale_epoch_checkpoint_id`）、
   `epoch_mismatch_policy="error"` 抛 `409 CHECKPOINT_STALE_EPOCH`、超管 `explicit_id`
   默认拦截与 `allow_cross_epoch_explicit=True` 放行；FastAPI `create_evolve_admin_router`
   `GET /checkpoints` / `GET /routing` 透出 `epochCompatible`/`staleEpoch`、
   `PUT /routing` 默认返 `409 CHECKPOINT_STALE_EPOCH`、`forceOverride=True` 缺 `reason` 返 `422`、
   附 `reason` 放行；
2. G2 + G4：`agent-evolve` 新产出 `eval_report.json` 与 `eval_summary` 统一含 6 项顶层指标
   （未评严格 `None`）；真实 `node` 子进程调用 `@tidaltolabs/agent-state`
   `mergeEvalReportDiagnostics` 对新归档及缺字段 `v1.4.0` 历史归档完成字段级互补合并，
   并校验 `buildEvolveNarrativeFacts` 准确输出 `durationMs`；
3. B-P0 `AgentTransportPort`：真实 `node` 子进程通过 `createCustomTransport` +
   `withUnauthorizedSingleFlight` 驱动 `AgentClient` 与 `CheckpointAdminClient`
   复用同一传输实例，验证并发 401 单飞刷新重放、大小写响应头归一、SSE `AsyncIterable`
   流式消费与异步 `SeqCheckpointStore`；
4. B-P1 `agent-llm`：`ThinkingEncoderRegistry` 自定义编码器注册 + 两个 `EvolveBudgetGuard`
   共享同一个 `InMemoryBudgetLedgerStore` 跨实例幂等去重与硬熔断；
5. B-P1 `agent-runtime` + G3 + G4：`JobDispatcherPort`（`InProcessAsyncJobDispatcher` +
   `WebhookJobDispatcher` SSRF 拦截）接入 `create_evolve_admin_router` 触发/取消闭环、
   顶层导出 `WORKER_COMPLETION_EVOLVE_STAGES` / `CompositeAuditStore`、
   `ThreeSetGate.evaluate_three_sets`、`StrongLlmSlotConfig.for_role` 3 级继承。
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from tidaltolabs.agent_core import SurfaceSpec, ToolRiskLevel
from tidaltolabs.agent_core.checkpoint import HarnessBundle, ToolReplayFixture
from tidaltolabs.agent_eval import EvalSetSummary, ThreeSetGate, ThreeSetGateConfig
from tidaltolabs.agent_evolve import (
    BaseOfflineEvolveTarget,
    EvolveConfig,
    EvolveEngine,
    EvolveProposal,
    EvolveWorker,
    InMemoryEpochWorkspace,
    InMemoryEvolveStateStore,
    StateStoreExperienceLibrary,
    StrongLlmSlotConfig,
    ThreeSetEvaluation,
    TraceCase,
    compute_always_on_prompt_chars,
)
from tidaltolabs.agent_evolve._summary_helpers import build_archive_payloads, build_unified_eval_summary
from tidaltolabs.agent_llm import (
    BudgetExceededError,
    ChatOptions,
    EvolveBudgetGuard,
    InMemoryBudgetLedgerStore,
    ThinkingEncodeResult,
    TokenUsage,
    build_default_thinking_encoder_registry,
)
from tidaltolabs.agent_runtime import (
    BUILTIN_FALLBACK_CHECKPOINT_ID,
    WORKER_COMPLETION_EVOLVE_STAGES,
    CheckpointConflictError,
    CheckpointRecord,
    CompositeAuditStore,
    DefaultCheckpointResolver,
    InMemoryAuditStore,
    InMemoryCheckpointStore,
    InMemoryEvolveRunStore,
    InProcessAsyncJobDispatcher,
    JobDispatchSpec,
    RuntimeRoutingPolicy,
    WebhookJobDispatcher,
)
from tidaltolabs.agent_runtime.checkpoint_ports import CanaryRoutingRule
from tidaltolabs.agent_runtime_fastapi import create_evolve_admin_router

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENT_CLIENT_DIST = REPO_ROOT / "repos" / "agent-web-core" / "packages" / "agent-client" / "dist" / "index.js"
AGENT_STATE_DIST = REPO_ROOT / "repos" / "agent-web-core" / "packages" / "agent-state" / "dist" / "index.js"


def _make_record(
    rk: str,
    cid: str,
    *,
    app_version: str,
    app_base_commit: str,
    status: str = "approved",
) -> CheckpointRecord:
    return CheckpointRecord(
        runtime_key=rk,
        checkpoint_id=cid,
        tenant_scope="global",
        app_version=app_version,
        app_base_commit=app_base_commit,
        status=status,  # type: ignore[arg-type]
        bundle={"system_prompts": {"system_0": f"prompt-{cid}"}},
    )


def test_scenario_1_g1_epoch_guard_resolver_and_fastapi() -> None:
    """场景 1：G1 Epoch Guard 运行时熔断与 FastAPI 管理面 409 / forceOverride 闭环。"""

    async def _run() -> None:
        rk = "rt_v150_epoch"
        store = InMemoryCheckpointStore()
        new_rec = await store.put(
            _make_record(rk, "ckpt-new", app_version="1.5.0", app_base_commit="sha-new", status="active")
        )
        old_rec = await store.put(
            _make_record(rk, "ckpt-old", app_version="1.4.1", app_base_commit="sha-old", status="active")
        )
        await store.set_routing(
            RuntimeRoutingPolicy(
                runtime_key=rk,
                active_checkpoint_id=new_rec.checkpoint_id,
                canary_rules=[
                    CanaryRoutingRule(
                        checkpoint_id=old_rec.checkpoint_id,
                        allow_users=["u-canary"],
                    )
                ],
            )
        )

        # fallback 策略：命中过期 canary 直接熔断 builtin_fallback，不退回 active
        resolver_fb = DefaultCheckpointResolver(
            store,
            current_app_base_commit="sha-new",
            current_app_version="1.5.0",
            epoch_mismatch_policy="fallback",
            allow_cross_epoch_explicit=False,
        )
        admin_ctx = {"user_id": "u-canary", "roles": ["super_admin"]}
        pinned_canary = await resolver_fb.resolve(rk, admin_ctx)
        assert pinned_canary.is_fallback is True
        assert pinned_canary.checkpoint_id == BUILTIN_FALLBACK_CHECKPOINT_ID
        assert pinned_canary.fallback_reason == "epoch_mismatch"
        assert pinned_canary.stale_epoch_checkpoint_id == "ckpt-old"

        # 正常用户命中当前世代 active 正常放行
        pinned_active = await resolver_fb.resolve(rk, {"user_id": "u-normal", "roles": ["user"]})
        assert pinned_active.is_fallback is False
        assert pinned_active.checkpoint_id == "ckpt-new"

        # 超管 explicit_id 默认同样拦截跨世代
        pinned_exp_blocked = await resolver_fb.resolve(rk, admin_ctx, explicit_id="ckpt-old")
        assert pinned_exp_blocked.is_fallback is True
        assert pinned_exp_blocked.fallback_reason == "epoch_mismatch"

        # error 策略抛 409 CHECKPOINT_STALE_EPOCH
        resolver_err = DefaultCheckpointResolver(
            store,
            current_app_base_commit="sha-new",
            current_app_version="1.5.0",
            epoch_mismatch_policy="error",
        )
        with pytest.raises(CheckpointConflictError) as exc_info:
            await resolver_err.resolve(rk, admin_ctx)
        assert exc_info.value.code == "CHECKPOINT_STALE_EPOCH"
        assert exc_info.value.status_code == 409

        # allow_cross_epoch_explicit=True 时超管显式调试放行
        resolver_allow_exp = DefaultCheckpointResolver(
            store,
            current_app_base_commit="sha-new",
            current_app_version="1.5.0",
            allow_cross_epoch_explicit=True,
        )
        pinned_exp_ok = await resolver_allow_exp.resolve(rk, admin_ctx, explicit_id="ckpt-old")
        assert pinned_exp_ok.is_fallback is False
        assert pinned_exp_ok.checkpoint_id == "ckpt-old"

        # verify_pinned_checkpoint 默认不误杀滚动发版在途 HITL，check_epoch=True 时拦截
        old_pinned = await DefaultCheckpointResolver(store).resolve(rk, admin_ctx, explicit_id="ckpt-old")
        assert (await resolver_fb.verify_pinned_checkpoint(old_pinned)).checkpoint_id == "ckpt-old"
        with pytest.raises(CheckpointConflictError) as verify_exc:
            await resolver_fb.verify_pinned_checkpoint(old_pinned, check_epoch=True)
        assert verify_exc.value.code == "CHECKPOINT_STALE_EPOCH"

        # FastAPI 管理面透出 epochCompatible / staleEpoch 与 PUT /routing 409 / 422 / forceOverride
        app = FastAPI()
        run_store = InMemoryEvolveRunStore()
        app.include_router(
            create_evolve_admin_router(
                checkpoint_store=store,
                evolve_run_store=run_store,
                admin_auth_dependency=lambda: {"username": "admin"},
                default_runtime_key=rk,
                current_app_base_commit="sha-new",
                current_app_version="1.5.0",
            )
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="https://admin.internal",
        ) as client:
            list_resp = await client.get("/checkpoints")
            assert list_resp.status_code == 200
            by_id = {item["checkpointId"]: item for item in list_resp.json()}
            assert by_id["ckpt-new"]["epochCompatible"] is True
            assert by_id["ckpt-new"]["staleEpoch"] is False
            assert by_id["ckpt-old"]["epochCompatible"] is False
            assert by_id["ckpt-old"]["staleEpoch"] is True

            routing_resp = await client.get("/routing")
            assert routing_resp.status_code == 200
            assert routing_resp.json()["epochCompatible"] is False
            assert routing_resp.json()["staleEpoch"] is True

            blocked = await client.put("/routing", json={"activeCheckpointId": "ckpt-old"})
            assert blocked.status_code == 409
            assert blocked.json()["detail"]["code"] == "CHECKPOINT_STALE_EPOCH"

            missing_reason = await client.put(
                "/routing", json={"activeCheckpointId": "ckpt-old", "forceOverride": True, "reason": "   "}
            )
            assert missing_reason.status_code == 422

            forced = await client.put(
                "/routing",
                json={"activeCheckpointId": "ckpt-old", "forceOverride": True, "reason": "回滚演练特批"},
            )
            assert forced.status_code == 200
            assert forced.json()["activeCheckpointId"] == "ckpt-old"

    asyncio.run(_run())


def test_scenario_2_g2_g4_top_metrics_and_node_merge_duration(tmp_path: Path) -> None:
    """场景 2：G2 新归档 6 顶层指标 + Node 侧 `mergeEvalReportDiagnostics` 与 `durationMs`。"""
    assert AGENT_STATE_DIST.exists()

    async def _produce() -> dict[str, Any]:
        rk = "rt_v150_metrics"
        spec = SurfaceSpec(
            runtime_key=rk,
            always_on_keys=("system_0",),
            read_allowlist=("surface/**",),
            editable_surface=("surface/**",),
            max_risk_ceiling=ToolRiskLevel.READ,
            leak_globs=("secrets/**",),
        )
        base_bundle = HarnessBundle(
            system_prompts={"system_0": "基线常驻", "skill_extra": "不计入常驻字符的技能段"},
            surface_paths=("surface/prompts/system_0.md",),
            tool_refs=("lookup",),
        )

        class _WinGen:
            async def generate(
                self,
                dimension: str,
                *,
                evidence_dir: Any,
                base_bundle: HarnessBundle,
                validation_feedback: tuple[str, ...] = (),
                attempt: int = 0,
            ) -> EvolveProposal | None:
                _ = (evidence_dir, base_bundle, validation_feedback, attempt)
                if dimension != "INV":
                    return None
                return EvolveProposal(
                    proposal_id="prop-150",
                    dimension="INV",
                    bundle=HarnessBundle(
                        system_prompts={"system_0": "改进后常驻指令", "skill_extra": "非常驻扩展"},
                        surface_paths=("surface/prompts/system_0.md",),
                        tool_refs=("lookup",),
                    ),
                    rationale="提升清晰度",
                )

        async def _eval_fn(bundle: HarnessBundle, cases: Sequence[TraceCase]) -> ThreeSetEvaluation:
            _ = cases
            improved = "改进后" in bundle.system_prompts.get("system_0", "")
            rate = 0.8 if improved else 0.4
            passed = 4 if improved else 2
            return ThreeSetEvaluation(
                diag=EvalSetSummary("diag", rate, 5, passed),
                regression=EvalSetSummary("regression", 0.6, 5, 3),
                holdout=EvalSetSummary("holdout", rate, 5, passed),
                tool_error_rate=0.125,
                avg_steps=7.5,
            )

        target = BaseOfflineEvolveTarget(
            runtime_key=rk,
            app_version="1.5.0",
            app_base_commit="sha-150",
            surface_spec=spec,
            base_bundle=base_bundle,
            tool_names=("lookup",),
            fixture=ToolReplayFixture(entries=()),
            evaluate_fn=_eval_fn,
        )
        engine = EvolveEngine(
            target,
            InMemoryEpochWorkspace(rk),
            StateStoreExperienceLibrary(InMemoryEvolveStateStore(), rk),
            _WinGen(),
            config=EvolveConfig(
                gate_config=ThreeSetGateConfig(min_diag_samples=5, min_regression_samples=5, min_holdout_samples=5)
            ),
        )
        cases = tuple(TraceCase(case_id=f"c-{i}", runtime_key=rk, user_message="q") for i in range(5))
        outcome = await EvolveWorker(engine).run(
            evolve_run_id="run-150-metrics", checkpoint_id="ckpt-150-metrics", cases=cases
        )
        assert outcome.result is not None
        assert outcome.result.decision == "PROMOTE_CANDIDATE"
        expected_chars = compute_always_on_prompt_chars(outcome.result.selected_bundle, spec)
        assert expected_chars == len("改进后常驻指令")

        eval_summary = build_unified_eval_summary(outcome.result, prompt_chars=expected_chars)
        winner = next(o for o in outcome.result.outcomes if o.proposal_id == outcome.result.selected_proposal_id)
        eval_report, _ = build_archive_payloads(
            checkpoint_id="ckpt-150-metrics",
            runtime_key=rk,
            epoch_id=outcome.result.epoch_id,
            dimension="INV",
            proposal_id="prop-150",
            rationale="提升清晰度",
            outcome=winner,
            outcomes=outcome.result.outcomes,
            baseline_eval=outcome.result.baseline_eval,
            selected_eval=outcome.result.selected_eval,
            best_candidate_eval=outcome.result.best_candidate_eval,
            budget_snapshot=outcome.result.budget_snapshot,
            prompt_chars=expected_chars,
        )
        for obj in (eval_summary, eval_report):
            assert obj["diag_score"] == 0.8
            assert obj["regression_score"] == 0.6
            assert obj["holdout_score"] == 0.8
            assert obj["tool_error_rate"] == 0.125
            assert obj["avg_steps"] == 7.5
            assert obj["prompt_chars"] == expected_chars

        t0 = datetime(2026, 12, 30, 10, 0, 0, tzinfo=timezone.utc)
        t1 = t0 + timedelta(seconds=95)
        return {
            "eval_report": eval_report,
            "eval_summary": eval_summary,
            "run_record": {
                "evolveRunId": "run-150-metrics",
                "stage": "awaiting_review",
                "startedAt": t0.isoformat(),
                "finishedAt": t1.isoformat(),
                "evalSummary": eval_summary,
            },
        }

    payload = asyncio.run(_produce())
    payload_file = tmp_path / "payload.json"
    payload_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    node_script = """
import fs from "node:fs";
import assert from "node:assert/strict";
import {
  buildEvolveNarrativeFacts,
  mergeEvalReportDiagnostics,
  parseEvolveRunDiagnostics,
} from %s;

const payload = JSON.parse(fs.readFileSync(%s, "utf8"));
const fresh = mergeEvalReportDiagnostics(payload.eval_report, payload.eval_summary);
assert.equal(fresh.diagScore, 0.8);
assert.equal(fresh.regressionScore, 0.6);
assert.equal(fresh.holdoutScore, 0.8);
assert.equal(fresh.toolErrorRate, 0.125);
assert.equal(fresh.avgSteps, 7.5);
assert.equal(fresh.promptChars, payload.eval_report.prompt_chars);

// 历史 v1.4.0 归档互补合并 + surfaceFiles 回落计算 promptChars
const legacy = mergeEvalReportDiagnostics(
  {
    baseline: { diag: { pass_rate: 0.2 } },
    candidate: { diag: { pass_rate: 0.4 }, regression: { pass_rate: 0.5 }, holdout: { pass_rate: null } },
  },
  {
    tool_error_rate: 0.1466,
    avg_steps: 30.93,
  },
  {
    surfaceFiles: [{ path: "surface/prompts/system_0.md", content: "abcdef" }],
  }
);
assert.equal(legacy.diagScore, 0.4);
assert.equal(legacy.regressionScore, 0.5);
assert.equal(legacy.holdoutScore, null);
assert.equal(legacy.toolErrorRate, 0.1466);
assert.equal(legacy.avgSteps, 30.93);
assert.equal(legacy.promptChars, 6);

const facts = buildEvolveNarrativeFacts(parseEvolveRunDiagnostics(payload.run_record));
assert.equal(facts.durationMs, 95000);
console.log("V150_G2_G4_NODE_OK");
""" % (
        json.dumps(AGENT_STATE_DIST.as_uri()),
        json.dumps(str(payload_file)),
    )
    proc = subprocess.run(["node", "--input-type=module", "-e", node_script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"STDOUT={proc.stdout}\nSTDERR={proc.stderr}"
    assert "V150_G2_G4_NODE_OK" in proc.stdout


def test_scenario_3_b_p0_agent_transport_port_node_e2e() -> None:
    """场景 3：B-P0 `AgentTransportPort` 并发 401 单飞刷新、SSE `AsyncIterable` 与异步 `SeqCheckpointStore`。"""
    assert AGENT_CLIENT_DIST.exists()
    node_script = """
import assert from "node:assert/strict";
import {
  AgentClient,
  CheckpointAdminClient,
  createCustomTransport,
  withUnauthorizedSingleFlight,
} from %s;

let token = "expired";
let refreshCalls = 0;

const baseTransport = createCustomTransport(async (req) => {
  const auth = req.headers?.Authorization ?? req.headers?.authorization ?? "";
  if (req.url.includes("/runs/r1/stream")) {
    const encoder = new TextEncoder();
    async function* gen() {
      yield encoder.encode('event: content_delta\\nid: 1\\ndata: {"seq":1,"delta":"hi"}\\n\\n');
      yield 'event: done\\nid: 2\\ndata: {"seq":2,"finishReason":"stop","usage":{"promptTokens":1,"completionTokens":1,"totalTokens":2},"totalMs":10,"totalSteps":1}\\n\\n';
    }
    return { status: 200, headers: { "Content-Type": "text/event-stream" }, stream: () => gen() };
  }
  if (auth !== "Bearer fresh") {
    return { status: 401, headers: { "content-type": "application/json" }, data: new TextEncoder().encode('{"code":"UNAUTHORIZED","message":"expired"}') };
  }
  if (req.url.includes("/checkpoints")) {
    return {
      status: 200,
      headers: { "CONTENT-TYPE": "application/json", "x-total-count": "1", "X-Has-More": "false" },
      data: new TextEncoder().encode('[{"checkpointId":"ckpt-1","runtimeKey":"rt"}]'),
    };
  }
  return {
    status: 200,
    headers: { "Content-Type": "application/json" },
    data: new TextEncoder().encode('{"ok":true}'),
  };
});

const authHeaders = () => ({ Authorization: `Bearer ${token}` });
const sharedTransport = withUnauthorizedSingleFlight(baseTransport, {
  onUnauthorized: async () => {
    refreshCalls += 1;
    await new Promise((r) => setTimeout(r, 20));
    token = "fresh";
  },
  isUnauthorized: (res) => res.status === 401,
  getHeaders: authHeaders,
});

const storeMap = new Map();
const asyncSeqStore = {
  async getRunCheckpoint(runId) { return storeMap.get("r:" + runId) ?? null; },
  async saveRunCheckpoint(cp) { storeMap.set("r:" + cp.runId, cp); },
  async clearRunCheckpoint(runId) { storeMap.delete("r:" + runId); },
  async getConversationRun(cid) { return storeMap.get("c:" + cid) ?? null; },
  async clearConversationRun(cid) { storeMap.delete("c:" + cid); },
};

const agentClient = new AgentClient({
  baseUrl: "https://host.internal",
  transport: sharedTransport,
  getHeaders: authHeaders,
  seqStore: asyncSeqStore,
});
const adminClient = new CheckpointAdminClient({
  transport: sharedTransport,
  baseUrl: "https://host.internal",
});

// 并发请求均 401 -> 仅触发 1 次刷新并全部重放成功（AgentClient 与 CheckpointAdminClient 共享同一 transport）
const [r1, r2, page, adminPage] = await Promise.all([
  agentClient.requestJson("/api/v1/agent/ping-a"),
  agentClient.requestJson("/api/v1/agent/ping-b"),
  agentClient.listCheckpointsPage({ runtimeKey: "rt" }),
  adminClient.listCheckpointsPage({ runtimeKey: "rt" }),
]);
assert.equal(refreshCalls, 1);
assert.deepEqual(r1, { ok: true });
assert.deepEqual(r2, { ok: true });
assert.equal(page.totalCount, 1);
assert.equal(page.hasMore, false);
assert.equal(adminPage.totalCount, 1);
assert.equal(adminPage.hasMore, false);

const frames = [];
const lastSeq = await agentClient.streamRun("r1", {
  conversationUid: "c1",
  onFrame: (frame) => frames.push(frame),
});
assert.equal(frames.length, 2);
assert.equal(frames[1].event, "done");
assert.equal(lastSeq, 2);
assert.equal(await asyncSeqStore.getRunCheckpoint("r1"), null);
console.log("V150_TRANSPORT_PORT_OK");
""" % json.dumps(AGENT_CLIENT_DIST.as_uri())
    proc = subprocess.run(["node", "--input-type=module", "-e", node_script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"STDOUT={proc.stdout}\nSTDERR={proc.stderr}"
    assert "V150_TRANSPORT_PORT_OK" in proc.stdout


def test_scenario_4_b_p1_llm_thinking_registry_and_shared_budget_ledger() -> None:
    """场景 4：B-P1 `ThinkingEncoderRegistry` 自定义策略与共享 `BudgetLedgerStore` 跨实例熔断。"""
    reg = build_default_thinking_encoder_registry()
    assert len(reg.list_names()) >= 12

    class _CustomVendorThinkingEncoder:
        def encode_extra_body(self, enabled: bool) -> dict[str, Any]:
            return {"vendor_think": bool(enabled)}

        def encode(
            self,
            options: ChatOptions,
            *,
            compat: Any = None,
            max_tokens: int | None = None,
            max_output_tokens_cap: int | None = None,
            policy: Any = "warn",
            diagnostics: list[str] | None = None,
        ) -> ThinkingEncodeResult:
            del compat, max_tokens, max_output_tokens_cap, policy, diagnostics
            enabled = bool(options.enable_thinking)
            return ThinkingEncodeResult(
                fields={"vendor_think": enabled},
                reasoning_active=enabled,
                thinking_managed=True,
            )

    reg.register("custom_vendor_think_e2e", _CustomVendorThinkingEncoder())
    assert reg.encode_extra_body("custom_vendor_think_e2e", True) == {"vendor_think": True}
    res = reg.encode("custom_vendor_think_e2e", ChatOptions(enable_thinking=True))
    assert res.fields == {"vendor_think": True}
    assert res.reasoning_active is True
    assert res.thinking_managed is True

    ledger = InMemoryBudgetLedgerStore(max_seen_charge_ids=100)
    g1 = EvolveBudgetGuard(max_tokens=100, max_usd=1.0, max_calls=5, ledger_store=ledger)
    g2 = EvolveBudgetGuard(max_tokens=100, max_usd=1.0, max_calls=5, ledger_store=ledger)

    g1.record(TokenUsage(prompt_tokens=40, completion_tokens=20, total_tokens=60), charge_id="shared-1")
    # 跨实例同 charge_id 幂等不双计
    g2.record(TokenUsage(prompt_tokens=40, completion_tokens=20, total_tokens=60), charge_id="shared-1")
    assert g1.snapshot().tokens_used == 60
    assert g2.snapshot().tokens_used == 60

    with pytest.raises(BudgetExceededError):
        g2.record(TokenUsage(prompt_tokens=30, completion_tokens=20, total_tokens=50), charge_id="shared-2")


def test_scenario_5_b_p1_runtime_dispatcher_g3_g4() -> None:
    """场景 5：B-P1 `JobDispatcherPort`、SSRF 防护、顶层导出、`evaluate_three_sets` 与 3 级槽位继承。"""
    assert "awaiting_review" in WORKER_COMPLETION_EVOLVE_STAGES
    comp = CompositeAuditStore(turn_store=InMemoryAuditStore(), tool_store=InMemoryAuditStore())
    assert comp is not None

    # G3 ThreeSetGate.evaluate_three_sets
    base = ThreeSetEvaluation(
        diag=EvalSetSummary("diag", 0.5, 2, 1),
        regression=EvalSetSummary("regression", 0.5, 2, 1),
        holdout=EvalSetSummary("holdout", 0.5, 2, 1),
    )
    cand = ThreeSetEvaluation(
        diag=EvalSetSummary("diag", 1.0, 2, 2),
        regression=EvalSetSummary("regression", 1.0, 2, 2),
        holdout=EvalSetSummary("holdout", 1.0, 2, 2),
    )
    verdict = ThreeSetGate(ThreeSetGateConfig(min_diag_samples=2, min_regression_samples=2, min_holdout_samples=2)).evaluate_three_sets(base, cand)
    assert verdict.passed is True

    # G4 StrongLlmSlotConfig 3 级继承
    parent = StrongLlmSlotConfig(
        base_url="https://llm.internal/v1",
        model="parent-m",
        max_tokens=4096,
        diagnoser_max_tokens=8192,
        temperature=0.3,
        top_p=0.9,
        diagnoser_override=StrongLlmSlotConfig(base_url="https://llm.internal/v1", model="diag-m"),
        judge_override=StrongLlmSlotConfig(base_url="https://llm.internal/v1", model="judge-m"),
    )
    diag_eff = parent.for_role("diagnoser")
    judge_eff = parent.for_role("judge")
    assert diag_eff.max_tokens == 8192 and diag_eff.temperature == 0.3 and diag_eff.top_p == 0.9
    assert judge_eff.max_tokens == 4096 and judge_eff.temperature == 0.3 and judge_eff.top_p == 0.9

    # WebhookJobDispatcher 拒绝云元数据 SSRF
    with pytest.raises(ValueError):
        WebhookJobDispatcher(dispatch_url="http://169.254.169.254/latest/meta-data")

    # InProcessAsyncJobDispatcher 对接 FastAPI 触发/取消端点
    async def _run_dispatcher() -> None:
        started = asyncio.Event()

        async def _worker_fn(_job_id: str, _spec: JobDispatchSpec) -> None:
            started.set()
            await asyncio.sleep(5)

        dispatcher = InProcessAsyncJobDispatcher(handler=_worker_fn)
        app = FastAPI()
        app.include_router(
            create_evolve_admin_router(
                checkpoint_store=InMemoryCheckpointStore(),
                evolve_run_store=InMemoryEvolveRunStore(),
                admin_auth_dependency=lambda: {"username": "admin"},
                default_runtime_key="rt_disp",
                job_dispatcher=dispatcher,
            )
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="https://admin.internal",
        ) as client:
            trig = await client.post("/evolve/runs", json={"reason": "smoke"})
            assert trig.status_code in (200, 202), trig.text
            run_id = trig.json().get("evolveRunId") or trig.json().get("jobId")
            assert run_id
            await asyncio.wait_for(started.wait(), timeout=2.0)
            cancel = await client.post(f"/evolve/runs/{run_id}/cancel")
            assert cancel.status_code == 200, cancel.text
            assert cancel.json()["cancelled"] is True

    asyncio.run(_run_dispatcher())
