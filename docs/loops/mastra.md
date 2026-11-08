# Mastra

[Python](../../python/loop_lab/mastra.py) · [TypeScript](../../typescript/mastra.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`9a85fd4c5c5de81ce7632ea35ba1b79e4357b9c5`

- [packages/core/src/loop/loop-builder.ts](https://github.com/mastra-ai/mastra/blob/9a85fd4c5c5de81ce7632ea35ba1b79e4357b9c5/packages/core/src/loop/loop-builder.ts)
- [LICENSE.md](https://github.com/mastra-ai/mastra/blob/9a85fd4c5c5de81ce7632ea35ba1b79e4357b9c5/LICENSE.md)

## 当前实现

model/tools/mapping/background/signals/complete/goal 阶段、外层继续判断、tripwire 优先、阶段游标恢复。

## 省略与改写

background/mapping 是明确的阶段观察点；快照仅为教学内存/JSON 状态，不提供数据库持久化、崩溃恢复或原生 durable engine 兼容。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `goal_continue`：期望 `completed`；详见 fixture 的 expect。
- `tripwire_wins`：期望 `tripwire`；详见 fixture 的 expect。
- `suspend_before_tools`：期望 `suspended`；详见 fixture 的 expect。
- `drain_signal`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py mastra --case repair
node typescript/cli.ts mastra --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
