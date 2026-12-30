#!/usr/bin/env python3
"""v1.4.0 跨仓全链路零 Mock 闭环 E2E 验证脚本。

覆盖全部 6 大验收场景（真实 FastAPI `httpx.ASGITransport` + 真实 SQLAlchemy `aiosqlite` +
真实 `EvolveEngine` / `RestEvolveStateStore` / `OfflineReplayProbeRunner` / `CheckpointArchiver` /
`AgentRuntimeHandlers` / `EvolveAdminHandlers` / `minimal_host_evolve_adapter.py`）：
1. 零本地磁盘纯内存闭环（`InMemoryEvolveStateStore` + 5 纯内存桥接 + `InMemoryArchiveStore` +
   `EvidenceSnapshot` + `InMemoryEpochWorkspace` + `GoldenEvalRunner(runmark_store=...)` 实跑缓存命中；
   同步拦截 `NamedTemporaryFile`/`mkstemp`/`os.open` 写标志/`Path.open` 写模式/`write_text`/`write_bytes`）；
2. `RestEvolveStateStore` ↔ FastAPI `create_evolve_worker_router` ↔ `SqlAlchemyEvolveStateStore`
   全契约（401/403/404/422/413/泄密 422/201/200/412、`create_only=True`、`delete_state` 全状态码与严格 ETag、
   `ObjectStorageEvolveStateStore` 与 `ObjectStorageEvolveStateAdapter` CRUD + 篡改信封/元数据 `etag` 重算、
   并集去重自动重试、连续 4 次冲突耗尽必抛 `EvolveStateConflictError`、`epoch_meta` 冲突直抛、
   `copy_evolve_state` 双向无预设迁移含 `dry_run=True`）；
3. `C96`/`C97` 双维克隆录播（真实原子计数器核验拦截器 `INV`/`DOM` 各命中 1 次、真实处理器调用严格 `== 0`）
   与只读桩直调计次熔断；
4. A 刀 #1/#3 零 `/tmp` 归档验真（`NamedTemporaryFile`/`mkstemp`/`os.open` 写标志零临时文件、
   `pack_bytes`/`verify_bytes` + `multipart` `archive_bytes` 上传、`surfaceDiff`/`EVIDENCE.md`、
   `If-Match: ""`/`W/` 弱 ETag、非法 UTF-8、JSON `\\u0054` 泄密、多 gzip member 拼接与尾随字节拒收、
   跨租户同 `checkpoint_id` 隔离）与旧 `handlers.py` 分叉消除；
5. `examples/minimal_host_evolve_adapter.py` 行数 `<= 200`、`--check-config` 退出码 `0`、
   禁键 env 退出码 `2`（零值回显）、`split.diag` 空场景 `skipped`、`sample_per_set=2, max_cases=6`
   真实烟测（`PROMOTE_CANDIDATE` → `multipart` 上传归档闭环、`judge` 真实调用数 == `router` == `budget_guard`
   零漏计零双计），以及退出码 `1`/`3`/`4` 触发断言；
6. 最小隔离 venv（仅装 `agent-evolve` 及其直接依赖）顶层导入零加载重依赖哨兵。
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import hmac
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import Depends, FastAPI, HTTPException, Request
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tidaltolabs.agent_core import (
    AgentContext,
    ModeSpec,
    SurfaceSpec,
    ToolRiskLevel,
    ToolSpec,
    TurnInput,
)
from tidaltolabs.agent_core.app import AgentRuntimeApp
from tidaltolabs.agent_core.checkpoint import (
    HarnessBundle,
    ReadonlyStubInvocationError,
    ToolRecordReplayInterceptor,
    ToolReplayFixture,
    TraceToReplayFixtureBuilder,
)
from tidaltolabs.agent_core.testing import ScriptedLlmRouter, ScriptedReply
from tidaltolabs.agent_eval import (
    EvalCase,
    EvalSetSummary,
    GoldenEvalRunner,
    InMemoryRunMarkStore,
    ThreeSetGateConfig,
    persist_runmark_to_store,
    try_resume_from_store,
)
from tidaltolabs.agent_evolve import (
    EXIT_BUDGET_EXCEEDED,
    EXIT_CONFIG_OR_ENV_ERROR,
    EXIT_OK,
    EXIT_RUN_FAILED,
    EXIT_STATE_CONFLICT,
    BaseOfflineEvolveTarget,
    CheckpointArchiveError,
    CheckpointArchiver,
    ControlPlaneClientConfig,
    EpochState,
    EvidenceReader,
    EvolveConfig,
    EvolveEngine,
    EvolveProposal,
    EvolveStateConflictError,
    EvolveStateLeakageError,
    EvolveStateObject,
    EvolveStateTooLargeError,
    EvolveWorkerApp,
    FileEvolveStateStore,
    InMemoryArchiveStore,
    InMemoryEpochWorkspace,
    InMemoryEvolveStateStore,
    ObjectStorageEvolveStateStore,
    OfflineReplayProbeRunner,
    OpenAiCompatResponse,
    ProbeResult,
    ProposalDimension,
    RestCheckpointPublisher,
    RestEvolveStateStore,
    StateStoreEpochState,
    StateStoreExperienceLibrary,
    StateStoreReviewSyncState,
    StateStoreTraceCursorStore,
    StateStoreTracePoolStore,
    ThreeSetEvaluation,
    TraceCase,
    build_evidence_snapshot,
    build_hmac_headers,
    copy_evolve_state,
    make_experience_entry,
)
from tidaltolabs.agent_llm import TokenUsage
from tidaltolabs.agent_runtime import (
    CheckpointArchiveError as RtCheckpointArchiveError,
    CheckpointArchiver as RtCheckpointArchiver,
    CheckpointRecord,
    EventToFrameMapper,
    EvolveStateConflictError as RtEvolveStateConflictError,
    InMemoryConversationStore,
    InMemoryRunBroker,
    ObjectStorageCheckpointArchiveAdapter,
    ObjectStorageEvolveStateAdapter,
    TurnLifecycleCoordinator,
    TurnPorts,
    TurnRunner,
    TurnRunnerConfig,
    compute_bundle_sha256,
    compute_state_sha256_and_etag,
)
from tidaltolabs.agent_runtime.testing import InMemoryObjectStorageBackend
from tidaltolabs.agent_runtime_fastapi import (
    AgentRuntimeHandlers,
    CheckpointReviewBody,
    EvolveAdminHandlers,
    UpdateRoutingBody,
    create_evolve_admin_router,
    create_evolve_worker_router,
)
from tidaltolabs.agent_runtime_sqlalchemy import (
    SqlAlchemyCheckpointStore,
    SqlAlchemyEvolveRunStore,
    SqlAlchemyEvolveStateStore,
    build_checkpoint_tables,
    build_evolve_state_table,
)

# 仅限本机内存 ASGITransport 回环验证使用的非真实凭据常量
_REPO_ROOT = Path(__file__).resolve().parents[2]
_ADAPTER_PATH = _REPO_ROOT / "examples" / "minimal_host_evolve_adapter.py"
_DIST_DIR = Path("/tmp/agent-kit-1.4.0-dist")
_ADMIN_TOKEN = "v140-e2e-admin-token"
_HMAC_KEY_ID = "v140-worker-key"
_HMAC_SECRET = "v140-e2e-hmac-secret"
_CP_BASE_URL = "https://control-plane.internal"
_LLM_BASE_URL = "https://llm.internal"
_RUNTIME_KEY = "rt_v140_e2e"
_TENANT_SCOPE = "tenant_v140"
_LEAK_MARKER = "SECRET_LEAK_TOKEN_V140"


def _make_sqlite_engine(db_path: Path) -> AsyncEngine:
    """创建启用外键约束的 `aiosqlite` 异步 SQLAlchemy 引擎。"""
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn: Any, _record: Any) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def _build_admin_auth() -> Any:
    """构造管理端 Bearer Token 鉴权依赖。"""

    async def _require_admin(request: Request) -> dict[str, str]:
        if request.headers.get("X-Evolve-Signature"):
            raise HTTPException(status_code=403, detail="Worker 凭据禁止访问管理端接口")
        auth = request.headers.get("Authorization") or ""
        if not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="缺少管理端 Bearer Token")
        token = auth[len("Bearer ") :].strip()
        if not hmac.compare_digest(token, _ADMIN_TOKEN):
            raise HTTPException(status_code=403, detail="管理端 Token 无效")
        return {"user_id": "admin-v140", "username": "e2e-admin"}

    return _require_admin


def _build_worker_auth() -> Any:
    """构造 Worker HMAC-SHA256 签名校验依赖。"""

    async def _require_worker(request: Request) -> dict[str, str]:
        auth = request.headers.get("Authorization") or ""
        if auth.startswith("Bearer "):
            raise HTTPException(status_code=403, detail="管理端 Bearer Token 禁止访问 Worker 接口")
        key_id = (request.headers.get("X-Evolve-Key-Id") or "").strip()
        ts_raw = (request.headers.get("X-Evolve-Timestamp") or "").strip()
        sig_hdr = (request.headers.get("X-Evolve-Signature") or "").strip()
        if not key_id or not ts_raw or not sig_hdr:
            raise HTTPException(status_code=401, detail="缺少 HMAC 签名请求头")
        if not hmac.compare_digest(key_id, _HMAC_KEY_ID):
            raise HTTPException(status_code=403, detail="未知 Worker Key Id")
        try:
            ts_int = int(ts_raw)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="HMAC 时间戳非法") from exc
        if abs(int(time.time()) - ts_int) > 300:
            raise HTTPException(status_code=401, detail="HMAC 请求过期")
        body = await request.body()
        path_with_query = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        body_sha = hashlib.sha256(body).hexdigest()
        canonical = f"{request.method.upper()}\n{path_with_query}\n{ts_raw}\n{body_sha}"
        expected = "sha256=" + hmac.new(
            _HMAC_SECRET.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig_hdr, expected):
            raise HTTPException(status_code=403, detail="HMAC 签名无效")
        return {"worker_id": key_id}

    return _require_worker


def _make_bundle(prompt: str) -> HarnessBundle:
    """构造最小演进评估 Bundle。"""
    return HarnessBundle(
        system_prompts={"system_0": prompt},
        surface_paths=("surface/prompts/system_0.md",),
        tool_refs=("read_metric",),
    )


def _make_surface_spec(runtime_key: str = _RUNTIME_KEY) -> SurfaceSpec:
    """构造最小合法 `SurfaceSpec`。"""
    return SurfaceSpec(
        runtime_key=runtime_key,
        always_on_keys=("system_0",),
        read_allowlist=("surface/**",),
        editable_surface=("surface/**",),
        max_risk_ceiling=ToolRiskLevel.READ,
        leak_globs=("secrets/**",),
    )


def _make_archive_bytes(checkpoint_id: str, prompt: str, *, extra_evidence: str = "") -> tuple[bytes, str]:
    """在内存中打包包含 6 项顶层结构的确定性归档包字节。"""
    archiver = CheckpointArchiver()
    data, res = archiver.pack_bytes(
        {
            "manifest.json": json.dumps({"checkpointId": checkpoint_id, "runtimeKey": _RUNTIME_KEY}).encode("utf-8"),
            "eval_report.json": json.dumps(
                {"gatePassed": True, "checkpointId": checkpoint_id, "pass_rate": 0.9},
                ensure_ascii=False,
            ).encode("utf-8"),
            "EVIDENCE.md": f"# Evidence for {checkpoint_id}\n{extra_evidence}\n".encode("utf-8"),
            "surface/prompts/system_0.md": prompt.encode("utf-8"),
            "patches/01.diff": f"--- a/surface/prompts/system_0.md\n+++ b/surface/prompts/system_0.md\n+{prompt}\n".encode(
                "utf-8"
            ),
        }
    )
    return data, res.sha256


async def _build_control_plane_app(
    db_path: Path,
    *,
    max_state_bytes: int = 4096,
    state_leak_markers: Sequence[str] = (_LEAK_MARKER,),
    archive_storage: ObjectStorageCheckpointArchiveAdapter | None = None,
    with_state_store: bool = True,
) -> tuple[FastAPI, AsyncEngine, SqlAlchemyCheckpointStore, SqlAlchemyEvolveRunStore, SqlAlchemyEvolveStateStore]:
    """挂载真实 SQLite（含独立第 4 表 `agent_evolve_state`）与双角色鉴权的 FastAPI 控制面应用。"""
    engine = _make_sqlite_engine(db_path)
    tables = build_checkpoint_tables(table_prefix="agent_")
    state_table = build_evolve_state_table(table_prefix="agent_", metadata=tables.metadata)
    async with engine.begin() as conn:
        await conn.run_sync(tables.metadata.create_all)

    ckpt_store = SqlAlchemyCheckpointStore(engine, tables=tables)
    run_store = SqlAlchemyEvolveRunStore(engine, tables=tables)
    sql_state_store = SqlAlchemyEvolveStateStore(engine, table=state_table, max_state_bytes=max_state_bytes)

    app = FastAPI(title="v1.4.0 E2E Control Plane")
    app.include_router(
        create_evolve_admin_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            archive_storage=archive_storage,
            admin_auth_dependency=Depends(_build_admin_auth()),
            default_runtime_key=_RUNTIME_KEY,
        )
    )
    app.include_router(
        create_evolve_worker_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            archive_storage=archive_storage,
            evolve_state_store=sql_state_store if with_state_store else None,
            max_state_bytes=max_state_bytes,
            state_leak_markers=state_leak_markers,
            worker_auth_dependency=Depends(_build_worker_auth()),
        )
    )
    return app, engine, ckpt_store, run_store, sql_state_store


def _make_dummy_coordinator(runtime_key: str = _RUNTIME_KEY) -> TurnLifecycleCoordinator:
    """构造旧 `AgentRuntimeHandlers` 委托校验所需的最小 `TurnLifecycleCoordinator`。"""

    class _NoopRegistry:
        def add_audit_listener(self, _listener: Any, *, key: str) -> None:
            _ = key

        def remove_audit_listener(self, *, key: str) -> None:
            _ = key

    class _DummyApp:
        def __init__(self) -> None:
            self.registry = _NoopRegistry()
            self.prompt_catalog = None
            self._modes = {"default": ModeSpec(name="default", description="d", system_prompt="s")}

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
            **_: Any,
        ) -> AsyncIterator[Any]:
            _ = user_id
            mapper = EventToFrameMapper(run_id)
            yield mapper.run_started(conversation_uid=conversation_uid, mode=turn_input.mode)
            yield mapper.done(finish_reason="stop")

    runner = TurnRunner(
        app=_DummyApp(),  # type: ignore[arg-type]
        ports=TurnPorts(history=InMemoryConversationStore()),
        config=TurnRunnerConfig(runtime_key=runtime_key),
    )
    return TurnLifecycleCoordinator(broker=InMemoryRunBroker(), runner=runner)


def _load_minimal_adapter_module() -> Any:
    """动态加载 `examples/minimal_host_evolve_adapter.py` 模块。"""
    spec = importlib.util.spec_from_file_location("minimal_host_evolve_adapter", _ADAPTER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class _AtomicCounter:
    """线程安全的原子计数器，用于真实调用与命中次数断言。"""

    def __init__(self, initial: int = 0) -> None:
        self._lock = threading.Lock()
        self._value = initial

    def inc(self, delta: int = 1) -> int:
        with self._lock:
            self._value += delta
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


class _DictObjectStorageBackend:
    """鸭子兼容 `ObjectStorageEvolveStateStore` 的纯内存对象存储后端。"""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def get_bytes(self, key: str) -> bytes | None:
        return self.objects.get(key)

    async def put_bytes(self, key: str, data: bytes, *, content_type: str = "application/octet-stream") -> None:
        _ = content_type
        self.objects[key] = bytes(data)

    async def delete_object(self, key: str) -> bool:
        return self.objects.pop(key, None) is not None


_OS_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


async def _scenario_1_pure_in_memory_loop(monkeypatch: pytest.MonkeyPatch | None = None) -> dict[str, Any]:
    """场景 1：零本地磁盘纯内存闭环（5 纯内存桥接 + `InMemoryArchiveStore` + `EvidenceSnapshot` + `GoldenEvalRunner`）。"""
    orig_write_text = Path.write_text
    orig_write_bytes = Path.write_bytes
    orig_path_open = Path.open
    orig_named_tmp = tempfile.NamedTemporaryFile
    orig_mkstemp = tempfile.mkstemp
    orig_os_open = os.open

    def _forbid_disk(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("纯内存闭环期间严禁发生任何本地磁盘写入或临时文件创建！")

    def _guarded_path_open(self: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if any(flag in mode for flag in ("w", "a", "x", "+")):
            raise AssertionError(f"纯内存闭环期间严禁以写模式打开文件: path={self}, mode={mode}")
        return orig_path_open(self, mode, *args, **kwargs)

    def _guarded_os_open(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
        if flags & _OS_WRITE_FLAGS:
            raise AssertionError(f"纯内存闭环期间严禁带写标志调用 os.open: path={path}, flags={flags:#x}")
        return orig_os_open(path, flags, *args, **kwargs)

    # 全面拦截常见写盘与临时文件入口，确定性证明零落盘
    Path.write_text = _forbid_disk  # type: ignore[assignment]
    Path.write_bytes = _forbid_disk  # type: ignore[assignment]
    Path.open = _guarded_path_open  # type: ignore[assignment]
    tempfile.NamedTemporaryFile = _forbid_disk  # type: ignore[assignment]
    tempfile.mkstemp = _forbid_disk  # type: ignore[assignment]
    os.open = _guarded_os_open  # type: ignore[assignment]
    try:
        state_store = InMemoryEvolveStateStore()
        cursor_bridge = StateStoreTraceCursorStore(state_store)
        pool_bridge = StateStoreTracePoolStore(state_store, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
        lib_bridge = StateStoreExperienceLibrary(state_store, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
        review_bridge = StateStoreReviewSyncState(state_store, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
        epoch_bridge = StateStoreEpochState(state_store, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
        workspace = InMemoryEpochWorkspace(_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE, state_store=epoch_bridge)
        archive_store = InMemoryArchiveStore()

        cases = (
            TraceCase(
                case_id="mem-case-1",
                runtime_key=_RUNTIME_KEY,
                tenant_scope=_TENANT_SCOPE,
                user_message="查询季度指标",
                trajectory=({"tool_name": "read_metric", "args": {"id": "m1"}, "observation": '{"v":42}'},),
            ),
        )
        await cursor_bridge.save_cursor(_RUNTIME_KEY, "cur-1", tenant_scope=_TENANT_SCOPE)
        assert await cursor_bridge.load_cursor(_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE) == "cur-1"
        added_pool = await pool_bridge.add_cases(cases)
        assert len(added_pool) == 1
        await review_bridge.save("2026-12-30T00:00:00+00:00", {"ckpt-old:approved"})
        assert await review_bridge.load() == ("2026-12-30T00:00:00+00:00", {"ckpt-old:approved"})

        fixture = TraceToReplayFixtureBuilder(allowed_tools=("read_metric",)).build_from_trajectories(
            [[{"tool_name": "read_metric", "args": {"id": "m1"}, "observation": '{"v":42}'}]]
        ).fixture
        base_bundle = _make_bundle("基线：查询指标")
        dom_bundle = _make_bundle("DOM 改进：先调 read_metric 再归纳结论")

        def _eval(bundle: HarnessBundle, _cases: Sequence[TraceCase]) -> ThreeSetEvaluation:
            if bundle.system_prompts.get("system_0") == dom_bundle.system_prompts["system_0"]:
                return ThreeSetEvaluation(
                    diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=4, passed_count=4),
                    regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=10, passed_count=10),
                    holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
                )
            return ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=0.5, sample_size=4, passed_count=2),
                regression=EvalSetSummary(name="regression", pass_rate=0.8, sample_size=10, passed_count=8),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.7, sample_size=10, passed_count=7),
            )

        target = BaseOfflineEvolveTarget(
            runtime_key=_RUNTIME_KEY,
            app_version="1.4.0",
            app_base_commit="membase001",
            surface_spec=_make_surface_spec(),
            base_bundle=base_bundle,
            tool_names=("read_metric",),
            fixture=fixture,
            evaluate_fn=_eval,
        )

        # 验证 EvidenceSnapshot 纯内存构建与零目录绑定
        pre_snap = build_evidence_snapshot(target, cases=cases, bundle=base_bundle)
        assert pre_snap.as_dir() is None
        assert "contracts/tools.json" in pre_snap.list_paths()

        class _MemGen:
            async def generate(
                self,
                dimension: ProposalDimension,
                *,
                evidence_dir: EvidenceReader | Path,
                base_bundle: HarnessBundle,
                validation_feedback: tuple[str, ...] = (),
                attempt: int = 0,
            ) -> EvolveProposal | None:
                _ = (base_bundle, validation_feedback, attempt)
                assert isinstance(evidence_dir, EvidenceReader)
                assert evidence_dir.as_dir() is None
                if dimension == "DOM":
                    return EvolveProposal(
                        proposal_id="dom-mem-1",
                        dimension="DOM",
                        bundle=dom_bundle,
                        rationale="纯内存闭环优化",
                    )
                return None

        engine = EvolveEngine(
            target,
            workspace,
            lib_bridge,
            _MemGen(),
            config=EvolveConfig(
                tenant_scope=_TENANT_SCOPE,
                gate_config=ThreeSetGateConfig(min_holdout_samples=10),
                archive_store=archive_store,
                materialize_evidence=False,
                write_archive_to_disk=False,
                replay_fixture=fixture,
            ),
        )
        res = await engine.run_round(cases, checkpoint_id="ckpt-mem-001")
        assert res.decision == "PROMOTE_CANDIDATE"
        assert res.evidence_dir is None
        assert res.evidence_snapshot is not None and res.evidence_snapshot.as_dir() is None
        assert res.archive_result is not None and res.archive_result.archive_path is None
        assert res.archive_bytes is not None
        assert archive_store.exists("ckpt-mem-001")
        verified = CheckpointArchiver().verify_bytes(res.archive_bytes)
        assert verified.sha256 == res.archive_result.sha256
        entries = await lib_bridge.list_entries()
        assert len(entries) == 1 and entries[0]["checkpoint_id"] == "ckpt-mem-001"
        persisted_epoch = await epoch_bridge.load_state()
        assert persisted_epoch is not None and persisted_epoch.app_version == "1.4.0"

        # RunMarkStore 纯内存续跑与指纹失配验证（零磁盘触碰）
        rm_store = InMemoryRunMarkStore()
        eval_case_dicts = [{"id": "g1", "input": "hello"}]
        persist_runmark_to_store(
            store=rm_store,
            checkpoint_sha256="a" * 64,
            case_inputs_sha256="b" * 64,
            contract_version="v1",
            payload={"suite": "mem-smoke", "pass_rate": 1.0},
            suite="mem-smoke",
        )
        cached_hit, _, _ = try_resume_from_store(
            store=rm_store,
            checkpoint_sha256="a" * 64,
            contract_version="v1",
            case_inputs_sha256="b" * 64,
            cases=eval_case_dicts,
        )
        assert cached_hit is not None and cached_hit["suite"] == "mem-smoke"
        cached_miss, _, _ = try_resume_from_store(
            store=rm_store,
            checkpoint_sha256="c" * 64,
            contract_version="v1",
            case_inputs_sha256="b" * 64,
            cases=eval_case_dicts,
        )
        assert cached_miss is None

        # 实跑 GoldenEvalRunner(runmark_store=...)：首跑调用 LLM 1 次，重跑命中缓存且调用次数不递增
        runner_rm_store = InMemoryRunMarkStore()
        scripted_llm = ScriptedLlmRouter(
            chat_replies=[
                ScriptedReply(content="ok-run-1", finish_reason="stop", usage=TokenUsage(prompt_tokens=10, completion_tokens=5)),
                ScriptedReply(content="ok-run-2", finish_reason="stop", usage=TokenUsage(prompt_tokens=10, completion_tokens=5)),
            ]
        )
        fake_chat = scripted_llm.chat("chat.main")
        eval_app = AgentRuntimeApp(llm=scripted_llm)
        eval_app.register_mode(ModeSpec(name="default", description="mem-eval", system_prompt="Reply ok."))
        golden_runner = GoldenEvalRunner(eval_app, runmark_store=runner_rm_store)
        eval_cases = [EvalCase(case_id="g1", prompt="hello", expected_substrings=("ok",))]
        report_1 = await golden_runner.run(
            eval_cases,
            checkpoint_sha256="d" * 64,
            contract_version="v1",
            case_inputs_sha256="e" * 64,
        )
        assert golden_runner.last_runmark_reused is False
        assert report_1.passed == 1
        assert len(fake_chat.calls) == 1

        report_2 = await golden_runner.run(
            eval_cases,
            checkpoint_sha256="d" * 64,
            contract_version="v1",
            case_inputs_sha256="e" * 64,
        )
        assert golden_runner.last_runmark_reused is True
        assert report_2.passed == 1
        assert len(fake_chat.calls) == 1

        report_3 = await golden_runner.run(
            eval_cases,
            checkpoint_sha256="f" * 64,
            contract_version="v1",
            case_inputs_sha256="e" * 64,
        )
        assert golden_runner.last_runmark_reused is False
        assert report_3.passed == 1
        assert len(fake_chat.calls) == 2
        scripted_llm.assert_all_consumed()
    finally:
        Path.write_text = orig_write_text  # type: ignore[assignment]
        Path.write_bytes = orig_write_bytes  # type: ignore[assignment]
        Path.open = orig_path_open  # type: ignore[assignment]
        tempfile.NamedTemporaryFile = orig_named_tmp  # type: ignore[assignment]
        tempfile.mkstemp = orig_mkstemp  # type: ignore[assignment]
        os.open = orig_os_open  # type: ignore[assignment]
        _ = monkeypatch

    return {
        "status": "ok",
        "decision": res.decision,
        "evidence_materialized": False,
        "archive_verified_in_memory": True,
        "five_bridges_verified": True,
        "runmark_memory_resume_verified": True,
        "golden_runner_cache_hit_calls": len(fake_chat.calls),
        "disk_hooks_count": 6,
    }


class _ConflictInjectingStateStore:
    """仅在首次 `put_state` 前向真实 SQLite 写入并发变更，以确定性触发真实 HTTP 412。"""

    def __init__(self, inner: RestEvolveStateStore, sql_store: SqlAlchemyEvolveStateStore, payload: bytes) -> None:
        self._inner = inner
        self._sql_store = sql_store
        self._concurrent_payload = payload
        self._injected = False

    async def get_state(self, runtime_key: str, namespace: str, *, tenant_scope: str = "global") -> EvolveStateObject | None:
        return await self._inner.get_state(runtime_key, namespace, tenant_scope=tenant_scope)

    async def put_state(
        self,
        runtime_key: str,
        namespace: str,
        payload: bytes,
        *,
        tenant_scope: str = "global",
        content_type: str = "application/json",
        schema_version: int = 1,
        updated_by: str | None = None,
        expected_etag: str | None = None,
        create_only: bool = False,
        max_bytes: int = 4096,
    ) -> EvolveStateObject:
        if not self._injected:
            self._injected = True
            await self._sql_store.put_state(
                runtime_key,
                namespace,
                self._concurrent_payload,
                tenant_scope=tenant_scope,
                content_type=content_type,
                updated_by="peer-worker",
            )
        return await self._inner.put_state(
            runtime_key,
            namespace,
            payload,
            tenant_scope=tenant_scope,
            content_type=content_type,
            schema_version=schema_version,
            updated_by=updated_by,
            expected_etag=expected_etag,
            create_only=create_only,
            max_bytes=max_bytes,
        )

    async def delete_state(
        self,
        runtime_key: str,
        namespace: str,
        *,
        tenant_scope: str = "global",
        expected_etag: str | None = None,
    ) -> bool:
        return await self._inner.delete_state(
            runtime_key, namespace, tenant_scope=tenant_scope, expected_etag=expected_etag
        )


class _AlwaysConflictStateStore:
    """每次对目标命名空间 `put_state` 前向真实 SQLite 写入并发新版本，耗尽 CAS 重试。"""

    def __init__(
        self,
        inner: RestEvolveStateStore,
        sql_store: SqlAlchemyEvolveStateStore,
        *,
        target_namespaces: frozenset[str] | None = None,
    ) -> None:
        self._inner = inner
        self._sql_store = sql_store
        self._target_namespaces = target_namespaces
        self.attempts = 0

    async def get_state(self, runtime_key: str, namespace: str, *, tenant_scope: str = "global") -> EvolveStateObject | None:
        return await self._inner.get_state(runtime_key, namespace, tenant_scope=tenant_scope)

    async def put_state(
        self,
        runtime_key: str,
        namespace: str,
        payload: bytes,
        *,
        tenant_scope: str = "global",
        content_type: str = "application/json",
        schema_version: int = 1,
        updated_by: str | None = None,
        expected_etag: str | None = None,
        create_only: bool = False,
        max_bytes: int = 4096,
    ) -> EvolveStateObject:
        if self._target_namespaces is None or namespace in self._target_namespaces:
            self.attempts += 1
            if namespace == "trace_pool":
                peer = TraceCase(
                    case_id=f"peer-exhaust-{self.attempts}",
                    runtime_key=runtime_key,
                    tenant_scope=tenant_scope,
                )
                concurrent_payload = (
                    json.dumps(peer.to_dict(), ensure_ascii=False, sort_keys=True) + "\n"
                ).encode("utf-8")
            else:
                concurrent_payload = json.dumps(
                    {"conflict_seq": self.attempts, "updated_by": "peer-worker"}, ensure_ascii=False
                ).encode("utf-8")
            await self._sql_store.put_state(
                runtime_key,
                namespace,
                concurrent_payload,
                tenant_scope=tenant_scope,
                content_type=content_type,
                updated_by="peer-worker",
            )
        return await self._inner.put_state(
            runtime_key,
            namespace,
            payload,
            tenant_scope=tenant_scope,
            content_type=content_type,
            schema_version=schema_version,
            updated_by=updated_by,
            expected_etag=expected_etag,
            create_only=create_only,
            max_bytes=max_bytes,
        )

    async def delete_state(
        self,
        runtime_key: str,
        namespace: str,
        *,
        tenant_scope: str = "global",
        expected_etag: str | None = None,
    ) -> bool:
        return await self._inner.delete_state(
            runtime_key, namespace, tenant_scope=tenant_scope, expected_etag=expected_etag
        )


async def _scenario_2_rest_state_store_contract(work_dir: Path) -> dict[str, Any]:
    """场景 2：`RestEvolveStateStore` ↔ FastAPI Worker Router ↔ `SqlAlchemyEvolveStateStore` + 对象存储全契约。"""
    db_path = work_dir / "v140_state.sqlite3"
    app, db_engine, _ckpt_s, _run_s, sql_state = await _build_control_plane_app(
        db_path, max_state_bytes=4096, state_leak_markers=(_LEAK_MARKER,)
    )
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(base_url=_CP_BASE_URL, transport=transport, timeout=15.0) as client:
            # 1. 无鉴权 401 & 错签名/管理端 Token 403
            r_unauth = await client.get("/internal/evolve/state/trace_cursor", params={"runtimeKey": _RUNTIME_KEY})
            assert r_unauth.status_code == 401
            r_bad_sig = await client.get(
                "/internal/evolve/state/trace_cursor",
                params={"runtimeKey": _RUNTIME_KEY},
                headers={
                    "X-Evolve-Key-Id": _HMAC_KEY_ID,
                    "X-Evolve-Timestamp": str(int(time.time())),
                    "X-Evolve-Signature": "sha256=" + "0" * 64,
                },
            )
            assert r_bad_sig.status_code == 403
            r_bearer = await client.get(
                "/internal/evolve/state/trace_cursor",
                params={"runtimeKey": _RUNTIME_KEY},
                headers={"Authorization": f"Bearer {_ADMIN_TOKEN}"},
            )
            assert r_bearer.status_code == 403

            rest_store = RestEvolveStateStore(
                base_url=_CP_BASE_URL,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                client=client,
            )

            # 2. 缺失 404
            assert await rest_store.get_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE) is None

            # 3. 非法命名空间 / 路径穿越 422（直接走 HTTP 覆盖绕过客户端校验）
            for bad_ns in ("..%2Fetc", "bad.ns.", "BadUpper"):
                pq = f"/internal/evolve/state/{bad_ns}?runtimeKey={_RUNTIME_KEY}&tenantScope={_TENANT_SCOPE}"
                hdrs = build_hmac_headers(method="GET", path_with_query=pq, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID)
                r_bad_ns = await client.get(pq, headers=hdrs)
                assert r_bad_ns.status_code in (404, 422) if "%2F" in bad_ns else r_bad_ns.status_code == 422, (
                    bad_ns,
                    r_bad_ns.status_code,
                    r_bad_ns.text,
                )

            # 4. 超限 413
            oversized = b'{"pad":"' + b"X" * 5000 + b'"}'
            with pytest.raises(EvolveStateTooLargeError):
                await rest_store.put_state(_RUNTIME_KEY, "trace_cursor", oversized, tenant_scope=_TENANT_SCOPE)

            # 5. 写前泄密拦截 422（标记词与私钥头）
            for bad_payload in (
                json.dumps({"leak": _LEAK_MARKER}).encode("utf-8"),
                b"-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
            ):
                with pytest.raises(EvolveStateLeakageError):
                    await rest_store.put_state(_RUNTIME_KEY, "trace_cursor", bad_payload, tenant_scope=_TENANT_SCOPE)

            # 6. 新建 201 / 更新 200 / 并发 If-Match 冲突 412 / create_only=True（首次 201，二次 412）
            pq_put = f"/internal/evolve/state/trace_cursor?runtimeKey={_RUNTIME_KEY}&tenantScope={_TENANT_SCOPE}&schemaVersion=1"
            body1 = b'{"cursor":"c1"}'
            hdrs1 = {
                **build_hmac_headers(
                    method="PUT", path_with_query=pq_put, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID, body=body1
                ),
                "Content-Type": "application/json",
            }
            r_create = await client.put(pq_put, content=body1, headers=hdrs1)
            assert r_create.status_code == 201 and r_create.json()["created"] is True
            etag1 = r_create.headers["etag"]

            body2 = b'{"cursor":"c2"}'
            hdrs2 = {
                **build_hmac_headers(
                    method="PUT", path_with_query=pq_put, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID, body=body2
                ),
                "Content-Type": "application/json",
                "If-Match": etag1,
            }
            r_update = await client.put(pq_put, content=body2, headers=hdrs2)
            assert r_update.status_code == 200 and r_update.json()["created"] is False
            etag2 = r_update.headers["etag"]
            assert etag2 != etag1

            # 陈旧 ETag -> 412
            with pytest.raises(EvolveStateConflictError):
                await rest_store.put_state(
                    _RUNTIME_KEY,
                    "trace_cursor",
                    b'{"cursor":"stale"}',
                    tenant_scope=_TENANT_SCOPE,
                    expected_etag=etag1,
                )

            # create_only=True（HTTP If-None-Match: * 首次 201、二次 412、非 * 弱比较 412）
            pq_co = f"/internal/evolve/state/review_sync_state?runtimeKey={_RUNTIME_KEY}&tenantScope={_TENANT_SCOPE}&schemaVersion=1"
            co_body = b'{"cursor":"sync-0"}'
            r_co1 = await client.put(
                pq_co,
                content=co_body,
                headers={
                    **build_hmac_headers(
                        method="PUT", path_with_query=pq_co, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID, body=co_body
                    ),
                    "Content-Type": "application/json",
                    "If-None-Match": "*",
                },
            )
            assert r_co1.status_code == 201
            co_etag = r_co1.headers["etag"]
            r_co2 = await client.put(
                pq_co,
                content=b'{"cursor":"sync-dup"}',
                headers={
                    **build_hmac_headers(
                        method="PUT",
                        path_with_query=pq_co,
                        secret=_HMAC_SECRET,
                        key_id=_HMAC_KEY_ID,
                        body=b'{"cursor":"sync-dup"}',
                    ),
                    "Content-Type": "application/json",
                    "If-None-Match": "*",
                },
            )
            assert r_co2.status_code == 412
            r_inm_exact = await client.put(
                pq_co,
                content=b'{"cursor":"sync-inm"}',
                headers={
                    **build_hmac_headers(
                        method="PUT",
                        path_with_query=pq_co,
                        secret=_HMAC_SECRET,
                        key_id=_HMAC_KEY_ID,
                        body=b'{"cursor":"sync-inm"}',
                    ),
                    "Content-Type": "application/json",
                    "If-None-Match": f"W/{co_etag}" if not co_etag.startswith("W/") else co_etag,
                },
            )
            assert r_inm_exact.status_code == 412

            # 6b. RestEvolveStateStore.delete_state 全契约（404/401/403/错 ETag 412/空引号与 W/ 412/正确 ETag 200 True）
            assert (
                await rest_store.delete_state(_RUNTIME_KEY, "nonexistent_ns", tenant_scope=_TENANT_SCOPE)
                is False
            )
            pq_del = f"/internal/evolve/state/review_sync_state?runtimeKey={_RUNTIME_KEY}&tenantScope={_TENANT_SCOPE}"
            r_del_unauth = await client.delete(pq_del)
            assert r_del_unauth.status_code == 401
            r_del_bearer = await client.delete(pq_del, headers={"Authorization": f"Bearer {_ADMIN_TOKEN}"})
            assert r_del_bearer.status_code == 403
            r_del_bad_sig = await client.delete(
                pq_del,
                headers={
                    "X-Evolve-Key-Id": _HMAC_KEY_ID,
                    "X-Evolve-Timestamp": str(int(time.time())),
                    "X-Evolve-Signature": "sha256=" + "0" * 64,
                },
            )
            assert r_del_bad_sig.status_code == 403
            with pytest.raises(EvolveStateConflictError):
                await rest_store.delete_state(
                    _RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE, expected_etag="deadbeef"
                )
            for bad_etag in ("", '""', "   ", f'W/"{co_etag.strip(chr(34))}"'):
                with pytest.raises(EvolveStateConflictError):
                    await rest_store.delete_state(
                        _RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE, expected_etag=bad_etag
                    )
            for bad_hdr in ('""', "   ", f'W/"{co_etag.strip(chr(34))}"'):
                r_del_bad_etag = await client.delete(
                    pq_del,
                    headers={
                        **build_hmac_headers(
                            method="DELETE", path_with_query=pq_del, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID
                        ),
                        "If-Match": bad_hdr,
                    },
                )
                assert r_del_bad_etag.status_code == 412, (bad_hdr, r_del_bad_etag.status_code)
            assert (
                await rest_store.delete_state(
                    _RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE, expected_etag=co_etag
                )
                is True
            )
            assert await rest_store.get_state(_RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE) is None
            assert (
                await rest_store.delete_state(_RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE)
                is False
            )

            # 再验证 RestEvolveStateStore.put_state(create_only=True) 首次创建、二次 412
            created_co = await rest_store.put_state(
                _RUNTIME_KEY,
                "review_sync_state",
                b'{"cursor":"rest-co-1"}',
                tenant_scope=_TENANT_SCOPE,
                create_only=True,
            )
            assert created_co.payload == b'{"cursor":"rest-co-1"}'
            with pytest.raises(EvolveStateConflictError):
                await rest_store.put_state(
                    _RUNTIME_KEY,
                    "review_sync_state",
                    b'{"cursor":"rest-co-2"}',
                    tenant_scope=_TENANT_SCOPE,
                    create_only=True,
                )
            assert (
                await rest_store.delete_state(
                    _RUNTIME_KEY, "review_sync_state", tenant_scope=_TENANT_SCOPE, expected_etag=created_co.etag
                )
                is True
            )

            # 6c. ObjectStorageEvolveStateStore（agent-evolve）CRUD + 篡改元数据 etag 重算
            ev_obj_backend = _DictObjectStorageBackend()
            ev_obj_store = ObjectStorageEvolveStateStore(ev_obj_backend, leak_markers=(_LEAK_MARKER,))
            assert await ev_obj_store.get_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE) is None
            ev_obj_1 = await ev_obj_store.put_state(
                _RUNTIME_KEY,
                "trace_cursor",
                b'{"cursor":"obj-1"}',
                tenant_scope=_TENANT_SCOPE,
                create_only=True,
                updated_by="worker-a",
            )
            with pytest.raises(EvolveStateConflictError):
                await ev_obj_store.put_state(
                    _RUNTIME_KEY,
                    "trace_cursor",
                    b'{"cursor":"obj-dup"}',
                    tenant_scope=_TENANT_SCOPE,
                    create_only=True,
                )
            meta_key = ev_obj_store._meta_key(_RUNTIME_KEY, _TENANT_SCOPE, "trace_cursor")
            tampered_meta = json.loads(ev_obj_backend.objects[meta_key].decode("utf-8"))
            tampered_meta["etag"] = "SPOOFED_META_ETAG"
            ev_obj_backend.objects[meta_key] = json.dumps(tampered_meta).encode("utf-8")
            ev_obj_reread = await ev_obj_store.get_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE)
            assert ev_obj_reread is not None
            _, expected_ev_etag = compute_state_sha256_and_etag(b'{"cursor":"obj-1"}')
            assert ev_obj_reread.etag == expected_ev_etag and ev_obj_reread.etag != "SPOOFED_META_ETAG"
            for bad_etag in ("", '""', f'W/"{ev_obj_1.etag}"', "wrong-etag"):
                with pytest.raises(EvolveStateConflictError):
                    await ev_obj_store.put_state(
                        _RUNTIME_KEY,
                        "trace_cursor",
                        b'{"cursor":"obj-bad"}',
                        tenant_scope=_TENANT_SCOPE,
                        expected_etag=bad_etag,
                    )
                with pytest.raises(EvolveStateConflictError):
                    await ev_obj_store.delete_state(
                        _RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE, expected_etag=bad_etag
                    )
            ev_obj_2 = await ev_obj_store.put_state(
                _RUNTIME_KEY,
                "trace_cursor",
                b'{"cursor":"obj-2"}',
                tenant_scope=_TENANT_SCOPE,
                expected_etag=ev_obj_reread.etag,
            )
            assert ev_obj_2.etag != ev_obj_reread.etag
            assert (
                await ev_obj_store.delete_state(
                    _RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE, expected_etag=ev_obj_2.etag
                )
                is True
            )
            assert await ev_obj_store.delete_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE) is False

            # 6d. ObjectStorageEvolveStateAdapter（agent-runtime）CRUD + 篡改信封 etag 重算与 sha256 校验
            rt_obj_backend = InMemoryObjectStorageBackend()
            rt_obj_store = ObjectStorageEvolveStateAdapter(rt_obj_backend, prefix="evolve-state")
            assert await rt_obj_store.get_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE) is None
            rt_obj_1 = await rt_obj_store.put_state(
                _RUNTIME_KEY,
                "trace_cursor",
                b'{"cursor":"rt-1"}',
                tenant_scope=_TENANT_SCOPE,
                create_only=True,
                updated_by="worker-rt",
            )
            with pytest.raises(RtEvolveStateConflictError):
                await rt_obj_store.put_state(
                    _RUNTIME_KEY,
                    "trace_cursor",
                    b'{"cursor":"rt-dup"}',
                    tenant_scope=_TENANT_SCOPE,
                    create_only=True,
                )
            rt_obj_key = rt_obj_store.build_object_key(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE)
            raw_env = json.loads((await rt_obj_backend.get_bytes(rt_obj_key)).decode("utf-8"))
            raw_env["etag"] = "SPOOFED_ENVELOPE_ETAG"
            await rt_obj_backend.put_bytes(
                rt_obj_key, json.dumps(raw_env).encode("utf-8"), content_type="application/json"
            )
            rt_reread = await rt_obj_store.get_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE)
            assert rt_reread is not None
            _, expected_rt_etag = compute_state_sha256_and_etag(b'{"cursor":"rt-1"}')
            assert rt_reread.etag == expected_rt_etag and rt_reread.etag != "SPOOFED_ENVELOPE_ETAG"
            for bad_etag in ("", '""', f'W/"{rt_obj_1.etag}"', "wrong-etag"):
                with pytest.raises(RtEvolveStateConflictError):
                    await rt_obj_store.put_state(
                        _RUNTIME_KEY,
                        "trace_cursor",
                        b'{"cursor":"rt-bad"}',
                        tenant_scope=_TENANT_SCOPE,
                        expected_etag=bad_etag,
                    )
            rt_obj_2 = await rt_obj_store.put_state(
                _RUNTIME_KEY,
                "trace_cursor",
                b'{"cursor":"rt-2"}',
                tenant_scope=_TENANT_SCOPE,
                expected_etag=rt_reread.etag,
            )
            assert rt_obj_2.etag != rt_obj_1.etag
            assert (
                await rt_obj_store.delete_state(
                    _RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE, expected_etag=rt_obj_2.etag
                )
                is True
            )
            assert await rt_obj_store.delete_state(_RUNTIME_KEY, "trace_cursor", tenant_scope=_TENANT_SCOPE) is False

            # 7. TracePoolStore 遇真实 412 自动并集去重重试自愈
            peer_case = TraceCase(case_id="peer-c1", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            my_case = TraceCase(case_id="my-c2", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            pool_wrapper = _ConflictInjectingStateStore(
                rest_store,
                sql_state,
                (json.dumps(peer_case.to_dict(), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"),
            )
            pool_bridge = StateStoreTracePoolStore(pool_wrapper, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            merged_cases = await pool_bridge.add_cases([my_case])
            assert {c.case_id for c in merged_cases} == {"peer-c1", "my-c2"}
            assert pool_wrapper._injected is True

            # 7b. TracePoolStore 连续 4 次冲突耗尽必抛 EvolveStateConflictError
            always_conflict = _AlwaysConflictStateStore(
                rest_store, sql_state, target_namespaces=frozenset({"trace_pool"})
            )
            exhaust_bridge = StateStoreTracePoolStore(always_conflict, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            with pytest.raises(EvolveStateConflictError):
                await exhaust_bridge.add_cases(
                    [TraceCase(case_id="exhaust-case", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)]
                )
            assert always_conflict.attempts == 4

            # 8. ExperienceLibrary 遇真实 412 自动并集去重重试自愈
            peer_entry = make_experience_entry(
                entry_id="exp-peer-1",
                domain="general",
                checkpoint_id="ckpt-p",
                epoch_id="ep-1",
                attribution="helped",
                dimension="DOM",
                summary="并发写入经验",
                evidence_refs=("trace:peer-1",),
            )
            my_entry = make_experience_entry(
                entry_id="exp-my-2",
                domain="general",
                checkpoint_id="ckpt-m",
                epoch_id="ep-1",
                attribution="helped",
                dimension="INV",
                summary="本地重试经验",
                evidence_refs=("trace:my-2",),
            )
            lib_wrapper = _ConflictInjectingStateStore(
                rest_store,
                sql_state,
                (json.dumps(peer_entry.to_dict(), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"),
            )
            lib_bridge = StateStoreExperienceLibrary(lib_wrapper, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            await lib_bridge.record_entry(my_entry)
            all_entries = await lib_bridge.list_entries()
            assert {e["entry_id"] for e in all_entries} == {"exp-peer-1", "exp-my-2"}

            # 9. epoch_meta 非幂等元数据遇真实 412 直接抛冲突
            init_epoch = EpochState(
                runtime_key=_RUNTIME_KEY,
                tenant_scope=_TENANT_SCOPE,
                epoch_id="ep-init",
                app_version="1.4.0",
                app_base_commit="abc",
                initial_commit="sha0",
                created_at="2026-12-30T00:00:00+00:00",
            )
            peer_epoch = EpochState(
                runtime_key=_RUNTIME_KEY,
                tenant_scope=_TENANT_SCOPE,
                epoch_id="ep-peer",
                app_version="1.4.0",
                app_base_commit="def",
                initial_commit="sha1",
                created_at="2026-12-30T00:01:00+00:00",
            )
            epoch_bridge = StateStoreEpochState(rest_store, _RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            await epoch_bridge.save_state(init_epoch)
            await sql_state.put_state(
                _RUNTIME_KEY,
                "epoch_meta",
                json.dumps(peer_epoch.to_dict(), ensure_ascii=False).encode("utf-8"),
                tenant_scope=_TENANT_SCOPE,
            )
            with pytest.raises(EvolveStateConflictError):
                await epoch_bridge.save_state(init_epoch)

            # 10. copy_evolve_state 双向无预设迁移（含 dry_run=True 与反向写回）
            file_store = FileEvolveStateStore(work_dir / "state_fs_copy")
            dry = await copy_evolve_state(
                rest_store,
                file_store,
                runtime_key=_RUNTIME_KEY,
                tenant_scope=_TENANT_SCOPE,
                dry_run=True,
                leak_markers=(_LEAK_MARKER,),
            )
            assert "trace_pool" in dry["copied"] and dry["dry_run"] is True
            assert await file_store.get_state(_RUNTIME_KEY, "trace_pool", tenant_scope=_TENANT_SCOPE) is None

            real_copy = await copy_evolve_state(
                rest_store,
                file_store,
                runtime_key=_RUNTIME_KEY,
                tenant_scope=_TENANT_SCOPE,
                leak_markers=(_LEAK_MARKER,),
            )
            assert {"trace_cursor", "trace_pool", "experience_library", "epoch_meta"} <= set(real_copy["copied"])

            mem_mid = InMemoryEvolveStateStore()
            await copy_evolve_state(file_store, mem_mid, runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            await sql_state.delete_state(_RUNTIME_KEY, "trace_pool", tenant_scope=_TENANT_SCOPE)
            reverse_copy = await copy_evolve_state(
                mem_mid, rest_store, runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE
            )
            assert "trace_pool" in reverse_copy["copied"]
            restored = await rest_store.get_state(_RUNTIME_KEY, "trace_pool", tenant_scope=_TENANT_SCOPE)
            orig_fs = await file_store.get_state(_RUNTIME_KEY, "trace_pool", tenant_scope=_TENANT_SCOPE)
            assert restored is not None and orig_fs is not None and restored.sha256 == orig_fs.sha256

            return {
                "status": "ok",
                "auth_and_error_codes_verified": True,
                "delete_state_verified": True,
                "create_only_verified": True,
                "object_storage_state_store_verified": True,
                "object_storage_state_adapter_verified": True,
                "pool_412_union_retry_verified": True,
                "pool_412_exhausted_attempts": always_conflict.attempts,
                "library_412_union_retry_verified": True,
                "epoch_meta_conflict_raised": True,
                "bidirectional_copy_verified": True,
            }
    finally:
        await db_engine.dispose()


def _instrument_stub_handler(registry: Any, tool_name: str, counter: _AtomicCounter) -> Any:
    """在只读桩 `ToolSpec.handler` 外层挂载真实原子计数器并返回包装后的 `ToolSpec`。"""
    stub_spec = registry.get(tool_name)
    assert stub_spec is not None
    orig_handler = stub_spec.handler

    async def _counting_stub_handler(args: Any, ctx: AgentContext) -> Any:
        counter.inc()
        return await orig_handler(args, ctx)

    wrapped_spec = ToolSpec(
        name=stub_spec.name,
        description=stub_spec.description,
        parameters_schema=stub_spec.parameters_schema,
        handler=_counting_stub_handler,
        modes=stub_spec.modes,
        risk_level=stub_spec.risk_level,
        pack=stub_spec.pack,
    )
    registry.register(wrapped_spec)
    return wrapped_spec


async def _scenario_3_dual_dim_clone_and_readonly_stub() -> dict[str, Any]:
    """场景 3：`C96`/`C97` 单条轨迹在 `INV`/`DOM` 双维克隆各命中 1 次、真实处理器调用严格 0 次与只读桩熔断。"""
    builder = TraceToReplayFixtureBuilder(allowed_tools=("read_metric",), ignore_arg_keys=("trace_id",))
    built = builder.build_from_trajectories(
        [[{"tool_name": "read_metric", "args": {"id": "m1", "trace_id": "t-0"}, "observation": '{"val":100}'}]]
    )
    assert len(built.fixture.entries) == 1

    def _eval(bundle: HarnessBundle, _cases: Sequence[TraceCase]) -> ThreeSetEvaluation:
        p = bundle.system_prompts.get("system_0", "")
        if "DOM" in p:
            return ThreeSetEvaluation(
                diag=EvalSetSummary(name="diag", pass_rate=1.0, sample_size=4, passed_count=4),
                regression=EvalSetSummary(name="regression", pass_rate=1.0, sample_size=10, passed_count=10),
                holdout=EvalSetSummary(name="holdout", pass_rate=0.9, sample_size=10, passed_count=9),
            )
        return ThreeSetEvaluation(
            diag=EvalSetSummary(name="diag", pass_rate=0.5, sample_size=4, passed_count=2),
            regression=EvalSetSummary(name="regression", pass_rate=0.8, sample_size=10, passed_count=8),
            holdout=EvalSetSummary(name="holdout", pass_rate=0.7, sample_size=10, passed_count=7),
        )

    target = BaseOfflineEvolveTarget(
        runtime_key=_RUNTIME_KEY,
        app_version="1.4.0",
        app_base_commit="c96c97",
        surface_spec=_make_surface_spec(),
        base_bundle=_make_bundle("基线指令"),
        tool_names=("read_metric",),
        fixture=built.fixture,
        evaluate_fn=_eval,
    )

    stub_counter = _AtomicCounter()
    wrapped_spec = _instrument_stub_handler(target.tool_registry, "read_metric", stub_counter)

    # C96：直接调用只读桩 handler 必须触发计数器递增并抛 ReadonlyStubInvocationError
    with pytest.raises(ReadonlyStubInvocationError) as exc_info:
        await wrapped_spec.handler(
            {"id": "m1"},
            AgentContext(user_id="u", username="u", mode="offline_probe", principal=None, conversation_uid="c", run_id="r", llm=None),
        )
    assert exc_info.value.tool_name == "read_metric"
    assert stub_counter.value == 1

    class _DualDimGen:
        async def generate(
            self,
            dimension: ProposalDimension,
            *,
            evidence_dir: EvidenceReader | Path,
            base_bundle: HarnessBundle,
            validation_feedback: tuple[str, ...] = (),
            attempt: int = 0,
        ) -> EvolveProposal:
            _ = (evidence_dir, base_bundle, validation_feedback, attempt)
            return EvolveProposal(
                proposal_id=f"{dimension.lower()}-clone-1",
                dimension=dimension,
                bundle=_make_bundle(f"{dimension} 维度优化提案"),
                rationale=f"{dimension} 克隆命中验证",
            )

    state_store = InMemoryEvolveStateStore()
    engine = EvolveEngine(
        target,
        InMemoryEpochWorkspace(_RUNTIME_KEY, state_store=StateStoreEpochState(state_store, _RUNTIME_KEY)),
        StateStoreExperienceLibrary(state_store, _RUNTIME_KEY),
        _DualDimGen(),
        config=EvolveConfig(
            gate_config=ThreeSetGateConfig(min_holdout_samples=10),
            archive_store=InMemoryArchiveStore(),
            materialize_evidence=False,
            write_archive_to_disk=False,
            replay_fixture=built.fixture,
            replay_ignore_keys=("trace_id",),
        ),
    )
    case = TraceCase(
        case_id="c97-single",
        runtime_key=_RUNTIME_KEY,
        trajectory=({"tool_name": "read_metric", "args": {"id": "m1", "trace_id": "t-eval"}},),
    )

    # 挂载真实拦截器命中探针，按 proposal 维度精确统计 hits
    orig_before_tool = ToolRecordReplayInterceptor.before_tool
    orig_run_probe = OfflineReplayProbeRunner.run_probe
    interceptor_hits: dict[str, _AtomicCounter] = {}
    active_proposal_var: dict[str, str] = {"id": ""}

    async def _spy_run_probe(self: OfflineReplayProbeRunner, bundle: HarnessBundle, cases: Sequence[TraceCase], **kw: Any) -> ProbeResult:
        prev = active_proposal_var["id"]
        active_proposal_var["id"] = str(kw.get("proposal_id") or "")
        try:
            return await orig_run_probe(self, bundle, cases, **kw)
        finally:
            active_proposal_var["id"] = prev

    async def _spy_before_tool(self: ToolRecordReplayInterceptor, call: Any, spec: Any, mode: Any, ctx: Any) -> Any:
        before = self.hits
        verdict = await orig_before_tool(self, call, spec, mode, ctx)
        delta = self.hits - before
        pid = active_proposal_var["id"] or ctx.run_id
        interceptor_hits.setdefault(pid, _AtomicCounter()).inc(delta)
        return verdict

    round_start_stub_calls = stub_counter.value
    OfflineReplayProbeRunner.run_probe = _spy_run_probe  # type: ignore[method-assign]
    ToolRecordReplayInterceptor.before_tool = _spy_before_tool  # type: ignore[method-assign]
    try:
        res = await engine.run_round([case], checkpoint_id="ckpt-c97-001")
        by_dim = {o.dimension: o for o in res.outcomes}
        assert set(by_dim) == {"INV", "DOM"}
        for dim in ("INV", "DOM"):
            stats = by_dim[dim].probe.replay_stats  # type: ignore[union-attr]
            assert stats is not None
            assert stats["hits"] == 1
            assert stats["misses"] == 0
            assert stats["hit_rate"] == 1.0
            assert stats["real_handler_calls"] == 0
            assert stats["fixture_entries"] == 1
            assert stats["offline_only"] is True
            assert stats["on_miss"] == "fail_closed"
            assert isinstance(stats["fixture_sha256"], str) and len(stats["fixture_sha256"]) == 64
        assert interceptor_hits["inv-clone-1"].value == 1
        assert interceptor_hits["dom-clone-1"].value == 1
        assert stub_counter.value - round_start_stub_calls == 0

        # 另直接验证 OfflineReplayProbeRunner 连续两次调用独立克隆命中且真实桩零触发
        direct_stub_counter = _AtomicCounter()
        runner = OfflineReplayProbeRunner(tool_names=("read_metric",), fixture=built.fixture, ignore_keys=("trace_id",))
        _instrument_stub_handler(runner.stub_registry, "read_metric", direct_stub_counter)
        p1: ProbeResult = await runner.run_probe(target.base_bundle, [case], proposal_id="direct-1")
        p2: ProbeResult = await runner.run_probe(target.base_bundle, [case], proposal_id="direct-2")
        assert p1.replay_stats is not None and p1.replay_stats["hits"] == 1
        assert p2.replay_stats is not None and p2.replay_stats["hits"] == 1
        assert interceptor_hits["direct-1"].value == 1
        assert interceptor_hits["direct-2"].value == 1
        assert direct_stub_counter.value == 0
    finally:
        OfflineReplayProbeRunner.run_probe = orig_run_probe  # type: ignore[method-assign]
        ToolRecordReplayInterceptor.before_tool = orig_before_tool  # type: ignore[method-assign]

    return {
        "status": "ok",
        "inv_hits": interceptor_hits["inv-clone-1"].value,
        "dom_hits": interceptor_hits["dom-clone-1"].value,
        "round_real_stub_calls": stub_counter.value - round_start_stub_calls,
        "direct_readonly_stub_attempts": stub_counter.value,
        "readonly_stub_blocked": True,
    }


async def _scenario_4_zero_tmp_archive_and_legacy_parity(work_dir: Path) -> dict[str, Any]:
    """场景 4：A 刀 #1/#3 零 `/tmp` 归档验真、安全回归与旧 `handlers.py` 分叉消除。"""
    obj_backend = InMemoryObjectStorageBackend()
    obj_storage = ObjectStorageCheckpointArchiveAdapter(obj_backend, bucket="e2e-v140-bucket")
    db_path = work_dir / "v140_archive.sqlite3"
    app, db_engine, ckpt_store, run_store, _sql_state = await _build_control_plane_app(
        db_path, archive_storage=obj_storage, with_state_store=True, state_leak_markers=(_LEAK_MARKER,)
    )
    allowed_sqlite_paths = {
        str(db_path.resolve()),
        f"{db_path.resolve()}-journal",
        f"{db_path.resolve()}-wal",
        f"{db_path.resolve()}-shm",
    }

    orig_named_tmp = tempfile.NamedTemporaryFile
    orig_mkstemp = tempfile.mkstemp
    orig_os_open = os.open

    def _forbid_tempfile(*_a: Any, **_kw: Any) -> Any:
        raise AssertionError("归档打包/上传/检视/下载与安全校验链路严禁创建临时文件！")

    def _guarded_os_open(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
        if flags & _OS_WRITE_FLAGS:
            resolved = str(Path(os.fsdecode(path)).resolve())
            if resolved not in allowed_sqlite_paths:
                raise AssertionError(f"归档/状态链路严禁写入临时或外部文件: path={resolved}, flags={flags:#x}")
        return orig_os_open(path, flags, *args, **kwargs)

    tempfile.NamedTemporaryFile = _forbid_tempfile  # type: ignore[assignment]
    tempfile.mkstemp = _forbid_tempfile  # type: ignore[assignment]
    os.open = _guarded_os_open  # type: ignore[assignment]
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(base_url=_CP_BASE_URL, transport=transport, timeout=15.0) as client:
            # 1. 纯内存打包与 verify_bytes 验真
            parent_bundle = {"system_prompts": {"system_0": "父版本提示词 v1"}}
            child_bundle = {"system_prompts": {"system_0": "子版本提示词 v2（零 /tmp 验真）"}}
            archive_bytes, archive_sha = _make_archive_bytes(
                "ckpt-child-v140",
                "子版本提示词 v2（零 /tmp 验真）",
                extra_evidence="零临时文件归档证据核验。",
            )
            verify_res = CheckpointArchiver().verify_bytes(archive_bytes)
            assert verify_res.sha256 == archive_sha
            rt_verify_res = RtCheckpointArchiver().verify_bytes(archive_bytes)
            assert rt_verify_res.sha256 == archive_sha

            # 1b. 多 gzip member 拼接、尾部垃圾与全零尾随字节拒收（双端归档器）
            for bad_label, bad_archive in (
                ("multi_gzip_member", archive_bytes + gzip.compress(b"smuggled-member")),
                ("trailing_garbage", archive_bytes + b"EVIL_TRAILING_GARBAGE"),
                ("trailing_zero_pad", archive_bytes + b"\x00" * 16),
            ):
                with pytest.raises(CheckpointArchiveError):
                    CheckpointArchiver().verify_bytes(bad_archive)
                with pytest.raises(RtCheckpointArchiveError):
                    RtCheckpointArchiver().verify_bytes(bad_archive)
                assert bad_label

            # 1c. 非法 UTF-8 与 JSON \u0054 转义泄密拦截（归档器 + 状态存储 HTTP）
            base_files = {
                "manifest.json": json.dumps({"checkpointId": "ckpt-leak", "runtimeKey": _RUNTIME_KEY}).encode("utf-8"),
                "eval_report.json": json.dumps({"gatePassed": True}).encode("utf-8"),
                "EVIDENCE.md": b"# clean\n",
                "patches/01.diff": b"--- a/surface/prompts/system_0.md\n+++ b/surface/prompts/system_0.md\n",
            }
            for bad_surface in (
                b"\xff-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
                b"\xffexpected_answer",
                b'{"leak": "SECRE\\u0054_MARKER"}',
            ):
                files_bad = {**base_files, "surface/prompts/system_0.json": bad_surface}
                with pytest.raises(CheckpointArchiveError):
                    CheckpointArchiver(verdict_markers=("SECRET_MARKER", "expected_answer")).pack_bytes(files_bad)
                with pytest.raises(RtCheckpointArchiveError):
                    RtCheckpointArchiver(verdict_markers=("SECRET_MARKER", "expected_answer")).pack_bytes(files_bad)

            # HTTP 状态端点严格 If-Match（"" / 空白 / W/ 弱 ETag -> 412）与非法 UTF-8 / \u0054 泄密（422）
            pq_sec = f"/internal/evolve/state/trace_cursor?runtimeKey={_RUNTIME_KEY}&tenantScope={_TENANT_SCOPE}&schemaVersion=1"
            for bad_state_body in (
                b'\xff{"k":"' + _LEAK_MARKER.encode("utf-8") + b'"}',
                b"\xff-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
                b'{"leak":"SECRE\\u0054_LEAK_TOKEN_V140"}',
            ):
                r_leak = await client.put(
                    pq_sec,
                    content=bad_state_body,
                    headers={
                        **build_hmac_headers(
                            method="PUT",
                            path_with_query=pq_sec,
                            secret=_HMAC_SECRET,
                            key_id=_HMAC_KEY_ID,
                            body=bad_state_body,
                        ),
                        "Content-Type": "application/json",
                    },
                )
                assert r_leak.status_code == 422, (bad_state_body, r_leak.status_code, r_leak.text)

            ok_body = b'{"cursor":"sec-1"}'
            r_sec_ok = await client.put(
                pq_sec,
                content=ok_body,
                headers={
                    **build_hmac_headers(
                        method="PUT", path_with_query=pq_sec, secret=_HMAC_SECRET, key_id=_HMAC_KEY_ID, body=ok_body
                    ),
                    "Content-Type": "application/json",
                },
            )
            assert r_sec_ok.status_code == 201
            sec_etag = r_sec_ok.headers["etag"].strip('"')
            for bad_if_match in ('""', "   ", f'W/"{sec_etag}"'):
                r_bad_im = await client.put(
                    pq_sec,
                    content=b'{"cursor":"sec-overwrite"}',
                    headers={
                        **build_hmac_headers(
                            method="PUT",
                            path_with_query=pq_sec,
                            secret=_HMAC_SECRET,
                            key_id=_HMAC_KEY_ID,
                            body=b'{"cursor":"sec-overwrite"}',
                        ),
                        "Content-Type": "application/json",
                        "If-Match": bad_if_match,
                    },
                )
                assert r_bad_im.status_code == 412, (bad_if_match, r_bad_im.status_code, r_bad_im.text)

            cp_cfg = ControlPlaneClientConfig(
                base_url=_CP_BASE_URL,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                default_upload_mode="multipart",
            )
            publisher = RestCheckpointPublisher(cp_cfg, client=client)

            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_KEY,
                checkpoint_id="ckpt-parent-v140",
                tenant_scope=_TENANT_SCOPE,
                bundle=parent_bundle,
                content_sha256=compute_bundle_sha256(parent_bundle),
                eval_summary={"gatePassed": True},
                status="eval_passed",
            )
            reg_child = await publisher.register_checkpoint(
                runtime_key=_RUNTIME_KEY,
                checkpoint_id="ckpt-child-v140",
                tenant_scope=_TENANT_SCOPE,
                parent_id="ckpt-parent-v140",
                bundle=child_bundle,
                content_sha256=compute_bundle_sha256(child_bundle),
                eval_summary={"gatePassed": True},
                archive_bytes=archive_bytes,
                archive_sha256=archive_sha,
                status="eval_passed",
            )
            assert reg_child["checkpointId"] == "ckpt-child-v140"

            # 1d. 跨租户同 checkpoint_id 物理隔离互不覆写回归
            bytes_ta, sha_ta = _make_archive_bytes("ckpt-shared-v140", "租户 A 专属提示词")
            bytes_tb, sha_tb = _make_archive_bytes("ckpt-shared-v140", "租户 B 专属提示词")
            bundle_ta = {"system_prompts": {"system_0": "租户 A 专属提示词"}}
            bundle_tb = {"system_prompts": {"system_0": "租户 B 专属提示词"}}
            reg_ta = await publisher.register_checkpoint(
                runtime_key=_RUNTIME_KEY,
                checkpoint_id="ckpt-shared-v140",
                tenant_scope="tenant_alpha",
                bundle=bundle_ta,
                content_sha256=compute_bundle_sha256(bundle_ta),
                eval_summary={"gatePassed": True},
                archive_bytes=bytes_ta,
                archive_sha256=sha_ta,
                status="eval_passed",
            )
            reg_tb = await publisher.register_checkpoint(
                runtime_key=_RUNTIME_KEY,
                checkpoint_id="ckpt-shared-v140",
                tenant_scope="tenant_beta",
                bundle=bundle_tb,
                content_sha256=compute_bundle_sha256(bundle_tb),
                eval_summary={"gatePassed": True},
                archive_bytes=bytes_tb,
                archive_sha256=sha_tb,
                status="eval_passed",
            )
            assert reg_ta["archiveUri"] != reg_tb["archiveUri"]
            admin_headers = {"Authorization": f"Bearer {_ADMIN_TOKEN}"}
            r_dl_ta = await client.get(
                "/checkpoints/ckpt-shared-v140/download",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": "tenant_alpha"},
                headers=admin_headers,
            )
            r_dl_tb = await client.get(
                "/checkpoints/ckpt-shared-v140/download",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": "tenant_beta"},
                headers=admin_headers,
            )
            assert r_dl_ta.status_code == 200 and r_dl_ta.headers["x-checkpoint-sha256"] == sha_ta
            assert r_dl_ta.content == bytes_ta
            assert r_dl_tb.status_code == 200 and r_dl_tb.headers["x-checkpoint-sha256"] == sha_tb
            assert r_dl_tb.content == bytes_tb

            # 2. 管理端检视 surfaceDiff / EVIDENCE.md & 下载归档全程零临时文件
            r_insp = await client.get(
                "/checkpoints/ckpt-child-v140/inspection",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_insp.status_code == 200, r_insp.text
            insp = r_insp.json()
            assert insp["integritySha256"] == archive_sha
            assert insp["surfaceDiff"]["hasParent"] is True
            assert "子版本提示词 v2" in insp["surfaceDiff"]["unifiedDiff"]
            assert "零临时文件归档证据核验" in insp["evidenceMarkdown"]

            r_dl = await client.get(
                "/checkpoints/ckpt-child-v140/download",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_dl.status_code == 200
            assert r_dl.headers["x-checkpoint-sha256"] == archive_sha
            assert r_dl.content == archive_bytes

            # 3. 构造门禁失败与 draft 候选，验证旧 AgentRuntimeHandlers 与新 EvolveAdminHandlers 完全一致
            for cid, status, gate_ok in (
                ("ckpt-fail-legacy", "eval_passed", False),
                ("ckpt-fail-new", "eval_passed", False),
                ("ckpt-draft-only", "draft", True),
            ):
                b = {"system_prompts": {"system_0": f"prompt-{cid}"}}
                await ckpt_store.put(
                    CheckpointRecord(
                        runtime_key=_RUNTIME_KEY,
                        tenant_scope=_TENANT_SCOPE,
                        checkpoint_id=cid,
                        status=status,  # type: ignore[arg-type]
                        eval_summary={"gatePassed": gate_ok},
                        bundle=b,
                        archive_uri=reg_child["archiveUri"],
                        archive_sha256=archive_sha,
                    )
                )

            legacy_handlers = AgentRuntimeHandlers(
                _make_dummy_coordinator(_RUNTIME_KEY),
                checkpoint_store=ckpt_store,
                evolve_run_store=run_store,
                archive_storage=obj_storage,
            )
            new_handlers = EvolveAdminHandlers(
                checkpoint_store=ckpt_store,
                evolve_run_store=run_store,
                default_runtime_key=_RUNTIME_KEY,
                archive_storage=obj_storage,
            )

            # gatePassed=False 无 forceOverride 均拒 409
            for label, handler, cid in (
                ("legacy", legacy_handlers, "ckpt-fail-legacy"),
                ("new", new_handlers, "ckpt-fail-new"),
            ):
                with pytest.raises(HTTPException) as exc_gate:
                    await handler.review_checkpoint(
                        cid,
                        CheckpointReviewBody(decision="approve", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE),
                    )
                assert exc_gate.value.status_code == 409, label
                assert exc_gate.value.detail["code"] == "CHECKPOINT_GATE_FAILED", label  # type: ignore[index]

                # forceOverride + reason 放行后均落 approved（而非 active）
                rev = await handler.review_checkpoint(
                    cid,
                    CheckpointReviewBody(
                        decision="approve",
                        force_override=True,
                        reason="人工复核放行",
                        runtime_key=_RUNTIME_KEY,
                        tenant_scope=_TENANT_SCOPE,
                    ),
                    admin_actor="admin-v140",
                )
                assert rev.status == "approved", (label, rev.status)

                # 未激活 draft 均无法切路由
                with pytest.raises(HTTPException) as exc_rt:
                    await handler.update_routing(
                        UpdateRoutingBody(
                            active_checkpoint_id="ckpt-draft-only",
                            runtime_key=_RUNTIME_KEY,
                            tenant_scope=_TENANT_SCOPE,
                        )
                    )
                assert exc_rt.value.status_code == 409, label
                assert exc_rt.value.detail["code"] == "CHECKPOINT_NOT_ROUTABLE", label  # type: ignore[index]

            # archive_storage=None 时两者下载均 fail-closed 404
            legacy_no_store = AgentRuntimeHandlers(_make_dummy_coordinator(_RUNTIME_KEY), checkpoint_store=ckpt_store)
            new_no_store = EvolveAdminHandlers(checkpoint_store=ckpt_store, default_runtime_key=_RUNTIME_KEY)
            for label, handler in (("legacy", legacy_no_store), ("new", new_no_store)):
                with pytest.raises(HTTPException) as exc_dl:
                    await handler.download_checkpoint_archive(
                        "ckpt-child-v140", runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE
                    )
                assert exc_dl.value.status_code == 404, label
                assert exc_dl.value.detail["code"] == "ARCHIVE_STORAGE_DISABLED", label  # type: ignore[index]

            return {
                "status": "ok",
                "zero_tmp_hooks_verified": True,
                "strict_if_match_and_leak_checks_verified": True,
                "gzip_multi_member_and_trailing_rejected": True,
                "cross_tenant_archive_isolation_verified": True,
                "multipart_archive_bytes_verified": True,
                "surface_diff_and_evidence_verified": True,
                "legacy_and_new_handlers_parity_verified": True,
            }
    finally:
        tempfile.NamedTemporaryFile = orig_named_tmp  # type: ignore[assignment]
        tempfile.mkstemp = orig_mkstemp  # type: ignore[assignment]
        os.open = orig_os_open  # type: ignore[assignment]
        await db_engine.dispose()


async def _scenario_5_minimal_host_adapter(work_dir: Path) -> dict[str, Any]:
    """场景 5：`examples/minimal_host_evolve_adapter.py` LOC、CLI 退出码、P0-1 计账对齐与 multipart 晋升闭环。"""
    assert _ADAPTER_PATH.is_file(), f"缺少样板文件: {_ADAPTER_PATH}"
    line_count = len(_ADAPTER_PATH.read_text(encoding="utf-8").splitlines())
    wc_proc = subprocess.run(["wc", "-l", str(_ADAPTER_PATH)], capture_output=True, text=True, check=True)
    wc_lines = int(wc_proc.stdout.strip().split()[0])
    assert wc_lines <= 200 and line_count <= 200, f"超过 200 LOC 上限: wc={wc_lines}, py={line_count}"

    clean_env = {"PATH": os.environ.get("PATH", ""), "EVOLVE_RUNTIME_KEY": "rt_minimal_e2e"}
    # 1. --check-config -> exit 0
    proc_ok = subprocess.run(
        [sys.executable, str(_ADAPTER_PATH), "--check-config", "--json-report"],
        env=clean_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == EXIT_OK, (proc_ok.stdout, proc_ok.stderr)
    chk_json = json.loads(proc_ok.stdout.strip())
    assert chk_json["check_config"] is True and chk_json["upload_mode"] == "multipart"

    # 2. 禁键 env -> exit 2 且零值回显
    proc_bad = subprocess.run(
        [sys.executable, str(_ADAPTER_PATH), "--check-config", "--json-report"],
        env={**clean_env, "DATABASE_URL": "postgres://u:TOP_SECRET_V140_PW@db/prod"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_bad.returncode == EXIT_CONFIG_OR_ENV_ERROR, (proc_bad.stdout, proc_bad.stderr)
    assert "DATABASE_URL" in proc_bad.stdout
    assert "TOP_SECRET_V140_PW" not in (proc_bad.stdout + proc_bad.stderr)

    # 3. 对接真实本地 FastAPI ASGITransport 控制面
    mod = _load_minimal_adapter_module()
    obj_storage = ObjectStorageCheckpointArchiveAdapter(InMemoryObjectStorageBackend(), bucket="smoke-bkt")
    db_path = work_dir / "v140_smoke.sqlite3"
    app, db_engine, ckpt_store, run_store, sql_state = await _build_control_plane_app(
        db_path, max_state_bytes=65536, archive_storage=obj_storage
    )

    trace_count_holder = {"count": 6}
    upload_content_types: list[str] = []

    @app.middleware("http")
    async def _capture_upload_ct(request: Request, call_next: Any) -> Any:
        if request.method == "POST" and request.url.path == "/internal/evolve/checkpoints":
            upload_content_types.append(request.headers.get("content-type", ""))
        return await call_next(request)

    @app.get("/internal/evolve/traces")
    async def _traces_endpoint(request: Request, _worker: Any = Depends(_build_worker_auth())) -> dict[str, Any]:
        req_scope = request.query_params.get("tenant_scope") or request.query_params.get("tenantScope") or _TENANT_SCOPE
        return {
            "items": [
                {
                    "case_id": f"smoke-{req_scope}-{i}",
                    "runtime_key": _RUNTIME_KEY,
                    "tenant_scope": req_scope,
                    "domain": "general",
                    "user_message": f"请说明指标 {i}",
                    "trajectory": [{"tool_name": "lookup_record", "args": {"id": str(i)}, "observation": f"val={i}"}],
                }
                for i in range(trace_count_holder["count"])
            ],
            "has_more": False,
        }

    def _sse_reply(content: str, *, p_tok: int = 20, c_tok: int = 10) -> httpx.Response:
        chunk_1 = json.dumps({"model": "smoke-model", "choices": [{"delta": {"content": content}}]}, ensure_ascii=False)
        chunk_2 = json.dumps({"choices": [{"delta": {}, "finish_reason": "stop"}]}, ensure_ascii=False)
        chunk_3 = json.dumps(
            {"choices": [], "usage": {"prompt_tokens": p_tok, "completion_tokens": c_tok, "total_tokens": p_tok + c_tok}},
            ensure_ascii=False,
        )
        sse = f"data: {chunk_1}\n\ndata: {chunk_2}\n\ndata: {chunk_3}\n\ndata: [DONE]\n\n"
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, content=sse.encode("utf-8"))

    role_counters: dict[str, _AtomicCounter] = {
        "probe": _AtomicCounter(),
        "diagnoser": _AtomicCounter(),
        "proposer": _AtomicCounter(),
        "judge": _AtomicCounter(),
    }
    real_total_tokens = _AtomicCounter()

    def _mock_llm(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        sys_msg = body["messages"][0]["content"]
        model = body.get("model", "")
        real_total_tokens.inc(30)
        if model == "probe-local":
            role_counters["probe"].inc()
            if "DOM 规则" in sys_msg:
                return _sse_reply("DOM 改进依据：根据记录查询结果，该指标数值准确无误。")
            return _sse_reply("基础说明：当前暂未引用记录依据。")
        if "根因诊断专家" in sys_msg:
            role_counters["diagnoser"].inc()
            return _sse_reply(json.dumps({"root_causes": ["缺乏显式依据引用"], "inv_focus": "约束", "dom_focus": "步骤"}))
        if "演进专家" in sys_msg:
            role_counters["proposer"].inc()
            dim = "DOM" if "`DOM`" in sys_msg else "INV"
            return _sse_reply(
                json.dumps(
                    {
                        "proposal_id": f"{dim.lower()}-smoke-1",
                        "target_key": "system_0",
                        "rationale": f"{dim} 烟雾测试改进",
                        "claims_edit": True,
                        "append_rules": [f"当用户询问指标时，遵循 {dim} 规则并引用 lookup_record 结果。"],
                    },
                    ensure_ascii=False,
                )
            )
        # Judge 响应：仅对引用依据的 DOM 候选回复判通过，形成可复现晋升门禁
        role_counters["judge"].inc()
        payload = json.loads(body["messages"][1]["content"])
        results = [
            {
                "case_id": item["case_id"],
                "passed": "DOM 改进依据" in json.dumps(item, ensure_ascii=False),
                "reason": "依据记录核验",
            }
            for item in payload["items"]
        ]
        return _sse_reply(json.dumps({"results": results}, ensure_ascii=False))

    def _fail_500_llm(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": {"message": "upstream boom"}})

    def _base_env(tenant_scope: str, **extra: str) -> dict[str, str]:
        return {
            "EVOLVE_RUNTIME_KEY": _RUNTIME_KEY,
            "EVOLVE_TENANT_SCOPE": tenant_scope,
            "EVOLVE_CONTROL_PLANE_URL": _CP_BASE_URL,
            "EVOLVE_TRACE_API_URL": _CP_BASE_URL,
            "EVOLVE_AUTH_MODE": "hmac",
            "EVOLVE_HMAC_KEY_ID": _HMAC_KEY_ID,
            "EVOLVE_HMAC_SECRET": _HMAC_SECRET,
            "EVOLVE_STRONG_LLM_BASE_URL": _LLM_BASE_URL,
            "EVOLVE_STRONG_LLM_MODEL": "strong-model",
            "EVOLVE_STRONG_LLM_API_KEY": "smoke-strong-key",
            "EVOLVE_PROBE_LLM_BASE_URL": _LLM_BASE_URL,
            "EVOLVE_PROBE_LLM_MODEL": "probe-local",
            "EVOLVE_PROBE_LLM_API_KEY": "smoke-probe-key",
            **extra,
        }

    try:
        fixture = TraceToReplayFixtureBuilder(allowed_tools=("lookup_record",)).build_from_trajectories(
            [[{"tool_name": "lookup_record", "args": {"id": str(i)}, "observation": f"val={i}"} for i in range(6)]]
        ).fixture
        async with (
            httpx.AsyncClient(base_url=_CP_BASE_URL, transport=httpx.ASGITransport(app=app)) as cp_client,
            httpx.AsyncClient(base_url=_LLM_BASE_URL, transport=httpx.MockTransport(_mock_llm)) as llm_client,
            httpx.AsyncClient(base_url=_LLM_BASE_URL, transport=httpx.MockTransport(_fail_500_llm)) as fail_llm_client,
        ):
            # 3a. P1-2：小样本池导致 split.diag 为空时必须跳过而非泄漏 holdout/regression
            trace_count_holder["count"] = 3
            skip_adapter = mod.MinimalHostEvolveAdapter(
                runtime_key=_RUNTIME_KEY,
                state_backend="rest",
                replay_fixture=fixture,
                http_client=cp_client,
                llm_http_client=llm_client,
            )
            skip_app = EvolveWorkerApp(
                skip_adapter,
                default_upload_mode="multipart",
                llm_router_factory=lambda s, g: mod._build_dual_slot_router(s, g, http_client=llm_client),
            )
            skip_settings = skip_app.load_settings(
                environ=_base_env("tenant_skip_3"), sample_per_set=2, max_cases=3
            )
            skip_report = await skip_app.run(settings=skip_settings, force_run=True)
            assert skip_report["status"] == "skipped"
            assert skip_report["exit_code"] == EXIT_OK
            assert skip_report["skipped"] is True
            assert "diag_split_empty" in skip_report["reason"]

            # 3b. 主烟测：sample_per_set=2, max_cases=6 -> 三集均非空，触发 PROMOTE_CANDIDATE -> multipart 上传
            trace_count_holder["count"] = 6
            captured_guard: list[Any] = []
            captured_router: list[Any] = []

            def _capture_router(s: Any, g: Any) -> Any:
                r = mod._build_dual_slot_router(s, g, http_client=llm_client)
                captured_guard.append(g)
                captured_router.append(r)
                return r

            promote_adapter = mod.MinimalHostEvolveAdapter(
                runtime_key=_RUNTIME_KEY,
                state_backend="rest",
                replay_fixture=fixture,
                http_client=cp_client,
                llm_http_client=llm_client,
            )
            promote_app = EvolveWorkerApp(
                promote_adapter,
                default_upload_mode="multipart",
                evolve_config=EvolveConfig(
                    tenant_scope=_TENANT_SCOPE,
                    gate_config=ThreeSetGateConfig(min_holdout_samples=2),
                    materialize_evidence=False,
                    write_archive_to_disk=False,
                ),
                llm_router_factory=_capture_router,
            )
            settings = promote_app.load_settings(
                environ=_base_env(_TENANT_SCOPE), sample_per_set=2, max_cases=6
            )
            report = await promote_app.run(settings=settings, force_run=True, checkpoint_id="ckpt-smoke-promote")
            assert report["exit_code"] == EXIT_OK, report
            assert report["decision"] == "PROMOTE_CANDIDATE", report
            assert report["final_stage"] == "awaiting_review", report
            assert any(ct.lower().startswith("multipart/form-data") for ct in upload_content_types), upload_content_types

            promoted_ckpt = await ckpt_store.get(
                runtime_key=_RUNTIME_KEY, checkpoint_id="ckpt-smoke-promote", tenant_scope=_TENANT_SCOPE
            )
            assert promoted_ckpt is not None and promoted_ckpt.archive_uri and promoted_ckpt.archive_sha256
            r_dl_smoke = await cp_client.get(
                "/checkpoints/ckpt-smoke-promote/download",
                params={"runtimeKey": _RUNTIME_KEY, "tenantScope": _TENANT_SCOPE},
                headers={"Authorization": f"Bearer {_ADMIN_TOKEN}"},
            )
            assert r_dl_smoke.status_code == 200
            assert r_dl_smoke.headers["x-checkpoint-sha256"] == promoted_ckpt.archive_sha256

            # P0-1 零漏计零双计：真实 LLM/judge 调用数 == router.total_usage_summary() == budget_guard
            assert len(captured_guard) == 1 and len(captured_router) == 1
            summary = captured_router[0].total_usage_summary()
            guard_snap = captured_guard[0].snapshot()
            total_real_calls = sum(c.value for c in role_counters.values())
            assert role_counters["judge"].value == summary["by_role"]["judge"]["calls"]
            assert role_counters["judge"].value == 9, role_counters["judge"].value
            assert total_real_calls == summary["calls"] == guard_snap.calls_used
            assert real_total_tokens.value == summary["total_tokens"] == guard_snap.tokens_used
            assert abs(summary["cost_usd"] - guard_snap.cost_usd) < 1e-8

            runs = await run_store.list_runs(runtime_key=_RUNTIME_KEY, tenant_scope=_TENANT_SCOPE)
            assert len(runs) >= 1

            # 3c. 退出码 4（预算熔断）
            budget_adapter = mod.MinimalHostEvolveAdapter(
                runtime_key=_RUNTIME_KEY,
                state_backend="rest",
                replay_fixture=fixture,
                http_client=cp_client,
                llm_http_client=llm_client,
            )
            budget_app = EvolveWorkerApp(
                budget_adapter,
                default_upload_mode="multipart",
                llm_router_factory=lambda s, g: mod._build_dual_slot_router(s, g, http_client=llm_client),
            )
            budget_settings = budget_app.load_settings(
                environ=_base_env("tenant_exit_budget", EVOLVE_MAX_CALLS="1"),
                sample_per_set=2,
                max_cases=6,
            )
            budget_report = await budget_app.run(
                settings=budget_settings, force_run=True, checkpoint_id="ckpt-smoke-budget"
            )
            assert budget_report["exit_code"] == EXIT_BUDGET_EXCEEDED, budget_report
            assert budget_report["budget_exceeded"] is True
            assert budget_report["status"] == "budget_exceeded"

            # 3d. 退出码 3（并发状态冲突未自愈）
            base_rest = RestEvolveStateStore(
                base_url=_CP_BASE_URL,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                client=cp_client,
            )
            conflict_store = _AlwaysConflictStateStore(
                base_rest, sql_state, target_namespaces=frozenset({"epoch_meta"})
            )
            conflict_adapter = mod.MinimalHostEvolveAdapter(
                runtime_key=_RUNTIME_KEY,
                state_store=conflict_store,
                replay_fixture=fixture,
                http_client=cp_client,
                llm_http_client=llm_client,
            )
            conflict_app = EvolveWorkerApp(
                conflict_adapter,
                default_upload_mode="multipart",
                llm_router_factory=lambda s, g: mod._build_dual_slot_router(s, g, http_client=llm_client),
            )
            conflict_settings = conflict_app.load_settings(
                environ=_base_env("tenant_exit_conflict"),
                sample_per_set=2,
                max_cases=6,
            )
            conflict_report = await conflict_app.run(
                settings=conflict_settings, force_run=True, checkpoint_id="ckpt-smoke-conflict"
            )
            assert conflict_report["exit_code"] == EXIT_STATE_CONFLICT, conflict_report
            assert conflict_report["state_conflict"] is True
            assert conflict_report["status"] == "state_conflict"

            # 3e. 退出码 1（普通运行失败）
            fail_adapter = mod.MinimalHostEvolveAdapter(
                runtime_key=_RUNTIME_KEY,
                state_backend="rest",
                replay_fixture=fixture,
                http_client=cp_client,
                llm_http_client=fail_llm_client,
            )
            fail_app = EvolveWorkerApp(
                fail_adapter,
                default_upload_mode="multipart",
                llm_router_factory=lambda s, g: mod._build_dual_slot_router(s, g, http_client=fail_llm_client),
            )
            fail_settings = fail_app.load_settings(
                environ=_base_env("tenant_exit_fail"),
                sample_per_set=2,
                max_cases=6,
            )
            fail_report = await fail_app.run(
                settings=fail_settings, force_run=True, checkpoint_id="ckpt-smoke-fail"
            )
            assert fail_report["exit_code"] == EXIT_RUN_FAILED, fail_report
            assert fail_report["status"] == "failed"
            assert fail_report["budget_exceeded"] is False
            assert fail_report["state_conflict"] is False

            return {
                "status": "ok",
                "adapter_wc_lines": wc_lines,
                "check_config_exit": proc_ok.returncode,
                "forbidden_env_exit": proc_bad.returncode,
                "empty_diag_skipped_verified": True,
                "smoke_exit_code": report["exit_code"],
                "smoke_decision": report["decision"],
                "multipart_upload_verified": True,
                "judge_real_calls": role_counters["judge"].value,
                "router_calls": summary["calls"],
                "budget_guard_calls": guard_snap.calls_used,
                "exit_code_1_verified": True,
                "exit_code_3_verified": True,
                "exit_code_4_verified": True,
                "usage_summary": summary,
            }
    finally:
        await db_engine.dispose()


def _scenario_6_minimal_evolve_isolation() -> dict[str, Any]:
    """场景 6：最小隔离 venv（仅装 `agent-evolve` 及其直接依赖）顶层导入零加载重依赖哨兵。"""
    min_venv = Path("/tmp/agent-kit-1.4.0-min-evolve-venv")
    if min_venv.exists():
        shutil.rmtree(min_venv)
    subprocess.run(["uv", "venv", str(min_venv)], check=True, capture_output=True, text=True)
    py_bin = str(min_venv / "bin" / "python")
    try:
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                py_bin,
                "tidaltolabs-agent-protocol==1.3.2",
                "tidaltolabs-agent-llm==1.3.2",
                "httpx",
                "pydantic",
                "pyyaml",
                "opentelemetry-api",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                py_bin,
                "--no-deps",
                "--force-reinstall",
                str(_DIST_DIR / "tidaltolabs_agent_core-1.3.2-py3-none-any.whl"),
                str(_DIST_DIR / "tidaltolabs_agent_eval-1.3.2-py3-none-any.whl"),
                str(_DIST_DIR / "tidaltolabs_agent_evolve-1.3.2-py3-none-any.whl"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        check_code = (
            "import importlib.util, json, sys\n"
            "import tidaltolabs, tidaltolabs.agent_evolve\n"
            "banned = ['sqlalchemy', 'fastapi', 'uvicorn', 'tidaltolabs.agent_runtime', 'tidaltolabs.safe_sql']\n"
            "loaded = [m for m in banned if any(k == m or k.startswith(m + '.') for k in sys.modules)]\n"
            "installed = [m for m in banned if importlib.util.find_spec(m) is not None]\n"
            "assert tidaltolabs.__file__ is None, f'PEP 420 broken: {tidaltolabs.__file__}'\n"
            "assert not loaded, f'banned loaded: {loaded}'\n"
            "assert not installed, f'banned installed: {installed}'\n"
            "print(json.dumps({'ok': True, 'loaded': loaded, 'installed': installed}))\n"
        )
        proc = subprocess.run([py_bin, "-c", check_code], check=True, capture_output=True, text=True)
        return {"status": "ok", **json.loads(proc.stdout.strip())}
    finally:
        shutil.rmtree(min_venv, ignore_errors=True)


# --- pytest 入口 ---
@pytest.mark.asyncio
async def test_scenario_1_pure_in_memory_loop() -> None:
    await _scenario_1_pure_in_memory_loop()


@pytest.mark.asyncio
async def test_scenario_2_rest_state_store_contract(tmp_path: Path) -> None:
    await _scenario_2_rest_state_store_contract(tmp_path)


@pytest.mark.asyncio
async def test_scenario_3_dual_dim_clone_and_readonly_stub() -> None:
    await _scenario_3_dual_dim_clone_and_readonly_stub()


@pytest.mark.asyncio
async def test_scenario_4_zero_tmp_archive_and_legacy_parity(tmp_path: Path) -> None:
    await _scenario_4_zero_tmp_archive_and_legacy_parity(tmp_path)


@pytest.mark.asyncio
async def test_scenario_5_minimal_host_adapter(tmp_path: Path) -> None:
    await _scenario_5_minimal_host_adapter(tmp_path)


def test_scenario_6_minimal_evolve_isolation() -> None:
    _scenario_6_minimal_evolve_isolation()


def main() -> int:
    work_dir = Path(tempfile.mkdtemp(prefix="agent-kit-v140-e2e-"))
    try:
        report = {
            "suite": "v1.4.0-closed-loop-e2e",
            "scenario_1_pure_in_memory": asyncio.run(_scenario_1_pure_in_memory_loop()),
            "scenario_2_rest_state_store": asyncio.run(_scenario_2_rest_state_store_contract(work_dir)),
            "scenario_3_dual_dim_clone_stub": asyncio.run(_scenario_3_dual_dim_clone_and_readonly_stub()),
            "scenario_4_zero_tmp_legacy_parity": asyncio.run(_scenario_4_zero_tmp_archive_and_legacy_parity(work_dir)),
            "scenario_5_minimal_host_adapter": asyncio.run(_scenario_5_minimal_host_adapter(work_dir)),
            "scenario_6_minimal_isolation": _scenario_6_minimal_evolve_isolation(),
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
