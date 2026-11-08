"""LangChain/LangGraph: explicit model/tools graph and checkpointed next-node state."""
from copy import deepcopy
from .core import Context


async def run(ctx: Context) -> dict:
    state = ctx.config.get("resume", {})
    node, pending = state.get("next_node", "model"), list(state.get("pending", []))
    if state:
        ctx.messages[:] = deepcopy(state["messages"])
    skip_interrupt = bool(state)
    direct = ctx.config.get("return_direct", [])
    for _ in range(ctx.config.get("max_nodes", 30)):
        if node == "END":
            return ctx.finish("completed")
        if node in ctx.config.get("interrupt_before", []) and not skip_interrupt:
            snapshot = {"next_node": node, "pending": deepcopy(pending), "messages": deepcopy(ctx.messages)}
            return ctx.finish("interrupted", snapshot=snapshot)
        skip_interrupt = False
        ctx.emit("graph.node", node=node)
        if node == "model":
            response = await ctx.ask()
            pending = list(response.get("calls", []))
            node = "tools" if pending else "END"
        elif node == "tools":
            for call in pending:
                await ctx.tool(call)
            # The pinned factory requires ALL executed client tools to be direct.
            all_direct = bool(pending) and all(c["name"] in direct for c in pending)
            node = "END" if all_direct else "model"
            pending = []
            if all_direct:
                ctx.emit("graph.return_direct")
        else:
            raise ValueError("UNKNOWN_NODE")
    return ctx.finish("node_limit")
