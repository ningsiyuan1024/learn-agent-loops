"""A progress-ledger decision with a fixed sequence of participant replies."""
import json
import sys


def run(case):
    events = []
    stalls = restarts = sent = 0
    spec = case["input"]
    for turn, entry in enumerate(spec["ledger"], 1):
        events.append({"kind": "assess", "detail": f"第 {turn} 次评估：{entry['note']}。"})
        if entry.get("done"):
            events.append({"kind": "finish", "detail": f"任务已完成，停滞计数保持 {stalls}。"})
            return {"id": case["id"], "events": events,
                    "result": f"重规划 {restarts} 次，派发 {sent} 次，停滞计数 {stalls}"}

        if not entry["progress"] or entry["loop"]:
            stalls += 1
        else:
            stalls = max(0, stalls - 1)
        events.append({"kind": "score", "detail": f"停滞计数变为 {stalls}。"})
        if stalls >= spec["max_stalls"]:
            restarts += 1
            events.append({"kind": "update", "detail": "更新事实与计划，跳过本轮派发。"})
            events.append({"kind": "restart", "detail": "重置成员，广播新计划，再次评估。"})
        else:
            sent += 1
            events.append({"kind": "dispatch", "detail": f"交给{entry['speaker']}继续核查。"})
    raise ValueError("Progress ledger exhausted before completion")


if __name__ == "__main__":
    print(json.dumps([run(c) for c in json.load(sys.stdin.buffer)]))
