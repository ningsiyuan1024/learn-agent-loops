"""Scripted action outputs and the mini-swe local submission boundary."""
import json
import sys

MARKER = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def run(case):
    events = []
    spec = case["input"]
    limit = spec["step_limit"]
    count = 0

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    while True:
        if 0 < limit <= count:
            emit("limit", f"已请求 {count} 次，在下一次查询前触发步数上限。")
            return {"id": case["id"], "events": events, "result": "LimitsExceeded"}
        if count == len(spec["steps"]):
            raise ValueError("剧本耗尽，未提交且未触发上限")
        actions = spec["steps"][count]
        count += 1
        emit("query", f"第 {count} 次请求返回 {len(actions)} 个动作。")
        for index, action in enumerate(actions, 1):
            lines = action["output"].lstrip().splitlines(keepends=True)
            first = lines[0].strip() if lines else ""
            code = action["returncode"]
            emit("action", f"动作 {index} 的退出码为 {code}，首行为「{first}」。")
            if first == MARKER and code == 0:
                emit("submit", "环境触发 Submitted，立即写入退出消息，跳过本批剩余动作。")
                return {"id": case["id"], "events": events, "result": "Submitted · " + "".join(lines[1:])}
        emit("observe", f"本批 {len(actions)} 份输出交给观察格式化器。")


if __name__ == "__main__":
    print(json.dumps([run(case) for case in json.load(sys.stdin.buffer)]))
