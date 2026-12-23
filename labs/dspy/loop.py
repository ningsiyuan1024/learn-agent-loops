"""Classic DSPy ReAct control flow with scripted choices and a local extractor."""
import json
import sys


def run(case):
    spec = case["input"]
    trajectory = []
    events = []

    def emit(kind, detail):
        events.append({"kind": kind, "detail": detail})

    for i in range(spec["max_iters"]):
        action = spec["decisions"][i]
        previous = trajectory[-1]["observation"] if trajectory else "无"
        emit("predict", f"第 {i + 1} 轮，上一条观察为「{previous}」。")
        if "after" in action and action["after"] != previous:
            raise ValueError("剧本要求的上一条观察未到达")
        if action.get("invalid"):
            emit("invalid", "模型选择未通过校验，本轮没有工具调用或观察。")
            break

        tool = action["tool"]
        if tool == "finish":
            observation = "Completed."
            emit("finish", "finish 返回 Completed.，写入轨迹后停止选工具。")
        elif tool == "lookup":
            key = action["key"]
            emit("lookup", f"查询订单 {key} 的配送状态。")
            try:
                observation = spec["orders"][key]
            except KeyError:
                observation = f"查询失败，未找到订单 {key}"
                emit("error", observation)
            else:
                emit("observe", observation)
        else:
            raise ValueError(f"未定义的剧本工具 {tool}")

        trajectory.append({"tool": tool, "observation": observation})
        if tool == "finish":
            break
    else:
        emit("limit", "已用完选工具的轮次。")

    emit("extract", f"提取器读取 {len(trajectory)} 条观察，生成最终答复。")
    facts = [item["observation"] for item in trajectory if item["tool"] == "lookup"]
    return {"id": case["id"], "events": events, "result": "；".join(facts) or "暂无订单信息"}


if __name__ == "__main__":
    cases = json.load(sys.stdin.buffer)
    print(json.dumps([run(case) for case in cases]))
