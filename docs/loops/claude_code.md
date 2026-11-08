# Claude Code behavioral reference

[Python](../../python/loop_lab/claude_code.py) · [TypeScript](../../typescript/claude_code.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`无：公开文档行为参考`

- [official-doc/how-claude-code-works](https://code.claude.com/docs/en/how-claude-code-works)

## 当前实现

公开文档指导的模型/工具/结果循环、allow/deny/ask 权限边界、教学 stop gate 与边界取消。

## 省略与改写

仅行为参考。stop gate 是明确的教学策略；不声称是原版内部实现。未执行原生 Claude Code 对照，不含未公开或泄露源码。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `deny`：期望 `completed`；详见 fixture 的 expect。
- `approval`：期望 `approval_required`；详见 fixture 的 expect。
- `stop_gate`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py claude_code --case repair
node typescript/cli.ts claude_code --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
