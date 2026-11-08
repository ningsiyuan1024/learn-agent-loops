# pi agent core

[Python](../../python/loop_lab/pi.py) · [TypeScript](../../typescript/pi.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`6e2222a8dda06e3d69fad46d630f152f5873567a`

- [packages/agent/src/agent-loop.ts](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent-loop.ts)

## 当前实现

内外层循环、动态 steering/follow-up 队列、并行工具完成与消息保存顺序、截断、结束边界、顺序覆盖和边界取消。

## 省略与改写

finish_turn 是可观察的教学边界与结束配置，不是上游完整 callback/hook 系统；未实现 token 流、动态工具声明、完整 Agent 类与在途网络 abort。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `direct`：期望 `completed`；详见 fixture 的 expect。
- `queues`：期望 `completed`；详见 fixture 的 expect。
- `truncated`：期望 `completed`；详见 fixture 的 expect。
- `error`：期望 `model_error`；详见 fixture 的 expect。
- `aborted`：期望 `cancelled`；详见 fixture 的 expect。
- `explicit_end`：期望 `hook_end`；详见 fixture 的 expect。
- `turn_limit`：期望 `turn_limit`；详见 fixture 的 expect。

```sh
python run.py pi --case repair
node typescript/cli.ts pi --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
