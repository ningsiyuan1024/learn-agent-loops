# LlamaIndex Workflows

[Python](../../python/loop_lab/llamaindex.py) · [TypeScript](../../typescript/llamaindex.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`6019e81075ca18f21457813e6437c49c9e57be24`

- [packages/llama-index-workflows/src/workflows/workflow.py](https://github.com/run-llama/llama-agents/blob/6019e81075ca18f21457813e6437c49c9e57be24/packages/llama-index-workflows/src/workflows/workflow.py)

## 当前实现

事件分发、工具 fan-out、按预期数量 fan-in、任一成功 direct 结果结束、上限时清理任务。

## 省略与改写

内存事件队列，未实现完整 Workflows runtime、异步流中的每个中间事件、存储/部署或多 agent 交接。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `mixed_direct_stops`：期望 `completed`；详见 fixture 的 expect。
- `failed_direct_continues`：期望 `completed`；详见 fixture 的 expect。
- `collect_entire_batch`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py llamaindex --case repair
node typescript/cli.ts llamaindex --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
