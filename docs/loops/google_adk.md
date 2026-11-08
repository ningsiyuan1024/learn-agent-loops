# Google ADK

[Python](../../python/loop_lab/google_adk.py) · [TypeScript](../../typescript/google_adk.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`1cb926d5b8d702261ec82a26d3f1c4296e0db7d7`

- [src/google/adk/agents/loop_agent.py](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py)
- [src/google/adk/flows/llm_flows/base_llm_flow.py](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/flows/llm_flows/base_llm_flow.py)
- [src/google/adk/workflow/_workflow.py](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/workflow/_workflow.py)
- [src/google/adk/workflow/_node.py](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/workflow/_node.py)
- [src/google/adk/workflow/_graph.py](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/workflow/_graph.py)

## 当前实现

当前 Workflow 的 ready-node/FIRST_COMPLETED 调度、显式/default 路由、分叉/汇合、循环 join 静态前缀。

## 省略与改写

限单模型节点与本仓库节点类型，多个模型节点会明确拒绝；没有完整 replay barrier、跨进程恢复或所有 ADK 节点 API。未选择已弃用 LoopAgent。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `explicit_route`：期望 `completed`；详见 fixture 的 expect。
- `fork_join`：期望 `completed`；详见 fixture 的 expect。
- `backedge`：期望 `completed`；详见 fixture 的 expect。
- `dag_join_consumes_all_arrivals`：期望 `completed`；详见 fixture 的 expect。
- `cyclic_join_keeps_setup`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py google_adk --case repair
node typescript/cli.ts google_adk --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
