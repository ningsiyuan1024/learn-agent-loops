# Vercel AI SDK · 哪一步会触发 stopWhen？

让模型先读邮件、再生成摘要。工具已经返回邮件内容，模型为什么没有继续回答？[generateText 默认只允许一步](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/generate-text.ts#L292-L299)。在 `default-limit` 中，第二条模型响应虽然写进了剧本，却永远不会被读取。

## 对照固定源码

Vercel AI SDK [`1e1b3211`](https://github.com/vercel/ai/commit/1e1b3211681e29995da2f3ed3fa7216c68f4484e)。这里追踪 [generateText 的轮末判断](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/generate-text.ts#L998-L1016) 和 [循环出口](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/generate-text.ts#L1723)，从已完成的步骤中还原是否需要下一次模型请求。

1. [decideNextStep](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/stopped-by.ts#L45-L105) 先处理模型中断，再按 [工具调用 ID](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/execute-tools.ts#L15-L32) 找出没有回答的调用。并排看 `approval-first` 和 `missing-handler`。两者都缺少调用 b 的结果，只有前者带人工审批请求。
2. 工具调用和结果均为空，又没有其他续跑信号时，模型自然结束。对照 `natural-stop` 的第二步，步数虽然正好为 2，却没有第二个 check 事件。
3. 仍可继续时才计算 [停止谓词](https://github.com/vercel/ai/blob/1e1b3211681e29995da2f3ed3fa7216c68f4484e/packages/ai/src/generate-text/stop-condition.ts#L68-L98)。`tool-rule` 中两个条件均会求值，任一命中便停止。事件按谓词声明顺序展示，与异步完成顺序无关。

## 对照原版决策函数

从仓库根目录运行，需要 Node 24 和 Python 3.11+。可用环境变量 `PYTHON` 指定解释器。

```sh
node labs/vercel/native.mjs
node labs/vercel/native.mjs /path/to/ai/packages/ai/src/generate-text
```

第一条从固定提交下载四个源码文件，第二条读取本地同版本目录，保留原始字节和 LF 换行。两种方式都先核对 Git blob SHA。脚本从 `execute-tools.ts` 取第 15 至 32 行的 `hasUnansweredToolCalls`，连同 `is-tool-execution-allowed-finish-reason.ts`、`stop-condition.ts` 和 `stopped-by.ts` 去掉导入和类型后加载，保持判断逻辑不变。

脚本把每个案例的步骤转换成原版函数所需的输入。默认一步限制由脚本显式传入。它调用原版 `decideNextStep` 并启动两种语言的本地实现，对照停止原因、实际步骤数和停止谓词调用次数。任一字段不符时以非零状态退出。这项检查只覆盖决策函数，未调用完整 `generateText`。

## 输入与观察范围

两个入口都从标准输入读取 [案例数组](cases.json)，只使用 id 和 input，输出每个案例的事件与最终 stoppedBy。将 `cases.json` 传给 `python loop.py` 或 `node loop.ts` 即可重放。脚本还需要下一轮而剧本已经耗尽时，两个入口都会报错。

每个 step 只提供模型结束原因 finish、客户端调用 calls、已返回的调用 ID 列表 outputs 和是否有人工审批请求 approval。stopWhen 支持步数相等和最近一步工具名两类条件。result 对应循环的停止原因，与模型单步的 finish 分开记录。

这是源码级教学复现。模型和工具均由固定数据代替，未覆盖执行中的工具、已拒绝的审批、服务端延迟结果、Steering、流式传输或自定义异步谓词。事件是为读者添加的观察点。两个实现给出相同轨迹只能证明这组脚本上的双语言一致性。
