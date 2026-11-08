"""OpenCode: tagged step outcomes, transient retry, overflow recovery, in-memory facts."""
import asyncio
from .core import Context, ModelFailure


async def run(ctx: Context) -> dict:
    retries = 0
    for step in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            return ctx.finish("cancelled")
        ctx.emit("step.started", step=step)
        try:
            response = await ctx.ask()
        except ModelFailure as exc:
            if str(exc) == "CONTEXT_OVERFLOW" and not ctx.config.get("compacted"):
                ctx.config["compacted"] = True
                ctx.messages[:] = [{"role": "system", "content": "checkpoint"}, *ctx.messages[-1:]]
                ctx.emit("step.outcome", outcome="Compacted")
                continue
            if retries < ctx.config.get("retries", 1):
                retries += 1
                ctx.emit("step.outcome", outcome="Retry")
                continue
            return ctx.finish("model_error")
        if ctx.cancelled:
            ctx.emit("step.outcome", outcome="Interrupted")
            return ctx.finish("cancelled")
        calls = response.get("calls", [])
        results = await asyncio.gather(*(ctx.tool(c, persist=False) for c in calls))
        for result in results:
            ctx.append("tool", result["value"], id=result["id"], error=result["error"])
        outcome = "OutputLimit" if response.get("stop") == "length" else "Completed"
        ctx.emit("step.outcome", outcome=outcome, needs_continuation=bool(calls))
        if not calls:
            return ctx.finish("output_limit" if outcome == "OutputLimit" else "completed")
        retries = 0
    return ctx.finish("turn_limit")
