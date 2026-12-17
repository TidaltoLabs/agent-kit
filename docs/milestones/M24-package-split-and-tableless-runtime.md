---
title: M24 · agent-runtime 无表微内核与单仓多包拆分
type: milestone
status: in_progress
milestone: M24
version_range: v1.0.0-beta.9
updated: 2026-12-17
related:
  - "[[ROADMAP]]"
  - "[[A07-runtime-tableless-microkernel-and-package-split]]"
---

# M24 · `agent-runtime` 无表微内核与单仓多包拆分（`1.0.0b9`）

## 一、目标
依据 [A07](../architecture/A07-runtime-tableless-microkernel-and-package-split.md) `C55`–`C57`、`D23`–`D26`，完成 `agent-runtime`（拆为 3 包：`tidaltolabs-agent-runtime`、`tidaltolabs-agent-runtime-sqlalchemy`、`tidaltolabs-agent-runtime-fastapi`）与 `agent-plugins`（拆为 2 包：`tidaltolabs-agent-plugins`、`tidaltolabs-agent-eval`）的物理与逻辑拆分，落地细粒度微端口、`TurnLifecycleCoordinator`、三模式自有表同构适配、可裁剪规范套表、契约测试套件及总仓多包工具链升级。

## 二、非目标
- ❌ 本里程碑不直接修改远端 Git 仓库或推送 PyPI OIDC 发布；
- ❌ 暂不破坏已有 `AgentSessionService` 高层调用者的核心契约（通过薄门面兼容）。

## 三、交付清单
- [ ] 总仓 `scripts/{version-matrix,check,repos}.mjs` 支持单仓扫描与校验 `packages/*/pyproject.toml`
- [ ] `repos/agent-runtime` 根包无表化重构（`ports.py` / `coordinator.py` / `hitl_store.py` / `testing.py` / `AsyncIterator[SseEventFrame]` 直通 / `CredentialProvider` / Cron 跳进算法）
- [ ] `repos/agent-runtime/packages/agent-runtime-sqlalchemy`（`SessionProvider`、模式 A/B/C 同构适配器、可裁剪 `build_agent_tables(include=...)`）
- [ ] `repos/agent-runtime/packages/agent-runtime-fastapi`（按端口动态挂载路由、`response_model`、`allow_anonymous=False`）
- [ ] `repos/agent-plugins/packages/agent-eval` 剥离并解除 `agent-plugins` 对 `agent-runtime` 的顶层硬依赖
- [ ] 对应仓库 CI / Release workflow 多包构建与 PEP 420 共存冒烟就绪
