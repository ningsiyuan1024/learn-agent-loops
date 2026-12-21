# 验证能证明什么

**本页保留旧教学回归的说明。新的第一优先级验收见 [native-fidelity.md](native-fidelity.md)：运行真实原版，分别对照Python/TS。教学测试通过不再作为原版一致性结论。pi原版探针已发现旧断言与原版相反的情况。**

## 三种证据分别记录

1. **源码阅读**：在固定提交定位机制，读取上游测试设计。证据位于 sources-*.json 与 source-notes.md。
2. **本仓库 mock 验证**：受控模型脚本与工具环境；每个场景具有显式期望。随后比较双语言完整结果。
3. **原生对照**：目前实际执行了 Pi 的 8 组有限观察探针，逐项差异见 reports/fidelity-pi-probe.json；其余对象未运行。尚未通过任何完整原生契约。真实模型未执行。

mock 测试验证本文档选定的控制行为；不能证明完整框架等价、真实模型推理能力、供应商协议兼容性、生产持久化、任意调度下的正确性或安全隔离。

## 一次验证

```sh
python scripts/verify.py
```

需要 Python 3.11+、Node 24+。模型、文件系统和工具都是本地确定性适配器，不使用 API key，也不调用模型服务。Python/TS 运行时无需第三方包。安装 npm 开发依赖后，同一命令还执行严格 TS 类型检查：

```sh
npm ci --ignore-scripts
python scripts/verify.py
```

未安装编译器时，报告明确把类型检查标为 `not_run`。CI 安装固定版本编译器并要求检查通过。

## 独立期望先于语言一致

`fixtures/scenarios.json` 是场景与预期的真源；`scripts/build_fixtures.py` 只生成输入和手写预期，不导入实现。

`tests/oracle.py` 检查停止原因、工具副作用、消息结果、下一次模型可见的反馈、事件顺序及特定事件计数。通过预期之后，才检查 Python/TS 的消息、请求、事件、文件状态、记忆和返回值是否完全一致。

两种语言都返回同一个错误答案，不足以通过测试。脚本响应耗尽会失败，不能伪装成任务完成。

全部 20 个修复场景还显式断言工具检查返回 `{passed:true, actual:5, expected:5}`。验证器随后分别把这些记录中的 passed 篡改为 false，确认 oracle 拒绝失败结果；这 20 个负向检查独立计数，不计作新的场景或语言执行。

## 参考 pi 的无模型验证

