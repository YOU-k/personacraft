# personacraft

> 描述你的任务和想要的角色，Persona Architect 生成 agent，Orchestrator 让它们协作。

多 agent 编排框架，基于 Claude。核心动作：

```bash
# 1. Architect 分析你的任务，生成 personas + orchestration
pc plan examples/lbti_review/task.md --project examples/lbti_review

# 2. 跑起来，agents 并行评审 + 汇总
pc run lbti-review --project examples/lbti_review

# 3. 查看输出
ls examples/lbti_review/.sessions/*/
# → round-1-scene-designer.md
# → round-1-critic.md
# → round-1-psychologist.md
# → round-1-relationship-expert.md
# → final-synthesis.md
```

## 安装

```bash
git clone git@github.com:you-k/personacraft.git
cd personacraft
pip install -e .
```

## LLM 后端（二选一）

**CLI 后端**（默认，免费）—— 复用你已经登录的 Claude Code：
```bash
which claude  # 得能找到 claude 命令
# 不需要任何 API key
```

**API 后端**（更快，付费）—— 直连 Anthropic SDK：
```bash
pip install -e ".[api]"
export ANTHROPIC_API_KEY=sk-ant-...
```

强制切后端：`export PERSONACRAFT_BACKEND=cli`（或 `api`）。否则自动挑：有 API key → API；否则 → CLI；都没有 → 报错。

## 核心概念

- **Persona** — 一个可复用的 agent 角色（name, system_prompt, tools）。存在 `personas/*.yaml`。
- **Orchestration** — 一份任务配方（哪些 personas 参与、用什么 pattern、有没有 aggregator）。存在 `.orchestrations/*.yaml`。
- **Pattern** — 编排模式：`parallel_fanout`（v0.1）、`pipeline`、`debate`（v0.2+）。
- **Blackboard** — 共享 session 目录，每轮 agent 输出都写到 `.sessions/<timestamp>/`。

## 目录结构

```
项目根/
├── personas/                 # 本项目专用 persona 定义
│   └── critic.yaml
├── .orchestrations/          # 由 Architect 生成的编排
│   └── lbti-review.yaml
└── .sessions/                # 每次 run 的日志（.gitignore 掉）
    └── 2026-07-02T10-30-00-lbti-review/
        ├── round-1-scene-designer.md
        └── final-synthesis.md
```

全局共享的 persona 放在 `~/.personacraft/personas/`。

## CLI

| 命令 | 作用 |
|---|---|
| `pc plan <task-file>` | Architect 读任务描述，生成 personas + orchestration |
| `pc run <task-name>` | 执行编排 |
| `pc list` | 列出所有可用 personas（全局 + 项目） |
| `pc version` | 版本 |

## 状态

**v0.1 — MVP**：Architect + parallel_fanout + CLI + registry。

见 [docs/design.md](docs/design.md) 了解架构与路线。

## License

MIT
