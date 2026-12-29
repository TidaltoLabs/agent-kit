#!/usr/bin/env python3
"""v1.3.0-rc.2 真跨仓零 Mock 端到端闭环 E2E 验证脚本。

覆盖全部 6 项 P0 与关键 P1 能力（真实本地 Uvicorn + 真实 aiosqlite + 真实 InMemoryObjectStorageBackend）：
1. 无 `TurnLifecycleCoordinator` 独立挂载 `create_evolve_admin_router` + `create_evolve_worker_router`
   及双角色强隔离鉴权（Admin Bearer Token / Worker HMAC-SHA256，跨角色与无凭据必返 401/403）；
2. Worker（HMAC 鉴权 + 非 `"global"` `tenant_scope`）双向闭环：
   - `RestStageReporter(auth_mode="hmac")` 上报阶段与三集得分；
   - `RestCheckpointPublisher` 上传真实 `.tar.gz` 归档（含 manifest/surface/patches/eval_report/EVIDENCE/checksums）
     并写入 `ObjectStorageCheckpointArchiveAdapter`；
   - `GET /checkpoints/{id}` 与 `GET /checkpoints/{id}/inspection`（含超小 `maxBytes` 截断验证）；
   - `POST /checkpoints/{id}/review` 无理由 `reject` 必返 422；带理由 `reject` 返 200；
   - `RestReviewFeedbackSyncer` 幂等回流 `ExperienceLibrary`（二次拉取不重复写 jsonl）；
   - `gatePassed=False` 直接 approve 必返 409 `CHECKPOINT_GATE_FAILED`；附 `forceOverride=True` + 非空 `reason`
     返 200 且默认落入 `approved`（而非 `active`）；
3. 对象存储流式下载与篡改拦截（核验响应头与字节一致，篡改对象存储字节后必返 409）；
4. 多世代 / 多运行时分页下推与响应头（`X-Total-Count` / `X-Has-More`），支持不传 `runtimeKey` 列表查询，
   以及未注入回调时 `POST /evolve/runs` 返 501；
5. `ShadowWriteInterceptor` 细粒度只读工具收紧（`deny_tools` + `deny_predicate`）与
   `ToolRecordReplayInterceptor` 离线无库录播回放（`on_miss="fail_closed"` 绝不调真实 handler）；
6. `MappedSqlCheckpointStore` 自定义 `t_ai_*` 表名映射、`verify_checkpoint_store_contract`、
   锁定引用完整性校验（`_verify_pinned_ref`）与 `AsyncTaskRecord` 溯源三字段；
7. 全 10 包 PEP 420 共存与最小 5 包（`protocol/llm/core/eval/evolve`）零反向泄漏哨兵。
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import JSON, Column, DateTime, Integer, MetaData, String, Table, Text, event, select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tidaltolabs.agent_core import (
    AgentContext,
    ModeSpec,
    ToolCallRequest,
    ToolRiskLevel,
    ToolSpec,
)
from tidaltolabs.agent_core.checkpoint import (
    ShadowWriteInterceptor,
    ToolRecordReplayInterceptor,
    ToolReplayFixture,
)
from tidaltolabs.agent_core.hooks import (
    ToolProceed,
    ToolShortCircuitErr,
    ToolShortCircuitOk,
)
from tidaltolabs.agent_evolve import (
    ControlPlaneClientConfig,
    ExperienceLibrary,
    RestCheckpointPublisher,
    RestReviewFeedbackSyncer,
    RestStageReporter,
)
from tidaltolabs.agent_evolve.worker import EvolveStageEvent
from tidaltolabs.agent_protocol import AsyncTaskRecord
from tidaltolabs.agent_runtime import (
    CheckpointArchiveError,
    CheckpointArchiver,
    CheckpointIntegrityError,
    CheckpointNotFoundError,
    CheckpointRecord,
    LocalFsCheckpointArchiveStorage,
    ObjectStorageCheckpointArchiveAdapter,
    PinnedCheckpointRef,
    compute_bundle_sha256,
)
from tidaltolabs.agent_runtime.runner._checkpoint_helper import _verify_pinned_ref
from tidaltolabs.agent_runtime.testing import (
    InMemoryObjectStorageBackend,
    verify_checkpoint_store_contract,
)
from tidaltolabs.agent_runtime_fastapi import (
    create_evolve_admin_router,
    create_evolve_worker_router,
)
from tidaltolabs.agent_runtime_sqlalchemy import (
    MappedSqlCheckpointStore,
    SqlAlchemyCheckpointStore,
    SqlAlchemyEvolveRunStore,
    build_checkpoint_tables,
)

# 默认最小 5 包隔离环境（protocol/llm/core/eval/evolve，指向本轮 GA 修瑕隔离环境）
DEFAULT_MIN5_VENV = Path("/tmp/agent-kit-1.3ga-min5-venv")

# 测试常量（仅本机内存回环专用，非真实生产凭据）
_ADMIN_TOKEN = "rc2-e2e-admin-token"
_HMAC_KEY_ID = "rc2-worker-key"
_HMAC_SECRET = "rc2-e2e-hmac-secret-value"
_TENANT_SCOPE = "tenant_acme"
_RUNTIME_ALPHA = "rt_alpha"
_RUNTIME_BETA = "rt_beta"

_MIN5_SENTINEL_CODE = r"""
import json
import sys

import tidaltolabs
import tidaltolabs.agent_protocol
import tidaltolabs.agent_llm
import tidaltolabs.agent_core
import tidaltolabs.agent_eval
import tidaltolabs.agent_evolve

assert getattr(tidaltolabs, "__file__", None) is None, (
    f"PEP 420 命名空间被破坏：tidaltolabs.__file__={getattr(tidaltolabs, '__file__', None)!r}"
)

forbidden_prefixes = (
    "sqlalchemy",
    "fastapi",
    "uvicorn",
    "tidaltolabs.agent_runtime",
    "tidaltolabs.safe_sql",
)
leaked = sorted(
    name for name in sys.modules
    if any(name == p or name.startswith(p + ".") for p in forbidden_prefixes)
)
assert not leaked, f"最小 5 包顶层导入意外加载了禁止模块：{leaked}"

print(json.dumps({
    "check": "min5_zero_reverse_leak",
    "namespace_file_is_none": True,
    "leaked_modules": leaked,
}, ensure_ascii=False))
"""


def _find_free_port() -> int:
    """在回环地址申请可用随机端口。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _make_sqlite_engine(db_path: Path) -> AsyncEngine:
    """创建启用外键与 WAL 安全的 `aiosqlite` 异步引擎。"""
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn: Any, _record: Any) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def _build_admin_auth_dependency(
    *,
    user_id: str = "admin-001",
    username: str = "张管理员",
    display_name: str | None = None,
) -> Any:
    """独立管理端 Bearer 鉴权依赖（拒绝无凭据或 Worker HMAC 请求）。"""

    async def _require_admin(request: Request) -> dict[str, str]:
        if request.headers.get("X-Evolve-Signature"):
            raise HTTPException(status_code=403, detail="Worker 凭据禁止访问管理端接口")
        auth = request.headers.get("Authorization") or ""
        if not auth.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="缺少管理端 Bearer Token")
        token = auth[len("Bearer ") :].strip()
        if not hmac.compare_digest(token, _ADMIN_TOKEN):
            raise HTTPException(status_code=403, detail="管理端 Token 无效")
        actor = {"user_id": user_id, "username": username}
        if display_name is not None:
            actor["display_name"] = display_name
        return actor

    return _require_admin


