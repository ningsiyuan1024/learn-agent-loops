# OpenCode session runner

[Python](../../python/loop_lab/opencode.py) · [TypeScript](../../typescript/opencode.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`ece56ca58419083275f2a2a81ac28d05f4a1b89b`

- [packages/core/src/session/runner/index.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/runner/index.ts)
- [packages/core/src/session/runner/step.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/runner/step.ts)
- [packages/core/src/session/execution.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/execution.ts)

## 当前实现

Completed/Retry/Compacted/OutputLimit 的选定结果分支、模型失败重试、简化溢出恢复、工具结果与事件记录。

## 省略与改写

事件和 checkpoint 摘要仅在内存；未实现 Effect、Location、原生 durable store、完整流式重叠执行或全部 outcome 分支。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `retry`：期望 `completed`；详见 fixture 的 expect。
- `overflow`：期望 `completed`；详见 fixture 的 expect。
- `retry_limit`：期望 `model_error`；详见 fixture 的 expect。
- `output_limit`：期望 `output_limit`；详见 fixture 的 expect。

```sh
python run.py opencode --case repair
node typescript/cli.ts opencode --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
