# AG2 Network

[Python](../../python/loop_lab/ag2.py) · [TypeScript](../../typescript/ag2.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`3539d0750059fce639ac88b2a20ca2f34e467cc2`

- [ag2/network/hub/core.py](https://github.com/ag2ai/ag2/blob/3539d0750059fce639ac88b2a20ca2f34e467cc2/ag2/network/hub/core.py)
- [ag2/network/adapters/workflow.py](https://github.com/ag2ai/ag2/blob/3539d0750059fce639ac88b2a20ca2f34e467cc2/ag2/network/adapters/workflow.py)

## 当前实现

当前 Network channel 的 substantive envelope、context-only 更新、包内上下文先更新后路由、发言者校验、finish 优先。

## 省略与改写

简化的扁平 set 映射，无完整删除/嵌套更新协议；没有 Hub 传输、认证、WAL 存储与 ack 超时。未混用 Classic GroupChat。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `context_then_route`：期望 `completed`；详见 fixture 的 expect。
- `wrong_sender`：期望 `protocol_error`；详见 fixture 的 expect。
- `finish_wins_limit`：期望 `completed`；详见 fixture 的 expect。
- `packet_context_before_route`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py ag2 --case repair
node typescript/cli.ts ag2 --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
