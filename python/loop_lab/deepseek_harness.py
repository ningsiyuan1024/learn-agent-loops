"""DeepSeek: derive requests from an append-only session log and admit queued input."""
from copy import deepcopy
from .core import Context


async def run(ctx: Context) -> dict:
    journal = deepcopy(ctx.config.get("journal", [{"type": "message", "message": m} for m in ctx.messages]))
    inbox = list(ctx.config.get("inbox", []))
    next_turn = list(ctx.config.get("next_turn", []))
    for step in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            journal.append({"type": "turn.end", "reason": "cancelled"})
            return ctx.finish("cancelled", journal=journal)
        if inbox:
            text = inbox.pop(0)
            journal.append({"type": "message", "message": {"role": "user", "content": text}})
            ctx.emit("inbox.claimed", text=text)
        ctx.messages[:] = [deepcopy(e["message"]) for e in journal if e["type"] == "message"]
        ctx.emit("context.projected", step=step, entries=len(journal))
        response = await ctx.ask()
        journal.append({"type": "message", "message": deepcopy(ctx.messages[-1])})
        for call in response.get("calls", []):
            await ctx.tool(call)
            journal.append({"type": "message", "message": deepcopy(ctx.messages[-1])})
        if not response.get("calls") and not inbox and next_turn:
            text = next_turn.pop(0)
            journal.append({"type": "message", "message": {"role": "user", "content": text}})
            ctx.emit("inbox.next_turn", text=text)
            continue
        if not response.get("calls") and not inbox:
            journal.append({"type": "turn.end", "reason": "completed"})
            return ctx.finish("completed", journal=journal)
    return ctx.finish("turn_limit", journal=journal)
