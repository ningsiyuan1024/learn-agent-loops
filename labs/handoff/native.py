"""Observe the pinned non-streaming Runner with a local ScriptedModel."""
import asyncio
from importlib.metadata import distribution
import json
from pathlib import Path
import subprocess
import sys

from agents import Agent, MaxTurnsExceeded, RunConfig, Runner, handoff, set_tracing_disabled
from agents.testing import ScriptedModel, assistant_message, function_call

HERE = Path(__file__).resolve().parent
PIN = "27c75c5f9c5fd957d28c04fb7e9eeacaad4630a9"
LABELS = {"reception": "前台", "billing": "账务", "audit": "复核"}
TRANSFERS = {"账务": "to_billing", "复核": "to_audit"}


async def observe(spec):
    steps = []
    for i, step in enumerate(spec["steps"]):
        if "answer" in step:
            steps.append([assistant_message(step["answer"])])
        else:
            steps.append([function_call(TRANSFERS[step["to"]], {}, call_id=f"call_{i}")])
    model = ScriptedModel(steps)
    transfers = []

    def route(agent):
        target = LABELS[agent.name]

        async def record(context):
            transfers.append((len(model.calls), target))

        return handoff(agent, tool_name_override=TRANSFERS[target], on_handoff=record)

    audit = Agent(name="audit", instructions=LABELS["audit"], model=model)
    billing = Agent(name="billing", instructions=LABELS["billing"], model=model, handoffs=[route(audit)])
    start = Agent(name="reception", instructions=LABELS["reception"], model=model, handoffs=[route(billing)])
    try:
        final = await Runner.run(start, "请核对退款申请", max_turns=spec["max_turns"],
                                 run_config=RunConfig(tracing_disabled=True))
    except MaxTurnsExceeded:
        answer = None
    else:
        answer = f"{LABELS[final.last_agent.name]}答复：{final.final_output}"

    events = []
    active = LABELS["reception"]
    for i, request in enumerate(model.calls, 1):
        if request.system_instructions != active:
            raise AssertionError((i, request.system_instructions, active))
        events.append({"kind": "request", "detail": f"第 {i} 次模型请求，由{active}发起。"})
        for turn, target in transfers:
            if turn == i:
                events.append({"kind": "handoff", "detail": f"{active}把申请交给{target}。"})
                active = target
    if answer is None:
        answer = "MaxTurnsExceeded，未取得最终答复"
        events.append({"kind": "limit", "detail": f"共享轮次已用完，未向{active}发起下一次请求。"})
    else:
        events.append({"kind": "answer", "detail": answer})
    return {"events": events, "result": answer}


async def main():
    dist = distribution("openai-agents")
    origin = json.loads(dist.read_text("direct_url.json") or "{}")
    if origin.get("vcs_info", {}).get("commit_id") != PIN:
        raise RuntimeError(f"Install openai-agents at commit {PIN} using the README command")
    set_tracing_disabled(True)
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    reference = [{"id": c["id"], **await observe(c["input"])} for c in inputs]
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        rows = json.loads(subprocess.check_output(cmd, cwd=HERE, input=json.dumps(inputs).encode(), timeout=30))
        for expected, actual in zip(reference, rows, strict=True):
            if expected != actual:
                raise AssertionError((cmd, expected, actual))
    print(f"PASS: {len(inputs)} handoff cases x 2, openai-agents {dist.version} @ {PIN}")


if __name__ == "__main__":
    asyncio.run(main())
