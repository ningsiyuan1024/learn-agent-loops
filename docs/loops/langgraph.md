# LangChain create_agent / LangGraph

[Python](../../python/loop_lab/langgraph.py) · [TypeScript](../../typescript/langgraph.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`d9caf083577c43a91c5bf6bd1f7dfc289581184d`

- [libs/langchain_v1/langchain/agents/factory.py](https://github.com/langchain-ai/langchain/blob/d9caf083577c43a91c5bf6bd1f7dfc289581184d/libs/langchain_v1/langchain/agents/factory.py)

## 当前实现

LangChain model/tools/END 图、全部工具 direct 才直接结束、next-node 检查点与恢复。

## 省略与改写

只实现三节点教学图；没有 Pregel reducer、完整 pending-write replay、任意图、原生 checkpointer 或 exactly-once 外部副作用。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `mixed_direct_continues`：期望 `completed`；详见 fixture 的 expect。
- `all_direct_stops`：期望 `completed`；详见 fixture 的 expect。
- `interrupt_before_tools`：期望 `interrupted`；详见 fixture 的 expect。

```sh
python run.py langgraph --case repair
node typescript/cli.ts langgraph --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
