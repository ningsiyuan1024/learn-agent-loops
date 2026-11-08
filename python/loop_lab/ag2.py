"""AG2 Network: channel protocol folds context and validates next substantive sender."""
from .core import Context


async def run(ctx: Context) -> dict:
    participants = ctx.config.get("participants", ["main", "worker"])
    ctx.agent = ctx.config.get("initial_speaker", participants[0])
    variables = dict(ctx.config.get("context", {}))
    envelopes, turns = [], 0
    for _ in range(ctx.config.get("max_steps", 24)):
        response = await ctx.ask()
        sender = response.get("speaker", ctx.agent)
        if sender not in participants or (response.get("kind") != "context_update" and sender != ctx.agent):
            ctx.emit("protocol.rejected", sender=sender)
            return ctx.finish("protocol_error", envelopes=envelopes)
        if response.get("kind") == "context_update":
            variables.update(response.get("value", {}))
            ctx.emit("channel.context", context=dict(variables))
            continue  # context-only envelopes do not consume a substantive turn
        turns += 1
        variables.update(response.get("context_updates", {}))
        envelopes.append({"sender": sender, "text": response.get("text", ""), "turn": turns})
        ctx.emit("envelope.accepted", sender=sender, turn=turns)
        for call in response.get("calls", []):
            await ctx.tool(call)
        if response.get("kind") == "finish":
            return ctx.finish("completed", envelopes=envelopes, context=variables)
        if turns >= ctx.config.get("max_turns", 12):
            return ctx.finish("turn_limit", envelopes=envelopes, context=variables)
        target = response.get("target")
        if not target and ctx.config.get("route_key"):
            target = variables.get(ctx.config["route_key"])
        if target:
            if target not in participants:
                return ctx.finish("protocol_error", envelopes=envelopes)
            ctx.emit("channel.route", source=ctx.agent, target=target)
            ctx.agent = target
        elif not response.get("calls"):
            return ctx.finish("completed", envelopes=envelopes, context=variables)
    return ctx.finish("step_limit", envelopes=envelopes, context=variables)
