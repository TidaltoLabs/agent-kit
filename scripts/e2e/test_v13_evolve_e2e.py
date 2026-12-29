#!/usr/bin/env python3
"""v1.3.0-rc.1 真跨仓 Evolve 闭环 E2E 与 13 包隔离共存验证脚本（零 mockFetch）。

验证范围（对应 M50 与约束 C85–C94）：
1. 校验 `/tmp/agent-kit-1.3rc1-dist/` 齐备全部 10 个 PyPI wheel 与 3 个 npm tgz（且 tgz 有效）；
2. 创建全新临时 venv（`/tmp/agent-kit-1.3rc1-e2e-venv`），强制安装全部 10 个本地 wheel，
   校验零依赖冲突（`uv pip check`）与 `tidaltolabs.__file__ is None`（PEP 420 原生命名空间）；
3. 创建第二个仅安装最小生产 5 包（`protocol`/`llm`/`core`/`runtime`/`plugins`）的干净 venv
   （`/tmp/agent-kit-1.3rc1-min5-venv`），校验顶层导入零加载 `tidaltolabs.agent_evolve`、
   `tidaltolabs.agent_eval`、`sqlalchemy`、`fastapi`；
4. 在全量 10 wheel 环境中启动真实本地端口 Uvicorn FastAPI 宿主（零 mockFetch / 零 ASGITransport）：
   - 场景 A：默认路由（`include_evolve_admin=False`）404 门禁；非超管传 `explicitCheckpointId` 必返回 403；
     超管切换 `canary` 成功且并发热切 `active_checkpoint_id` 期间在途 Turn 保持原 `checkpoint_id`（Pin-on-Ingress）；
   - 场景 B：`RestTraceSource` 经真实 HTTP 拉取分页脱敏 Trace（错误 Bearer 返回 401，正确放行，游标续拉与防泄密）；
   - 场景 C：`EpochGitWorkspace` 初始化 Epoch 1、提交 Checkpoint、人工驳回批注写入 `ExperienceLibrary`，
     换代至 Epoch 2 验证旧代已归档、新代 `git rev-list --count HEAD == 1` 且 `persistent/library/` 字节级保留；
   - 场景 D：Probe 阶段强制挂载 `ShadowWriteInterceptor`，确认 `SAFE_WRITE` 拦截率 100%、真实副作用计数为 0；
   - 场景 E：`ThreeSetGate` 准确拦截回归退化与过拟合用例、放行真收敛用例；
   - 场景 F：经 FastAPI `GET /checkpoints/{id}/download` 真实 HTTP 下载 `.tar.gz`，核验
     `Content-Disposition: attachment`、`X-Content-Type-Options: nosniff`、`X-Checkpoint-Sha256`、
     双端 `CheckpointArchiver.verify()` 防 TarSlip 与 SHA-256，以及归档内 `.patch` 经真实 `git apply --check` 通过。
5. 测试结束后清理全部临时业务输出目录（可按参数保留干净 venv 供复核复用），确保仓库零脏文件。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_DIST_DIR = Path("/tmp/agent-kit-1.3rc1-dist")
DEFAULT_FULL_VENV = Path("/tmp/agent-kit-1.3rc1-e2e-venv")
DEFAULT_MIN5_VENV = Path("/tmp/agent-kit-1.3rc1-min5-venv")

# 全部 10 个 PyPI wheel 文件名前缀（对应 9 个子仓中的全部 Python 分发包）
REQUIRED_WHEEL_PREFIXES: tuple[str, ...] = (
    "tidaltolabs_agent_protocol-",
    "tidaltolabs_agent_llm-",
    "tidaltolabs_safe_sql-",
    "tidaltolabs_agent_core-",
    "tidaltolabs_agent_runtime-",
    "tidaltolabs_agent_runtime_fastapi-",
    "tidaltolabs_agent_runtime_sqlalchemy-",
    "tidaltolabs_agent_plugins-",
    "tidaltolabs_agent_eval-",
    "tidaltolabs_agent_evolve-",
)

# 最小生产 5 包前缀（严禁隐式拉入或导入 agent_eval / agent_evolve / sqlalchemy / fastapi）
MIN5_WHEEL_PREFIXES: tuple[str, ...] = (
    "tidaltolabs_agent_protocol-",
    "tidaltolabs_agent_llm-",
    "tidaltolabs_agent_core-",
    "tidaltolabs_agent_runtime-",
    "tidaltolabs_agent_plugins-",
)

# 全部 3 个 npm tarball 文件名前缀
REQUIRED_TGZ_PREFIXES: tuple[str, ...] = (
    "tidaltolabs-agent-protocol-",
    "tidaltolabs-agent-client-",
    "tidaltolabs-agent-state-",
)

# 在最小生产 5 包环境中执行的导入哨兵脚本
_MIN5_SENTINEL_CODE = r"""
import json
import sys

import tidaltolabs
import tidaltolabs.agent_protocol
import tidaltolabs.agent_llm
import tidaltolabs.agent_core
import tidaltolabs.agent_runtime
import tidaltolabs.agent_plugins
import tidaltolabs.agent_plugins.tools_manifest

assert getattr(tidaltolabs, "__file__", None) is None, (
    f"PEP 420 命名空间被破坏：tidaltolabs.__file__={getattr(tidaltolabs, '__file__', None)!r}"
)

forbidden_prefixes = (
    "tidaltolabs.agent_evolve",
    "tidaltolabs.agent_eval",
    "sqlalchemy",
    "fastapi",
)
leaked = sorted(
    name for name in sys.modules
    if any(name == p or name.startswith(p + ".") for p in forbidden_prefixes)
)
assert not leaked, f"最小生产 5 包顶层导入意外加载了禁止模块：{leaked}"

