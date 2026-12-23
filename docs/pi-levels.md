# Pi Agent Loop 分级实验

同样在任务开始前追加两条 follow-up，为什么三个实现分别发出一次、三次和两次模型请求？

在仓库根目录使用 Python 3.11+ 和 Node 24，无需模型密钥。每条命令同时运行 Python 和 TypeScript，并逐项核对两种语言的轨迹。

```sh
python scripts/pi_levels.py minimal
python scripts/pi_levels.py structured
python scripts/pi_levels.py faithful --trace
python scripts/pi_levels.py all
```

## 先预测，再读轨迹

输入来自 [probes.json](../fidelity/pi/probes.json) 的 `followup_all_mode`。模型每轮只给文本回答。下表列出每次请求能看到的用户消息，省略 assistant 回复。

| 实现 | 请求 1 | 请求 2 | 请求 3 | 决定行为的分支 |
|---|---|---|---|---|
| minimal | task | — | — | 没有工具调用就结束，未处理队列 |
| structured | task | task、follow-1 | task、follow-1、follow-2 | 内层自然结束后，外层每次只取一条 |
| faithful | task | task、follow-1、follow-2 | — | 外层按 all 取出当时的整批消息 |

把输入换成 `default_steering_admission`。在后两个实现中，steer-1 已进入第一次请求。找出两种队列的检查位置，再看[逐轮答案](testing.md#pi-两种队列首次进入哪次模型请求)。最后用 `read_hello` 检查三个实现都只读取一次文件，第二次请求都看到了文件内容。

- 极简与结构版代码见 [Python](../python/loop_lab/pi_levels.py) 和 [TypeScript](../typescript/pi_levels.ts)。仅用于上述受控剧本，不能用来处理真实截断、取消或有副作用的工具。
- faithful 是持续对照的实现名，见 [Python](../python/loop_lab/pi.py) 和 [TypeScript](../typescript/pi.ts)。是否达到某一级取决于下表的证据。
- 原版定位见 [Agent 队列](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent.ts#L149-L184) 和 [runLoop](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent-loop.ts#L185-L320)。

## 如何判级

按机制和事先声明的观察范围判定。L1、L2 记录实现深度。L3–L5 记录行为证据，结构不同的实现也可以参加差分测试。没有覆盖的字段保留为空缺。某项退化时只撤回受影响的结论。

| 级别 | 可复核的通过条件 |
|---|---|
| L1 基本循环 | 直接回答能结束，工具结果能进入下一次请求 |
| L2 结构对应 | 定位原版和双语言的同一判断，能说明分支次序及其影响 |
| L3 正常行为 | 固定原版及输入，指定正常场景的必需字段逐项一致 |
| L4 边界行为 | 在 L3 范围上增加适用的异常、取消、并发、重入调度，按相同标准实测 |
| L5 限定契约 | 契约要求的观察无遗漏，适配器与实现变异均可检出，严格检查通过 |

## 机制与证据

以下 L3 仅指列出的正常场景和字段。单个边界反例通过不授予整个机制 L4。完整契约当前未通过。

| 机制 | 结构证据 | 已核对行为 | 仍缺什么 |
|---|---|---|---|
| 循环推进与停止 | L2 内外循环、继续判断 | L3 plain_answer、finish_turn_continue 的次数及上一条回复 | 同时出现继续、结束和新输入时的优先级 |
| Turn 生命周期 | L2 请求、工具、轮末回调 | 回调继续时能发出第二次请求 | 原版轮次边界和回调上下文未逐项比较 |
| 模型交互 | L1 脚本模型 | L3 read_hello 的用户消息和工具文本 | 流式增量、工具声明、请求参数 |
| 工具执行 | L2 分批执行与结果追加 | L3 read_hello 的调用与结果，另验截断错误 | 参数校验、并发完成顺序、批中取消 |
| 消息入场 | L2 两处队列检查 | L3 三种 steering 与 follow-up all 的逐轮用户消息 | follow-up 其他模式仅教学回归，缺原版重入调度 |
| 状态变化 | L2 请求快照、消息追加 | L3 上述队列场景的最终用户消息 | 队列残留、完整中间状态 |
| 事件顺序 | 教学事件可见 | 双语言轨迹已对照 | 原版事件映射、监听器等待与异常 |
| 取消 | 有取消分支 | 串行取消有教学回归 | 未启动工具的结果配对仍有疑问，需原版调度反例 |

## 如何复核

```sh
python fidelity/replay_pi.py
python scripts/check_pi_docs.py
python scripts/verify.py
```

第一条重放[存档](../reports/fidelity-pi-probe.json)中的原版投影，重新执行两个复现。第二条核对文档。第三条包含前两条、三级实验与全仓教学回归。更新原版或输入后，应重新执行[原版严格检查](native-fidelity.md)，保留失败原因，再刷新报告与表格。

### 同名探针还能重放吗？

将 `plain_answer` 的回复从 `done` 改成另一段文本，原来的比较字段仍可能全部相同。重放现在会在启动两个适配器前核对 `probe_inputs_sha256`。若缺少摘要或输入已变，请用固定的原版重新运行 `python fidelity/compare_pi.py`，不要从新输入倒填旧存档。可用 `python fidelity/test_probe_harness.py` 验证同名改动、回复顺序变化和缺失摘要均会被拒绝。

原版运行日志与报告使用相同的两个摘要。第一个覆盖 [probes.json](../fidelity/pi/probes.json) 解析后的完整数组，第二个 `native_projections_sha256` 只覆盖按探针顺序取出的 `[case["original"]["projection"] for case in report["cases"]]`，便于核对 CI 的原版观察。二者都用 Python 的 `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)` 序列化，再对 UTF-8 字节计算 SHA-256。调整缩进或对象的键顺序不影响摘要，交换数组元素会影响摘要。投影摘要不覆盖原始事件和时间戳。

反例练习：将 faithful 的 follow-up 批大小临时改成 1。预期重放在 `followup_all_mode` 报告请求数和入场次序的差异，最终用户消息仍一致。恢复后再将工具错误替换为简写，预期 `truncated_tool_payload` 的工具历史和下一次请求文本同时出现差异，次数不变。
