"""MetaGPT historical SOP: watched causes, per-role deduplication, message fan-out."""
from .core import Context


async def run(ctx: Context) -> dict:
    roles = ctx.config.get("roles", [{"name": "worker", "watch": ["task"], "produces": "done"}])
    bus = list(ctx.config.get("inbox", [{"id": "initial", "cause": "task", "text": ctx.messages[-1]["content"]}]))
    seen = {r["name"]: set() for r in roles}
    actions, generation = 0, 0
    while actions < ctx.config.get("max_turns", 12):
        progressed = False
        for role in roles:
            news = list({m["id"]: m for m in bus if m["cause"] in role["watch"] and m["id"] not in seen[role["name"]]}.values())
            if not news:
                continue
            progressed = True
            seen[role["name"]].update(m["id"] for m in news)
            ctx.agent = role["name"]
            ctx.append("user", [m["text"] for m in news], role_name=ctx.agent)
            ctx.emit("role.observe", role=ctx.agent, ids=[m["id"] for m in news])
            response = await ctx.ask()
            actions += 1
            for call in response.get("calls", []):
                await ctx.tool(call)
            generation += 1
            cause = role["watch"][0] if response.get("calls") else role["produces"]
            bus.append({"id": f"message-{generation}", "cause": cause, "text": response.get("text", "")})
            ctx.emit("role.publish", role=ctx.agent, cause=cause)
            if actions >= ctx.config.get("max_turns", 12):
                break
        if not progressed:
            return ctx.finish("completed" if actions else "idle", bus=bus)
    return ctx.finish("turn_limit", bus=bus)
