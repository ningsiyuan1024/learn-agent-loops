"""One validation decision per scripted model request."""
import json
import re
import sys


def run(case):
    spec = case["input"]
    attempts = {}
    events = []
    effects = []

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    def finish(result):
        return {"id": case["id"], "events": events, "result": result}

    for number, action in enumerate(spec["calls"], 1):
        name, value = action["tool"], action["qty"]
        emit("request", f'第 {number} 轮，模型请求 {name}(qty={json.dumps(value, ensure_ascii=False)})。')
        if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
            value = int(value)
        if type(value) is not int:
            prior = attempts.get(name, 0)
            if prior >= spec["retries"]:
                emit("abort", f"{name} 已用完重试次数，终止运行。")
                return finish("UnexpectedModelBehavior")
            attempts[name] = prior + 1
            emit("retry", f"{name} 第 {prior + 1} 次校验失败，反馈给模型，工具未执行。")
            continue

        attempts.pop(name, None)
        effects.append(f"{name}({value})")
        emit("execute", f"{name} 收到整数 {value}，执行成功，清除本工具的失败计数。")

    emit("answer", "模型返回文本，结束运行。")
    return finish("实际执行：" + "、".join(effects))


if __name__ == "__main__":
    print(json.dumps([run(case) for case in json.load(sys.stdin.buffer)]))
