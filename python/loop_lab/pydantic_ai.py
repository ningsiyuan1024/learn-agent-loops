"""Pydantic AI: validated output, run-wide output retries, separate tool retries."""
from .core import Context


async def run(ctx: Context) -> dict:
    output_retries, tool_retries = 0, {}
    for _ in range(ctx.config.get("max_turns", 12)):
        response = await ctx.ask()
        calls = response.get("calls", [])
        for call in calls:
            result = await ctx.tool(call)
            if result["error"]:
                name = call["name"]
                tool_retries[name] = tool_retries.get(name, 0) + 1
                if tool_retries[name] > ctx.config.get("tool_retries", 1):
                    return ctx.finish("tool_retry_limit")
            else:
                tool_retries[call["name"]] = 0
        if calls:
            continue
        value = response.get("value")
        valid = isinstance(value, dict) and type(value.get("answer")) in (int, float)
        ctx.emit("output.validated", valid=valid)
        if valid:
            return ctx.finish("completed", output=value)
        output_retries += 1
        if output_retries > ctx.config.get("output_retries", 2):
            return ctx.finish("output_retry_limit")
        ctx.append("user", "OUTPUT_VALIDATION: expected {answer: number}")
        ctx.emit("output.retry", attempt=output_retries)
    return ctx.finish("turn_limit")
