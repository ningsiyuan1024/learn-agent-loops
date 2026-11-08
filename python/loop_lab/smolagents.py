"""smolagents CodeAgent: execute code actions, retain observations, explicit final answer."""
from .core import Context, execute_fixture_code


async def run(ctx: Context) -> dict:
    answer = {"ready": False, "value": None}
    state: dict = {}
    namespace: dict = {}
    call_number = 0

    async def tool(name: str, args: dict):
        nonlocal call_number
        call_number += 1
        result = await ctx.tool({"id": f"code-{call_number}", "name": name, "args": args})
        if result["error"]:
            raise ValueError(result["value"])
        return result["value"]

    def final_answer(value):
        answer.update(ready=True, value=value)

    for step in range(ctx.config.get("max_turns", 12)):
        ctx.emit("action_step", step=step)
        response = await ctx.ask()
        if response.get("kind") == "final":
            final_answer(response.get("value", response.get("text", "")))
        elif response.get("code_py"):
            try:
                await execute_fixture_code(response["code_py"], {"tool": tool, "state": state, "final_answer": final_answer}, namespace)
                ctx.emit("code.executed")
            except (ValueError, SyntaxError, NameError, KeyError, TypeError) as exc:
                ctx.append("tool", "CODE_ERROR: " + type(exc).__name__)
                ctx.emit("code.error", kind=type(exc).__name__)
        else:
            # Normalized tool-call mode is useful for the shared repair task.
            for call in response.get("calls", []):
                await ctx.tool(call)
            if not response.get("calls"):
                ctx.append("tool", "FORMAT_ERROR: expected code or final_answer")
        if answer["ready"]:
            return ctx.finish("completed", answer=answer["value"], state=state)
    return ctx.finish("turn_limit", state=state)
