#!/usr/bin/env python3
"""TidaltoLabs/agent-kit v1.4.0 最小通用宿主适配样板（<= 200 LOC，严守 C101）。"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence

import httpx
from tidaltolabs.agent_core import ModeSpec, SurfaceSpec, ToolRiskLevel
from tidaltolabs.agent_core.checkpoint import HarnessBundle, ToolReplayFixture
from tidaltolabs.agent_evolve import (
    DEFAULT_HARD_RULES, BaseOfflineEvolveTarget, ControlPlaneClientConfig, EvolveEnvSettings,
    EvolveLlmClient, EvolveLlmRouter, EvolveStateStore, HostControlPlanePorts, HostStoragePorts,
    InMemoryArchiveStore, InMemoryEpochWorkspace, InMemoryEvolveStateStore, LlmSurgicalProposalGenerator,
    OfflineReplayProbeRunner, OfflineThreeSetEvaluator, ProbeLlmSlotConfig, RestCheckpointPublisher,
    RestEvolveStateStore, RestReviewFeedbackSyncer, RestStageReporter, RestTraceSource,
    RestTraceSourceConfig, StateStoreEpochState, StateStoreExperienceLibrary, StateStoreReviewSyncState,
    StateStoreTraceCursorStore, StateStoreTracePoolStore, StrongLlmSlotConfig, ThreeSetSplitResult,
    TraceCase, TraceCursorStore, TraceSourcePort, run_evolve_worker_cli,
)
from tidaltolabs.agent_llm import EvolveBudgetGuard

_DEFAULT_TOOLS = ("lookup_record",)
_DEFAULT_PROMPT = "通用助手指令：回答前先调用 lookup_record 获取上下文，严禁编造事实。"


class MinAnswerLengthRule:
    """自定义硬规则：拦截过短回复并短路跳过 Judge LLM。"""

    rule_id = "min_answer_length"

    def __init__(self, min_chars: int = 4) -> None:
        self._min_chars = min_chars

    def evaluate(self, *, case: TraceCase, reply: str, finish_reason: str | None = None) -> tuple[bool, str] | None:
        _ = (case, finish_reason)
        return (False, f"回复正文不足 {self._min_chars} 个字符") if len((reply or "").strip()) < self._min_chars else None


class GenericDomainRubricProvider:
    """自定义判别准则提供者（零诱导元词、零宿主业务硬编码）。"""

    def build_rubric(self, case: TraceCase) -> str:
        return f"核验回复是否围绕业务域 {case.domain} 完整作答且严格依据工具过程记录，不得臆造。"


def _build_dual_slot_router(
    settings: EvolveEnvSettings,
    budget_guard: EvolveBudgetGuard,
    *,
    http_client: httpx.AsyncClient | None = None,
    llm_clients: Mapping[str, EvolveLlmClient] | None = None,
) -> EvolveLlmRouter:
    """构造强/弱双槽位 `EvolveLlmRouter`（`probe` 弱槽位费用恒为 `0.0`）。"""
    strong_cfg = StrongLlmSlotConfig(
        base_url=settings.strong_llm_base_url, model=settings.strong_llm_model,
        api_key=settings.strong_llm_api_key, allow_insecure_http=settings.allow_insecure_http,
        prompt_usd_per_1m=2.0, completion_usd_per_1m=8.0,
    ) if settings.strong_llm_base_url and settings.strong_llm_model else None
    probe_cfg = ProbeLlmSlotConfig(
        base_url=settings.probe_llm_base_url, model=settings.probe_llm_model,
        api_key=settings.probe_llm_api_key, allow_insecure_http=settings.allow_insecure_http,
    ) if settings.probe_llm_base_url and settings.probe_llm_model else None
    return EvolveLlmRouter(
        strong_config=strong_cfg, probe_config=probe_cfg,
        budget_guard=budget_guard, clients=llm_clients, http_client=http_client,
    )


class MinimalHostEvolveAdapter:
    """最小通用宿主适配器：存储后端须经参数或 `EVOLVE_STATE_BACKEND` 显式选定。"""

    def __init__(
        self, *, runtime_key: str = "rt_minimal_host", state_backend: str | None = None,
        state_store: EvolveStateStore | None = None, trace_source: TraceSourcePort | None = None,
        replay_fixture: ToolReplayFixture | None = None, http_client: httpx.AsyncClient | None = None,
        llm_http_client: httpx.AsyncClient | None = None, llm_clients: Mapping[str, EvolveLlmClient] | None = None,
    ) -> None:
        self._runtime_key, self._state_backend, self._state_store = runtime_key, state_backend, state_store
        self._trace_source, self._replay_fixture = trace_source, replay_fixture or ToolReplayFixture(entries=())
        self._http_client, self._llm_http_client, self._llm_clients = http_client, llm_http_client, llm_clients

    @property
    def runtime_key(self) -> str:
        return self._runtime_key

    def _resolve_state_store(self, settings: EvolveEnvSettings) -> EvolveStateStore:
        if self._state_store is not None:
            return self._state_store
        backend = (self._state_backend or os.environ.get("EVOLVE_STATE_BACKEND", "")).strip().lower()
        if backend == "memory":
            return InMemoryEvolveStateStore()
        if backend == "rest":
            return RestEvolveStateStore(
                base_url=settings.control_plane_base_url, auth_mode=settings.auth_mode,
                auth_token=settings.auth_token, hmac_secret=settings.hmac_secret,
                hmac_key_id=settings.hmac_key_id, allow_insecure_http=settings.allow_insecure_http,
                client=self._http_client,
            )
        raise ValueError("必须显式指定 state_store 或 EVOLVE_STATE_BACKEND=memory|rest（禁止隐含默认）。")

    def build_storage_ports(self, settings: EvolveEnvSettings) -> HostStoragePorts:
        store, rk, ts = self._resolve_state_store(settings), settings.runtime_key, settings.tenant_scope
        return HostStoragePorts(
            cursor_store=StateStoreTraceCursorStore(store), pool_store=StateStoreTracePoolStore(store, rk, tenant_scope=ts),
            library=StateStoreExperienceLibrary(store, rk, tenant_scope=ts), archive_store=InMemoryArchiveStore(),
            workspace=InMemoryEpochWorkspace(rk, tenant_scope=ts, state_store=StateStoreEpochState(store, rk, tenant_scope=ts)),
            review_sync_state=StateStoreReviewSyncState(store, rk, tenant_scope=ts),
        )

    def build_trace_source(self, settings: EvolveEnvSettings, cursor_store: TraceCursorStore) -> TraceSourcePort:
        if self._trace_source is not None:
            return self._trace_source
        if not settings.trace_api_url:
            raise ValueError("必须配置 EVOLVE_TRACE_API_URL 或显式注入 trace_source。")
        cfg = RestTraceSourceConfig(
            base_url=settings.trace_api_url, runtime_key=settings.runtime_key, tenant_scope=settings.tenant_scope,
            auth_mode=settings.auth_mode, auth_token=settings.auth_token, hmac_secret=settings.hmac_secret,
            hmac_key_id=settings.hmac_key_id, allow_insecure_http=settings.allow_insecure_http,
        )
        return RestTraceSource(cfg, cursor_store=cursor_store, client=self._http_client)

    def build_target(
        self, settings: EvolveEnvSettings, *, split: ThreeSetSplitResult, llm_router: EvolveLlmRouter
    ) -> BaseOfflineEvolveTarget:
        async def _reply(bundle: HarnessBundle, case: TraceCase) -> tuple[str, str | None]:
            prompt = bundle.system_prompts.get("system_0", _DEFAULT_PROMPT)
            msgs = [{"role": "system", "content": prompt}, {"role": "user", "content": case.user_message}]
            res = await llm_router.complete("probe", msgs)
            return res.content, res.finish_reason

        evaluator = OfflineThreeSetEvaluator(
            llm_router=llm_router, reply_generator=_reply, rubric_provider=GenericDomainRubricProvider(),
            hard_rules=(*DEFAULT_HARD_RULES, MinAnswerLengthRule(min_chars=4)),
            regression_cases=split.regression, holdout_cases=split.holdout,
        )
        # 基于 BaseOfflineEvolveTarget（内置 OfflineReplayProbeRunner 只读桩+克隆录播）装配目标
        target = BaseOfflineEvolveTarget(
            runtime_key=settings.runtime_key, app_version="1.4.0", app_base_commit="minimal-base",
            mode_spec=ModeSpec(name="offline_probe", system_prompt=_DEFAULT_PROMPT),
            surface_spec=SurfaceSpec(
                runtime_key=settings.runtime_key, always_on_keys=("system_0",),
                read_allowlist=("surface/**",), editable_surface=("surface/**",),
                max_risk_ceiling=ToolRiskLevel.READ, leak_globs=("secrets/**",),
            ),
            base_bundle=HarnessBundle(
                system_prompts={"system_0": _DEFAULT_PROMPT},
                surface_paths=("surface/prompts/system_0.md",), tool_refs=_DEFAULT_TOOLS,
            ),
            tool_names=_DEFAULT_TOOLS, fixture=self._replay_fixture, on_miss="fail_closed",
            evaluate_fn=lambda b, dc: evaluator.evaluate_three_sets(b, diag_cases=dc),
        )
        assert isinstance(target.probe_runner, OfflineReplayProbeRunner)
        return target

    def build_proposal_generator(self, settings: EvolveEnvSettings, *, llm_router: EvolveLlmRouter) -> LlmSurgicalProposalGenerator:
        _ = settings
        return LlmSurgicalProposalGenerator(llm_router, target_prompt_key="system_0")

    def build_control_plane(self, settings: EvolveEnvSettings, *, storage: HostStoragePorts) -> HostControlPlanePorts:
        if not settings.control_plane_base_url:
            return HostControlPlanePorts()
        cp = ControlPlaneClientConfig(
            base_url=settings.control_plane_base_url, auth_mode=settings.auth_mode, auth_token=settings.auth_token,
            hmac_secret=settings.hmac_secret, hmac_key_id=settings.hmac_key_id,
            allow_insecure_http=settings.allow_insecure_http, default_upload_mode=settings.upload_mode,
        )
        return HostControlPlanePorts(
            checkpoint_publisher=RestCheckpointPublisher(cp, client=self._http_client),
            review_feedback_syncer=RestReviewFeedbackSyncer(
                cp, storage.library, runtime_key=settings.runtime_key, tenant_scope=settings.tenant_scope,
                state_store=storage.review_sync_state, client=self._http_client),
            reporter=RestStageReporter(
                base_url=settings.control_plane_base_url, auth_mode=settings.auth_mode, auth_token=settings.auth_token,
                hmac_secret=settings.hmac_secret, hmac_key_id=settings.hmac_key_id,
                allow_insecure_http=settings.allow_insecure_http, client=self._http_client),
        )


def main(argv: Sequence[str] | None = None) -> int:
    adapter = MinimalHostEvolveAdapter()
    return run_evolve_worker_cli(
        adapter, argv, default_upload_mode="multipart",
        llm_router_factory=lambda s, g: _build_dual_slot_router(s, g, http_client=adapter._llm_http_client, llm_clients=adapter._llm_clients),
    )


if __name__ == "__main__":
    raise SystemExit(main())
