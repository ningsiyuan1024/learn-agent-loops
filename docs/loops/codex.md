# Codex CLI turn loop

[Python](../../python/loop_lab/codex.py) · [TypeScript](../../typescript/codex.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`c9b4267c370a755da12ec1c8648c2451163212b7`

- [codex-rs/core/src/session/turn.rs](https://github.com/openai/codex/blob/c9b4267c370a755da12ec1c8648c2451163212b7/codex-rs/core/src/session/turn.rs)
- [codex-rs/core/src/session/input_queue.rs](https://github.com/openai/codex/blob/c9b4267c370a755da12ec1c8648c2451163212b7/codex-rs/core/src/session/input_queue.rs)

## 当前实现

活动轮次、工具后继续、pending input 阻止自然结束、显式完成/取消、可选并行工具。

## 省略与改写

归一化 pending input 不包含 Rust mailbox 的完整因果语义；没有 stop-hook 调度、Responses 协议、进程/权限环境。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `pending_input`：期望 `completed`；详见 fixture 的 expect。
- `continue`：期望 `completed`；详见 fixture 的 expect。
- `limit`：期望 `turn_limit`；详见 fixture 的 expect。

```sh
python run.py codex --case repair
node typescript/cli.ts codex --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
