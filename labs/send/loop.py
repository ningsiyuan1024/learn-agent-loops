"""A scripted StateGraph slice: Send packets, one channel, one downstream node."""
import json
import sys


def display(items: list[str]) -> str:
    return "、".join(items) or "空"


def run(case: dict) -> dict:
    config = case["input"]
    reducer = config["reducer"]
    if reducer not in ("append", "last"):
        raise ValueError("unknown reducer")
    reports = []
    events = []

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    for wave, batch in enumerate(config["batches"], 1):
        jobs = batch["jobs"]
        order = batch["finish"]
        if any(type(i) is not int for i in order) or sorted(order) != list(range(len(jobs))):
            raise ValueError("finish must be a permutation of job indices")

        packets = [(job, reports.copy()) for job in jobs]
        emit("send", f"第 {wave} 批派发 {len(packets)} 个核查任务。")
        if not packets:
            emit("idle", "没有核查任务，汇总节点未触发。")
            break

        pending = {}
        for index in order:
            item, snapshot = packets[index]
            pending[index] = [item]
            emit("finish", f"任务 {index} 核查完{item}，派发时的清单为「{display(snapshot)}」。")

        emit("barrier", f"本批收到 {len(pending)} 份写入，按派发序号提交。")
        if reducer == "last" and len(pending) > 1:
            emit("conflict", "LastValue 同一步收到多份写入，更新失败。")
            return {"id": case["id"], "events": events, "result": "InvalidUpdateError，未进入本批汇总"}

        for index in sorted(pending):
            if reducer == "append":
                reports.extend(pending[index])
            else:
                reports = pending[index]
        emit("join", f"下一步只汇总一次，清单为「{display(reports)}」。")

    return {"id": case["id"], "events": events, "result": f"最终清单为「{display(reports)}」"}


if __name__ == "__main__":
    cases = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    print(json.dumps([run(case) for case in cases]))