def _build_worker_auth_dependency() -> Any:
    """独立 Worker HMAC-SHA256 验签依赖（拒绝 Admin Token 与篡改签名）。"""

    async def _require_worker(request: Request) -> dict[str, str]:
        auth = request.headers.get("Authorization") or ""
        if auth.startswith("Bearer "):
            raise HTTPException(status_code=403, detail="管理端 Bearer Token 禁止访问 Worker 内部接口")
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
            raise HTTPException(status_code=401, detail="HMAC 时间戳格式非法") from exc
        if abs(int(time.time()) - ts_int) > 300:
            raise HTTPException(status_code=401, detail="HMAC 请求已过期")
        body = await request.body()
        path_with_query = request.url.path
        if request.url.query:
            path_with_query = f"{path_with_query}?{request.url.query}"
        body_sha = hashlib.sha256(body).hexdigest()
        canonical = f"{request.method.upper()}\n{path_with_query}\n{ts_raw}\n{body_sha}"
        expected = "sha256=" + hmac.new(
            _HMAC_SECRET.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig_hdr, expected):
            raise HTTPException(status_code=403, detail="HMAC 签名校验失败")
        return {"worker_id": key_id}

    return _require_worker


class _UvicornServerThread:
    """在后台线程运行真实端口 Uvicorn FastAPI 宿主。"""

    def __init__(self, app: FastAPI) -> None:
        self.port = _find_free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        config = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="warning")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    def start(self, timeout_sec: float = 10.0) -> None:
        self._thread.start()
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            if self._server.started:
                return
            if not self._thread.is_alive():
                raise RuntimeError("Uvicorn 服务线程提前退出")
            time.sleep(0.05)
        raise TimeoutError(f"Uvicorn 未在 {timeout_sec}s 内启动")

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5.0)


