# 装箱失败后，成功询价能恢复重试预算吗？

先读 `other-success` 和 `own-success`。模型第一次请求 `pack(qty="many")`，第三次请求 `pack(qty="few")`。两份剧本只在中间的工具名上有区别。

| 第二轮调用 | 第三轮参数错误后 | 实际执行过的工具 |
|---|---|---|
| quote(2) | 重试额度用完，Agent 抛出 UnexpectedModelBehavior | quote(2) |
| pack(2) | 模型收到反馈，第四轮可以修正 | pack(2)、pack(3) |

校验失败时工具体没有运行。第二轮的成功只清除同名工具此前的计数。可以把两个例子里的 `retries` 都改为 0，在第一次参数错误时就会终止。

## 固定源码

- [校验入口](https://github.com/pydantic/pydantic-ai/blob/0f7648a1b0685389ea368ea4f7b754b393cea8c7/pydantic_ai_slim/pydantic_ai/tool_manager.py#L621-L631) 将字典参数交给 Pydantic 校验器。`coerce` 用默认的 `int` 校验，把字符串数字转换为整数。
- [重试上限](https://github.com/pydantic/pydantic-ai/blob/0f7648a1b0685389ea368ea4f7b754b393cea8c7/pydantic_ai_slim/pydantic_ai/tool_manager.py#L519-L533) 比较此前失败的次数与允许次数。上限为 1 时，第一次失败产生反馈，第二次连续失败触发异常。
- [下一步的计数](https://github.com/pydantic/pydantic-ai/blob/0f7648a1b0685389ea368ea4f7b754b393cea8c7/pydantic_ai_slim/pydantic_ai/tool_manager.py#L423-L447) 按工具名移除成功项，更新失败项。若同一步里有多个同名调用，还需考虑整步结算，本实验限定每轮只有一个调用。
- [重试记录](https://github.com/pydantic/pydantic-ai/blob/0f7648a1b0685389ea368ea4f7b754b393cea8c7/pydantic_ai_slim/pydantic_ai/messages.py#L1955-L1979) 的 `attempt` 是供程序观察的元数据。模型收到错误反馈，页面展示的计数来自程序。

## 运行

在仓库根目录执行以下命令。前两条只需要 Python 3.11+ 与 Node 24。

```sh
python labs/run.py retry --case other-success
python labs/run.py retry --case own-success
```

原版对照请使用独立的 Python 3.11 虚拟环境，从同一提交安装两个包。

```sh
python -m pip install "git+https://github.com/pydantic/pydantic-ai.git@0f7648a1b0685389ea368ea4f7b754b393cea8c7#subdirectory=pydantic_graph" "git+https://github.com/pydantic/pydantic-ai.git@0f7648a1b0685389ea368ea4f7b754b393cea8c7#subdirectory=pydantic_ai_slim"
python labs/retry/native.py
```

`native.py` 通过 FunctionModel 给 Agent 提供固定响应，实际调用参数校验器与重试管理器。工具只记录名称和实参，不执行真实装箱或报价。脚本比对两种复现的请求次序、反馈次数、实际执行参数和终止结果，无需模型密钥。

教学实现只识别案例所用的小整数、ASCII 数字串和英文单词。未复现完整的 Pydantic 类型转换、工具内部抛出的 ModelRetry、输出校验或并行工具调用。
