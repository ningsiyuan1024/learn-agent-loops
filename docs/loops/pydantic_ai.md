# Pydantic AI

[Python](../../python/loop_lab/pydantic_ai.py) · [TypeScript](../../typescript/pydantic_ai.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`0f7648a1b0685389ea368ea4f7b754b393cea8c7`

- [pydantic_ai_slim/pydantic_ai/_agent_graph.py](https://github.com/pydantic/pydantic-ai/blob/0f7648a1b0685389ea368ea4f7b754b393cea8c7/pydantic_ai_slim/pydantic_ai/_agent_graph.py)

## 当前实现

最终输出校验、run-wide 输出重试、各工具重试预算和成功重置。

## 省略与改写

只验证 {answer:number} 小契约；没有 Pydantic 的完整类型、coercion、union、流式验证或 provider fallback。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `output_retry`：期望 `completed`；详见 fixture 的 expect。
- `output_budget_survives_tools`：期望 `output_retry_limit`；详见 fixture 的 expect。
- `tool_budget_resets_on_success`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py pydantic_ai --case repair
node typescript/cli.ts pydantic_ai --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
