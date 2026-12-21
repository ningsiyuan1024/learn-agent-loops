"""Two deliberately small Pi teaching loops. The full experiment lives in pi.py."""
from .core import Context


async def minimal(ctx: Context) -> dict:
    while True:
        response = await ctx.ask()
        calls = response.get("calls", [])
        if not calls:
            return ctx.finish("completed")
        for call in calls:
            await ctx.tool(call)


async def structured(ctx: Context) -> dict:
    steering = ctx.config.setdefault("steering", [])
    follow = ctx.config.setdefault("follow_up", [])
    while True:
        while True:
            if steering:
                ctx.append("user", steering.pop(0))
            response = await ctx.ask()
            if response.get("stop") in ("error", "aborted"):
                return ctx.finish("interrupted")
            calls = response.get("calls", [])
            for call in calls:
                await ctx.tool(call)
            if not calls and not steering:
                break
        if not follow:
            return ctx.finish("completed")
        ctx.append("user", follow.pop(0))