def _create_sample_archive(
    work_dir: Path,
    *,
    runtime_key: str,
    checkpoint_id: str,
    prompt_text: str,
    eval_report: dict[str, Any],
) -> tuple[Path, str]:
    """用 `CheckpointArchiver` 打包包含全量标准成员的确定性 `.tar.gz`。"""
    src_dir = work_dir / f"src_{checkpoint_id}"
    (src_dir / "surface").mkdir(parents=True, exist_ok=True)
    (src_dir / "patches").mkdir(parents=True, exist_ok=True)

    (src_dir / "manifest.json").write_text(
        json.dumps(
            {
                "runtimeKey": runtime_key,
                "checkpointId": checkpoint_id,
                "tenantScope": _TENANT_SCOPE,
                "appVersion": "1.3.0",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (src_dir / "surface" / "system_prompt.md").write_text(prompt_text, encoding="utf-8")
    (src_dir / "patches" / "001-tighten-sql.patch").write_text(
        "--- a/surface/system_prompt.md\n"
        "+++ b/surface/system_prompt.md\n"
        "@@ -1 +1 @@\n"
        "-旧版提示词：直接执行查询。\n"
        f"+{prompt_text}\n",
        encoding="utf-8",
    )
    (src_dir / "eval_report.json").write_text(
        json.dumps(eval_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    # 写入足够长的 EVIDENCE.md 以验证 maxBytes=1024 时必然触发截断
    evidence_body = (
        f"# 演进证据报告（{checkpoint_id}）\n\n"
        "本候选修复了复合条件查询的遗漏边界，三集评测指标均满足门禁。\n\n"
        + ("- 验证样本明细：查询参数绑定安全、只读约束生效、未触发额外副作用。\n" * 40)
    )
    (src_dir / "EVIDENCE.md").write_text(evidence_body, encoding="utf-8")

    out_path = work_dir / f"{checkpoint_id}.tar.gz"
    pack_res = CheckpointArchiver().pack(src_dir, out_path)
    return out_path, pack_res.sha256


async def _test_http_closed_loop(work_dir: Path) -> dict[str, Any]:
    """覆盖场景 1–4：独立路由挂载、鉴权隔离、HMAC 双向闭环、流式下载与篡改拦截、分页下推。"""
    db_path = work_dir / "rc2_e2e.sqlite3"
    engine = _make_sqlite_engine(db_path)
    bundle = build_checkpoint_tables(table_prefix="agent_")
    async with engine.begin() as conn:
        await conn.run_sync(bundle.metadata.create_all)

    ckpt_store = SqlAlchemyCheckpointStore(engine, tables=bundle)
    run_store = SqlAlchemyEvolveRunStore(engine, tables=bundle)

    # 真实内存对象存储后端 + 适配器
    obj_backend = InMemoryObjectStorageBackend()
    archive_storage = ObjectStorageCheckpointArchiveAdapter(
        obj_backend,
        prefix="checkpoints/",
        uri_scheme="s3://",
        bucket="rc2-bucket",
    )

    # 场景 1：仅挂载独立管理端与 Worker 端路由，绝不引入 TurnLifecycleCoordinator
    app = FastAPI(title="RC2 Standalone Evolve Control Plane")
    app.include_router(
        create_evolve_admin_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            admin_auth_dependency=Depends(_build_admin_auth_dependency()),
            default_runtime_key=_RUNTIME_ALPHA,
            archive_storage=archive_storage,
            leak_markers=("expected_answer", "sk-secret"),
            # 刻意不注入 trigger_evolve_run 回调，用于校验 501
        )
    )
    app.include_router(
        create_evolve_worker_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            worker_auth_dependency=Depends(_build_worker_auth_dependency()),
            archive_storage=archive_storage,
        )
    )
    # 挂载返回 JSONResponse 的 response_wrapper 路由，用于校验分页响应头透传（GA-1）
    app.include_router(
        create_evolve_admin_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            admin_auth_dependency=Depends(
                _build_admin_auth_dependency(
                    user_id="admin-002",
                    username="mgr",
                    display_name="王服务端管理员",
                )
            ),
            default_runtime_key=_RUNTIME_ALPHA,
            archive_storage=archive_storage,
            leak_markers=("expected_answer", "sk-secret"),
            response_wrapper=lambda payload: JSONResponse(
                content={"code": 0, "data": jsonable_encoder(payload)}
            ),
            prefix="/wrapped",
        )
    )
    # 挂载自定义 admin_display_name_extractor 路由（GA-3）
    app.include_router(
        create_evolve_admin_router(
            checkpoint_store=ckpt_store,
            evolve_run_store=run_store,
            admin_auth_dependency=Depends(
                _build_admin_auth_dependency(
                    user_id="admin-003",
                    username="reviewer",
                    display_name="应被自定义提取器覆盖",
                )
            ),
            default_runtime_key=_RUNTIME_ALPHA,
            archive_storage=archive_storage,
            admin_display_name_extractor=lambda actor: f"自定义-{actor['user_id']}",
            prefix="/custom-extractor",
        )
    )

    server = _UvicornServerThread(app)
    server.start()
    admin_headers = {"Authorization": f"Bearer {_ADMIN_TOKEN}"}

    try:
        async with httpx.AsyncClient(base_url=server.base_url, timeout=15.0) as client:
            # --- 1. 双角色强鉴权与跨角色拦截 ---
            r_no_auth_admin = await client.get("/checkpoints")
            assert r_no_auth_admin.status_code == 401, r_no_auth_admin.text

            r_no_auth_worker = await client.get("/internal/evolve/reviews")
            assert r_no_auth_worker.status_code == 401, r_no_auth_worker.text

            r_admin_to_worker = await client.get("/internal/evolve/reviews", headers=admin_headers)
            assert r_admin_to_worker.status_code in (401, 403), r_admin_to_worker.text

            cp_cfg = ControlPlaneClientConfig(
                base_url=server.base_url,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                allow_insecure_http=True,
            )
            worker_hdrs = cp_cfg.build_headers(method="GET", path_with_query="/checkpoints")
            r_worker_to_admin = await client.get("/checkpoints", headers=worker_hdrs)
            assert r_worker_to_admin.status_code in (401, 403), r_worker_to_admin.text

            # 篡改 HMAC 签名必被拒绝
            bad_hdrs = dict(worker_hdrs)
            bad_hdrs["X-Evolve-Signature"] = "sha256=" + ("0" * 64)
            r_bad_sig = await client.get("/internal/evolve/reviews", headers=bad_hdrs)
            assert r_bad_sig.status_code in (401, 403), r_bad_sig.text

            # --- 2. Worker HMAC 双向闭环（非 global tenant_scope）---
            reporter = RestStageReporter(
                base_url=server.base_url,
                auth_mode="hmac",
                hmac_key_id=_HMAC_KEY_ID,
                hmac_secret=_HMAC_SECRET,
                allow_insecure_http=True,
                client=client,
            )
            ev = EvolveStageEvent(
                evolve_run_id="run-rc2-001",
                runtime_key=_RUNTIME_ALPHA,
                tenant_scope=_TENANT_SCOPE,
                app_version="1.3.0",
                app_base_commit="abc1234",
                stage="eval_gating",
                base_checkpoint_id="cp-parent-001",
                result_checkpoint_id="cp-cand-001",
                diag_score=0.92,
                regression_score=0.95,
                holdout_score=0.90,
                tool_error_rate=0.02,
                avg_steps=3.5,
                prompt_chars=1280,
                overfit_suspected=False,
                tokens_used=2400,
                cost_usd=0.03,
            )
            await reporter(ev)

            r_runs = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_runs.status_code == 200, r_runs.text
            runs_data = r_runs.json()
            assert len(runs_data) == 1
            run_row = runs_data[0]
            assert run_row["diagScore"] == 0.92
            assert run_row["regressionScore"] == 0.95
            assert run_row["holdoutScore"] == 0.90
            assert run_row["toolErrorRate"] == 0.02
            assert run_row["avgSteps"] == 3.5
            assert run_row["promptChars"] == 1280
            # R09 P1-03：overfit_suspected 必须在 agent_evolve_run / GET /evolve/runs 中完整落库回读
            assert run_row.get("overfitSuspected") is False, run_row
            overfit_persisted = True

            publisher = RestCheckpointPublisher(cp_cfg, client=client)

            # 先注册父版本 cp-parent-001，供 surfaceDiff 对比
            parent_bundle = {
                "system_prompts": {"main": "旧版提示词：直接执行查询。"},
                "patches": [],
            }
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-parent-001",
                bundle=parent_bundle,
                tenant_scope=_TENANT_SCOPE,
                app_version="1.3.0",
                app_base_commit="abc1234",
                min_code_version="1.3.0",
                evolve_run_id="run-rc2-001",
                eval_summary={"gatePassed": True, "holdoutScore": 0.85},
                status="eval_passed",
            )

            # 构建候选版本真实 .tar.gz 归档并上传至 ObjectStorageCheckpointArchiveAdapter
            cand_prompt = "新版提示词：先验证只读边界，再绑定参数执行查询。"
            cand_eval = {
                "gatePassed": True,
                "diagScore": 0.92,
                "regressionScore": 0.95,
                "holdoutScore": 0.90,
                "overfitSuspected": False,
            }
            archive_path, archive_sha = _create_sample_archive(
                work_dir,
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-cand-001",
                prompt_text=cand_prompt,
                eval_report=cand_eval,
            )
            cand_bytes = archive_path.read_bytes()
            cand_bundle = {
                "system_prompts": {"main": cand_prompt},
                "patches": [{"path": "patches/001-tighten-sql.patch"}],
            }
            reg_res = await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-cand-001",
                bundle=cand_bundle,
                tenant_scope=_TENANT_SCOPE,
                app_version="1.3.0",
                app_base_commit="abc1234",
                min_code_version="1.3.0",
                parent_id="cp-parent-001",
                evolve_run_id="run-rc2-001",
                eval_summary=cand_eval,
                archive_path=archive_path,
                archive_sha256=archive_sha,
                status="eval_passed",
            )
            assert reg_res["checkpointId"] == "cp-cand-001"
            archive_uri = reg_res["archiveUri"]
            assert archive_uri and archive_uri.startswith("s3://rc2-bucket/checkpoints/")

            # GET 详情
            r_detail = await client.get(
                "/checkpoints/cp-cand-001",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_detail.status_code == 200, r_detail.text
            detail = r_detail.json()
            assert detail["archiveAvailable"] is True
            assert detail["archiveSha256"] == archive_sha
            assert detail["patchCount"] == 1

            # GET 在线安全检视（全字段）
            r_insp = await client.get(
                "/checkpoints/cp-cand-001/inspection",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "sections": "manifest,evidence,eval_report,patches,surface_diff",
                },
                headers=admin_headers,
            )
            assert r_insp.status_code == 200, r_insp.text
            insp = r_insp.json()
            assert insp["manifest"]["checkpointId"] == "cp-cand-001"
            assert insp["evalReport"]["holdoutScore"] == 0.90
            assert "演进证据报告（cp-cand-001）" in (insp["evidenceMarkdown"] or "")
            assert len(insp["patches"]) == 1
            assert insp["surfaceDiff"]["hasParent"] is True
            assert "新版提示词" in insp["surfaceDiff"]["unifiedDiff"]
            assert insp["truncated"] is False

            # 超小 maxBytes 触发截断
            r_insp_trunc = await client.get(
                "/checkpoints/cp-cand-001/inspection",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "sections": "evidence,patches,surface_diff",
                    "maxBytes": 1024,
                },
                headers=admin_headers,
            )
            assert r_insp_trunc.status_code == 200, r_insp_trunc.text
            insp_trunc = r_insp_trunc.json()
            assert insp_trunc["truncated"] is True
            assert len(insp_trunc["truncationReasons"]) >= 1

            # Reject 无理由 -> 必返 422
            r_rej_empty = await client.post(
                "/checkpoints/cp-cand-001/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "decision": "reject",
                },
                headers=admin_headers,
            )
            assert r_rej_empty.status_code == 422, r_rej_empty.text

            # Reject 附明确理由与审阅人姓名 -> 200
            reject_reason = "边界用例：未处理空日期区间过滤，需补充约束。"
            r_rej_ok = await client.post(
                "/checkpoints/cp-cand-001/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "decision": "reject",
                    "reason": reject_reason,
                    "reviewedByName": "李审阅",
                },
                headers=admin_headers,
            )
            assert r_rej_ok.status_code == 200, r_rej_ok.text
            rej_data = r_rej_ok.json()
            assert rej_data["status"] == "rejected"
            assert rej_data["reviewedByName"] == "李审阅"

            # RestReviewFeedbackSyncer 第一次同步写入 ExperienceLibrary
            lib_dir = work_dir / "exp_library"
            library = ExperienceLibrary(lib_dir, _RUNTIME_ALPHA)
            syncer = RestReviewFeedbackSyncer(
                cp_cfg,
                library,
                runtime_key=_RUNTIME_ALPHA,
                tenant_scope=_TENANT_SCOPE,
                state_path=work_dir / "sync_state.json",
                client=client,
            )
            sync1 = await syncer.sync()
            assert sync1.fetched_count == 1, sync1
            assert sync1.applied_count == 1, sync1
            index_md = (library.library_dir / "INDEX.md").read_text(encoding="utf-8")
            assert reject_reason in index_md
            jsonl_files = sorted(lib_dir.rglob("*.jsonl"))
            assert len(jsonl_files) >= 1
            first_line_counts = {
                str(p): len(p.read_text(encoding="utf-8").splitlines()) for p in jsonl_files
            }

            # 第二次同步：幂等不重复写 jsonl
            sync2 = await syncer.sync()
            assert sync2.applied_count == 0, sync2
            second_line_counts = {
                str(p): len(p.read_text(encoding="utf-8").splitlines()) for p in sorted(lib_dir.rglob("*.jsonl"))
            }
            assert second_line_counts == first_line_counts

            # 门禁失败候选：直接 approve -> 409 CHECKPOINT_GATE_FAILED
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-gate-fail",
                bundle={"system_prompts": {"main": "退化版本"}},
                tenant_scope=_TENANT_SCOPE,
                app_version="1.3.0",
                app_base_commit="abc1234",
                min_code_version="1.3.0",
                eval_summary={"gatePassed": False, "holdoutScore": 0.41},
                status="eval_passed",
            )
            r_gate_block = await client.post(
                "/checkpoints/cp-gate-fail/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "decision": "approve",
                },
                headers=admin_headers,
            )
            assert r_gate_block.status_code == 409, r_gate_block.text
            assert "CHECKPOINT_GATE_FAILED" in r_gate_block.text

            # 附 forceOverride=True + 非空 reason -> 200 且默认落入 approved
            r_gate_override = await client.post(
                "/checkpoints/cp-gate-fail/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "decision": "approve",
                    "forceOverride": True,
                    "reason": "紧急灰度回滚验证，经双人审批临时放行。",
                },
                headers=admin_headers,
            )
            assert r_gate_override.status_code == 200, r_gate_override.text
            assert r_gate_override.json()["status"] == "approved"

            # --- 3. 对象存储流式下载与篡改拦截 ---
            r_dl = await client.get(
                "/checkpoints/cp-cand-001/download",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_dl.status_code == 200, r_dl.text
            assert r_dl.headers["content-disposition"].startswith("attachment;")
            assert r_dl.headers["x-content-type-options"] == "nosniff"
            assert r_dl.headers["x-checkpoint-sha256"] == archive_sha
            assert r_dl.content == cand_bytes

            # 直接篡改对象存储中的归档字节 -> 再次下载必返 409
            obj_key = archive_uri.removeprefix("s3://rc2-bucket/")
            assert obj_backend.has_object(obj_key)
            await obj_backend.put_bytes(obj_key, b"corrupted-archive-bytes", content_type="application/gzip")
            r_dl_tampered = await client.get(
                "/checkpoints/cp-cand-001/download",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_dl_tampered.status_code == 409, r_dl_tampered.text

            # --- 4. 多世代 / 多运行时分页下推与 501 ---
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-legacy-120",
                bundle={"system_prompts": {"main": "1.2 世代"}},
                tenant_scope=_TENANT_SCOPE,
                app_version="1.2.0",
                app_base_commit="old1200",
                min_code_version="1.2.0",
                status="eval_passed",
            )
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_BETA,
                checkpoint_id="cp-beta-130",
                bundle={"system_prompts": {"main": "Beta 运行时 1.3"}},
                tenant_scope=_TENANT_SCOPE,
                app_version="1.3.0",
                app_base_commit="beta130",
                min_code_version="1.3.0",
                status="eval_passed",
            )

            # 跨运行时 + 按 appVersion 分页下推（rt_alpha 3 条 + rt_beta 1 条 = 4 条 1.3.0）
            r_page = await client.get(
                "/checkpoints",
                params={
                    "appVersion": "1.3.0",
                    "tenantScope": _TENANT_SCOPE,
                    "limit": 1,
                    "offset": 0,
                },
                headers=admin_headers,
            )
            assert r_page.status_code == 200, r_page.text
            assert len(r_page.json()) == 1
            assert r_page.headers["x-total-count"] == "4"
            assert r_page.headers["x-has-more"] == "true"

            r_all_rt = await client.get(
                "/checkpoints",
                params={"tenantScope": _TENANT_SCOPE, "limit": 20, "offset": 0},
                headers=admin_headers,
            )
            assert r_all_rt.status_code == 200, r_all_rt.text
            runtime_keys_seen = {item["runtimeKey"] for item in r_all_rt.json()}
            assert runtime_keys_seen == {_RUNTIME_ALPHA, _RUNTIME_BETA}
            assert r_all_rt.headers["x-total-count"] == "5"
            assert r_all_rt.headers["x-has-more"] == "false"

            # 未注入 trigger_evolve_run 回调 -> 501
            r_trigger_501 = await client.post(
                "/evolve/runs",
                json={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": _TENANT_SCOPE},
                headers=admin_headers,
            )
            assert r_trigger_501.status_code == 501, r_trigger_501.text

            # --- R09 P1 回归专项断言（使用独立 tenant_scope="tenant_r09" 避免干扰既有分页计数）---
            r09_scope = "tenant_r09"

            async def _worker_post_json(path: str, payload: dict[str, Any]) -> httpx.Response:
                raw_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                hdrs = cp_cfg.build_headers(method="POST", path_with_query=path, body=raw_body)
                hdrs["Content-Type"] = "application/json"
                return await client.post(path, content=raw_body, headers=hdrs)

            # R09-1：overfit_suspected 与 eval_summary（含 gate_verdict.passed 与顶层 gatePassed）拒收/过拟合态完整落库与回读
            overfit_eval_summary = {
                "gate_verdict": {"passed": False, "reason": "overfit_detected"},
                "gatePassed": False,
                "diagScore": 0.96,
                "holdoutScore": 0.52,
            }
            r_overfit_evt = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-overfit",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "rejected",
                    "diagScore": 0.96,
                    "holdoutScore": 0.52,
                    "overfitSuspected": True,
                    "evalSummary": overfit_eval_summary,
                },
            )
            assert r_overfit_evt.status_code == 200, r_overfit_evt.text

            r_overfit_list = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": r09_scope},
                headers=admin_headers,
            )
            assert r_overfit_list.status_code == 200, r_overfit_list.text
            overfit_rows = [row for row in r_overfit_list.json() if row["evolveRunId"] == "run-r09-overfit"]
            assert len(overfit_rows) == 1, r_overfit_list.text
            assert overfit_rows[0]["overfitSuspected"] is True
            assert overfit_rows[0]["evalSummary"]["gate_verdict"]["passed"] is False
            assert overfit_rows[0]["evalSummary"]["gatePassed"] is False

            # 直接核验 SQLite 表 agent_evolve_run 物理落库
            async with engine.connect() as conn:
                tbl_run = bundle.evolve_run
                db_row = (
                    await conn.execute(select(tbl_run).where(tbl_run.c.evolve_run_id == "run-r09-overfit"))
                ).mappings().one()
                assert db_row["overfit_suspected"] is True
                assert db_row["eval_summary_json"]["gate_verdict"]["passed"] is False
                assert db_row["eval_summary_json"]["gatePassed"] is False

            # R09-2：timestamp（兼容 event_timestamp）正确锚定为 started_at
            ts_anchor_a = "2024-06-15T08:30:00+00:00"
            r_ts_a = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-ts-legacy",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "collecting",
                    "timestamp": ts_anchor_a,
                },
            )
            assert r_ts_a.status_code == 200, r_ts_a.text
            assert datetime.fromisoformat(r_ts_a.json()["startedAt"].replace("Z", "+00:00")) == datetime(
                2024, 6, 15, 8, 30, 0, tzinfo=timezone.utc
            )

            ts_anchor_b = "2024-07-01T12:00:00+00:00"
            r_ts_b = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-ts-event",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "collecting",
                    "event_timestamp": ts_anchor_b,
                },
            )
            assert r_ts_b.status_code == 200, r_ts_b.text
            assert datetime.fromisoformat(r_ts_b.json()["startedAt"].replace("Z", "+00:00")) == datetime(
                2024, 7, 1, 12, 0, 0, tzinfo=timezone.utc
            )

            # R09-3：PUT /routing 拒绝激活 rejected 与 draft 状态 checkpoint（HTTP 409）
            draft_bundle = {"system_prompts": {"main": "草稿提示词"}}
            r_reg_draft = await _worker_post_json(
                "/internal/evolve/checkpoints",
                {
                    "runtimeKey": _RUNTIME_ALPHA,
                    "checkpointId": "cp-r09-draft",
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "bundle": draft_bundle,
                    "contentSha256": compute_bundle_sha256(draft_bundle),
                    "status": "draft",
                },
            )
            assert r_reg_draft.status_code in (200, 201), r_reg_draft.text

            r_route_rejected = await client.put(
                "/routing",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "activeCheckpointId": "cp-cand-001",
                },
                headers=admin_headers,
            )
            assert r_route_rejected.status_code == 409, r_route_rejected.text
            assert "CHECKPOINT_NOT_ROUTABLE" in r_route_rejected.text

            r_route_draft = await client.put(
                "/routing",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "activeCheckpointId": "cp-r09-draft",
                },
                headers=admin_headers,
            )
            assert r_route_draft.status_code == 409, r_route_draft.text
            assert "CHECKPOINT_NOT_ROUTABLE" in r_route_draft.text

            # 正向对照：已 approved 的 cp-gate-fail 可正常激活
            r_route_approved = await client.put(
                "/routing",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": _TENANT_SCOPE,
                    "activeCheckpointId": "cp-gate-fail",
                },
                headers=admin_headers,
            )
            assert r_route_approved.status_code == 200, r_route_approved.text

            # R09-4：纯嵌套 eval_summary={"gate_verdict": {"passed": False}} 直接 approve 返 409
            nested_bundle = {"system_prompts": {"main": "嵌套门禁失败候选"}}
            r_reg_nested = await _worker_post_json(
                "/internal/evolve/checkpoints",
                {
                    "runtimeKey": _RUNTIME_ALPHA,
                    "checkpointId": "cp-r09-nested-fail",
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "bundle": nested_bundle,
                    "contentSha256": compute_bundle_sha256(nested_bundle),
                    "evalSummary": {"gate_verdict": {"passed": False}},
                    "status": "eval_passed",
                },
            )
            assert r_reg_nested.status_code in (200, 201), r_reg_nested.text
            r_nested_approve = await client.post(
                "/checkpoints/cp-r09-nested-fail/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "decision": "approve",
                },
                headers=admin_headers,
            )
            assert r_nested_approve.status_code == 409, r_nested_approve.text
            assert "CHECKPOINT_GATE_FAILED" in r_nested_approve.text

            # R09-5：EVIDENCE.md 与大小写变体 EXPECTED_ANSWER / SK-SECRET 在 /inspection 预览中被拦截
            leak_src_dir = work_dir / "src_cp_r09_leak"
            (leak_src_dir / "surface").mkdir(parents=True, exist_ok=True)
            (leak_src_dir / "patches").mkdir(parents=True, exist_ok=True)
            (leak_src_dir / "manifest.json").write_text(
                json.dumps({"runtimeKey": _RUNTIME_ALPHA, "checkpointId": "cp-r09-leak"}),
                encoding="utf-8",
            )
            (leak_src_dir / "eval_report.json").write_text(
                json.dumps({"gatePassed": True}),
                encoding="utf-8",
            )
            (leak_src_dir / "surface" / "system_prompt.md").write_text("正常提示词内容", encoding="utf-8")
            (leak_src_dir / "EVIDENCE.md").write_text(
                "# 证据\n发现泄漏标记 EXPECTED_ANSWER 与 SK-SECRET-12345。\n",
                encoding="utf-8",
            )
            leak_archive = work_dir / "cp-r09-leak.tar.gz"
            leak_pack = CheckpointArchiver().pack(leak_src_dir, leak_archive)
            try:
                CheckpointArchiver(verdict_markers=("expected_answer", "sk-secret")).verify(leak_archive)
                raise AssertionError("预期 CheckpointArchiver.verify 拦截含大写泄密词的 EVIDENCE.md")
            except CheckpointArchiveError:
                pass

            leak_bundle = {"system_prompts": {"main": "含泄密证据的归档"}}
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-r09-leak",
                bundle=leak_bundle,
                tenant_scope=r09_scope,
                app_version="1.3.0",
                app_base_commit="leak130",
                min_code_version="1.3.0",
                archive_path=leak_archive,
                archive_sha256=leak_pack.sha256,
                status="eval_passed",
            )
            r_insp_leak = await client.get(
                "/checkpoints/cp-r09-leak/inspection",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "sections": "evidence",
                },
                headers=admin_headers,
            )
            assert r_insp_leak.status_code == 400, r_insp_leak.text

            # 无归档回落分支在 eval_summary 含大写泄密词时亦被拦截
            fallback_leak_bundle = {"system_prompts": {"main": "无归档回落泄密"}}
            r_reg_fb_leak = await _worker_post_json(
                "/internal/evolve/checkpoints",
                {
                    "runtimeKey": _RUNTIME_ALPHA,
                    "checkpointId": "cp-r09-fb-leak",
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "bundle": fallback_leak_bundle,
                    "contentSha256": compute_bundle_sha256(fallback_leak_bundle),
                    "evalSummary": {"note": "leak SK-SECRET in eval summary"},
                    "status": "eval_passed",
                },
            )
            assert r_reg_fb_leak.status_code in (200, 201), r_reg_fb_leak.text
            r_insp_fb_leak = await client.get(
                "/checkpoints/cp-r09-fb-leak/inspection",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "sections": "eval_report",
                },
                headers=admin_headers,
            )
            assert r_insp_fb_leak.status_code == 400, r_insp_fb_leak.text

            # R09-6：list_reviews 在存在 205 条较新 draft 时不截断旧的 rejected 记录
            bulk_scope = "tenant_r09_bulk"
            old_ts = datetime.now(timezone.utc) - timedelta(days=5)
            old_rej_bundle = {"system_prompts": {"main": "旧的已驳回记录"}}
            await ckpt_store.put(
                CheckpointRecord(
                    runtime_key=_RUNTIME_ALPHA,
                    tenant_scope=bulk_scope,
                    checkpoint_id="cp-r09-old-rejected",
                    app_version="1.3.0",
                    app_base_commit="bulk000",
                    min_code_version="1.3.0",
                    content_sha256=compute_bundle_sha256(old_rej_bundle),
                    status="rejected",
                    origin="harness2_evolve",
                    bundle=old_rej_bundle,
                    review_note="历史驳回原因不应被截断",
                    reviewed_by="admin-001",
                    reviewed_at=old_ts,
                    created_at=old_ts,
                )
            )
            base_draft_ts = datetime.now(timezone.utc) - timedelta(minutes=300)
            for idx in range(205):
                d_bundle = {"system_prompts": {"main": f"bulk draft {idx}"}}
                d_ts = base_draft_ts + timedelta(seconds=idx)
                await ckpt_store.put(
                    CheckpointRecord(
                        runtime_key=_RUNTIME_ALPHA,
                        tenant_scope=bulk_scope,
                        checkpoint_id=f"cp-bulk-draft-{idx:03d}",
                        app_version="1.3.0",
                        app_base_commit="bulk001",
                        min_code_version="1.3.0",
                        content_sha256=compute_bundle_sha256(d_bundle),
                        status="draft",
                        origin="harness2_evolve",
                        bundle=d_bundle,
                        created_at=d_ts,
                    )
                )
            rev_path = f"/internal/evolve/reviews?runtimeKey={_RUNTIME_ALPHA}&tenantScope={bulk_scope}&limit=50"
            rev_hdrs = cp_cfg.build_headers(method="GET", path_with_query=rev_path)
            r_bulk_reviews = await client.get(rev_path, headers=rev_hdrs)
            assert r_bulk_reviews.status_code == 200, r_bulk_reviews.text
            bulk_ids = [item["checkpointId"] for item in r_bulk_reviews.json()]
            assert bulk_ids == ["cp-r09-old-rejected"], bulk_ids

            # R09-7：终态 promoted 不被迟到或跨租户/跨运行时 failed 覆写（跨归属返 409）
            r_prom = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-terminal",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "promoted",
                },
            )
            assert r_prom.status_code == 200, r_prom.text
            assert r_prom.json()["stage"] == "promoted"

            # 同归属迟到 failed -> 幂等保留 promoted
            r_late_fail = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-terminal",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "failed",
                    "errorMessage": "late failure",
                },
            )
            assert r_late_fail.status_code == 200, r_late_fail.text
            assert r_late_fail.json()["stage"] == "promoted"
            assert r_late_fail.json().get("errorMessage") is None

            # 跨租户 failed -> 409
            r_cross_tenant = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-terminal",
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": "tenant_other",
                    "appVersion": "1.3.0",
                    "stage": "failed",
                    "errorMessage": "cross tenant hijack",
                },
            )
            assert r_cross_tenant.status_code == 409, r_cross_tenant.text

            # 跨运行时 failed -> 409
            r_cross_rt = await _worker_post_json(
                "/internal/evolve/runs",
                {
                    "evolveRunId": "run-r09-terminal",
                    "runtimeKey": _RUNTIME_BETA,
                    "tenantScope": r09_scope,
                    "appVersion": "1.3.0",
                    "stage": "failed",
                    "errorMessage": "cross runtime hijack",
                },
            )
            assert r_cross_rt.status_code == 409, r_cross_rt.text

            # 最终回读仍为原归属 promoted
            r_term_check = await client.get(
                "/evolve/runs",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": r09_scope},
                headers=admin_headers,
            )
            assert r_term_check.status_code == 200, r_term_check.text
            term_rows = [row for row in r_term_check.json() if row["evolveRunId"] == "run-r09-terminal"]
            assert len(term_rows) == 1
            assert term_rows[0]["stage"] == "promoted"
            assert term_rows[0]["runtimeKey"] == _RUNTIME_ALPHA
            assert term_rows[0]["tenantScope"] == r09_scope
            assert term_rows[0].get("errorMessage") is None

            # --- GA 修瑕回归专项断言（使用独立 tenant_scope="tenant_ga_polish" 避免干扰既有分页计数）---
            ga_scope = "tenant_ga_polish"

            # GA-1：response_wrapper 返回 JSONResponse 时仍保留 X-Total-Count 与 X-Has-More 响应头
            r_wrap_ckpts = await client.get(
                "/wrapped/checkpoints",
                params={
                    "appVersion": "1.3.0",
                    "tenantScope": _TENANT_SCOPE,
                    "limit": 1,
                    "offset": 0,
                },
                headers=admin_headers,
            )
            assert r_wrap_ckpts.status_code == 200, r_wrap_ckpts.text
            wrap_ckpt_body = r_wrap_ckpts.json()
            assert wrap_ckpt_body["code"] == 0
            assert len(wrap_ckpt_body["data"]) == 1
            assert r_wrap_ckpts.headers["x-total-count"] == "4", r_wrap_ckpts.headers
            assert r_wrap_ckpts.headers["x-has-more"] == "true", r_wrap_ckpts.headers

            r_wrap_runs = await client.get(
                "/wrapped/evolve/runs",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": r09_scope,
                    "limit": 1,
                    "offset": 0,
                },
                headers=admin_headers,
            )
            assert r_wrap_runs.status_code == 200, r_wrap_runs.text
            wrap_run_body = r_wrap_runs.json()
            assert wrap_run_body["code"] == 0
            assert len(wrap_run_body["data"]) == 1
            assert r_wrap_runs.headers["x-total-count"] == "4", r_wrap_runs.headers
            assert r_wrap_runs.headers["x-has-more"] == "true", r_wrap_runs.headers

            # GA-2：仅修改 hook_configs / lexicon_overlay 的父子 Checkpoint，inspection 输出非空 surfaceDiff
            ga_parent_bundle = {
                "system_prompts": {"main": "保持不变的系统提示词。"},
                "hook_configs": {"pre_tool": {"timeout_ms": 1000, "mode": "strict"}},
                "lexicon_overlay": {"毛利口径": "含税旧定义"},
            }
            ga_child_bundle = {
                "system_prompts": {"main": "保持不变的系统提示词。"},
                "hook_configs": {"pre_tool": {"timeout_ms": 2500, "mode": "strict"}},
                "lexicon_overlay": {"毛利口径": "不含税新定义"},
            }
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-ga-parent",
                bundle=ga_parent_bundle,
                tenant_scope=ga_scope,
                app_version="1.3.0",
                app_base_commit="gaparent",
                min_code_version="1.3.0",
                eval_summary={"gatePassed": True},
                status="eval_passed",
            )
            await publisher.register_checkpoint(
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-ga-child",
                bundle=ga_child_bundle,
                tenant_scope=ga_scope,
                app_version="1.3.0",
                app_base_commit="gachild",
                min_code_version="1.3.0",
                parent_id="cp-ga-parent",
                eval_summary={"gatePassed": True},
                status="eval_passed",
            )
            r_ga_insp = await client.get(
                "/checkpoints/cp-ga-child/inspection",
                params={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": ga_scope,
                    "sections": "surface_diff",
                },
                headers=admin_headers,
            )
            assert r_ga_insp.status_code == 200, r_ga_insp.text
            ga_diff = r_ga_insp.json()["surfaceDiff"]
            assert ga_diff["hasParent"] is True
            assert "hook_configs/pre_tool" in ga_diff["changed"], ga_diff
            assert "lexicon_overlay/毛利口径" in ga_diff["changed"], ga_diff
            assert "2500" in ga_diff["unifiedDiff"], ga_diff
            assert "不含税新定义" in ga_diff["unifiedDiff"], ga_diff

            # GA-3：review_checkpoint 优先使用服务端 admin 显示名与自定义提取器覆盖客户端 reviewedByName
            r_ga_rev_default = await client.post(
                "/wrapped/checkpoints/cp-ga-child/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": ga_scope,
                    "decision": "approve",
                    "reviewedByName": "客户端伪造姓名",
                },
                headers=admin_headers,
            )
            assert r_ga_rev_default.status_code == 200, r_ga_rev_default.text
            assert r_ga_rev_default.json()["data"]["reviewedByName"] == "王服务端管理员", r_ga_rev_default.text

            r_ga_rev_custom = await client.post(
                "/custom-extractor/checkpoints/cp-ga-parent/review",
                json={
                    "runtimeKey": _RUNTIME_ALPHA,
                    "tenantScope": ga_scope,
                    "decision": "approve",
                    "reviewedByName": "客户端伪造姓名2",
                },
                headers=admin_headers,
            )
            assert r_ga_rev_custom.status_code == 200, r_ga_rev_custom.text
            assert r_ga_rev_custom.json()["reviewedByName"] == "自定义-admin-003", r_ga_rev_custom.text

            # GA-4：RestCheckpointPublisher(upload_mode="multipart") + HMAC 真实对接 POST /internal/evolve/checkpoints
            mp_events: dict[str, Any] = {}

            async def _capture_mp_req(req: httpx.Request) -> None:
                mp_events["content_type"] = req.headers.get("content-type", "")
                mp_events["has_base64_field"] = b"archiveBase64" in req.content

            async def _capture_mp_resp(resp: httpx.Response) -> None:
                mp_events["status_code"] = resp.status_code

            mp_archive_path, mp_archive_sha = _create_sample_archive(
                work_dir,
                runtime_key=_RUNTIME_ALPHA,
                checkpoint_id="cp-ga-multipart",
                prompt_text="Multipart 上传验证提示词。",
                eval_report={"gatePassed": True, "holdoutScore": 0.93},
            )
            mp_bytes = mp_archive_path.read_bytes()
            async with httpx.AsyncClient(
                base_url=server.base_url,
                timeout=15.0,
                event_hooks={"request": [_capture_mp_req], "response": [_capture_mp_resp]},
            ) as mp_client:
                mp_publisher = RestCheckpointPublisher(cp_cfg, client=mp_client)
                mp_reg_res = await mp_publisher.register_checkpoint(
                    runtime_key=_RUNTIME_ALPHA,
                    checkpoint_id="cp-ga-multipart",
                    bundle={"system_prompts": {"main": "Multipart 上传验证提示词。"}},
                    tenant_scope=ga_scope,
                    app_version="1.3.0",
                    app_base_commit="gamultipart",
                    min_code_version="1.3.0",
                    eval_summary={"gatePassed": True, "holdoutScore": 0.93},
                    archive_path=mp_archive_path,
                    archive_sha256=mp_archive_sha,
                    status="eval_passed",
                    upload_mode="multipart",
                )
            assert mp_events.get("status_code") == 201, mp_events
            assert mp_events.get("content_type", "").lower().startswith("multipart/form-data;"), mp_events
            assert mp_events.get("has_base64_field") is False, mp_events
            assert mp_reg_res["checkpointId"] == "cp-ga-multipart"
            assert mp_reg_res["archiveSha256"] == mp_archive_sha

            r_mp_dl = await client.get(
                "/checkpoints/cp-ga-multipart/download",
                params={"runtimeKey": _RUNTIME_ALPHA, "tenantScope": ga_scope},
                headers=admin_headers,
            )
            assert r_mp_dl.status_code == 200, r_mp_dl.text
            assert r_mp_dl.headers["x-checkpoint-sha256"] == mp_archive_sha
            assert r_mp_dl.content == mp_bytes

            # GA-6：open_archive_stream(..., max_bytes=...) 超限前置抛 CheckpointArchiveError
            mp_uri = mp_reg_res["archiveUri"]
            try:
                async for _chunk in archive_storage.open_archive_stream(
                    mp_uri,
                    chunk_size=128,
                    max_bytes=64,
                ):
                    pass
                raise AssertionError("预期 ObjectStorageCheckpointArchiveAdapter.open_archive_stream 超限抛错")
            except CheckpointArchiveError:
                pass

            local_storage = LocalFsCheckpointArchiveStorage(work_dir)
            local_uri, _local_sha = await local_storage.put_archive(
                "local_ga/cp-ga-multipart.tar.gz",
                mp_bytes,
            )
            try:
                async for _chunk in local_storage.open_archive_stream(
                    local_uri,
                    chunk_size=128,
                    max_bytes=64,
                ):
                    pass
                raise AssertionError("预期 LocalFsCheckpointArchiveStorage.open_archive_stream 超限抛错")
            except CheckpointArchiveError:
                pass

            # 正向对照：max_bytes 等于归档精确字节数时应完整流式读取
            streamed_buf = bytearray()
            async for chunk in archive_storage.open_archive_stream(
                mp_uri,
                chunk_size=256,
                expected_sha256=mp_archive_sha,
                max_bytes=len(mp_bytes),
            ):
                streamed_buf.extend(chunk)
            assert bytes(streamed_buf) == mp_bytes

            return {
                "status": "ok",
                "overfit_suspected_persisted_in_run_record": overfit_persisted,
                "r09_regressions_passed": 7,
                "ga_http_regressions_passed": 5,
                "archive_sha256": archive_sha,
                "sync1_applied": sync1.applied_count,
                "sync2_applied": sync2.applied_count,
                "cross_runtime_keys": sorted(runtime_keys_seen),
                "v13_total_count": int(r_page.headers["x-total-count"]),
            }
    finally:
        server.stop()
        await engine.dispose()


