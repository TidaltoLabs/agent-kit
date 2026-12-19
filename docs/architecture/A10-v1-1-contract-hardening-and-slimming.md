---
title: A10 · v1.1.0-rc.1 契约加固、上帝文件瘦身与跨仓 E2E 规格
type: architecture
status: active
arch_id: A10
updated: 2026-12-19
related:
  - "[[R03-v1-1-redteam-contract-and-seam-audit]]"
  - "[[A09-v1-1-architecture-purification-and-real-fault-hardening]]"
  - "[[D37-redteam-b-cross-repo-p0-closure]]"
  - "[[D38-low-value-code-and-god-file-slimming]]"
  - "[[D39-contract-discriminated-union-and-immutability]]"
  - "[[D40-cross-repo-e2e-and-production-redlines]]"
---

# A10 · `v1.1.0-rc.1` 契约加固、上帝文件瘦身与跨仓 E2E 规格

本规格响应 [R03 红队深度审计报告](../reviews/R03-v1-1-redteam-contract-and-seam-audit.md)，在 `A09`（`C66`–`C76`）基础上追加 **`C77`–`C84`** 强制约束，指导 **`M34`–`M37`** 在发版前一次性清零 7 项跨仓 P0 断链、Top 10 低价值代码/上帝文件、脆弱抽象契约与多 Pod 生产红线，并建立真跨仓 E2E 门禁。

---

## 一、全局新增约束（`C77`–`C84`）

| 编号 | 约束摘要 | 关联红队项 | 归属里程碑 |
| --- | --- | --- | --- |
| `C77` | **零信任入站元数据与防提示词劫持**：`StartTurnBody.metadata` 与 `converters.py` 必须剥离/拒绝服务端保留键（`system_prefix_override`、`guard_system_prefix_append` 等）；服务端 `PreparedTurn` 始终拥有最高优先级，绝不允许客户端元数据覆盖。 | `P0-A` | `M35`, `M36` |
| `C78` | **HITL 动作/脱敏/草案单一真源**：`action="revise"`/`"cancel"` 请求严禁默认 `approved: true`（前端统一发 `approved: false` 或显式语义）；前后端脱敏键集合取并集并保护 `toolName`/`draftId`/`roundNum` 审批元数据不被剥离；`HitlDraftStore` 修订时须先生成/持久化新版本或保证回滚，严禁先 `consume()` 再跑 LLM 丢草案。 | `P0-B`, `P0-C` | `M35`, `M36` |
| `C79` | **多模态思考签名与 `reasoningTokens` 全链路保真**：`chunk.thinking_signature`、`thinking_blocks`、`thought_signatures`、`source_model`、`source_api` 与 `reasoning_tokens`（TS `reasoningTokens`）须贯穿 `agent-protocol` → `agent-llm` → `agent-core` → `agent-runtime` 落库与回载，同模型重放不断链、跨模型切换安全剥离。 | `P0-D` | `M34`, `M35`, `M36` |
| `C80` | **终态语义、归约策略与 Schema 严格性唯一源**：`circuit_breaker` 终态三端统一为 `phase="failed"` / `status="error"`；`evidence_meta.citations`（去重追加）与 `step_start` 重复帧（保留既有）Py/TS 归约一致；`SseEventFrame` 为 19 联判别联合（零业务 `as`）；`HitlFormField.metadata` 受控放行；`contract-check.mjs` 校验 `additionalProperties: false`。 | `P0-E`, RedTeam 2 | `M34`, `M35`, `M36` |
| `C81` | **统一路由、分页游标与 `markdown-kit` 接缝对齐**：Demo 所有产物下载/预览/分页/PDF 路由须与真 FastAPI 契约完全对齐；长会话消息加载支持游标分页（默认最新页或 `beforeSeq`/`afterSeq`），绝不因 `seq ASC LIMIT 100` 丢最新回复；无表模式明确能力边界不返回意外 404；对齐 `markdown-mermaid-py` `option.code`/`diagramCode`、`parse_echarts_fence` 修复返回值与 `ChartArtifactView.height`/`aspectRatio`/`echartsTheme`。 | `P0-F`, `P0-G`, RedTeam 3 | `M36` |
| `C82` | **低价值代码清零、上帝文件拆分与单一词法源**：拆解超长上帝文件（L0 `src/` 核心模块目标 `< 600–650 LOC`、`htmlSanitizer.ts` ~70 LOC、`seq-store.ts` ~150 LOC、`PromptCatalog` 去 Protocol 镜像、`client.ts`/`turn-reducer.ts` 模块化）；SQL 词法统一收归 `safe-sql/lexer.py`（`iter_sql_tokens`），清除各处死函数、空壳子类、手写深拷贝与 `4×4` 嵌套重试；收敛 `>10` 参构造为配置/选项对象。 | RedTeam 1 | `M34`, `M35`, `M36` |
| `C83` | **契约不可变性与安全优先顺序**：关键 Spec Dataclass 采用 `kw_only=True` 与只读映射/元组防跨租户污染；`TurnState` 并发工具隔离副本；TS 公共状态补齐 `readonly`；`RECONCILER_ORDER_CUSTOM_DEFAULT` 不得排在安全守卫之前；`WorkingMemory` 与 `ToolResultBudget` 协调防止 `guidance_note` 被误截；`BoundSessionProvider` 并发/后台隔离、`SessionFactoryProvider` 不静默丢写、`ScheduleRunner` 租约 Fencing、`RedisStreamBroker` 缺口检测与禁默认脑裂、`LocalFsArtifactStore` 多 Pod 安全。 | RedTeam 2, RedTeam 4 | `M34`, `M35`, `M36` |
| `C84` | **真跨仓 E2E 硬门禁与红队复审达标**：总仓提供 `pnpm run test:e2e`，至少落地 2 套不经 `mockFetch` 的真实跨仓端到端流水线（覆盖真 FastAPI + `TurnRunner`/`Coordinator` + `agent-web-core` 客户端协议链路，以及多轮 HITL/长会话游标/熔断终态/Artifacts 路由）；`M37` 产出的全新 4 路红队复审报告 `R04` 严苛口径得分须 **`≥ 88/100`**。 | RedTeam 4 | `M37` |

