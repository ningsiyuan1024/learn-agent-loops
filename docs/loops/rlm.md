# Recursive Language Models

[Python](../../python/loop_lab/rlm.py) · [TypeScript](../../typescript/rlm.ts) · [场景数据](../../fixtures/scenarios.json)

## 源码依据

固定提交：`c4cfe00266c890bdf83ca293ee2c1f67e1d3bffd`

- [rlm/core/rlm.py](https://github.com/alexzhang13/rlm/blob/c4cfe00266c890bdf83ca293ee2c1f67e1d3bffd/rlm/core/rlm.py)

## 当前实现

REPL context、真实父子模型调用栈、子环境隔离、深度边界退化普通调用、answer.ready 终止。

## 省略与改写

代码执行只接可信 fixture；未实现完整沙箱/环境。迭代耗尽返回 turn_limit，上游还会请求 fallback answer。原始长上下文不直接塞入根模型消息。

## 本地验证

- `repair`：期望 `completed`；详见 fixture 的 expect。
- `recursive_child`：期望 `completed`；详见 fixture 的 expect。
- `persistent_scope`：期望 `completed`；详见 fixture 的 expect。
- `depth_zero`：期望 `completed`；详见 fixture 的 expect。

```sh
python run.py rlm --case repair
node typescript/cli.ts rlm --case repair
```

调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。

仅验证以上教学契约；未执行原生上游套件或真实模型对照。
