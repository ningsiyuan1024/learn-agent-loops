# smolagents CodeAgent

[Python](../../python/loop_lab/smolagents.py) · [TypeScript](../../typescript/smolagents.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`96f33faaf028479119ec8d34507b47694cf14e34`

- [src/smolagents/agents.py](https://github.com/huggingface/smolagents/blob/96f33faaf028479119ec8d34507b47694cf14e34/src/smolagents/agents.py)

## 当前实现

真实执行可信代码动作、跨步骤变量、工具观察、执行错误反馈、显式 final_answer。

## 省略与改写

执行器是注入的 fixture 适配器；未移植完整 Python interpreter、隔离环境或周期规划。达到上限返回 turn_limit，上游可生成 fallback answer。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `persistent_code`：期望 `completed`；详见 fixture 的 expect。
- `code_error`：期望 `completed`；详见 fixture 的 expect。
- `explicit_final_required`：期望 `turn_limit`；详见 fixture 的 expect。

```sh
python run.py smolagents --case repair
node typescript/cli.ts smolagents --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
