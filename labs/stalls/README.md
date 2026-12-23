# Magentic-One · 团队卡住时，谁决定改计划？

财务还没拿到退款凭证，客服找到一张凭证却反复打开同一页。第二次评估写着“有进展”，协调者还会继续派发吗？

先在仓库根目录运行两个案例。它们读取相同的进度记录，只改变 `max_stalls`。

```sh
python labs/run.py stalls --case replan
python labs/run.py stalls --case delegate
```

阈值为 2 时，第二次评估触发外层重规划，原本要接手的客服没有收到派发。阈值为 3 时，客服收到派发。两次都在第三条进度记录结束。最后一条记录由剧本提供，不能据此推断哪种策略更能解决真实退款问题。

## 读源码

锁定 Microsoft AutoGen 的 `83909851` 版本。实验从首次评估开始，每条记录表示一次协调者判断。

1. [先判断任务完成](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py#L387-L391)。`done` 对应 `is_request_satisfied`。完成后直接准备最终答复，跳过本次停滞计数。
2. [再更新计数](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py#L393-L406)。`progress` 对应 `is_progress_being_made`，`loop` 对应 `is_in_loop`。没有进展或陷入循环都会加一，二者同时发生也只加一次。有进展且没有打转时减一，下限为零。达到阈值立即进入外层。
3. [更新事实与计划](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py#L451-L477)，[重置成员并广播新计划](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py#L262-L298)。这条路径保留停滞计数，再次进入内层评估。只有没达到阈值才会[请求下一位成员发言](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py#L408-L441)。

| 案例 | 未完成时的计数 | 观察 |
|---|---|---|
| replan | 1、2 | 第二次评估触发重规划 |
| delegate | 1、2 | 阈值为 3，第二次继续派发 |
| decay | 1、2、1、2、3 | 一次有效进展只抵消一次停滞 |
| double | 1 | 两项坏信号没有重复计数 |
| carry | 1、2、3 | 达到阈值后连续两次重规划 |
| complete | 0 | 完成优先，未再次计分 |

练习：把重规划后的计数改成零。重跑 `carry` 时会出现一次额外派发，少一次重规划。若改成“有进展就清零”，`decay` 在第五次评估也会偏离原版。

## 核对固定版本

```sh
python labs/stalls/native.py
```

需要 Python 3.11+ 与 Node 24。脚本下载固定提交的协调者源文件，核对 Git blob 后用 AST 提取原始 `_orchestrate_step`、`_update_task_ledger` 和 `_reenter_outer_loop`。也可指定本地原版文件作为第一个参数。对照项包含各步计数、派发对象、重规划和重置顺序、最终统计。

这里只运行三个原版方法。有效 JSON、成员回复时机、模型、消息总线和最终答复均由本地替身提供。未验证模型能否正确识别停滞、运行时异步调度、无效记录重试、总轮数限制或外部任务执行。
