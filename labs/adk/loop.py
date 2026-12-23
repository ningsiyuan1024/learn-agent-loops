"""Scripted, resumable ADK LoopAgent with fixed child event streams."""
import json
import sys


def run(case):
    spec = case["input"]
    agents = spec["agents"]
    saved = spec.get("resume")
    done = saved["times_looped"] if saved else 0
    start = next((i for i, a in enumerate(agents) if saved and a["name"] == saved["current_sub_agent"]), 0)
    events = []
    escalated = False

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    while done < spec["max_iterations"] and not escalated:
        for agent in agents[start:]:
            name = agent["name"]
            if not saved:
                emit("cursor", f"第 {done + 1} 轮，记录当前子 Agent「{name}」。")
            saved = None
            paused = False
            for event in agent["events"]:
                signal = event.get("escalate", False)
                wait = event.get("pause", False)
                emit("signal" if signal else "pending" if wait else "message", f'{name}：{event["text"]}')
                escalated |= signal
                paused |= wait
            if paused:
                return {"id": case["id"], "events": events, "result": "暂停，保留当前进度"}
            if escalated:
                break
        done += 1
        start = 0
        emit("reset", "清除子 Agent 的运行状态。")
    emit("end", "记录 LoopAgent 结束事件。")
    return {"id": case["id"], "events": events, "result": "子 Agent 请求退出" if escalated else "达到轮次上限"}


if __name__ == "__main__":
    print(json.dumps([run(case) for case in json.load(sys.stdin.buffer)]))
