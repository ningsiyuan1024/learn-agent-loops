"""One handoff or final text per model turn."""
import json
import sys

ROUTES = {"前台": "账务", "账务": "复核"}


def run(case):
    spec = case["input"]
    active = "前台"
    events = []
    for i in range(spec["max_turns"]):
        step = spec["steps"][i]
        events.append({"kind": "request", "detail": f"第 {i + 1} 次模型请求，由{active}发起。"})
        if "answer" in step:
            result = f"{active}答复：{step['answer']}"
            events.append({"kind": "answer", "detail": result})
            break
        target = step["to"]
        if target != ROUTES.get(active):
            raise ValueError(f"没有从{active}到{target}的交接")
        events.append({"kind": "handoff", "detail": f"{active}把申请交给{target}。"})
        active = target
    else:
        result = "MaxTurnsExceeded，未取得最终答复"
        events.append({"kind": "limit", "detail": f"共享轮次已用完，未向{active}发起下一次请求。"})
    return {"id": case["id"], "events": events, "result": result}


if __name__ == "__main__":
    print(json.dumps([run(c) for c in json.load(sys.stdin.buffer)]))
