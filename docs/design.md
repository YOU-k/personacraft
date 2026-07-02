# personacraft — 设计文档

## 定位

一个**元 agent 框架**：你描述任务 + 想要哪些角色，Persona Architect 帮你生成 agent，orchestrator 让它们协作。核心是**复用**：同一批角色以后能给不同任务用。

## 三层结构

```
User NL description
     ↓
【Persona Architect】     元 agent，生成 personas + orchestration
     ↓
【Persistent Registry】   ~/.personacraft/personas/ + project/personas/
     ↓
【Orchestrator + Patterns】parallel_fanout / pipeline / debate
     ↓
【Session Blackboard】    .sessions/<timestamp>/ 每轮 I/O 全存
```

## 关键设计选择

### 1. Persona = 纯配置，不是代码
`Persona` 只是 pydantic 模型：name, description, system_prompt, tools, output_format。**没有代码逻辑**。这样 Architect 可以纯写配置，人类可以手编辑 yaml。

### 2. Orchestration Pattern 是硬编码模板，不是通用图引擎
v0.1 提供 3 种模板：`parallel_fanout`、`pipeline`、`debate`。90% 场景够用。等真的需要 DAG 再扩展。

### 3. Communication = Blackboard，不是消息传递
所有 agent 输出写到共享 session 目录。下一轮 agent 读之前的输出。**append-only、可回溯、容易 debug**。

### 4. Prompt Caching 默认开启
Anthropic prompt caching 打在 system prompt 上。当 4 个 agent 共享同样的任务上下文（比如 20 道题）只是 persona 不同，缓存命中率极高。

### 5. Threaded parallel，不是 asyncio
Anthropic SDK 是 sync；`ThreadPoolExecutor` 就够了。asyncio 只在需要 100+ 并发才有优势。

### 6. Registry 有作用域
Persona 分 `global`（跨项目）和 `project`（本地覆盖）两级。全局的 `critic` 可能通用，但 `lbti-scene-designer` 只属于这个项目。

## 数据流示例

```
$ pc plan task.md
    ↓ Architect 读 task.md
    ↓ LLM 返回 JSON { personas: [...], orchestration: {...} }
    ↓ 写入 personas/*.yaml + .orchestrations/lbti-review.yaml

$ pc run lbti-review --project examples/lbti_review
    ↓ 加载 .orchestrations/lbti-review.yaml
    ↓ 解析 inputs（file path → 读文件）
    ↓ pattern = parallel_fanout
    ↓ 并发跑 4 个 agent (round 1)
    ↓ 每个输出写到 .sessions/<ts>/round-1-<agent>.md
    ↓ Aggregator 读所有输出，写 final-synthesis.md
```

## v0.1 → v0.2 → v1.0 路线

| 版本 | 新能力 |
|---|---|
| v0.1（当前）| Architect + parallel_fanout + registry + CLI |
| v0.2 | pipeline pattern + inputs 解析支持 glob |
| v0.3 | debate pattern + rebuttal rounds + tool granting |
| v0.4 | 跨项目 registry 同步 + persona 版本管理 |
| v1.0 | agent-to-agent 通信（不只 blackboard）+ 图状 DAG |

## 不做的

- 不做 provider 抽象层（v0.1 固定 Claude）
- 不做 web UI（CLI first）
- 不做 memory 层（session log 就够 v0.1）
- 不做 tool 授予/沙箱（agent 只能 read，跑 shell 是后续版本）

## 参考

- [Anthropic multi-agent research system](https://www.anthropic.com/engineering/built-multi-agent-research-system) — 架构最接近
- CrewAI — role-based agent 的 OSS 参考
- LangGraph — 想上图状 DAG 时的参考
- OpenAI Swarm — 轻量 handoff 参考
