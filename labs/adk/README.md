# Google ADK LoopAgent · 发出退出信号后，还会收到消息吗？

质检先发出“检查已完成”，再发“附上检查记录”。下一位是编辑。只把第一条事件的 `actions.escalate` 从 true 改成 false，比较两次运行。

```sh
python labs/run.py adk --case escalate
python labs/run.py adk --case continue
```

在仓库根目录运行，需要 Python 3.11+ 和 Node 24。这里研究的 [LoopAgent 已在固定版本中标为弃用](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py#L58-L70)。仓库中的 Google ADK Workflow 图调度器另有实现。

| 剧本 | 观察点 |
|---|---|
| escalate | 质检仍能发出检查记录，编辑不会启动。 |
| continue | 两段质检文本完全相同，流程进入编辑。 |
| rounds | 两名子 Agent 跑两轮，共有四次子任务。 |
| zero | 零轮没有子任务，仍记录父 Agent 结束事件。 |
| pause | 编辑等待签字，仍发出预览。没有轮末清理，也没有父 Agent 结束事件。 |
| resume | 已完成一轮，保存位置为质检。第二轮从质检开始，不重复记录同一游标。 |

## 读源码

1. [恢复游标](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py#L144-L165) 决定从哪一轮、哪个子 Agent 开始。恢复时跳过此前已经发出的游标事件。
2. [子 Agent 事件流](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py#L118-L127) 先转发每条事件，再更新退出和暂停标志。跳出子 Agent 列表的检查在事件流读完之后。若在首个退出信号处直接返回，就会丢掉质检记录。
3. [清理与结束](https://github.com/google/adk-python/blob/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py#L129-L142) 区分暂停与退出。只有未暂停的轮次才更新轮数并重置子 Agent 状态。

## 原版对照

从仓库根目录运行 `python labs/adk/native.py`。程序获取固定版 loop_agent.py，核对 Git blob，然后单独编译原版 `_run_async_impl` 和 `_get_start_state`。可将已下载的未改动源文件路径作为第一个参数离线运行。

实验限定为非空子 Agent 列表、有限轮次、可恢复上下文和固定子任务事件。子 Agent、状态存取和暂停判断由测试替身提供。`pause` 代表上下文给出的判断。原版异步循环决定何时调用、转发、重置或结束。对照脚本把状态写入、转发事件和重置回调映射为教学事件，逐项比较两种实现。最后的中文结果由轨迹归纳。未验证真实的事件持久化、子任务内部恢复、模型或实时流。
