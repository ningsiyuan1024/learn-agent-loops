# LangGraph Send · 法务先完成，为什么财务排第一？

先运行 `reverse`，再把 `finish` 从 `[1, 0]` 改成 `[0, 1]`。核查完成的轨迹会交换位置，最终清单保持不变。若把实现改成“谁先完成就把谁追加到共享列表”，第一种排程立刻暴露差异。

在本目录运行以下任一命令，查看全部五组案例。两个程序都从标准输入读取 JSON 数组，每项只使用 `id` 和 `input`。

```sh
python loop.py < cases.json
node loop.ts < cases.json
```

PowerShell 可用 `python -c "import subprocess,sys; subprocess.run([sys.executable,'loop.py'],stdin=open('cases.json','rb'),check=True)"`。

## 一轮是怎么走的

路由器按 `jobs` 顺序把同一个核查节点派给不同部门。每条 Send 显式携带部门和当前清单的副本。核查任务各返回只有本部门的一项列表。`finish` 用从零开始的任务序号指定一次可能的完成顺序。核查节点通过普通边连接汇总节点，汇总后如有下一批再派发。每一批横跨核查、汇总两个超步。

| 问题 | 固定版本源码 | 观察点 |
|---|---|---|
| 相同参数会去重吗？ | [Send 的自定义参数](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/types.py#L748-L794) · [派发任务编号](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/_algo.py#L438-L466) | 每个待处理的包都有独立的 PUSH 序号。 |
| 何时能读到本批写入？ | [Pregel 的三个阶段](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/main.py#L463-L484) · [after_tick](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/_loop.py#L702-L732) | 所有任务完成后，运行时才把积累的写入交给通道。 |
| 谁决定追加次序？ | [路径编码](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/_algo.py#L1417-L1425) · [排序与分组](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/_algo.py#L254-L319) | 当前例子只有同批 PUSH 路径，排序简化为按 Send 序号升序。 |
| 同一步允许写两次吗？ | [列表合并](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/channels/binop.py#L127-L148) · [LastValue](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/channels/last_value.py#L56-L66) | `append` 对应 `Annotated[list[str], operator.add]`，`last` 对应普通列表字段。后者收到两个值会抛出 InvalidUpdateError。 |
| 汇总几次？ | [普通边的触发通道](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/graph/state.py#L1525-L1559) · [选择下一步节点](https://github.com/langchain-ai/langgraph/blob/e5e37b5d70dbfd93c7006bd90a658c6179a95946/libs/langgraph/langgraph/pregel/_algo.py#L470-L517) | 汇总节点在下一步作为 PULL 任务只出现一次。若改用多条 Send 直接派发汇总任务，结论就会改变。 |

## 对照真实的 StateGraph

默认的两个教学入口不加载 LangGraph。在独立的 Python 3.11 虚拟环境中安装指定提交，并确保有 Node 24 和 Git，再从本目录运行：

```sh
python -m pip install "git+https://github.com/langchain-ai/langgraph.git@e5e37b5d70dbfd93c7006bd90a658c6179a95946#subdirectory=libs/langgraph"
python native.py
```

`native.py` 检查 pip 记录的提交号，用原版 `StateGraph.compile()` 构建图，再通过 `ainvoke` 执行五个案例。核查节点用 `asyncio.Event` 控制返回前的记录顺序。原版负责实际派发、调度、通道更新和下游触发。程序比较原版与两份实现的派发、核查、汇总轨迹及最终清单或冲突结果。若实际收到的 `InvalidUpdateError` 指向其他字段，程序会继续抛出异常。

这里指定了业务节点的返回顺序，没有测量线程或运行时事件的完成时刻。中文事件只用于讲解，`barrier`、`idle` 和 `conflict` 标签不参与原版事件比较。依赖版本由 pip 按上游约束解析，未单独锁定。示例没有覆盖缓存、重试、中断、跨步长度不同的分支或混合 PUSH 与 PULL 的排序。请勿把这组顺序当成其他版本或任意图拓扑的保证。
