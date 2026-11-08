"""Letta: committed-memory projection, transcript-before-reflection boundary."""
from copy import deepcopy
from .core import Context


async def run(ctx: Context) -> dict:
    steps = 0
    for _ in range(ctx.config.get("max_turns", 12)):
        if ctx.config.get("memfs", True):
            ctx.messages[:] = [{"role": "system", "content": deepcopy(ctx.world.memory)},
                               *(m for m in ctx.messages if m["role"] != "system")]
            ctx.emit("memory.projected", keys=sorted(ctx.world.memory))
        response = await ctx.ask()
        steps += 1
        for call in response.get("calls", []):
            await ctx.tool(call)
        if response.get("calls"):
            continue
        ctx.emit("transcript.appended", steps=steps)
        compaction = bool(ctx.config.pop("compaction_pending", False))
        ctx.emit("reflection.trigger_consumed", compaction=compaction)
        enabled = ctx.config.get("memfs", True) and ctx.config.get("reflection", "off") != "off"
        trigger = ctx.config.get("reflection", "off")
        due = compaction if trigger == "compaction-event" else steps >= ctx.config.get("reflect_after", 2)
        if enabled and due:
            ctx.emit("reflection.started")
            ctx.world.memory.update(ctx.config.get("reflection_memory", {}))
            ctx.emit("memory.committed", keys=sorted(ctx.world.memory))
        return ctx.finish("completed", steps=steps)
    return ctx.finish("turn_limit")
