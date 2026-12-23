"""One greedy Tree of Thoughts beam across all parents in each layer."""
import json
import sys


def solve(case):
    beam = [""]
    events = []
    spec = case["input"]
    for depth, layer in enumerate(spec["levels"], 1):
        proposals = []
        for parent in beam:
            for label, value in layer[parent or "入口"]:
                path = f"{parent}/{label}" if parent else label
                proposals.append((path, value))
        events.append({"kind": "expand", "detail": f"第 {depth} 层展开 {len(beam)} 条路径，生成 {len(proposals)} 个候选。"})

        seen = set()
        scored = []
        for path, value in proposals:
            scored.append((path, 0 if path in seen else value))
            seen.add(path)
        scores = "、".join(f"{path}（{value}）" for path, value in scored)
        events.append({"kind": "score", "detail": f"按生成顺序评分：{scores}。"})

        ranked = sorted(scored, key=lambda entry: entry[1], reverse=True)
        beam = [path for path, _ in ranked[:spec["width"]]]
        events.append({"kind": "keep", "detail": f"本层保留：{'、'.join(beam)}。"})
    return {"id": case["id"], "events": events, "result": "、".join(beam)}


if __name__ == "__main__":
    print(json.dumps([solve(c) for c in json.load(sys.stdin.buffer)]))
