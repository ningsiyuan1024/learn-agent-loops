# mini-swe-agent · 谁决定提交？

模型返回动作，环境检查输出，最后由 Agent 消费退出消息。把“所有测试通过”作为输出，即使退出码是 0，模型仍可能收到下一次请求。

## 先猜，再跑

在仓库根目录运行以下命令。前两条只需要 Python 3.11+ 和 Node 24。最后一条下载三个固定版本的 Python 文件，核验 Git blob 后运行原版方法。

```sh
python labs/run.py submission
python labs/run.py submission --case batch
python labs/submission/native.py
```

| 案例 | 改变的输入 | 可观察结果 |
|---|---|---|
| success | 第一轮只输出“所有测试通过” | 正常格式化观察，再请求一次 |
| failure | 有标记但退出码为 1 | 第一轮没有提交，下一轮可修正 |
| late | 标记上方有一行日志，步数限制为 1 | 输出进入观察，下一次查询前触发 LimitsExceeded |
| batch | 第二个动作提交，后面还有一个动作 | 第三个动作不执行，整批不进入观察格式化器 |
| whitespace | 标记前留白，正文带缩进与换行 | 标记可识别，正文逐字保留 |
| first-success | 将 failure 中的首次退出码改为 0 | 第一份补丁被接受，后续动作不再执行 |

## 读源码

1. [DefaultAgent.query 和 execute_actions](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/agents/default.py#L130-L157) 在请求前检查预算，再逐个调用环境。列表推导式全部完成后，才会格式化这一批观察。
2. [LocalEnvironment._check_finished](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/environments/local.py#L45-L56) 先移除输出开头的空白。首行去掉两端空白后必须等于 `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`，且退出码为 0。满足两项时，它把其余文本包装成退出消息，抛出 `Submitted`。
3. [DefaultAgent.run](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/agents/default.py#L96-L123) 捕获 `InterruptAgentFlow` 并追加消息。保存后，最后一条消息的角色为 `exit` 时结束。

**反例练习**　若改成“输出任意位置包含标记即可”，哪一例会错？`late` 会提前提交。若先完成整批动作再扫描输出，`batch` 会多执行一次动作，即使最终提交文本相同。

## 验证边界

[原版对照脚本](native.py) 提取上述方法及 `step` 的原始 AST，加载固定版本的异常类。命令执行被替换为读取预设的输出和退出码。模型、消息格式化与存盘均由测试替身承担。对照两个实现的请求、动作、格式化、终止顺序及提交文本，不验证完整框架、模型解析、成本和超时。离线时可将固定提交中的 `src/minisweagent` 目录作为脚本的第一个参数。