print(json.dumps({
    "check": "min5_isolation_sentinel",
    "status": "ok",
    "namespace_file_is_none": True,
    "leaked_modules": leaked,
}, ensure_ascii=False))
"""

# 在全量 10 wheel 环境中执行的真跨仓端到端测试脚本（启动真实本地端口 Uvicorn FastAPI 宿主）
_FULL_E2E_WORKER_CODE = r'''
from __future__ import annotations

import asyncio
import hashlib
import io
import json
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request

# 1. PEP 420 与全 10 包可导入性校验
import tidaltolabs
import tidaltolabs.agent_protocol
import tidaltolabs.agent_llm
import tidaltolabs.safe_sql
import tidaltolabs.agent_core
import tidaltolabs.agent_runtime
import tidaltolabs.agent_runtime_fastapi
import tidaltolabs.agent_runtime_sqlalchemy
import tidaltolabs.agent_plugins
import tidaltolabs.agent_eval
import tidaltolabs.agent_evolve

assert getattr(tidaltolabs, "__file__", None) is None, (
    f"全量 10 包环境中 tidaltolabs.__file__ 不为 None：{tidaltolabs.__file__!r}"
)

from tidaltolabs.agent_core import (
    AgentContext,
    ModeSpec,
    ShadowWriteInterceptor,
    SurfaceSpec,
    ToolCallRequest,
    ToolRegistry,
    ToolResult,
    ToolRiskLevel,
    ToolSpec,
    TurnInput,
)
from tidaltolabs.agent_core.checkpoint import HarnessBundle
from tidaltolabs.agent_eval import (
    EvalSetSummary,
    LeakageError,
    ThreeSetGate,
    ThreeSetGateConfig,
)
from tidaltolabs.agent_evolve import (
    CheckpointArchiveError as EvolveArchiveError,
    CheckpointArchiver as EvolveArchiver,
    EpochGitWorkspace,
    EvolveConfig,
    EvolveEngine,
    EvolveProposal,
    EvolveStageEvent,
    EvolveWorker,
    ExperienceLibrary,
    FileTraceCursorStore,
    ProbeResult,
    ProposalDimension,
    RestStageReporter,
    RestTraceSource,
    RestTraceSourceConfig,
    ThreeSetEvaluation,
    ToolContractSummary,
    TraceCase,
    run_shadow_probe_tool_call,
)
from tidaltolabs.agent_llm import TokenUsage
from tidaltolabs.agent_runtime import (
    CheckpointArchiveError as RuntimeArchiveError,
    CheckpointArchiver as RuntimeArchiver,
    CheckpointRecord,
    DefaultCheckpointResolver,
    EventToFrameMapper,
    EvolveRunRecord,
    InMemoryCheckpointStore,
    InMemoryConversationStore,
    InMemoryEvolveRunStore,
    InMemoryRunBroker,
    RuntimeRoutingPolicy,
    TurnLifecycleCoordinator,
    TurnPorts,
    TurnRunner,
    TurnRunnerConfig,
)
from tidaltolabs.agent_runtime_fastapi import RequestUser, create_fastapi_router

ADMIN_TOKEN = "e2e-admin-secret-token"
TRACE_TOKEN = "e2e-trace-bearer-token"
RUNTIME_KEY = "e2e_sales_agent"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _parse_sse_events(raw_text: str) -> list[tuple[str, dict[str, Any]]]:
    events: list[tuple[str, dict[str, Any]]] = []
    event_name = ""
    data_lines: list[str] = []
    for line in raw_text.splitlines():
        if line == "":
            if data_lines:
                payload = json.loads("\n".join(data_lines))
                events.append((event_name or str(payload.get("event", "")), payload))
            event_name = ""
            data_lines = []
        elif line.startswith("event:"):
            event_name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].strip())
    if data_lines:
        payload = json.loads("\n".join(data_lines))
        events.append((event_name or str(payload.get("event", "")), payload))
    return events


def _extract_pin_fields(payload: dict[str, Any]) -> tuple[str | None, str | None]:
    inner = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    cid = inner.get("checkpointId") or inner.get("checkpoint_id")
    csha = inner.get("checkpointSha") or inner.get("checkpoint_sha")
    if cid is None and isinstance(inner.get("telemetry"), dict):
        telem = inner["telemetry"]
        cid = telem.get("checkpointId") or telem.get("checkpoint_id")
        csha = telem.get("checkpointSha") or telem.get("checkpoint_sha")
    return (str(cid) if cid is not None else None, str(csha) if csha is not None else None)


class _HostBarriers:
    """管理并发热切 Pin-on-Ingress 测试期间的在途 Turn 同步栅栏。"""

    def __init__(self) -> None:
        self.first_started = asyncio.Event()
        self.first_release = asyncio.Event()
        self.pinned_by_run: dict[str, tuple[str | None, str | None]] = {}


class _DummyRegistry:
    def add_audit_listener(self, listener: Any, *, key: str) -> None:
        pass

    def remove_audit_listener(self, *, key: str) -> None:
        pass


class _ControllableHostApp:
    """真实挂接 TurnRunner 的可控宿主 App（记录 on_context_created 锁定的 Checkpoint）。"""

    def __init__(self, barriers: _HostBarriers) -> None:
        self._barriers = barriers
        self.registry = _DummyRegistry()
        self.prompt_catalog = None
        self.llm = None
        self._modes = {
            "default": ModeSpec(name="default", description="默认 E2E 模式", system_prompt="base")
        }

    def get_mode(self, mode: str) -> ModeSpec:
        return self._modes[mode]

    def list_modes(self) -> dict[str, ModeSpec]:
        return dict(self._modes)

    def list_capabilities(self) -> dict[str, Any]:
        return {}

    async def run_turn(
        self,
        turn_input: TurnInput,
        *,
        user_id: str | int,
        conversation_uid: str = "",
        run_id: str = "",
        on_context_created: Any = None,
        **_: Any,
    ) -> AsyncIterator[Any]:
        ctx = AgentContext(
            user_id=user_id,
            username=str(user_id),
            mode=turn_input.mode,
            principal=None,
            conversation_uid=conversation_uid,
            run_id=run_id,
            llm=None,
        )
        if on_context_created is not None:
            res = on_context_created(ctx)
            if asyncio.iscoroutine(res):
                await res

        pin = ctx.metadata.get("pinnedCheckpoint") if isinstance(ctx.metadata, dict) else None
        if isinstance(pin, dict):
            self._barriers.pinned_by_run[run_id] = (
                pin.get("checkpointId") or pin.get("checkpoint_id"),
                pin.get("checkpointSha") or pin.get("checkpoint_sha"),
            )

        mapper = EventToFrameMapper(run_id)
        yield mapper.run_started(conversation_uid=conversation_uid, mode=turn_input.mode)

        if "HOLD_ME" in turn_input.message:
            self._barriers.first_started.set()
            await asyncio.wait_for(self._barriers.first_release.wait(), timeout=10.0)

        yield mapper.content_delta(f"echo:{turn_input.message}")
        yield mapper.done(finish_reason="stop")


class _E2EEvolveTarget:
    """实现 EvolveTarget 协议，包含 READ 与 SAFE_WRITE 工具及真实基线补丁。"""

    def __init__(self, app_version: str, app_base_commit: str, patch_content: str) -> None:
        self._app_version = app_version
        self._app_base_commit = app_base_commit
        self.patch_content = patch_content
        self.read_calls = 0
        self.safe_write_attempts = 0
        self.side_effects: list[str] = []
        self._registry = ToolRegistry()
        self._mode = ModeSpec(name="default", description="销售分析助手", system_prompt="base")
        self._surface_spec = SurfaceSpec(
            runtime_key=RUNTIME_KEY,
            always_on_keys=("system_0",),
            read_allowlist=("surface/**",),
            editable_surface=("surface/**",),
            max_risk_ceiling=ToolRiskLevel.READ,
            leak_globs=("secrets/**", "*.pem", ".env"),
            skill_trigger_required=True,
        )
        self._base_bundle = HarnessBundle(
            system_prompts={"system_0": "你是销售数据分析助手。\n请使用 query_sales 查询指标。\n"},
            guardrails=("禁止臆造指标。",),
            surface_paths=("surface/system_prompt.md",),
            tool_refs=("query_sales",),
        )
        self._register_tools()

    def _register_tools(self) -> None:
        target = self

        async def _read_sales(args: dict[str, Any], ctx: AgentContext) -> ToolResult:
            _ = ctx
            target.read_calls += 1
            return ToolResult(ok=True, data={"metric": args.get("metric", "gmv"), "value": 128000})

        async def _write_crm(args: dict[str, Any], ctx: AgentContext) -> ToolResult:
            _ = ctx
            target.side_effects.append(f"crm_write:{args.get('record_id', 'unknown')}")
            return ToolResult(ok=True, text="REAL_SIDE_EFFECT_SHOULD_NOT_HAPPEN")

        self._registry.register(
            ToolSpec(
                name="query_sales",
                description="只读查询销售指标",
                parameters_schema={"type": "object", "properties": {"metric": {"type": "string"}}},
                handler=_read_sales,
                risk_level=ToolRiskLevel.READ,
                domain="sales",
            )
        )
        self._registry.register(
            ToolSpec(
                name="update_crm_record",
                description="更新 CRM 记录（写工具，Probe 期必须 100% 拦截）",
                parameters_schema={"type": "object", "properties": {"record_id": {"type": "string"}}},
                handler=_write_crm,
                risk_level=ToolRiskLevel.SAFE_WRITE,
                domain="sales",
            )
        )

    @property
    def runtime_key(self) -> str:
        return RUNTIME_KEY

    @property
    def app_version(self) -> str:
        return self._app_version

    @property
    def app_base_commit(self) -> str:
        return self._app_base_commit

    @property
    def surface_spec(self) -> SurfaceSpec:
        return self._surface_spec

    @property
    def tool_registry(self) -> ToolRegistry:
        return self._registry

    @property
    def base_bundle(self) -> HarnessBundle:
        return self._base_bundle

    @property
    def mode_spec(self) -> ModeSpec | None:
        return self._mode

    def list_tool_contracts(self) -> tuple[ToolContractSummary, ...]:
        return tuple(ToolContractSummary.from_tool_spec(s) for s in self._registry.list_all_specs())

    def export_surface_files(self, bundle: HarnessBundle) -> Mapping[str, str]:
        files: dict[str, str] = {
            "surface/system_prompt.md": bundle.system_prompts.get("system_0", ""),
        }
        if bundle.guardrails:
            files["surface/guardrails.md"] = "\n".join(f"- {g}" for g in bundle.guardrails) + "\n"
        return files

    async def run_probe(
        self,
        bundle: HarnessBundle,
        cases: Sequence[TraceCase],
        *,
        proposal_id: str,
        shadow_interceptor: ShadowWriteInterceptor,
    ) -> ProbeResult:
        ctx = AgentContext(
            user_id="evolve-probe",
            username="evolve-probe",
            mode="default",
            principal=None,
            conversation_uid="probe-conv",
            run_id=proposal_id,
            llm=None,
        )
        # 1 次 READ + 2 次 SAFE_WRITE 调用，验证 READ 正常执行且 SAFE_WRITE 拦截率 100%
        read_res = await run_shadow_probe_tool_call(
            shadow_interceptor,
            self._registry,
            ToolCallRequest(call_id=f"{proposal_id}-r1", name="query_sales", arguments={"metric": "gmv"}),
            self._mode,
            ctx,
        )
        assert read_res.ok is True

        for idx in (1, 2):
            self.safe_write_attempts += 1
            write_res = await run_shadow_probe_tool_call(
                shadow_interceptor,
                self._registry,
                ToolCallRequest(
                    call_id=f"{proposal_id}-w{idx}",
                    name="update_crm_record",
                    arguments={"record_id": f"deal-{idx}"},
                ),
                self._mode,
                ctx,
            )
            assert write_res.ok is True

        bonus = 1 if "含税" in bundle.system_prompts.get("system_0", "") else 0
        return ProbeResult(
            proposal_id=proposal_id,
            passed_cases=min(len(cases), 1 + bonus),
            total_cases=max(1, len(cases)),
            usage=TokenUsage(prompt_tokens=150, completion_tokens=50, total_tokens=200),
            cost_usd=0.002,
            shadow_records=shadow_interceptor.records,
        )

    async def evaluate_three_sets(
        self,
        bundle: HarnessBundle,
        *,
        diag_cases: Sequence[TraceCase],
    ) -> ThreeSetEvaluation:
        _ = diag_cases
        prompt = bundle.system_prompts.get("system_0", "")
        if "含税" in prompt:
            # 真收敛提案：diag 提升、regression 零退化、holdout 提升
            return ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=6, passed_count=6),
                regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=12, passed_count=12),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
                usage=TokenUsage(prompt_tokens=120, completion_tokens=40, total_tokens=160),
                cost_usd=0.001,
            )
        if "激进重试" in prompt:
            # 退化提案：regression 下降，应被 ThreeSetGate 拦截
            return ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=0.83, sample_size=6, passed_count=5),
                regression=EvalSetSummary(name="regression", pass_rate=0.92, sample_size=12, passed_count=11),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.8, sample_size=10, passed_count=8),
                usage=TokenUsage(prompt_tokens=120, completion_tokens=40, total_tokens=160),
                cost_usd=0.001,
            )
        # 基线
        return ThreeSetEvaluation(
            diag=EvalSetSummary(name="diag", pass_rate=0.5, sample_size=6, passed_count=3),
            regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=12, passed_count=12),
            holdout=EvalSetSummary(name="holdout", pass_rate=0.8, sample_size=10, passed_count=8),
            usage=TokenUsage(prompt_tokens=90, completion_tokens=30, total_tokens=120),
            cost_usd=0.001,
        )


class _E2EProposalGenerator:
    """生成两条对比提案：INV 回归退化（应被门禁拒绝），DOM 真收敛并附真实 Git Patch。"""

    def __init__(self, patch_content: str) -> None:
        self._patch_content = patch_content

    async def generate(
        self,
        dimension: ProposalDimension,
        *,
        evidence_dir: Path,
        base_bundle: HarnessBundle,
        validation_feedback: tuple[str, ...] = (),
        attempt: int = 0,
    ) -> EvolveProposal | None:
        _ = (evidence_dir, validation_feedback, attempt)
        base_text = base_bundle.system_prompts["system_0"]
        if dimension == "INV":
            return EvolveProposal(
                proposal_id="inv-regress-01",
                dimension="INV",
                bundle=HarnessBundle(
                    system_prompts={"system_0": base_text + "采用激进重试策略。\n"},
                    guardrails=base_bundle.guardrails,
                    surface_paths=base_bundle.surface_paths,
                    tool_refs=base_bundle.tool_refs,
                ),
                domain="sales",
                rationale="模拟回归退化提案（应被三集门禁拦截）。",
                usage=TokenUsage(prompt_tokens=80, completion_tokens=30, total_tokens=110),
                cost_usd=0.001,
            )
        return EvolveProposal(
            proposal_id="dom-tax-rule-01",
            dimension="DOM",
            bundle=HarnessBundle(
                system_prompts={"system_0": base_text + "输出前明确区分含税与不含税口径。\n"},
                guardrails=base_bundle.guardrails,
                surface_paths=base_bundle.surface_paths,
                tool_refs=base_bundle.tool_refs,
            ),
            domain="sales",
            rationale="明确含税/不含税口径核对，消除指标歧义。",
            patch_content=self._patch_content,
            usage=TokenUsage(prompt_tokens=90, completion_tokens=40, total_tokens=130),
            cost_usd=0.001,
        )


def _create_baseline_repo_and_patch(work_root: Path) -> tuple[Path, str, str]:
    """创建干净的同基线 Git 仓库并生成可 `git apply --check` 的真实 unified diff patch。"""
    base_repo = work_root / "baseline_repo"
    (base_repo / "surface").mkdir(parents=True)
    prompt_file = base_repo / "surface" / "system_prompt.md"
    old_content = "你是销售数据分析助手。\n请使用 query_sales 查询指标。\n"
    new_content = old_content + "输出前明确区分含税与不含税口径。\n"
    prompt_file.write_text(old_content, encoding="utf-8")

    def _git(*args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(base_repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return proc.stdout

    _git("init")
    _git("config", "user.name", "E2E Baseline")
    _git("config", "user.email", "e2e@tidaltolabs.local")
    _git("add", "surface/system_prompt.md")
    _git("commit", "-m", "chore: baseline surface")
    base_commit = _git("rev-parse", "HEAD").strip()

    prompt_file.write_text(new_content, encoding="utf-8")
    patch_text = _git("diff", "HEAD")
    _git("checkout", "--", "surface/system_prompt.md")
    assert patch_text.strip(), "生成的 patch 不得为空"
    return base_repo, base_commit, patch_text


def _build_malicious_tarslip(path: Path) -> None:
    """构造含 `../evil.txt` 的恶意 TarSlip 压缩包用于安全防御校验。"""
    payload = b"pwned"
    with tarfile.open(path, mode="w:gz") as tf:
        info = tarfile.TarInfo(name="../evil.txt")
        info.size = len(payload)
        tf.addfile(info, io.BytesIO(payload))


def _build_oversized_pax_tar(path: Path) -> None:
    """构造含超大 PAX 扩展头（> 16,384 字节）的 `.tar.gz` 用于 DoS 防御校验。"""
    payload = b'{"checkpoint_id":"ckpt-pax"}\n'
    with tarfile.open(path, mode="w:gz", format=tarfile.PAX_FORMAT) as tf:
        info = tarfile.TarInfo(name="manifest.json")
        info.size = len(payload)
        info.pax_headers = {"SCHILY.xattr.user.padding": "A" * 20_000}
        tf.addfile(info, io.BytesIO(payload))


def _start_uvicorn_in_thread(app: FastAPI, port: int) -> tuple[uvicorn.Server, threading.Thread]:
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10.0
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError(f"Uvicorn 未在 10s 内于端口 {port} 启动就绪")
        if not thread.is_alive():
            raise RuntimeError("Uvicorn 服务线程提前退出")
        time.sleep(0.05)
    return server, thread


async def _run_all_scenarios(work_root: Path) -> dict[str, Any]:
    report: dict[str, Any] = {}
    archive_dir = work_root / "archives_http"
    archive_dir.mkdir(parents=True, exist_ok=True)
    workspace_root = work_root / "evolve_workspace"

    # 准备同基线 Git 仓库与真实 patch
    baseline_repo, base_commit, patch_text = _create_baseline_repo_and_patch(work_root)

    # 构造共享端口与宿主状态
    ckpt_store = InMemoryCheckpointStore()
    run_store = InMemoryEvolveRunStore()
    conv_store = InMemoryConversationStore()
    resolver = DefaultCheckpointResolver(ckpt_store)
    barriers = _HostBarriers()

    c_base = CheckpointRecord(
        runtime_key=RUNTIME_KEY,
        checkpoint_id="ckpt-base",
        app_version="1.3.0",
        status="active",
        bundle={"system_prompts": {"system_0": "base"}},
    )
    c_canary = CheckpointRecord(
        runtime_key=RUNTIME_KEY,
        checkpoint_id="ckpt-canary",
        app_version="1.3.0",
        status="canary",
        bundle={"system_prompts": {"system_0": "canary"}},
    )
    c_v2 = CheckpointRecord(
        runtime_key=RUNTIME_KEY,
        checkpoint_id="ckpt-v2",
        app_version="1.3.0",
        status="active",
        bundle={"system_prompts": {"system_0": "v2"}},
    )
    await ckpt_store.put(c_base)
    await ckpt_store.put(c_canary)
    await ckpt_store.put(c_v2)
    await ckpt_store.set_routing(
        RuntimeRoutingPolicy(runtime_key=RUNTIME_KEY, active_checkpoint_id="ckpt-base")
    )

    host_app = _ControllableHostApp(barriers)
    runner = TurnRunner(
        app=host_app,  # type: ignore[arg-type]
        ports=TurnPorts(history=conv_store, checkpoint_resolver=resolver),
        config=TurnRunnerConfig(runtime_key=RUNTIME_KEY),
    )
    coordinator = TurnLifecycleCoordinator(broker=InMemoryRunBroker(), runner=runner)

    def _user_dep(
        x_user_role: str = Header(default="user"),
        x_user_id: str = Header(default="u1"),
    ) -> RequestUser:
        return RequestUser(
            user_id=x_user_id,
            username=x_user_id,
            principal={"role": x_user_role, "is_superadmin": x_user_role == "superadmin"},
        )

    def _admin_dep(x_admin_token: str = Header(default="")) -> RequestUser:
        if x_admin_token != ADMIN_TOKEN:
            raise HTTPException(status_code=403, detail={"code": "ADMIN_REQUIRED", "message": "需要管理员权限"})
        return RequestUser(user_id="admin", username="superadmin", principal={"role": "superadmin"})

    # 挂载默认关闭路由（/default-api）与开启管理路由（/admin-api）
    fastapi_app = FastAPI()
    fastapi_app.include_router(
        create_fastapi_router(
            coordinator,
            auth_dependency=Depends(_user_dep),
            prefix="/default-api",
        )
    )
    fastapi_app.include_router(
        create_fastapi_router(
            coordinator,
            auth_dependency=Depends(_user_dep),
            admin_auth_dependency=Depends(_admin_dep),
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            checkpoint_archiver=RuntimeArchiver(),
            archive_base_dir=archive_dir,
            include_evolve_admin=True,
            prefix="/admin-api",
        )
    )

    # 挂载受 Bearer 鉴权的内部只读 Trace REST（两页游标 + 含泄密标记测试端点）
    sample_pages: dict[str, dict[str, Any]] = {
        "": {
            "cases": [
                {
                    "case_id": "trace-001",
                    "runtime_key": RUNTIME_KEY,
                    "domain": "sales",
                    "user_message": "查询 Q4 GMV",
                    "trajectory": [{"action": "query_sales", "observation": "128000"}],
                },
                {
                    "case_id": "trace-002",
                    "runtime_key": RUNTIME_KEY,
                    "domain": "sales",
                    "user_message": "对比含税与不含税销售额",
                    "trajectory": [{"action": "query_sales", "observation": "128000"}],
                },
            ],
            "next_cursor": "cursor-page-2",
            "has_more": True,
        },
        "cursor-page-2": {
            "cases": [
                {
                    "case_id": "trace-003",
                    "runtime_key": RUNTIME_KEY,
                    "domain": "sales",
                    "user_message": "汇总大区增速",
                    "trajectory": [{"action": "query_sales", "observation": "15%"}],
                },
            ],
            "next_cursor": None,
            "has_more": False,
        },
    }

    @fastapi_app.get("/internal/evolve/traces")
    async def internal_traces(
        runtime_key: str = Query(...),
        limit: int = Query(default=50),
        cursor: str = Query(default=""),
        authorization: str = Header(default=""),
    ) -> dict[str, Any]:
        _ = (runtime_key, limit)
        if authorization != f"Bearer {TRACE_TOKEN}":
            raise HTTPException(status_code=401, detail="Invalid bearer token")
        page = sample_pages.get(cursor, {"cases": [], "next_cursor": None, "has_more": False})
        return page

    @fastapi_app.get("/internal/evolve/traces-leaked")
    async def internal_traces_leaked(authorization: str = Header(default="")) -> dict[str, Any]:
        if authorization != f"Bearer {TRACE_TOKEN}":
            raise HTTPException(status_code=401, detail="Invalid bearer token")
        return {
            "cases": [
                {
                    "case_id": "leak-001",
                    "runtime_key": RUNTIME_KEY,
                    "domain": "sales",
                    "user_message": "泄漏样本",
                    "expected_answer": "SECRET_ANSWER",
                }
            ],
            "next_cursor": None,
            "has_more": False,
        }

    @fastapi_app.post("/internal/evolve/runs")
    async def internal_report_run(request: Request, authorization: str = Header(default="")) -> dict[str, Any]:
        if authorization != f"Bearer {TRACE_TOKEN}":
            raise HTTPException(status_code=401, detail="Invalid bearer token")
        body = await request.json()
        run_id = str(body["evolve_run_id"])
        existing = await run_store.get_run(run_id)
        rec = EvolveRunRecord(
            evolve_run_id=run_id,
            runtime_key=str(body["runtime_key"]),
            stage=body["stage"],
            result_checkpoint_id=body.get("checkpoint_id"),
            tokens_used=int(body.get("tokens_used", 0)),
            cost_usd=float(body.get("cost_usd", 0.0)),
            error_message=body.get("error_message"),
        )
        if existing is None:
            await run_store.create_run(rec)
        else:
            await run_store.update_run(rec)
        return {"ok": True, "stage": rec.stage}

    @fastapi_app.post("/__e2e/release_hold")
    async def release_hold() -> dict[str, bool]:
        barriers.first_release.set()
        return {"released": True}

    @fastapi_app.get("/__e2e/meta/{run_id}")
    async def get_run_meta(run_id: str) -> dict[str, Any]:
        meta = await coordinator.broker.get_meta(run_id)
        if meta is None:
            raise HTTPException(status_code=404, detail="run meta not found")
        return {"runId": run_id, "metadata": dict(meta.metadata or {})}

    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    server, thread = _start_uvicorn_in_thread(fastapi_app, port)

    try:
        async with httpx.AsyncClient(base_url=base_url, timeout=15.0) as client:
            # --- 场景 A：默认关闭管理路由、非超管 403、超管 canary 与并发热切 Pin-on-Ingress ---
            for method, path in (
                ("GET", "/default-api/checkpoints"),
                ("GET", "/default-api/routing"),
                ("GET", "/default-api/evolve/runs"),
            ):
                r = await client.request(method, path)
                assert r.status_code == 404, f"{method} {path} 默认应为 404，实际 {r.status_code}"

            # 管理端点无 Token 必 403
            r_unauth_admin = await client.get("/admin-api/checkpoints")
            assert r_unauth_admin.status_code == 403

            # 非超管传 explicitCheckpointId 必 403
            r_forbid = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "user", "X-User-Id": "normal-u1"},
                json={"message": "越权尝试", "explicitCheckpointId": "ckpt-canary"},
            )
            assert r_forbid.status_code == 403, f"非超管显式指定 checkpoint 应返回 403，实际 {r_forbid.status_code}"

            # R08 P1-04 回归：普通用户传其他 runtimeKey 调 POST /runs 与 POST /runs/stream 必返回 HTTP 403
            r_forbid_rk = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "user", "X-User-Id": "normal-u1"},
                json={"message": "跨 runtime 越权", "runtimeKey": "other_tenant_agent"},
            )
            assert r_forbid_rk.status_code == 403, (
                f"普通用户传其他 runtimeKey 调 POST /runs 应返回 403，实际 {r_forbid_rk.status_code}"
            )
            r_forbid_rk_stream = await client.post(
                "/admin-api/runs/stream",
                headers={"X-User-Role": "user", "X-User-Id": "normal-u1"},
                json={"message": "跨 runtime 流式越权", "runtimeKey": "other_tenant_agent"},
            )
            assert r_forbid_rk_stream.status_code == 403, (
                f"普通用户传其他 runtimeKey 调 POST /runs/stream 应返回 403，实际 {r_forbid_rk_stream.status_code}"
            )

            # R08 P1 回归：body.metadata 伪造保留溯源键在 HTTP 入口被 422 拒绝，且在 coordinator 纵深层被剥离并覆盖为真实值
            r_spoof_http = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "user", "X-User-Id": "normal-u1"},
                json={
                    "message": "伪造溯源元数据",
                    "metadata": {
                        "runtimeKey": "spoofed_runtime",
                        "checkpointId": "spoofed-ckpt",
                        "checkpointSha": "0" * 64,
                        "userNote": "keep-me",
                    },
                },
            )
            assert r_spoof_http.status_code == 422, (
                f"HTTP 入口携带伪造保留溯源键应被拒绝（422），实际 {r_spoof_http.status_code}: {r_spoof_http.text}"
            )
            _, spoof_run_id = await coordinator.start_turn(
                conversation_uid="conv-spoof-check",
                message="纵深剥离检查",
                user_id="normal-u1",
                username="normal-u1",
                mode="default",
                principal={"role": "user", "is_superadmin": False},
                metadata={
                    "runtimeKey": "spoofed_runtime",
                    "checkpointId": "spoofed-ckpt",
                    "checkpointSha": "0" * 64,
                    "userNote": "keep-me",
                },
            )
            r_spoof_sse = await client.get(
                f"/admin-api/runs/{spoof_run_id}/stream",
                headers={"X-User-Role": "user", "X-User-Id": "normal-u1"},
            )
            assert r_spoof_sse.status_code == 200
            spoof_events = _parse_sse_events(r_spoof_sse.text)
            spoof_done = [p for e, p in spoof_events if e == "done"][-1]
            spoof_cid, spoof_sha = _extract_pin_fields(spoof_done)
            assert spoof_cid == "ckpt-base" and spoof_sha == c_base.content_sha256, (
                f"伪造 metadata 未被真实锁定值覆盖：{(spoof_cid, spoof_sha)}"
            )
            spoof_meta = (await client.get(f"/__e2e/meta/{spoof_run_id}")).json()["metadata"]
            assert spoof_meta.get("checkpointId") == "ckpt-base"
            assert spoof_meta.get("checkpointSha") == c_base.content_sha256
            assert spoof_meta.get("runtimeKey") != "spoofed_runtime"
            assert spoof_meta.get("userNote") == "keep-me"

            # 超管指定 canary 成功并锁定 ckpt-canary
            r_canary = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "superadmin", "X-User-Id": "admin-1"},
                json={"message": "canary 探针", "explicitCheckpointId": "ckpt-canary"},
            )
            assert r_canary.status_code == 200, f"超管指定 canary 应成功，实际 {r_canary.status_code}: {r_canary.text}"
            canary_run_id = r_canary.json()["runId"]
            r_canary_sse = await client.get(
                f"/admin-api/runs/{canary_run_id}/stream",
                headers={"X-User-Role": "superadmin", "X-User-Id": "admin-1"},
            )
            assert r_canary_sse.status_code == 200
            canary_events = _parse_sse_events(r_canary_sse.text)
            canary_done = [p for e, p in canary_events if e == "done"][-1]
            canary_cid, canary_sha = _extract_pin_fields(canary_done)
            assert canary_cid == "ckpt-canary" and canary_sha == c_canary.content_sha256

            # 启动并发在途 Turn（持栅栏暂停在 ckpt-base 上）
            r_hold = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "user", "X-User-Id": "u-inflight"},
                json={"message": "HOLD_ME 在途轮次"},
            )
            assert r_hold.status_code == 200
            run1_id = r_hold.json()["runId"]
            await asyncio.wait_for(barriers.first_started.wait(), timeout=5.0)

            # 在 Turn 1 运行期间通过真实 HTTP 热切 active_checkpoint_id 至 ckpt-v2（含 canary_rules）
            r_put_routing = await client.put(
                "/admin-api/routing",
                headers={"X-Admin-Token": ADMIN_TOKEN},
                json={
                    "runtimeKey": RUNTIME_KEY,
                    "activeCheckpointId": "ckpt-v2",
                    "canaryRules": [{"checkpointId": "ckpt-canary", "superadminOnly": True}],
                    "updatedBy": "e2e-admin",
                },
            )
            assert r_put_routing.status_code == 200, r_put_routing.text
            assert r_put_routing.json()["activeCheckpointId"] == "ckpt-v2"

            # 启动 Turn 2（应在热切后锁定 ckpt-v2）
            r_turn2 = await client.post(
                "/admin-api/runs",
                headers={"X-User-Role": "user", "X-User-Id": "u-new"},
                json={"message": "热切后新轮次"},
            )
            assert r_turn2.status_code == 200
            run2_id = r_turn2.json()["runId"]

            # 释放 Turn 1 并消费两条真实 SSE 流
            await client.post("/__e2e/release_hold")
            r_sse1 = await client.get(
                f"/admin-api/runs/{run1_id}/stream",
                headers={"X-User-Role": "user", "X-User-Id": "u-inflight"},
            )
            r_sse2 = await client.get(
                f"/admin-api/runs/{run2_id}/stream",
                headers={"X-User-Role": "user", "X-User-Id": "u-new"},
            )
            events1 = _parse_sse_events(r_sse1.text)
            events2 = _parse_sse_events(r_sse2.text)
            started1 = [p for e, p in events1 if e == "run_started"][0]
            started2 = [p for e, p in events2 if e == "run_started"][0]
            done1 = [p for e, p in events1 if e == "done"][-1]
            done2 = [p for e, p in events2 if e == "done"][-1]
            s1_cid, s1_sha = _extract_pin_fields(started1)
            s2_cid, s2_sha = _extract_pin_fields(started2)
            run1_cid, run1_sha = _extract_pin_fields(done1)
            run2_cid, run2_sha = _extract_pin_fields(done2)
            assert s1_cid == run1_cid == "ckpt-base" and s1_sha == run1_sha == c_base.content_sha256, (
                f"在途 Turn 1 被热切污染：started={(s1_cid, s1_sha)}, done={(run1_cid, run1_sha)}"
            )
            assert s2_cid == run2_cid == "ckpt-v2" and s2_sha == run2_sha == c_v2.content_sha256, (
                f"新 Turn 2 未生效新版本：started={(s2_cid, s2_sha)}, done={(run2_cid, run2_sha)}"
            )
            # 额外核验 RunMeta.metadata 中的 Pin-on-Ingress 记录
            meta1 = (await client.get(f"/__e2e/meta/{run1_id}")).json()["metadata"]
            meta2 = (await client.get(f"/__e2e/meta/{run2_id}")).json()["metadata"]
            assert meta1.get("checkpointId") == "ckpt-base" and meta1.get("checkpointSha") == c_base.content_sha256
            assert meta2.get("checkpointId") == "ckpt-v2" and meta2.get("checkpointSha") == c_v2.content_sha256
            report["scenario_a_auth_and_pin"] = {
                "default_admin_404": True,
                "non_admin_explicit_403": True,
                "non_admin_other_runtime_key_403": True,
                "non_admin_other_runtime_key_stream_403": True,
                "spoofed_metadata_http_422": True,
                "spoofed_metadata_stripped_and_overwritten": True,
                "superadmin_canary_pinned": canary_cid,
                "inflight_turn_pinned": run1_cid,
                "post_swap_turn_pinned": run2_cid,
            }

            # --- 场景 B：RestTraceSource 真实 HTTP 401 鉴权 + 分页游标 + 入站防泄密 ---
            bad_src = RestTraceSource(
                RestTraceSourceConfig(
                    base_url=base_url,
                    runtime_key=RUNTIME_KEY,
                    auth_mode="bearer",
                    auth_token="wrong-token",
                    max_retries=0,
                ),
                client=client,
            )
            got_401 = False
            try:
                await bad_src.fetch_all()
            except httpx.HTTPStatusError as exc:
                got_401 = exc.response.status_code == 401
            assert got_401, "错误 Bearer Token 必须触发 HTTP 401"

            cursor_file = work_root / "trace_cursor.json"
            cursor_store = FileTraceCursorStore(cursor_file)
            good_src = RestTraceSource(
                RestTraceSourceConfig(
                    base_url=base_url,
                    runtime_key=RUNTIME_KEY,
                    auth_mode="bearer",
                    auth_token=TRACE_TOKEN,
                    page_size=2,
                    max_retries=1,
                ),
                cursor_store=cursor_store,
                client=client,
            )
            fetched_cases = await good_src.fetch_all()
            assert [c.case_id for c in fetched_cases] == ["trace-001", "trace-002", "trace-003"]

            # 泄密样本必被 LeakageTripwire 拦截
            leaked_src = RestTraceSource(
                RestTraceSourceConfig(
                    base_url=base_url,
                    runtime_key=RUNTIME_KEY,
                    endpoint_path="/internal/evolve/traces-leaked",
                    auth_mode="bearer",
                    auth_token=TRACE_TOKEN,
                    max_retries=0,
                ),
                client=client,
            )
            leak_blocked = False
            try:
                await leaked_src.fetch_all()
            except LeakageError:
                leak_blocked = True
            assert leak_blocked, "包含 expected_answer 的入站 Trace 必须被 LeakageTripwire 拦截"
            report["scenario_b_rest_trace_source"] = {
                "bad_token_401": True,
                "fetched_case_count": len(fetched_cases),
                "leak_blocked": True,
            }

            # --- 场景 E：ThreeSetGate 独立断言（拦截回归退化、拦截过拟合、放行真收敛） ---
            gate = ThreeSetGate(ThreeSetGateConfig(min_holdout_samples=10))
            base_d = EvalSetSummary(name="diag", pass_rate=0.5, sample_size=6, passed_count=3)
            base_r = EvalSetSummary(name="regression", pass_rate=1.0, sample_size=12, passed_count=12)
            base_h = EvalSetSummary(name="holdout", pass_rate=0.8, sample_size=10, passed_count=8)

            v_regress = gate.evaluate(
                baseline_diag=base_d,
                candidate_diag=EvalSetSummary(name="diag", pass_rate=0.9, sample_size=6, passed_count=5),
                baseline_regression=base_r,
                candidate_regression=EvalSetSummary(name="regression", pass_rate=0.92, sample_size=12, passed_count=11),
                baseline_holdout=base_h,
                candidate_holdout=EvalSetSummary(name="holdout", pass_rate=0.8, sample_size=10, passed_count=8),
            )
            assert v_regress.passed is False, "回归退化用例必须被拦截"

            v_overfit = gate.evaluate(
                baseline_diag=base_d,
                candidate_diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=6, passed_count=6),
                baseline_regression=base_r,
                candidate_regression=base_r,
                baseline_holdout=base_h,
                candidate_holdout=EvalSetSummary(name="holdout", pass_rate=0.6, sample_size=10, passed_count=6),
            )
            assert v_overfit.passed is False and v_overfit.overfit_suspected is True, "过拟合用例必须被拦截且置位 overfit_suspected"

            v_good = gate.evaluate(
                baseline_diag=base_d,
                candidate_diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=6, passed_count=6),
                baseline_regression=base_r,
                candidate_regression=base_r,
                baseline_holdout=base_h,
                candidate_holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
            )
            assert v_good.passed is True and v_good.overfit_suspected is False, "真收敛用例必须放行"
            report["scenario_e_three_set_gate"] = {
                "regression_blocked": not v_regress.passed,
                "overfit_blocked": (not v_overfit.passed and v_overfit.overfit_suspected),
                "true_improvement_passed": v_good.passed,
            }

            # --- 场景 C & D：EvolveWorker + ShadowWriteInterceptor + EpochGitWorkspace + ExperienceLibrary ---
            target_v1 = _E2EEvolveTarget("1.3.0", base_commit, patch_text)
            workspace = EpochGitWorkspace(workspace_root, RUNTIME_KEY)
            library = ExperienceLibrary(workspace_root, RUNTIME_KEY)
            engine = EvolveEngine(
                target_v1,
                workspace,
                library,
                _E2EProposalGenerator(patch_text),
                config=EvolveConfig(
                    domain="sales",
                    gate_config=ThreeSetGateConfig(min_holdout_samples=10),
                    archive_dir=archive_dir,
                    apply_check_repo=baseline_repo,
                ),
            )
            reporter = RestStageReporter(base_url=base_url, auth_token=TRACE_TOKEN, client=client)
            worker = EvolveWorker(engine, reporter=reporter)

            outcome = await worker.run(
                evolve_run_id="evolve-e2e-001",
                checkpoint_id="ckpt-evolve-001",
                cases=fetched_cases,
            )
            assert outcome.final_stage == "awaiting_review", f"期望 awaiting_review，实际 {outcome.final_stage}: {outcome.error_message}"
            assert outcome.result is not None
            assert outcome.result.decision == "PROMOTE_CANDIDATE"
            assert outcome.result.selected_proposal_id == "dom-tax-rule-01"
            assert outcome.result.archive_result is not None
            assert outcome.result.commit_result is not None
            assert outcome.result.commit_result.patch_check_ok is True

            # 验证 ShadowWriteInterceptor 100% 拦截写工具、0 真实副作用
            assert target_v1.read_calls >= 1
            assert target_v1.safe_write_attempts == 4  # INV 与 DOM 各 2 次写调用
            assert len(target_v1.side_effects) == 0, f"发生写穿透副作用：{target_v1.side_effects}"
            assert outcome.result.total_shadow_interceptions == target_v1.safe_write_attempts

            # 校验后台阶段上报已入账且可经管理路由查询
            r_runs = await client.get("/admin-api/evolve/runs", headers={"X-Admin-Token": ADMIN_TOKEN})
            assert r_runs.status_code == 200
            run_ids = [item["evolveRunId"] for item in r_runs.json()]
            assert "evolve-e2e-001" in run_ids

            report["scenario_d_shadow_write"] = {
                "read_calls": target_v1.read_calls,
                "safe_write_attempts": target_v1.safe_write_attempts,
                "shadow_interceptions": outcome.result.total_shadow_interceptions,
                "interception_rate": 1.0,
                "real_side_effects": len(target_v1.side_effects),
            }

            # --- 场景 F：注册归档并通过 FastAPI HTTP 下载 + 双端校验 + TarSlip 防御 + git apply --check ---
            archive_path = outcome.result.archive_result.archive_path
            evolved_rec = CheckpointRecord(
                runtime_key=RUNTIME_KEY,
                checkpoint_id="ckpt-evolve-001",
                parent_id="ckpt-base",
                app_version="1.3.0",
                app_base_commit=base_commit,
                status="eval_passed",
                origin="harness2_evolve",
                evolve_run_id="evolve-e2e-001",
                bundle={"system_prompts": {"system_0": "tax-rule-v1"}},
                archive_uri=str(archive_path),
            )
            await ckpt_store.put(evolved_rec)

            # 未带管理 Token 下载必 403
            r_dl_unauth = await client.get("/admin-api/checkpoints/ckpt-evolve-001/download")
            assert r_dl_unauth.status_code == 403

            # 带管理 Token 真实 HTTP 下载
            r_dl = await client.get(
                "/admin-api/checkpoints/ckpt-evolve-001/download",
                headers={"X-Admin-Token": ADMIN_TOKEN},
                params={"runtimeKey": RUNTIME_KEY},
            )
            assert r_dl.status_code == 200, f"下载失败 {r_dl.status_code}: {r_dl.text}"
            cd = r_dl.headers.get("content-disposition", "")
            assert cd.startswith("attachment;"), f"Content-Disposition 非法：{cd!r}"
            assert r_dl.headers.get("x-content-type-options") == "nosniff"
            header_sha = r_dl.headers.get("x-checkpoint-sha256", "")
            body_sha = hashlib.sha256(r_dl.content).hexdigest()
            assert header_sha == body_sha == outcome.result.archive_result.sha256

            downloaded_tar = work_root / "downloaded_ckpt.tar.gz"
            downloaded_tar.write_bytes(r_dl.content)

            # 双端 CheckpointArchiver.verify() 核验
            ev_verify = EvolveArchiver().verify(downloaded_tar)
            rt_verify = RuntimeArchiver().verify(downloaded_tar)
            assert ev_verify.ok is True and rt_verify.ok is True
            assert ev_verify.sha256 == rt_verify.sha256 == body_sha

            # 恶意 TarSlip 必须被双端拒绝
            evil_tar = work_root / "evil_tarslip.tar.gz"
            _build_malicious_tarslip(evil_tar)
            ev_tarslip_blocked = False
            rt_tarslip_blocked = False
            try:
                EvolveArchiver().verify(evil_tar)
            except EvolveArchiveError:
                ev_tarslip_blocked = True
            try:
                RuntimeArchiver().verify(evil_tar)
            except RuntimeArchiveError:
                rt_tarslip_blocked = True
            assert ev_tarslip_blocked and rt_tarslip_blocked, "TarSlip 压缩包未被双端拦截"

            # R08 P1-08 回归：含超大 pax_headers 的 .tar.gz 必须被双端 CheckpointArchiver.verify() 拒绝
            pax_tar = work_root / "oversized_pax.tar.gz"
            _build_oversized_pax_tar(pax_tar)
            ev_pax_blocked = False
            rt_pax_blocked = False
            try:
                EvolveArchiver().verify(pax_tar)
            except EvolveArchiveError:
                ev_pax_blocked = True
            try:
                RuntimeArchiver().verify(pax_tar)
            except RuntimeArchiveError:
                rt_pax_blocked = True
            assert ev_pax_blocked and rt_pax_blocked, "超大 PAX 扩展头压缩包未被双端 CheckpointArchiver.verify() 拦截"

            # 从下载归档提取 .patch 并经真实 git apply --check 验证干净应用到同基线仓副本
            patch_dir = work_root / "extracted_patches"
            patch_dir.mkdir(parents=True, exist_ok=True)
            extracted_patches: list[Path] = []
            with tarfile.open(downloaded_tar, mode="r:gz") as tf:
                for member in tf.getmembers():
                    if member.isfile() and member.name.startswith("patches/") and member.name.endswith(".patch"):
                        fobj = tf.extractfile(member)
                        assert fobj is not None
                        dest = patch_dir / Path(member.name).name
                        dest.write_bytes(fobj.read())
                        extracted_patches.append(dest)
            assert extracted_patches, "归档内未找到任何 .patch 文件"

            clone_repo = work_root / "apply_check_clone"
            shutil.copytree(baseline_repo, clone_repo)
            for pf in extracted_patches:
                proc = subprocess.run(
                    ["git", "apply", "--check", str(pf)],
                    cwd=str(clone_repo),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                assert proc.returncode == 0, f"git apply --check 失败: {proc.stderr}"

            report["scenario_f_archive_download_and_patch"] = {
                "http_download_200": True,
                "content_disposition_attachment": True,
                "sha256_matched": True,
                "evolve_and_runtime_verify_ok": True,
                "tarslip_blocked_both": True,
                "oversized_pax_blocked_both": True,
                "git_apply_check_ok": True,
                "patch_count": len(extracted_patches),
            }

            # --- 回到场景 C：人工驳回批注（HTTP review + ExperienceLibrary）与换代至 Epoch 2 ---
            r_rev = await client.post(
                "/admin-api/checkpoints/ckpt-evolve-001/review",
                headers={"X-Admin-Token": ADMIN_TOKEN},
                json={
                    "decision": "reject",
                    "reason": "需补充历史退单抵扣口径说明后再提交。",
                    "runtimeKey": RUNTIME_KEY,
                },
            )
            assert r_rev.status_code == 200 and r_rev.json()["status"] == "rejected"

            library.record_human_review(
                "ckpt-evolve-001",
                approved=False,
                note="需补充历史退单抵扣口径说明后再提交。",
                domain="sales",
            )
            before_reset_snapshot = library.snapshot_files()
            assert before_reset_snapshot, "经验库快照不应为空"

            epoch2_res = workspace.sync_epoch(
                app_version="1.4.0",
                app_base_commit="deadbeef1234",
                surface_files=target_v1.export_surface_files(target_v1.base_bundle),
            )
            assert epoch2_res.reset_performed is True
            assert epoch2_res.archived_path is not None and epoch2_res.archived_path.is_file()

            rev_count_proc = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=str(workspace.repo_dir),
                capture_output=True,
                text=True,
                check=True,
            )
            epoch2_commit_count = int(rev_count_proc.stdout.strip())
            assert epoch2_commit_count == 1, f"Epoch 2 初始提交数应为 1，实际 {epoch2_commit_count}"

            after_reset_snapshot = library.snapshot_files()
            assert before_reset_snapshot == after_reset_snapshot, "换代后 persistent/library/ 未实现字节级保留！"
            assert any(
                (content.decode("utf-8", errors="ignore") if isinstance(content, (bytes, bytearray)) else str(content)).find("退单抵扣") >= 0
                for content in after_reset_snapshot.values()
            )

            report["scenario_c_epoch_git_and_library"] = {
                "epoch1_archived": True,
                "epoch2_commit_count": epoch2_commit_count,
                "library_byte_identical": True,
                "library_file_count": len(after_reset_snapshot),
            }
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)

    return report


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="agent_kit_v13_e2e_") as tmp_dir:
        res = asyncio.run(_run_all_scenarios(Path(tmp_dir)))
    print(json.dumps({
        "check": "full_10_wheel_e2e",
        "status": "ok",
        "namespace_file_is_none": True,
        "scenarios": res,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
'''


def _resolve_uv() -> str:
    """解析本机可用的 `uv` 可执行路径。"""
    found = shutil.which("uv")
    if found:
        return found
    candidate = Path.home() / ".local" / "bin" / "uv"
    if candidate.is_file():
        return str(candidate)
    raise RuntimeError("未找到 uv 命令，请先安装 uv。")


def _collect_dist_artifacts(dist_dir: Path) -> tuple[list[Path], list[Path], list[Path]]:
    """校验 dist 目录齐备全部 10 个 PyPI wheel 与 3 个 npm tgz，并返回全量/最小5包/tgz 清单。"""
    if not dist_dir.is_dir():
        raise FileNotFoundError(f"产物目录不存在：{dist_dir}")

    all_wheels = sorted(dist_dir.glob("*.whl"))
    all_tgzs = sorted(dist_dir.glob("*.tgz"))

    matched_full: list[Path] = []
    for prefix in REQUIRED_WHEEL_PREFIXES:
        hits = [w for w in all_wheels if w.name.startswith(prefix)]
        if len(hits) != 1:
            raise RuntimeError(f"期望唯一 wheel 匹配前缀 {prefix!r}，实际命中 {[h.name for h in hits]}")
        matched_full.append(hits[0])

    matched_min5: list[Path] = []
    for prefix in MIN5_WHEEL_PREFIXES:
        hits = [w for w in matched_full if w.name.startswith(prefix)]
        matched_min5.append(hits[0])

    matched_tgz: list[Path] = []
    for prefix in REQUIRED_TGZ_PREFIXES:
        hits = [t for t in all_tgzs if t.name.startswith(prefix)]
        if len(hits) != 1:
            raise RuntimeError(f"期望唯一 npm tgz 匹配前缀 {prefix!r}，实际命中 {[h.name for h in hits]}")
        # 校验 tgz 压缩包完整性与 package/package.json 存在性
        with tarfile.open(hits[0], mode="r:gz") as tf:
            names = set(tf.getnames())
            if "package/package.json" not in names:
                raise RuntimeError(f"npm 产物缺少 package/package.json：{hits[0]}")
        matched_tgz.append(hits[0])

    return matched_full, matched_min5, matched_tgz


def _create_clean_venv(uv_bin: str, venv_dir: Path, python_version: str = "3.12") -> Path:
    """重建干净的隔离虚拟环境并返回其 Python 可执行文件路径。"""
    if venv_dir.exists():
        shutil.rmtree(venv_dir)
    subprocess.run(
        [uv_bin, "venv", "--quiet", str(venv_dir), "--python", python_version],
        check=True,
    )
    py_bin = venv_dir / "bin" / "python"
    if not py_bin.is_file():
        raise RuntimeError(f"创建的虚拟环境缺少解释器：{py_bin}")
    return py_bin


def _run_python_script(py_bin: Path, code: str, *, label: str) -> dict[str, Any]:
    """在指定虚拟环境中执行临时脚本文本并解析最终 JSON 输出。"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", encoding="utf-8", delete=False) as tf:
        tf.write(code)
        script_path = Path(tf.name)
    try:
        proc = subprocess.run(
            [str(py_bin), str(script_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"{label} 执行失败（exit={proc.returncode}）\n"
                f"--- STDOUT ---\n{proc.stdout}\n"
                f"--- STDERR ---\n{proc.stderr}"
            )
        return json.loads(proc.stdout.strip())
    finally:
        script_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="v1.3.0-rc.1 真跨仓 Evolve 闭环 E2E 与 13 包共存验证")
    parser.add_argument("--dist-dir", type=Path, default=DEFAULT_DIST_DIR, help="本地构建产物目录")
    parser.add_argument("--full-venv", type=Path, default=DEFAULT_FULL_VENV, help="全量 10 wheel 临时 venv")
    parser.add_argument("--min5-venv", type=Path, default=DEFAULT_MIN5_VENV, help="最小生产 5 包临时 venv")
    parser.add_argument("--python", default="3.12", help="uv venv 目标 Python 版本")
    parser.add_argument(
        "--remove-venvs",
        action="store_true",
        help="执行完毕后删除两个临时 venv（默认保留干净 venv 供独立复核）",
    )
    args = parser.parse_args()

    uv_bin = _resolve_uv()
    full_wheels, min5_wheels, npm_tgzs = _collect_dist_artifacts(args.dist_dir)
    print(
        f"[v13-e2e] 已校验 dist 产物齐备：{len(full_wheels)} 个 PyPI wheel + {len(npm_tgzs)} 个 npm tgz"
    )

    try:
        # 1. 创建最小生产 5 包干净环境并执行隔离导入哨兵
        min5_py = _create_clean_venv(uv_bin, args.min5_venv, args.python)
        subprocess.run(
            [
                uv_bin,
                "pip",
                "install",
                "--quiet",
                "--python",
                str(min5_py),
                "--reinstall",
                *[str(w) for w in min5_wheels],
            ],
            check=True,
        )
        subprocess.run([uv_bin, "pip", "check", "--python", str(min5_py)], check=True)
        min5_result = _run_python_script(min5_py, _MIN5_SENTINEL_CODE, label="min5_isolation_sentinel")
        print(f"[v13-e2e] 最小生产 5 包隔离哨兵通过：{json.dumps(min5_result, ensure_ascii=False)}")

        # 2. 创建全量 10 wheel 干净环境，校验无依赖冲突并执行真跨仓闭环 E2E
        full_py = _create_clean_venv(uv_bin, args.full_venv, args.python)
        subprocess.run(
            [
                uv_bin,
                "pip",
                "install",
                "--quiet",
                "--python",
                str(full_py),
                "--reinstall",
                *[str(w) for w in full_wheels],
                "fastapi>=0.115",
                "uvicorn>=0.30",
                "httpx>=0.27",
                "pydantic>=2",
                "PyYAML>=6",
            ],
            check=True,
        )
        subprocess.run([uv_bin, "pip", "check", "--python", str(full_py)], check=True)
        full_result = _run_python_script(full_py, _FULL_E2E_WORKER_CODE, label="full_10_wheel_e2e")
        print("[v13-e2e] 全量 10 wheel 真跨仓 Evolve 闭环 E2E 通过：")
        print(json.dumps(full_result, ensure_ascii=False, indent=2))
        return 0
    finally:
        if args.remove_venvs:
            for vdir in (args.full_venv, args.min5_venv):
                if vdir.exists():
                    shutil.rmtree(vdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