pi 的固定源码测试位置见 [coding-source-notes.md](coding-source-notes.md#pi-mock-patterns-worth-transferring)。本地转化包括：

- gate 阻塞第一个工具，让第二个先完成：完成事件为 b/a，历史结果为 a/b。
- 在第一个工具开始时插入 steering；在第二个工具完成、但第一工具未完成时确认消息尚未注入。
- 工具声明 sequential 时覆盖批次并行默认值。
- 截断的 assistant 响应不会产生工具副作用；下一次模型请求看见错误。
- 结果写入 → finish_turn 观察边界 → turn.end 的顺序。
- error/aborted 硬退出优先于结束/继续钩子配置。
- 在模型边界、工具之间取消，后续写入不发生。

并发测试使用显式 gate/事件，避免用墙钟等待来猜测执行顺序。

### Pi steering

在第一次请求前，按顺序把 `steer-1` 和 `steer-2` 放进队列，再提交 `task`。模型每轮只回复文本。先分别写下默认模式和 `all` 模式的请求次数，以及每次请求中出现的用户消息。特别留意第二条指令首次出现的轮次。

从仓库根目录读取[已提交的对照报告](../reports/fidelity-pi-probe.json)。以下命令只用 Python 标准库。要重跑原版，按[原生对照说明](native-fidelity.md)准备依赖并运行 `python fidelity/compare_pi.py`。

```sh
python - <<'PY'
import json
from pathlib import Path

cases = json.loads(Path("reports/fidelity-pi-probe.json").read_text(encoding="utf-8"))["cases"]
for case in cases:
    if "steering" in case["name"]:
        print(case["name"])
        for side in ("original", "python", "typescript"):
            print(" ", side, case[side]["projection"]["request_user_messages"])
PY
```

<details>
<summary>展开核对每轮的用户消息</summary>

| 模式 | 第一次请求 | 第二次请求 |
| --- | --- | --- |
| 默认或 `one-at-a-time` | task, steer-1 | task, steer-1, steer-2 |
| `all` | task, steer-1, steer-2 | 无 |

[原版队列](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent.ts#L149-L182)在每次取消息时确定本批范围。[Python](../python/loop_lab/pi.py) 和 [TypeScript](../typescript/pi.ts) 都先取出本批，再发出事件。默认只取一条，余下的指令让内层循环再执行一轮。即使选择 `all`，投递过程中才入队的消息也留给下一轮。

[修复前](https://github.com/ningsiyuan1024/learn-agent-loops/tree/9e1c51f0e3ca469710b5f157e0219123580e972d)的两个复现会一次清空队列。只比较最终用户消息，两种模式得到的都是 task, steer-1, steer-2。逐轮检查 `requests` 才看得出默认模式少了一次请求。

</details>

在两种实现上验证默认、显式逐条、整批、投递中追加消息和提前结束的行为。

```sh
python -m unittest discover -s tests -p test_python.py -k pi_steering
node --test --test-name-pattern="pi steering" tests/typescript.test.ts
```

## 其他关键回归

- 序列化审批快照后恢复，仅执行未完成工具；已完成工具不重复。
- LangGraph 在 tools 节点恢复，不重新调用之前的模型节点。
- Mastra 在信号已注入后暂停，恢复仍保留继续执行状态。
- Pydantic AI 的输出重试预算跨工具轮次保留，工具重试在成功后重置。
- Letta 轮后先追加 transcript，再按选中的触发器启动反思。
- RLM 父子执行环境中的变量互相隔离。
- ADK 区分普通 join 的到达消费与循环 join 的静态前缀保留；快分支后继无需等待无关慢分支。
- LlamaIndex 等齐整个工具批次；事件上限会清理阻塞任务。
- LangChain 全部 direct 与 LlamaIndex 任意成功 direct 的差异分别有明确预期。

## Pi 两种队列首次进入哪次模型请求？

分别预置 a、b，模型每次直接回答。数字为各消息首次可见的请求编号。

| 队列 | 默认 a / b | one-at-a-time | all | 消费位置 |
|---|---|---|---|---|
| Steering | 1 / 2 | 1 / 2 | 1 / 1 | 内层请求前 [Python](../python/loop_lab/pi.py#L18) · [TS](../typescript/pi.ts#L14) |
| Follow-up | 2 / 3 | 2 / 3 | 2 / 2 | 内层自然结束后 [Python](../python/loop_lab/pi.py#L68) · [TS](../typescript/pi.ts#L53) |

参照 [Pi 原版的两处队列检查](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent-loop.ts#L304-L316)。Follow-up 默认与显式逐条模式有双语言回归，原版报告只覆盖 all。

## Pi 输出截断后如何恢复？

练习：把 echo 换成 read，即使文件路径看起来完整，工具能执行吗？哪句话告诉模型下一步要做什么？

答案：停止原因是 length，整批调用都可能缺少参数。检查工具副作用为空，再看第二次请求中同一调用 ID 的错误结果。`Re-issue the tool call with complete arguments.` 提示模型补全参数后重新调用。对照[原版错误说明](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent-loop.ts#L488-L510)。

## 适配器边界

World 是内存文件系统，不运行 shell；修复示例修改 calculator.json 的 operation 并执行真实的本地算术断言。它证明脚本指定的修复动作经过该 loop 到达工具并通过检查，不证明模型自行发现了修复方案。

代码动作示例只执行仓库自带的可信 fixture：Python 顶层 await 与 TS VM 上下文。TS 跨步骤持久化变量使用赋值形式；函数内 let/const 保持函数局部。这里没有生产级代码隔离承诺。

类型和工具消息均为教学归一化格式；上游 stream/event/wire schema 不在兼容性声明内。异步工具 double 在 Python 使用一次显式调度让出，使固定场景的微任务边界可与 Promise 版比较；受控轨迹相等不意味着所有实际时序都相等。
