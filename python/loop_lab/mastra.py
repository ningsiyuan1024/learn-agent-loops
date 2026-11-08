"""Mastra: iteration workflow stages, signal drain, goal predicate and resume cursor."""
from copy import deepcopy
from .core import Context


STAGES = ("model", "tools", "mapping", "background", "signals", "complete", "goal")


async def run(ctx: Context) -> dict:
    saved = ctx.config.get("resume", {})
    stage, iteration = saved.get("stage", 0), saved.get("iteration", 0)
    response = deepcopy(saved.get("response", {}))
    if saved:
        ctx.messages[:] = deepcopy(saved["messages"])
    signals = list(saved.get("signals", ctx.config.get("signals", [])))
    goals = list(saved.get("goals", ctx.config.get("goals", [])))
    skip_pause, signal_added = bool(saved), saved.get("signal_added", False)
    while iteration < ctx.config.get("max_turns", 12):
        name = STAGES[stage]
        if ctx.config.get("pause_before") == name and not skip_pause:
            snapshot = {"stage": stage, "iteration": iteration, "response": deepcopy(response),
                        "messages": deepcopy(ctx.messages), "signals": signals, "goals": goals, "signal_added": signal_added}
            return ctx.finish("suspended", snapshot=snapshot)
        skip_pause = False
        ctx.emit("workflow.stage", stage=name, iteration=iteration)
        if name == "model":
            response = await ctx.ask()
        elif name == "tools":
            for call in response.get("calls", []):
                await ctx.tool(call)
        elif name == "signals":
            signal_added = bool(signals)
            while signals:
                ctx.append("user", signals.pop(0))
        elif name == "complete":
            if ctx.config.get("tripwire") or response.get("stop") == "tripwire":
                return ctx.finish("tripwire")
        elif name == "goal":
            verdict = goals.pop(0) if goals else "done"
            ctx.emit("continuation.decided", verdict=verdict)
            if not response.get("calls") and not signal_added and verdict != "continue":
                return ctx.finish("completed")
        stage += 1
        if stage == len(STAGES):
            stage = 0
            iteration += 1
    return ctx.finish("turn_limit")
