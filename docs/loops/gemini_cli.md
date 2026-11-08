# Gemini CLI

[Python](../../python/loop_lab/gemini_cli.py) · [TypeScript](../../typescript/gemini_cli.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`62bab5b232c15b925d31e655ce844ab939c882b7`

- [packages/core/src/core/client.ts](https://github.com/google-gemini/gemini-cli/blob/62bab5b232c15b925d31e655ce844ab939c882b7/packages/core/src/core/client.ts)
- [packages/core/src/services/loopDetectionService.ts](https://github.com/google-gemini/gemini-cli/blob/62bab5b232c15b925d31e655ce844ab939c882b7/packages/core/src/services/loopDetectionService.ts)

## 当前实现

相同调用重复检测、首次检测的一次恢复、再次检测结束、AfterAgent 阻止停止。

## 省略与改写

使用可配置 exact-call 连续重复计数；生产检测器含文本/循环/模型辅助等更多策略，恢复提示也为教学格式。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `repeated_call`：期望 `loop_detected`；详见 fixture 的 expect。
- `first_detection_recovers_once`：期望 `loop_detected`；详见 fixture 的 expect。
- `different_arguments`：期望 `completed`；详见 fixture 的 expect。
- `after_agent`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py gemini_cli --case repair
node typescript/cli.ts gemini_cli --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