async def _test_shadow_and_replay() -> dict[str, Any]:
    """覆盖场景 5：只读工具细粒度收紧（`deny_tools` / `deny_predicate`）与离线无库录播回放。"""
    real_handler_calls = 0

    async def _forbidden_handler(_args: Any, _ctx: Any) -> str:
        nonlocal real_handler_calls
        real_handler_calls += 1
        return "SHOULD_NOT_BE_CALLED"

    mode = ModeSpec(name="probe", system_prompt="probe")
    ctx = AgentContext(
        user_id="u1",
        username="probe",
        mode="probe",
        principal=None,
        conversation_uid="conv-1",
        run_id="run-1",
        llm=None,
    )

    spec_read = ToolSpec(
        name="list_reports",
        description="纯只读工具",
        parameters_schema={"type": "object"},
        handler=_forbidden_handler,
        risk_level=ToolRiskLevel.READ,
    )
    spec_denied = ToolSpec(
        name="export_snapshot",
        description="显式禁用工具",
        parameters_schema={"type": "object"},
        handler=_forbidden_handler,
        risk_level=ToolRiskLevel.READ,
    )
    spec_compound = ToolSpec(
        name="http_probe",
        description="复合型只读工具",
        parameters_schema={"type": "object"},
        handler=_forbidden_handler,
        risk_level=ToolRiskLevel.READ,
    )
    spec_write = ToolSpec(
        name="delete_report",
        description="写工具",
        parameters_schema={"type": "object"},
        handler=_forbidden_handler,
        risk_level=ToolRiskLevel.SAFE_WRITE,
    )

    def _deny_mutating_method(call: ToolCallRequest, spec: ToolSpec, _ctx: AgentContext) -> str | None:
        if spec.name == "http_probe" and str(call.arguments.get("method", "GET")).upper() != "GET":
            return "compound read tool forbids non-GET method"
        return None

    shadow = ShadowWriteInterceptor(
        deny_tools=("export_snapshot",),
        deny_predicate=_deny_mutating_method,
    )

    assert isinstance(
        await shadow.before_tool(ToolCallRequest("c1", "list_reports", {}), spec_read, mode, ctx),
        ToolProceed,
    )
    assert isinstance(
        await shadow.before_tool(ToolCallRequest("c2", "export_snapshot", {}), spec_denied, mode, ctx),
        ToolShortCircuitOk,
    )
    assert isinstance(
        await shadow.before_tool(ToolCallRequest("c3", "http_probe", {"method": "GET"}), spec_compound, mode, ctx),
        ToolProceed,
    )
    verdict_compound_block = await shadow.before_tool(
        ToolCallRequest("c4", "http_probe", {"method": "POST"}), spec_compound, mode, ctx
    )
    assert isinstance(verdict_compound_block, ToolShortCircuitOk)
    assert isinstance(
        await shadow.before_tool(ToolCallRequest("c5", "delete_report", {}), spec_write, mode, ctx),
        ToolShortCircuitOk,
    )
    assert len(shadow.records) == 3

    # GA-5：deny_predicate 返回空串或纯空白时 Fail-Closed 拦截，原因记为 denied_by_policy:predicate
    shadow_empty_pred = ShadowWriteInterceptor(deny_predicate=lambda _call, _spec, _ctx: "")
    verdict_empty = await shadow_empty_pred.before_tool(
        ToolCallRequest("c_empty", "list_reports", {}), spec_read, mode, ctx
    )
    assert isinstance(verdict_empty, ToolShortCircuitOk)
    assert shadow_empty_pred.records[-1].reason == "denied_by_policy:predicate"

    shadow_ws_pred = ShadowWriteInterceptor(deny_predicate=lambda _call, _spec, _ctx: "   ")
    verdict_ws = await shadow_ws_pred.before_tool(
        ToolCallRequest("c_ws", "list_reports", {}), spec_read, mode, ctx
    )
    assert isinstance(verdict_ws, ToolShortCircuitOk)
    assert shadow_ws_pred.records[-1].reason == "denied_by_policy:predicate"

    # 离线无库录播回放：on_miss="fail_closed" 严禁触发真实 handler
    fixture = ToolReplayFixture.from_trajectory(
        [
            {
                "tool_name": "list_reports",
                "arguments": {"limit": 5},
                "result_text": '{"items":["r1","r2"]}',
                "ok": True,
            }
        ]
    )
    replay = ToolRecordReplayInterceptor(fixture, on_miss="fail_closed")
    hit = await replay.before_tool(ToolCallRequest("r1", "list_reports", {"limit": 5}), spec_read, mode, ctx)
    assert isinstance(hit, ToolShortCircuitOk)
    assert hit.observation == '{"items":["r1","r2"]}'

    miss = await replay.before_tool(ToolCallRequest("r2", "list_reports", {"limit": 99}), spec_read, mode, ctx)
    assert isinstance(miss, ToolShortCircuitErr)
    assert real_handler_calls == 0

    return {
        "status": "ok",
        "shadow_blocked_count": len(shadow.records),
        "shadow_empty_predicate_fail_closed": True,
        "replay_hit": True,
        "replay_miss_fail_closed": True,
        "real_handler_calls": real_handler_calls,
    }


