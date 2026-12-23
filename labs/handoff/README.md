# OpenAI Agents SDK · 交接后，谁发起下一次请求？

前台收到一张退款申请，交给账务核对。先猜一下，如果整次运行只允许一次模型请求，交接回调会不会执行？

从仓库根目录运行下面两条命令。两份剧本只相差一轮预算。

```sh
python labs/run.py handoff --case transfer
python labs/run.py handoff --case limit
```

第一次请求已经返回交接调用。Runner 执行回调，再把当前 Agent 换成账务。第二次请求发出之前，Runner 先检查共享轮次。额度为 1 时，交接已经生效，账务却没有调用模型。这时如果把“交接成功”记录成“账务已答复”，业务日志会夸大完成率。

| 案例 | 额度 | 发起模型请求的顺序 | 交接次数 | 结果 |
|---|---:|---|---:|---|
| direct | 1 | 前台 | 0 | 前台答复 |
| transfer | 2 | 前台、账务 | 1 | 账务答复 |
| limit | 1 | 前台 | 1 | MaxTurnsExceeded |
| two_hops | 3 | 前台、账务、复核 | 2 | 复核答复 |
| shared_budget | 2 | 前台、账务 | 2 | MaxTurnsExceeded |
| one_turn | 1 | 前台 | 1 | MaxTurnsExceeded，第二次交接没有发生 |

## 对照固定版本

1. [交接切换当前 Agent](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9/src/agents/run.py#L2386-L2396)。下一轮沿用同一次运行中的计数。
2. [轮次检查](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9/src/agents/run.py#L1597-L1622)。默认没有注册超限处理器，超过上限时直接抛出异常。
3. [ScriptedModel](https://github.com/openai/openai-agents-python/blob/27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9/src/agents/testing/model.py#L249-L277) 保存实际模型请求。对照脚本给三个 Agent 分配不同指令，结合回调发生时的请求数和最终答复核对两份复现。

在独立 Python 3.11 环境中安装固定提交。安装需要联网，运行时禁用追踪，模型使用本地剧本，无需 API 密钥。

```sh
python -m pip install 'git+https://github.com/openai/openai-agents-python.git@27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9'
python labs/handoff/native.py
```

每轮只产生一条交接或文本。这个实验不覆盖历史过滤、流式交接、复合工具调用、恢复或自定义超限处理器。
