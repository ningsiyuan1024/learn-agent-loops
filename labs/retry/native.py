"""Run the real Pydantic AI validator and retry manager on scripted model responses."""
import asyncio
from importlib.metadata import distribution
import json
from pathlib import Path
import subprocess
import sys

from pydantic_ai import Agent, ModelResponse, TextPart, ToolCallPart, ToolReturnPart, UnexpectedModelBehavior
from pydantic_ai.models.function import FunctionModel

HERE = Path(__file__).resolve().parent
PIN = "0f7648a1b0685389ea368ea4f7b754b393cea8c7"


async def observe(spec):
    events = []
    effects = []
    calls = iter(spec["calls"])

    def record(name, qty):
        if type(qty) is not int:
            raise AssertionError((name, qty))
        effects.append(f"{name}({qty})")
        events.append(("execute", f"{name} 收到整数 {qty}，执行成功，清除本工具的失败计数。"))
        return "OK"

    def pack(qty: int) -> str:
        return record("pack", qty)

    def quote(qty: int) -> str:
        return record("quote", qty)

    async def model(messages, info):
        for part in messages[-1].parts:
            if isinstance(part, ToolReturnPart) and part.retry is not None:
                if part.retry.cause != "validation_error":
                    raise AssertionError(part)
                events.append(("retry", f"{part.tool_name} 第 {part.retry.attempt} 次校验失败，反馈给模型，工具未执行。"))
        action = next(calls, None)
        if action is None:
            events.append(("answer", "模型返回文本，结束运行。"))
            return ModelResponse(parts=[TextPart(content="实际执行：" + "、".join(effects))])
        events.append(("request", action["tool"]))
        return ModelResponse(parts=[ToolCallPart(tool_name=action["tool"], args={"qty": action["qty"]})])

    agent = Agent(FunctionModel(model), tools=[pack, quote], retries=spec["retries"])
    try:
        result = (await agent.run("按订单处理")).output
    except UnexpectedModelBehavior as exc:
        if "exceeded max retries count" not in str(exc):
            raise
        events.append(("abort", None))
        result = "UnexpectedModelBehavior"
    return result, events


async def main():
    origin = json.loads(distribution("pydantic-ai-slim").read_text("direct_url.json") or "{}")
    if origin.get("vcs_info", {}).get("commit_id") != PIN:
        raise RuntimeError(f"Install pydantic-ai-slim at commit {PIN} using the README command")
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    reference = {c["id"]: await observe(c["input"]) for c in inputs}
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        rows = json.loads(subprocess.check_output(cmd, cwd=HERE, input=json.dumps(inputs).encode(), timeout=30))
        for case, row in zip(inputs, rows, strict=True):
            events = [(e["kind"], e["detail"]) for e in row["events"]]
            expected_result, expected_events = reference[case["id"]]
            if row["id"] != case["id"] or row["result"] != expected_result:
                raise AssertionError((cmd, case["id"], expected_result, row))
            for (kind, detail), (expected, value) in zip(events, expected_events, strict=True):
                if kind != expected or (kind == "request" and f"{value}(qty=" not in detail) or (
                    kind not in {"request", "abort"} and detail != value
                ):
                    raise AssertionError((cmd, case["id"], expected_events, events))
    for key, (result, events) in reference.items():
        print(key, result, [kind for kind, _ in events])


if __name__ == "__main__":
    asyncio.run(main())
