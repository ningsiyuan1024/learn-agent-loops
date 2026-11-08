"""Claude Code behavioral model: policy boundary and stop-hook continuation.

No proprietary or leaked source is used; this is an explicit behavioral reference.
"""
from .core import Context


async def run(ctx: Context) -> dict:
    decisions = ctx.config.get("permissions", {})
    gates = list(ctx.config.get("stop_gate", []))
    for _ in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            return ctx.finish("cancelled")
        response = await ctx.ask()
        if ctx.cancelled:
            return ctx.finish("cancelled")
        calls = response.get("calls", [])
        for call in calls:
            if ctx.cancelled:
                return ctx.finish("cancelled")
            decision = decisions.get(call["name"], "allow")
            ctx.emit("permission", id=call["id"], decision=decision)
            if decision == "ask":
                return ctx.finish("approval_required", pending=call)
            if decision == "deny":
                ctx.append("tool", "DENIED", id=call["id"], error=True)
                continue
            await ctx.tool(call)
        if calls:
            continue
        verdict = gates.pop(0) if gates else "end"
        ctx.emit("stop_hook", verdict=verdict)
        if verdict == "end":
            return ctx.finish("completed")
        ctx.append("user", "Stop hook: verify the task before finishing")
    return ctx.finish("turn_limit")
