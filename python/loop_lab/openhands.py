"""OpenHands: resume unmatched actions before sampling; confirmation suspends effects."""
from .core import Context


async def run(ctx: Context) -> dict:
    pending = list(ctx.config.get("pending_actions", []))
    for _ in range(ctx.config.get("max_turns", 12)):
        if pending:
            ctx.emit("actions.resume", count=len(pending))
        else:
            response = await ctx.ask()
            pending = list(response.get("calls", []))
            if not pending:
                return ctx.finish("completed")
        if ctx.config.get("confirmation") == "ask":
            if pending[0]["name"] == "finish":
                ctx.emit("action.finish")
                return ctx.finish("completed")
            ctx.emit("confirmation.required", count=len(pending))
            return ctx.finish("approval_required", pending_actions=pending)
        for call in pending:
            if call["name"] == "finish":
                ctx.emit("action.finish")
                return ctx.finish("completed")
            if ctx.config.get("confirmation") == "deny":
                ctx.append("tool", "DENIED", id=call["id"], error=True)
                ctx.emit("action.rejected", id=call["id"])
            else:
                await ctx.tool(call)
        pending = []
    return ctx.finish("turn_limit")
