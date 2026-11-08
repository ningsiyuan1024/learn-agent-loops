"""Agents SDK: active-agent handoff, pending approvals and serializable run state."""
from copy import deepcopy
from .core import Context


async def run(ctx: Context) -> dict:
    state = ctx.config.get("resume")
    turns = 0
    pending = []
    if state:
        ctx.agent = state["active_agent"]
        ctx.messages[:] = deepcopy(state["messages"])
        pending = deepcopy(state["pending"])
        turns = state["turns"]
        ctx.emit("run.resumed", agent=ctx.agent)
    while True:
        while pending:
            call = pending[0]
            if call["name"] in ctx.config.get("approval_tools", []):
                decision = ctx.config.get("approval_decision", "ask")
                if decision == "ask":
                    snapshot = {"active_agent": ctx.agent, "messages": deepcopy(ctx.messages),
                                "pending": deepcopy(pending), "turns": turns}
                    return ctx.finish("approval_required", snapshot=snapshot)
                if decision == "deny":
                    ctx.append("tool", "DENIED", id=call["id"], error=True)
                    pending.pop(0)
                    continue
            await ctx.tool(call)
            pending.pop(0)
        if turns >= ctx.config.get("max_turns", 12):
            return ctx.finish("turn_limit")
        response = await ctx.ask()
        turns += 1
        if response.get("kind") == "handoff":
            previous = ctx.agent
            ctx.agent = response["target"]
            ctx.emit("handoff", source=previous, target=ctx.agent)
            continue
        pending = list(response.get("calls", []))
        if not pending:
            return ctx.finish("completed", active_agent=ctx.agent)