---

## 二、分层治理结构图

```mermaid
flowchart TB
    subgraph L0["M34 · L0 基座加固与拆解"]
        P["agent-protocol<br/>判别联合 / readonly / metadata / reasoningTokens / circuit_breaker"]
        L["agent-llm<br/>拆 router.py & assembly.py / Adapter 下沉 / 网关怪癖 VCR"]
        S["safe-sql<br/>lexer.py 统一词法 / 拆 ast_guard.py / 零依赖保持"]
    end

    subgraph L1["M35 · L1 核心与无头前端"]
        C["agent-core<br/>防劫持 / Thinking 签名 / PromptCatalog 收敛 / 不可变与序"]
        W["agent-web-core<br/>revise 422 / 脱敏对齐 / seq-store 150 LOC / 拆 client & reducer"]
    end

    subgraph L2["M36 · Runtime / Plugins / Demo"]
        R["agent-runtime (3 包)<br/>防劫持边界 / 游标 / id_codec / Fencing / Broker 缺口"]
        PL["agent-plugins (2 包)<br/>复用 lexer / markdown-kit 对齐 / 修订不丢草案 / Excel 性能"]
        D["agent-web-demo<br/>4 路由对齐 / htmlSanitizer ~70 LOC / 去 mock 遮蔽"]
    end

    subgraph E2E["M37 · 真跨仓 E2E 与 R04 复审"]
        T["pnpm run test:e2e + 全新 4 路红队复审 (>=88/100)"]
    end

    P & L & S --> C & W
    C & W --> R & PL & D
    R & PL & D --> T
```

---

## 三、阶段红线与不变量

1. **版本锁步**：全 8 仓保持 `1.1.0rc1` / `1.1.0-rc.1` 不变，增量变更追加记入各仓 `CHANGELOG.md` 的 `## [1.1.0-rc.1] - 2026-12-19`；
2. **零远端副作用**：未经用户最终发版口令，严禁 `git push`、打远端 Tag 或发布至 PyPI/npm；总仓严禁暂存 `repos/*` 指针；
3. **验证铁律**：每个里程碑必须完整经过「前置深度探查 → 编码 + 四层测试 → 独立只读审查 → 全量修复 → 全新独立复审 `PASS`」；Python 子仓消费本地 wheel 时严禁跑无 `--no-sync` 的 `uv run`。
