"""Run the two original LoopAgent methods against scripted child event streams."""
import __future__
import ast
import asyncio
from contextlib import aclosing
import hashlib
import json
import logging
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/google/adk-python/1cb926d5b8d702261ec82a26d3f1c4296e0db7d7/src/google/adk/agents/loop_agent.py"
BLOB = "9f3bf8857a6705abebed395e733d5304abfe170e"


def load_methods():
    if len(sys.argv) == 2:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != BLOB:
        raise ValueError("Unexpected Google ADK source blob")
    cls = next(n for n in ast.parse(data).body if isinstance(n, ast.ClassDef) and n.name == "LoopAgent")
    methods = [n for n in cls.body if getattr(n, "name", None) in ("_run_async_impl", "_get_start_state")]
    namespace = dict(override=lambda f: f, Aclosing=aclosing, LoopAgentState=SimpleNamespace,
                     logger=logging.getLogger("adk-lab"))
    module = ast.Module(body=methods, type_ignores=[])
    exec(compile(module, URL, "exec", flags=__future__.annotations.compiler_flag), namespace)
    return namespace


def child(spec):
    async def run_async(ctx):
        for event in spec["events"]:
            yield SimpleNamespace(actions=SimpleNamespace(escalate=event.get("escalate", False)),
                                  pause=event.get("pause", False), text=event["text"], name=spec["name"])
    return SimpleNamespace(name=spec["name"], run_async=run_async)


async def observe(case, methods):
    spec = case["input"]
    events = []
    saved = SimpleNamespace(**spec["resume"]) if "resume" in spec else None

    def set_state(name, *, agent_state=None, end_of_agent=False):
        if end_of_agent:
            ctx.event = {"kind": "end", "detail": "记录 LoopAgent 结束事件。"}
        else:
            ctx.event = {"kind": "cursor", "detail":
                         f"第 {agent_state.times_looped + 1} 轮，记录当前子 Agent「{agent_state.current_sub_agent}」。"}

    ctx = SimpleNamespace(is_resumable=True, set_agent_state=set_state,
                          should_pause_invocation=lambda event: event.pause,
                          reset_sub_agent_states=lambda _: events.append({"kind": "reset", "detail": "清除子 Agent 的运行状态。"}))
    agent = SimpleNamespace(name="review", sub_agents=[child(a) for a in spec["agents"]],
                            max_iterations=spec["max_iterations"], _load_agent_state=lambda *_: saved,
                            _create_agent_state_event=lambda context: context.event)
    agent._get_start_state = methods["_get_start_state"].__get__(agent)
    async for event in methods["_run_async_impl"](agent, ctx):
        if isinstance(event, dict):
            events.append(event)
        else:
            kind = "signal" if event.actions.escalate else "pending" if event.pause else "message"
            events.append({"kind": kind, "detail": f"{event.name}：{event.text}"})
    kinds = [event["kind"] for event in events]
    result = "暂停，保留当前进度" if "end" not in kinds else "子 Agent 请求退出" if "signal" in kinds else "达到轮次上限"
    return {"id": case["id"], "events": events, "result": result}


async def main():
    methods = load_methods()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    expected = [await observe(case, methods) for case in inputs]
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        raw = subprocess.check_output(cmd, input=json.dumps(inputs).encode(), cwd=HERE, timeout=30)
        for reference, actual in zip(expected, json.loads(raw), strict=True):
            if reference != actual:
                raise AssertionError((cmd, reference, actual))
    print(f"PASS: {len(inputs)} Google ADK LoopAgent cases x 2. Scripted context and children.")


if __name__ == "__main__":
    asyncio.run(main())
