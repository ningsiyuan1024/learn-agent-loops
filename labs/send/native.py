"""Compare both teaching loops to a compiled LangGraph StateGraph, without a model."""
import asyncio
from importlib.metadata import distribution
import json
import operator
from pathlib import Path
import subprocess
import sys
from typing import Annotated, TypedDict

from langgraph.errors import InvalidUpdateError
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

HERE = Path(__file__).resolve().parent
PIN = "e5e37b5d70dbfd93c7006bd90a658c6179a95946"


class AppendState(TypedDict):
    batch: int
    reports: Annotated[list[str], operator.add]


class LastState(TypedDict):
    batch: int
    reports: list[str]


def display(items):
    return "、".join(items) or "空"


async def observe(case):
    config = case["input"]
    batches = config["batches"]
    events = []
    gates = [[asyncio.Event() for _ in batch["jobs"]] for batch in batches]

    async def dispatch(state):
        batch = state["batch"]
        if batch == len(batches):
            return END
        jobs = batches[batch]["jobs"]
        events.append(("send", f"第 {batch + 1} 批派发 {len(jobs)} 个核查任务。"))
        return [Send("check", (batch, index, item, state["reports"].copy()))
                for index, item in enumerate(jobs)]

    async def check(packet):
        batch, index, item, snapshot = packet
        order = batches[batch]["finish"]
        rank = order.index(index)
        if rank:
            await gates[batch][order[rank - 1]].wait()
        events.append(("finish", f"任务 {index} 核查完{item}，派发时的清单为「{display(snapshot)}」。"))
        gates[batch][index].set()
        return {"reports": [item]}

    async def collect(state):
        events.append(("join", f"下一步只汇总一次，清单为「{display(state['reports'])}」。"))
        return {"batch": state["batch"] + 1}

    graph = StateGraph(AppendState if config["reducer"] == "append" else LastState)
    graph.add_node("check", check)
    graph.add_node("collect", collect)
    graph.add_conditional_edges(START, dispatch)
    graph.add_edge("check", "collect")
    graph.add_conditional_edges("collect", dispatch)
    app = graph.compile()
    try:
        final = await asyncio.wait_for(app.ainvoke({"batch": 0, "reports": []}), timeout=10)
    except InvalidUpdateError as exc:
        if "At key 'reports'" not in str(exc):
            raise
        result = "InvalidUpdateError，未进入本批汇总"
    else:
        result = f"最终清单为「{display(final['reports'])}」"
    return result, events


async def main():
    dist = distribution("langgraph")
    origin = json.loads(dist.read_text("direct_url.json") or "{}")
    if origin.get("vcs_info", {}).get("commit_id") != PIN:
        raise RuntimeError(f"Install LangGraph from commit {PIN} using the README command")
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    reference = {case["id"]: await observe(case) for case in inputs}
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        rows = json.loads(subprocess.check_output(
            cmd, cwd=HERE, input=json.dumps(inputs).encode(), timeout=30))
        for case, row in zip(inputs, rows, strict=True):
            events = [(e["kind"], e["detail"]) for e in row["events"]
                      if e["kind"] in {"send", "finish", "join"}]
            expected = reference[case["id"]]
            if row["id"] != case["id"] or (row["result"], events) != expected:
                raise AssertionError((cmd, case["id"], expected, row))
    print(f"LangGraph {dist.version} @ {PIN}")
    for name, (result, events) in reference.items():
        print(f"{name}: {result} {[kind for kind, _ in events]}")


if __name__ == "__main__":
    asyncio.run(main())
