# mini-swe-agent DefaultAgent

[Python](../../python/loop_lab/mini_swe_agent.py) · [TypeScript](../../typescript/mini_swe_agent.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`04d809ceab9df28f9adaed044884180159172930`

- [src/minisweagent/agents/default.py](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/agents/default.py)

## 当前实现

query→归一化环境动作→观察、格式错误连续预算、查询前步数限制、显式退出。

## 省略与改写

fixture calls 对应模型适配器的 actions；stop=exit 映射退出观察，是本地适配约定。没有实际 shell/container、原生解析器、成本或墙钟预算。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `format_repair`：期望 `completed`；详见 fixture 的 expect。
- `format_limit`：期望 `format_error`；详见 fixture 的 expect。
- `explicit_exit`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py mini_swe_agent --case repair
node typescript/cli.ts mini_swe_agent --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
