"""mini-swe: normalized environment actions, explicit exit observation, format budget."""
from .core import Context


async def run(ctx: Context) -> dict:
    consecutive_errors = 0
    for step in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            return ctx.finish("cancelled")
        ctx.emit("environment.query", step=step)
        response = await ctx.ask()
        if response.get("stop") == "exit":
            ctx.append("exit", response.get("text", ""))
            return ctx.finish("completed")
        actions = response.get("calls", [])
        if not actions:
            consecutive_errors += 1
            ctx.append("user", "FORMAT_ERROR: expected an action or explicit exit")
            ctx.emit("format.retry", attempt=consecutive_errors)
            if consecutive_errors >= ctx.config.get("format_retries", 2):
                return ctx.finish("format_error")
            continue
        consecutive_errors = 0
        for action in actions:
            await ctx.tool(action)
        ctx.emit("observation.formatted", count=len(actions))
    return ctx.finish("turn_limit")