async def _test_mapped_store_pinned_and_task_provenance(work_dir: Path) -> dict[str, Any]:
    """覆盖场景 6：`MappedSqlCheckpointStore` 自定义表名、锁定引用完整性校验与 `AsyncTaskRecord` 溯源。"""
    db_path = work_dir / "mapped_store.sqlite3"
    engine = _make_sqlite_engine(db_path)

    meta = MetaData()
    ckpt_table = Table(
        "t_ai_checkpoint",
        meta,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("rt_key", String(64), nullable=False),
        Column("scope_code", String(64), nullable=False),
        Column("ckpt_uid", String(64), nullable=False),
        Column("parent_uid", String(64), nullable=True),
        Column("app_ver", String(32), nullable=False),
        Column("base_commit", String(64), nullable=False),
        Column("min_ver", String(32), nullable=False),
        Column("sha256_hex", String(64), nullable=False),
        Column("state_code", String(32), nullable=False),
        Column("origin_code", String(32), nullable=False),
        Column("run_uid", String(64), nullable=True),
        Column("bundle_json", JSON, nullable=False),
        Column("eval_json", JSON, nullable=True),
        Column("arch_uri", String(256), nullable=True),
        Column("arch_sha", String(64), nullable=True),
        Column("rev_note", Text, nullable=True),
        Column("rev_by", String(64), nullable=True),
        Column("rev_by_name", String(128), nullable=True),
        Column("rev_at", DateTime(timezone=True), nullable=True),
        Column("gmt_create", DateTime(timezone=True), nullable=False),
    )
    routing_table = Table(
        "t_ai_routing",
        meta,
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("rt_key", String(64), nullable=False),
        Column("scope_code", String(64), nullable=False),
        Column("active_ckpt", String(64), nullable=False),
        Column("canary_json", JSON, nullable=False),
        Column("upd_by", String(64), nullable=True),
        Column("gmt_modified", DateTime(timezone=True), nullable=False),
    )
    async with engine.begin() as conn:
        await conn.run_sync(meta.create_all)

    store = MappedSqlCheckpointStore(
        engine,
        ckpt_table,
        routing_table,
        checkpoint_columns={
            "runtime_key": "rt_key",
            "tenant_scope": "scope_code",
            "checkpoint_id": "ckpt_uid",
            "parent_id": "parent_uid",
            "app_version": "app_ver",
            "app_base_commit": "base_commit",
            "min_code_version": "min_ver",
            "content_sha256": "sha256_hex",
            "status": "state_code",
            "origin": "origin_code",
            "evolve_run_id": "run_uid",
            "bundle": "bundle_json",
            "eval_summary": "eval_json",
            "archive_uri": "arch_uri",
            "archive_sha256": "arch_sha",
            "review_note": "rev_note",
            "reviewed_by": "rev_by",
            "reviewed_by_name": "rev_by_name",
            "reviewed_at": "rev_at",
            "created_at": "gmt_create",
        },
        routing_columns={
            "runtime_key": "rt_key",
            "tenant_scope": "scope_code",
            "active_checkpoint_id": "active_ckpt",
            "canary_rules": "canary_json",
            "updated_by": "upd_by",
            "updated_at": "gmt_modified",
        },
    )

    try:
        # 复用官方契约套件验收自定义 t_ai_* 映射存储
        await verify_checkpoint_store_contract(store, runtime_key="contract_rt", tenant_scope=_TENANT_SCOPE)

        # 验证 SQLite 下 JSON 文本反序列化及锁定引用完整性校验
        rec_bundle = {"system_prompts": {"main": "pinned prompt"}}
        rec_sha = compute_bundle_sha256(rec_bundle)
        rec = CheckpointRecord(
            runtime_key="pin_rt",
            tenant_scope=_TENANT_SCOPE,
            checkpoint_id="cp-pin-001",
            app_version="1.3.0",
            app_base_commit="pin001",
            min_code_version="1.3.0",
            content_sha256=rec_sha,
            status="active",
            origin="manual",
            bundle=rec_bundle,
            created_at=datetime.now(timezone.utc),
        )
        await store.put(rec)

        good_ref = PinnedCheckpointRef(
            runtime_key="pin_rt",
            checkpoint_id="cp-pin-001",
            checkpoint_sha=rec_sha,
            tenant_scope=_TENANT_SCOPE,
            source="active",
        )
        verified = await _verify_pinned_ref(store, good_ref, tenant_scope=_TENANT_SCOPE)
        assert verified.checkpoint_sha == rec_sha

        # SHA 不一致 -> CheckpointIntegrityError
        bad_sha_ref = PinnedCheckpointRef(
            runtime_key="pin_rt",
            checkpoint_id="cp-pin-001",
            checkpoint_sha="0" * 64,
            tenant_scope=_TENANT_SCOPE,
            source="active",
        )
        try:
            await _verify_pinned_ref(store, bad_sha_ref, tenant_scope=_TENANT_SCOPE)
            raise AssertionError("预期抛出 CheckpointIntegrityError")
        except CheckpointIntegrityError:
            pass

        # 不存在的锁定记录 -> CheckpointNotFoundError
        missing_ref = PinnedCheckpointRef(
            runtime_key="pin_rt",
            checkpoint_id="cp-missing",
            checkpoint_sha=rec_sha,
            tenant_scope=_TENANT_SCOPE,
            source="active",
        )
        try:
            await _verify_pinned_ref(store, missing_ref, tenant_scope=_TENANT_SCOPE)
            raise AssertionError("预期抛出 CheckpointNotFoundError")
        except CheckpointNotFoundError:
            pass

        # AsyncTaskRecord 溯源三字段往返
        task = AsyncTaskRecord(
            taskUid="task-rc2-001",
            taskType="report_export",
            title="RC2 溯源导出任务",
            status="queued",
            runtimeKey="pin_rt",
            checkpointId="cp-pin-001",
            checkpointSha=rec_sha,
        )
        dumped = task.model_dump(mode="json", by_alias=True)
        assert dumped["runtimeKey"] == "pin_rt"
        assert dumped["checkpointId"] == "cp-pin-001"
        assert dumped["checkpointSha"] == rec_sha
        restored = AsyncTaskRecord.model_validate(dumped)
        assert restored.runtime_key == "pin_rt"
        assert restored.checkpoint_id == "cp-pin-001"
        assert restored.checkpoint_sha == rec_sha

        return {
            "status": "ok",
            "mapped_tables": ["t_ai_checkpoint", "t_ai_routing"],
            "contract_suite_passed": True,
            "pinned_ref_verified": True,
            "async_task_provenance": True,
        }
    finally:
        await engine.dispose()


