# Agent Loop Lab

改一个输入，预测下一步。每个实验有六个案例、两份可运行实现、一组只改变一个字段的对照，以及独立的原版验证程序。无需模型密钥。

**先试一次交接**。给前台一轮模型调用额度。前台把退款申请交给账务。此时交接回调已经执行，账务能不能回复？

打开 [离线实验页](../artifacts/loop-lab.html)，选 OpenAI Agents SDK，点“单变量对照”。在 GitHub 上先下载该 HTML，再用浏览器打开。页面内嵌所有轨迹，只有源码链接需要联网。也可以从仓库根目录直接运行。

```sh
python labs/run.py handoff --case limit
python labs/run.py handoff --case transfer
```

观察第三个事件。两个剧本只改变 `max_turns`，额度为 1 时触发 `limit`，额度为 2 时账务发出 `request`。如果只看交接回调，很容易误以为第二个 Agent 已经工作。

## 九个问题

| 实验 | 只改变什么 | 看哪里 | 原版验证入口 |
|---|---|---|---|
| [Vercel AI SDK](vercel/) | 发送请求是否需要审批 | 同样缺一份工具结果，为什么停止原因不同？ | [decideNextStep](vercel/native.mjs) |
| [DSPy ReAct](dspy/) | 选择工具的轮次上限 | 答案相同，提取器收到的观察条数是否相同？ | [经典版 forward](dspy/native.py) |
| [LangGraph Send](send/) | 字段的合并策略 | 先完成的任务能否先写入？两份写入是否冲突？ | [编译后的 StateGraph](send/native.py) |
| [OpenAI Agents SDK](handoff/) | 整次运行的轮次上限 | 交接回调和下一次模型请求相隔哪一步？ | [Runner.run](handoff/native.py) |
| [Pydantic AI](retry/) | 中间成功调用的工具名 | 另一个工具成功，能清除上次校验的失败计数吗？ | [Agent + FunctionModel](retry/native.py) |
| [mini-swe-agent](submission/) | 第一次提交的退出码 | 两次输出都有提交标记，最终哪份补丁会被接受？ | [DefaultAgent 与提交判断](submission/native.py) |
| [Tree of Thoughts](tot/) | 每层保留的候选数 | 第一层的最高分路径一定能走到宝箱吗？ | [solve 和评分函数](tot/native.py) |
| [Magentic-One](stalls/) | 停滞次数阈值 | 何时停止派发，转而修改计划？ | [编排器的进度判断](stalls/native.py) |
| [Google ADK](adk/) | 子 Agent 的退出信号 | 当前子 Agent 的剩余消息和后续子 Agent 都会被跳过吗？ | [LoopAgent 异步循环](adk/native.py) |

## 如何复核

使用 Python 3.11+、Node 24。在仓库根目录运行，不需要安装 Python 或 npm 第三方包。

```sh
python labs/run.py
python labs/run.py send --case reverse
python labs/run.py retry --json
python labs/run.py --check
```

1. **教学回归。** 两种实现只收到 `id` 和 `input`。逐例核对完整事件、结果和手写的事件类型序列。单变量检查移除指定字段后要求两份输入完全一致。
2. **原版对照。** [独立 CI](../.github/workflows/loop-labs.yml) 为每个实验使用单独的环境。LangGraph、OpenAI Agents SDK 和 Pydantic AI 从固定提交安装，使用真实框架入口。其余六项核对源码文件的 Git blob，再单独运行原版函数或方法。各子目录注明了替换的依赖和实际比较的字段。
3. **阅读页。** 编辑案例后用 `python labs/run.py --write` 生成 HTML。审查改动，再用 `--check` 复核页面中的数据与程序输出。页面的下一步按钮只回放，修改输入需要运行代码。

浏览器回归需要额外安装 Playwright 和 Chrome。运行 `python labs/check_viewer.py`，或在命令后附本地 Chromium 可执行文件路径。检查使用离线页面，覆盖 375 和 1370 像素宽度、对照组、逐步回放、结果和键盘操作。

## 试着让测试失败

- 在 Vercel 的 `late-result` 中让旧结果的 ID 混进当前批次。若把 ID 配对改成仅比较调用和结果数量，待审批的调用会被误判为已完成。
- 在 Send 的 `reverse` 中按完成顺序追加结果。两个任务都能完成，但最终清单的顺序会改变。
- 在 Pydantic AI 的 `other-success` 中，尝试每次成功后清空所有工具计数。这样本应终止的请求就会多获得一次重试。

这些实验限定于各自版本和输入。教学事件名称用于解释控制流，原版执行只验证列明的行为。所有模型回复均由剧本提供，未测试模型能力，也没有改变 [原仓库的完整契约认证](../docs/native-fidelity.md)。
