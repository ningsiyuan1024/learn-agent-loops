"""Gemini CLI: streamed turns, repetition detection and after-agent blocking.

The repetition predicate is a documented exact-call teaching approximation.
"""
import json
from .core import Context


async def run(ctx: Context) -> dict:
    previous, repeated = None, 0
    recovered = False
    blocks = list(ctx.config.get("after_agent", []))
    for _ in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            return ctx.finish("cancelled")
        response = await ctx.ask()
        calls = response.get("calls", [])
        fingerprint = json.dumps([{k: c[k] for k in ("name", "args") if k in c} for c in calls], sort_keys=True)
        repeated = repeated + 1 if calls and fingerprint == previous else 1
        previous = fingerprint
        if calls and repeated >= ctx.config.get("repeat_limit", 3):
            ctx.emit("loop.detected", count=repeated)
            if ctx.config.get("recover_on_first", True) and not recovered:
                recovered = True
                previous, repeated = None, 0
                ctx.append("user", "Loop recovery: reconsider the repeated action")
                ctx.emit("loop.recovered")
                continue
            return ctx.finish("loop_detected")
        for call in calls:
            await ctx.tool(call)
        if calls:
            continue
        decision = blocks.pop(0) if blocks else "allow"
        ctx.emit("after_agent", decision=decision)
        if decision == "block":
            ctx.append("user", "AfterAgent: continue verification")
            continue
        return ctx.finish("completed")
    return ctx.finish("turn_limit")
