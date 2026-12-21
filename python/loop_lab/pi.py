"""Pi: nested tool/steering and follow-up loops; source-ordered batch persistence."""
import asyncio
from .core import Context


async def run(ctx: Context, *, finish_turn=None) -> dict:
    steering = ctx.config.setdefault("steering", [])
    follow_up = ctx.config.setdefault("follow_up", [])
    injected = False
    turns = 0
    ctx.emit("run.start")
    while True:  # Outer loop admits follow-up only after natural completion.
        while True:
            if ctx.cancelled:
                return ctx.finish("cancelled")
            if turns >= ctx.config.get("max_turns", 12):
                return ctx.finish("turn_limit")
            # Snapshot before emitting events so newly queued messages wait for the next turn.
            count = len(steering) if ctx.config.get("steering_mode") == "all" else 1
            batch = steering[:count]
            del steering[:count]
            for text in batch:
                ctx.append("user", text)
                ctx.emit("steering", text=text)
            turns += 1
            ctx.emit("turn.start", turn=turns)
            response = await ctx.ask()
            calls = response.get("calls", [])
            stop = response.get("stop", "stop")
            if stop in ("error", "aborted") or ctx.cancelled:
                ctx.emit("finish_turn", turn=turns)
                ctx.emit("turn.end", turn=turns)
                return ctx.finish("model_error" if stop == "error" else "cancelled")
            if stop == "length":
                for call in calls:
                    message = (f'Tool call "{call["name"]}" was not executed: the response hit the output '
                               'token limit, so its arguments may be truncated. Re-issue the tool call '
                               'with complete arguments.')
                    ctx.append("tool", message, id=call["id"], name=call["name"], error=True)
                    ctx.emit("tool.skipped", id=call["id"])
            elif ctx.config.get("parallel", True) and not any(c["name"] in ctx.config.get("sequential_tools", []) for c in calls):
                results = await asyncio.gather(*(ctx.tool(c, persist=False) for c in calls))
                for result in results:
                    ctx.append("tool", result["value"], id=result["id"], error=result["error"])
            else:
                for call in calls:
                    if ctx.cancelled:
                        ctx.append("tool", "CANCELLED", id=call["id"], error=True)
                    else:
                        await ctx.tool(call)
            decision = finish_turn(ctx, response) if finish_turn else None
            ctx.emit("finish_turn", turn=turns)
            ctx.emit("turn.end", turn=turns)
            if decision == "end" or ctx.config.get("end_after_turn"):
                return ctx.finish("hook_end", steering_remaining=steering, follow_up_remaining=follow_up)
            if ctx.cancelled:
                return ctx.finish("cancelled")
            if calls and not injected:
                steering.extend(ctx.config.get("steering_after_tools", []))
                injected = True
            if calls or steering:
                continue
            break
        if not follow_up:
            if decision == "continue":
                continue
            return ctx.finish("completed")
        count = len(follow_up) if ctx.config.get("follow_up_mode") == "all" else 1
        batch = follow_up[:count]
        del follow_up[:count]
        for text in batch:
            ctx.append("user", text)
            ctx.emit("follow_up", text=text)
