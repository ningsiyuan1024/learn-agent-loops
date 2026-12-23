"""Replay the client-tool subset of generateText's step boundary."""
import json
import sys


def replay(case):
    events = []
    rules = case["input"].get("stopWhen", [{"stepCount": 1}])

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    def stop(reason):
        emit("stop", f"循环结束，stoppedBy = {reason}。")
        return {"id": case["id"], "events": events, "result": reason}

    for number, step in enumerate(case["input"]["steps"], start=1):
        finish = step["finish"]
        calls = step.get("calls", [])
        outputs = step.get("outputs", [])
        emit("step", f"第 {number} 轮，模型返回 {finish}。")
        if finish == "interrupted":
            return stop("model")

        answered = set(outputs)
        pending = [c["id"] for c in calls if c["id"] not in answered]
        if pending:
            emit("pending", f"尚未收到调用 {'、'.join(pending)} 的结果。")
            if finish not in ("stop", "tool-calls"):
                return stop("model")
            return stop("approval" if step.get("approval") else "tool-without-execute")

        if not calls and not outputs:
            emit("idle", "没有工具调用或结果，也没有其他续跑信号。")
            return stop("model")

        emit("ready", f"已收到调用 {'、'.join(outputs)} 的结果，可以判断是否续跑。")
        hits = []
        for rule in rules:
            if "stepCount" in rule:
                label = f'isStepCount({rule["stepCount"]})'
                hit = number == rule["stepCount"]
            else:
                label = f'hasToolCall("{rule["toolName"]}")'
                hit = any(c["name"] == rule["toolName"] for c in calls)
            hits.append(hit)
            emit("check", f"{label} {'命中' if hit else '未命中'}。")
        if any(hits):
            return stop("stop-condition")
        emit("continue", "没有满足停止条件，再请求一次模型。")
    raise ValueError(f'{case["id"]}: 模型剧本已耗尽，循环仍需要下一轮')


if __name__ == "__main__":
    cases = json.loads(sys.stdin.buffer.read())
    print(json.dumps([replay(case) for case in cases]))
