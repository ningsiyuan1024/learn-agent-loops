# DeepSeek Harness ReactLoopAgent

[Python](../../python/loop_lab/deepseek_harness.py) · [TypeScript](../../typescript/deepseek_harness.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159`

- [packages/core/agent-loop/src/agent.ts](https://github.com/deepseek-ai/deepseek-harness/blob/fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159/packages/core/agent-loop/src/agent.ts)

## 当前实现

追加式消息日志投影、每步输入与自然轮次后的输入、记录 turn.end。

## 省略与改写

内存 journal 只覆盖选定消息/结束记录；未实现 Cordis、原生 assistant attempts、dense stream、失败恢复或完整事件存储。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `log_rebuild`：期望 `completed`；详见 fixture 的 expect。
- `queued_input`：期望 `completed`；详见 fixture 的 expect。
- `failure_observation`：期望 `completed`；详见 fixture 的 expect。
- `step_before_turn_queue`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py deepseek_harness --case repair
node typescript/cli.ts deepseek_harness --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
