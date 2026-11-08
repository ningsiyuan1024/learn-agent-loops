# Letta Code

[Python](../../python/loop_lab/letta.py) · [TypeScript](../../typescript/letta.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`9176d8c0b16f408e9240422a98379a423e2176c3`

- [src/backend/dev/provider-turn-executor.ts](https://github.com/letta-ai/letta-code/blob/9176d8c0b16f408e9240422a98379a423e2176c3/src/backend/dev/provider-turn-executor.ts)
- [src/backend/local/system-prompt-compilation.ts](https://github.com/letta-ai/letta-code/blob/9176d8c0b16f408e9240422a98379a423e2176c3/src/backend/local/system-prompt-compilation.ts)
- [src/cli/helpers/post-turn-reflection.ts](https://github.com/letta-ai/letta-code/blob/9176d8c0b16f408e9240422a98379a423e2176c3/src/cli/helpers/post-turn-reflection.ts)
- [src/cli/app/use-conversation-loop.ts](https://github.com/letta-ai/letta-code/blob/9176d8c0b16f408e9240422a98379a423e2176c3/src/cli/app/use-conversation-loop.ts)

## 当前实现

已提交记忆快照投影、追加 transcript 后按 step-count/compaction-event 触发注入的反思 worker。

## 省略与改写

用内存字典模拟 committed MemFS；没有 git/Cloud 同步、实际反思模型或真实自我学习。ProviderTurnExecutor 是单次适配器，未误作整轮循环。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `memory_projection`：期望 `completed`；详见 fixture 的 expect。
- `reflection_order`：期望 `completed`；详见 fixture 的 expect。
- `wrong_trigger_does_not_launch`：期望 `completed`；详见 fixture 的 expect。
- `compaction_trigger_only`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py letta --case repair
node typescript/cli.ts letta --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
