# Aider Coder

[Python](../../python/loop_lab/aider.py) · [TypeScript](../../typescript/aider.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`5dc9490bb35f9729ef2c95d00a19ccd30c26339c`

- [aider/coders/base_coder.py](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/coders/base_coder.py)

## 当前实现

唯一文本编辑应用、失败反馈的有界反思、可选自动检查、成功后停止、直接编辑前取消。

## 省略与改写

仅 literal replacement，没有完整 edit parser、模糊匹配、仓库地图、git 提交或 provider 集成。通用 calls 只是受控环境适配。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `edit_reflection`：期望 `completed`；详见 fixture 的 expect。
- `successful_edit_stops`：期望 `completed`；详见 fixture 的 expect。
- `reflection_limit`：期望 `reflection_limit`；详见 fixture 的 expect。

```sh
python run.py aider --case repair
node typescript/cli.ts aider --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
