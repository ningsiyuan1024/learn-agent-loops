# DSPy ReAct 经典版：失败发生在哪一步？

把订单号 A17 写成 A71，查询抛错，下一轮还有机会纠正。如果模型选择工具时就出现 `ValueError`，即使还有剩余轮次，循环也会立即转入答案提取。

本实验固定 [DSPy 6457efed 的同步 forward](https://github.com/stanfordnlp/dspy/blob/6457efed1d172250b72f59e65c380d9557f85b68/dspy/predict/react.py#L96-L122)。[后续改版](https://github.com/stanfordnlp/dspy/commit/b8485dde4a7abc239a204eea612d296a89f53ccc) 引入了 `submit` 路径，以下结论只适用于这里固定的经典版。

## 读源码时看三个位置

1. [第 63–89 行](https://github.com/stanfordnlp/dspy/blob/6457efed1d172250b72f59e65c380d9557f85b68/dspy/predict/react.py#L63-L89) 注册返回 `Completed.` 的 `finish` 工具，同时创建负责动作选择的 `react` 与负责生成输出的 `extract`。
2. [第 99–116 行](https://github.com/stanfordnlp/dspy/blob/6457efed1d172250b72f59e65c380d9557f85b68/dspy/predict/react.py#L99-L116) 有两处不同的异常处理。选择失败会跳出循环。执行失败会把错误文本写进本轮的 `observation`，下一轮仍能读取。
3. [第 118–122 行](https://github.com/stanfordnlp/dspy/blob/6457efed1d172250b72f59e65c380d9557f85b68/dspy/predict/react.py#L118-L122) 检查工具名是否为 `finish`。随后在循环外调用提取器。因此耗尽轮次也会触发提取。

## 自己跑一次

在本目录使用 Python 3.11+ 和 Node 24。两个入口都从标准输入读取 JSON 数组，返回完整事件和答案。

```sh
python -c "import subprocess,sys,pathlib; subprocess.run([sys.executable,'loop.py'],input=pathlib.Path('cases.json').read_bytes(),check=True)"
python -c "import subprocess,pathlib; subprocess.run(['node','loop.ts'],input=pathlib.Path('cases.json').read_bytes(),check=True)"
```

先比较 [cases.json](cases.json) 中的 `budget` 和 `invalid_after_lookup`。两者都得到「订单 A17 已签收」。前者在一次查询后用完预算，后者第二次预测失败。只比较答案会漏掉这两个分支。再将 `recover` 中第二个动作的 `after` 改成错误的观察值，两种实现都应拒绝继续。这是对剧本输入的校验。

## 复现边界

[Python](loop.py) 和 [TypeScript](loop.ts) 使用内存订单表和预设动作。本地提取器按顺序拼接查询观察，忽略 `finish` 的回执。错误说明经过简化，不覆盖上下文截断、异步调用或模型输出质量。

在本目录运行 `python native.py`。脚本下载并核验固定版本的 react.py，也可以用第一个参数指定该源文件的本地路径。它通过 Python AST 单独执行原版同步 forward，替换模型、工具和错误格式化器，对照预测与提取的调用次序、工具名及观察类型。这里没有安装整个 DSPy，也不评价生成文本。
