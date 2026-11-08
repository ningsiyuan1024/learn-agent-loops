"""LlamaIndex: event-dispatched tool fan-out, count-based fan-in, any valid direct result."""
import asyncio
from .core import Context


async def run(ctx: Context) -> dict:
    queue = [{"type": "AgentInput"}]
    expected, results = 0, []
    direct = ctx.config.get("return_direct", [])
    tasks: list[asyncio.Task] = []

    async def dispatch(call: dict):
        result = await ctx.tool(call, persist=False)
        queue.append({"type": "ToolResult", "call": call, "result": result})

    try:
        for _ in range(ctx.config.get("max_events", 100)):
            if not queue:
                await asyncio.gather(*tasks)
                tasks = []
            if not queue:
                return ctx.finish("completed")
            event = queue.pop(0)
            ctx.emit("workflow.event", kind=event["type"])
            if event["type"] == "AgentInput":
                response = await ctx.ask()
                calls = response.get("calls", [])
                if not calls:
                    return ctx.finish("completed")
                expected, results = len(calls), []
                for call in calls:
                    tasks.append(asyncio.create_task(dispatch(call)))
            else:
                results.append(event)
                if len(results) != expected:
                    continue
                for item in results:
                    r = item["result"]
                    ctx.append("tool", r["value"], id=r["id"], error=r["error"])
                ctx.emit("tool_results.collected", count=expected)
                if any(item["call"]["name"] in direct and not item["result"]["error"] for item in results):
                    return ctx.finish("completed", direct=True)
                queue.append({"type": "AgentInput"})
        return ctx.finish("event_limit")
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
