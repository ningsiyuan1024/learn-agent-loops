"""Codex: active turn, parallel-safe calls, queued input, explicit turn completion."""
import asyncio
from .core import Context


async def run(ctx: Context) -> dict:
    pending = list(ctx.config.get("pending_input", []))
    ctx.emit("turn.started")
    for _ in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            ctx.emit("turn.aborted")
            return ctx.finish("cancelled")
        response = await ctx.ask()
        if ctx.cancelled:
            ctx.emit("turn.aborted")
            return ctx.finish("cancelled")
        calls = response.get("calls", [])
        if ctx.config.get("parallel"):
            results = await asyncio.gather(*(ctx.tool(c, persist=False) for c in calls))
            for result in results:
                ctx.append("tool", result["value"], id=result["id"], error=result["error"])
        else:
            for call in calls:
                await ctx.tool(call)
        if pending:
            text = pending.pop(0)
            ctx.append("user", text)
            ctx.emit("input.accepted", text=text)
            continue
        if calls or response.get("stop") == "continue":
            continue
        ctx.emit("turn.completed")
        return ctx.finish("completed")
    return ctx.finish("turn_limit")
