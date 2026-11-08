# OpenAI Agents SDK

[Python](../../python/loop_lab/openai_agents.py) · [TypeScript](../../typescript/openai_agents.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9`

- [src/agents/run.py](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9/src/agents/run.py)
- [src/agents/run_internal/run_loop.py](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9/src/agents/run_internal/run_loop.py)

## 当前实现

当前 agent handoff、工具执行、审批中断、序列化快照恢复未完成调用。

## 省略与改写

只兼容本仓库 RunState 数据格式；不兼容 SDK 原生序列化、托管工具/MCP 审批、完整 guardrails 或 tracing。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `handoff`：期望 `completed`；详见 fixture 的 expect。
- `approval`：期望 `approval_required`；详见 fixture 的 expect。
- `denied_feedback`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py openai_agents --case repair
node typescript/cli.ts openai_agents --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
