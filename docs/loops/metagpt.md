# MetaGPT

[Python](../../python/loop_lab/metagpt.py) · [TypeScript](../../typescript/metagpt.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`11cdf466d042aece04fc6cfd13b28e1a70341b1f`

- [metagpt/roles/role.py](https://github.com/FoundationAgents/MetaGPT/blob/11cdf466d042aece04fc6cfd13b28e1a70341b1f/metagpt/roles/role.py)
- [metagpt/environment/base_env.py](https://github.com/FoundationAgents/MetaGPT/blob/11cdf466d042aece04fc6cfd13b28e1a70341b1f/metagpt/environment/base_env.py)

## 当前实现

历史 SOP 的 cause 订阅、每角色消息去重、无消息时 idle、动作后环境发布。

## 省略与改写

确定性顺序 SOP，未实现并发角色执行、完整 model-driven think/plan 模式或软件公司产品。参考提交最后更新 2026-01-21。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `sop`：期望 `completed`；详见 fixture 的 expect。
- `unrelated_message`：期望 `idle`；详见 fixture 的 expect。
- `duplicate_message`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py metagpt --case repair
node typescript/cli.ts metagpt --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
