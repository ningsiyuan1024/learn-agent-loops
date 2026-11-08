# OpenHands Software Agent SDK

[Python](../../python/loop_lab/openhands.py) · [TypeScript](../../typescript/openhands.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`51ad22388a154d48353fac7a82cfd5255dbeefc1`

- [openhands-sdk/openhands/sdk/agent/agent.py](https://github.com/OpenHands/software-agent-sdk/blob/51ad22388a154d48353fac7a82cfd5255dbeefc1/openhands-sdk/openhands/sdk/agent/agent.py)

## 当前实现

未匹配动作优先恢复、审批暂停/拒绝、finish 截断后续动作、动作/观察配对。

## 省略与改写

恢复测试序列化本仓库动作与消息；没有远端 conversation event tree、critic、condensation 或安全分析器有效性证明。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `confirmation`：期望 `approval_required`；详见 fixture 的 expect。
- `pending_first`：期望 `completed`；详见 fixture 的 expect。
- `finish_truncates`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py openhands --case repair
node typescript/cli.ts openhands --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