def _test_pep420_and_min5(min5_venv: Path) -> dict[str, Any]:
    """覆盖场景 7：全 10 包 PEP 420 共存与最小 5 包零反向泄漏。"""
    import tidaltolabs
    import tidaltolabs.agent_core  # noqa: F401
    import tidaltolabs.agent_eval  # noqa: F401
    import tidaltolabs.agent_evolve  # noqa: F401
    import tidaltolabs.agent_llm  # noqa: F401
    import tidaltolabs.agent_plugins  # noqa: F401
    import tidaltolabs.agent_protocol  # noqa: F401
    import tidaltolabs.agent_runtime  # noqa: F401
    import tidaltolabs.agent_runtime_fastapi  # noqa: F401
    import tidaltolabs.agent_runtime_sqlalchemy  # noqa: F401
    import tidaltolabs.safe_sql  # noqa: F401

    assert getattr(tidaltolabs, "__file__", None) is None, "全 10 包环境下 PEP 420 命名空间被破坏"

    min5_py = min5_venv / "bin" / "python"
    if not min5_py.is_file():
        raise FileNotFoundError(f"最小 5 包解释器不存在：{min5_py}")
    proc = subprocess.run(
        [str(min5_py), "-c", _MIN5_SENTINEL_CODE],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"最小 5 包零反向泄漏哨兵失败（exit={proc.returncode}）\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    min5_res = json.loads(proc.stdout.strip())
    return {
        "status": "ok",
        "full10_namespace_file_is_none": True,
        "min5_sentinel": min5_res,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="v1.3.0-rc.2 真跨仓零 Mock 端到端闭环 E2E")
    parser.add_argument(
        "--min5-venv",
        type=Path,
        default=DEFAULT_MIN5_VENV,
        help="最小 5 包（protocol/llm/core/eval/evolve）隔离 venv 目录",
    )
    args = parser.parse_args()

    work_dir = Path(tempfile.mkdtemp(prefix="agent-kit-rc2-e2e-"))
    try:
        http_res = asyncio.run(_test_http_closed_loop(work_dir))
        shadow_res = asyncio.run(_test_shadow_and_replay())
        mapped_res = asyncio.run(_test_mapped_store_pinned_and_task_provenance(work_dir))
        iso_res = _test_pep420_and_min5(args.min5_venv)

        summary = {
            "suite": "v1.3.0-rc.2-closed-loop-e2e",
            "http_closed_loop": http_res,
            "shadow_and_replay": shadow_res,
            "mapped_store_and_provenance": mapped_res,
            "pep420_and_min5_isolation": iso_res,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
