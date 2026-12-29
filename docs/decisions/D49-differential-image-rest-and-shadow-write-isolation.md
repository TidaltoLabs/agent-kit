---
title: D49 · 差分镜像同源部署、内部 REST 解耦与探针写副作用硬熔断
type: decision
status: accepted
updated: 2026-12-29
related:
  - "[[A12-v1-3-harness-checkpoint-and-evolve-architecture]]"
  - "[[02-google-harness2-architecture]]"
---

# D49 · 差分镜像同源部署、内部 REST 解耦与探针写副作用硬熔断

## 一、背景

后台 Harness² 子系统需要与线上 Agent 环境（Python 依赖、工具契约、`agent-core` 版本）100% 同源，同时绝不能把 `agent-evolve`、`agent-eval` 和 `git` 塞进在线 Serving 镜像拖慢启动或扩大攻击面；此外，演进过程需要在真实线上部署中做对照探针（Probe），一旦意外触发写数据库、发飞书消息或受控写工具，将造成严重生产事故。

## 二、选项

- **选项 A：完全独立构建的外部工具服务**（通过 HTTP 反复远程调用线上 Serving 接口做探针）。
- **选项 B：与线上 Serving 同镜像同进程运行**（通过后台协程跑演进循环）。
- **选项 C：差分镜像（`FROM <base-app-image>`）+ 独立 Worker 进程 + 受鉴权内部 REST 通信 + 本地 Probe 强制 `ShadowWriteInterceptor`**。

## 三、决定

选择 **选项 C**：在线 Serving 镜像保持纯净零演进依赖；进化镜像以基础业务镜像为父层增量叠加 `agent-evolve`、`agent-eval` 与 `git`，作为独立容器/工作负载运行；通过受鉴权内部 REST API 拉取脱敏 Trace 并暴露后台可观测与下载接口；Probe 在容器内直跑同源 Agent 代码并强制挂载最高优先级 `ShadowWriteInterceptor`（Fail-Closed）。

## 四、理由

1. **同源零漂移且主镜像零污染**：增量层构建仅需数秒，工具 Schema 与核心依赖天然与线上逐字节一致，同时线上 Serving 镜像不增加任何非生产依赖与攻击面。
2. **彻底保护线上 P99 与写安全**：本地直跑 Probe 不冲击线上流量与连接池；`ShadowWriteInterceptor` 在 `BeforeToolHook` 第 0 序拦截所有非只读工具，杜绝误发消息、误写业务库。
3. **版本强锁步**：CI 发版产出 `app:vX.Y.Z` 时同步打出 `app-evolve:vX.Y.Z`，天然配合 `D48` 自动触发 Epoch 换代。

## 五、放弃的代价

1. CI/CD 流水线需要多维护一个轻量 `Dockerfile.evolve` 构建步骤和一份独立 K8s Deployment/CronJob 清单。
2. 宿主业务服务需额外暴露一个受内网/Token 鉴权的只读脱敏 Trace 导出 REST 端点。

## 六、推翻与止损条件

- **技术推翻条件**：若目标宿主本身为纯本地桌面端或无容器编排环境，无法部署独立差分镜像 Worker，则降级为同源虚拟环境下的独立 CLI 定时任务（复用同一套 `RestTraceSource` / `ShadowWriteInterceptor` 契约）。
- **止损条件（Kill Criteria）**：若在 `M50` 对抗测试或预发演练中出现任何一次非只读工具穿透 `ShadowWriteInterceptor` 的现象（`> 0` 次），立即熔断禁止 Evolve Worker 在连接生产网络的任何环境中运行 Probe，直至改用纯离线录播回放（Replay-only）。

## 七、对文档与 Eval 的影响

- 架构规格：`A12`（约束 `C90`、`C94`）
- 里程碑：`M45`、`M48`、`M49`、`M50`
- Eval 守卫：写工具穿透对抗测试（Fail-Closed 验证）与真内部 REST 拉取/预算熔断 E2E
