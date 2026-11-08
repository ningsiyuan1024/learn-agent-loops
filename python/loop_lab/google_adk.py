"""Current ADK Workflow: ready-node triggers, route tags, fork/join generations."""
import asyncio
from .core import Context


async def run(ctx: Context) -> dict:
    nodes = ctx.config.get("nodes", {"model": "model", "tools": "tools"})
    edges = ctx.config.get("edges", [
        {"from": "model", "to": "tools", "route": "tools"},
        {"from": "tools", "to": "model"},
    ])
    joins = ctx.config.get("joins", {})
    arrivals: dict[tuple[str, str], int] = {}
    pending_calls = []
    ready = [ctx.config.get("start", "model")]
    running: dict[asyncio.Task, str] = {}
    scheduled = 0
    if sum(kind == "model" for kind in nodes.values()) > 1:
        raise ValueError("TEACHING_SCOPE: one active model node")

    def reachable(start: str, destination: str) -> bool:
        visited, frontier = set(), [start]
        while frontier:
            current = frontier.pop()
            if current == destination:
                return True
            if current not in visited:
                visited.add(current)
                frontier.extend(e["to"] for e in edges if e["from"] == current)
        return False

    async def execute(node: str) -> str:
        nonlocal pending_calls
        ctx.emit("node.start", node=node)
        kind = nodes[node]
        if kind == "model":
            response = await ctx.ask()
            pending_calls = response.get("calls", [])
            route = response.get("route", "tools" if pending_calls else "end")
        elif kind == "tools":
            for call in pending_calls:
                await ctx.tool(call)
            pending_calls = []
            route = "default"
        else:
            gate = ctx.config.get("node_gates", {}).get(node)
            if gate:
                await ctx.world.gates.setdefault(gate, asyncio.Event()).wait()
            if ctx.cancelled:
                return "cancelled"
            route = "default"
        ctx.emit("node.done", node=node)
        return route

    while ready or running:
        while ready:
            node = ready.pop(0)
            scheduled += 1
            if scheduled > ctx.config.get("max_nodes", 100):
                for task in running:
                    task.cancel()
                await asyncio.gather(*running, return_exceptions=True)
                return ctx.finish("node_limit")
            running[asyncio.create_task(execute(node))] = node
        done, _ = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
        for task in list(running):  # stable ordering for simultaneously ready tasks
            if task not in done:
                continue
            node = running.pop(task)
            route = task.result()
            outgoing = [e for e in edges if e["from"] == node]
            explicit = any(e.get("route") == route for e in outgoing)
            for edge in outgoing:
                tag = edge.get("route")
                if tag is not None and tag != route and not (tag == "default" and not explicit):
                    continue
                target = edge["to"]
                if target == "END":
                    continue
                if target in joins:
                    key = (target, node)
                    arrivals[key] = 1  # A predecessor contributes presence, not credit backlog.
                    if not all(arrivals.get((target, p), 0) for p in joins[target]):
                        continue
                    on_cycle = any(reachable(target, p) for p in joins[target])
                    for predecessor in joins[target]:
                        if not on_cycle or reachable(target, predecessor):
                            arrivals[(target, predecessor)] = 0
                ready.append(target)
    return ctx.finish("completed")
