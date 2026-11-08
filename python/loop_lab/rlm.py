"""RLM: context in REPL, recursive child calls, depth fallback, answer readiness."""
from .core import Context, execute_fixture_code


async def run(ctx: Context) -> dict:
    max_depth = ctx.config.get("max_depth", 1)

    async def complete(prompt: str, depth: int, agent: str):
        local = Context(ctx.model, ctx.world, ctx.config, agent=agent, events=ctx.events)
        local.append("user", prompt)
        if depth == 0:
            ctx.messages = local.messages
        if depth >= max_depth:
            ctx.emit("depth.fallback", depth=depth)
            response = await local.ask()
            return response.get("text", "")
        answer = {"ready": False, "content": None}
        scope, namespace = {}, {}
        call_number = 0

        async def tool(name: str, args: dict):
            nonlocal call_number
            call_number += 1
            result = await local.tool({"id": f"repl-{depth}-{call_number}", "name": name, "args": args})
            if result["error"]:
                raise ValueError(result["value"])
            return result["value"]

        async def llm_query(text: str):
            ctx.emit("subcall.start", depth=depth + 1)
            value = await complete(text, depth + 1, agent + "/child")
            ctx.emit("subcall.end", depth=depth + 1)
            return value

        for _ in range(ctx.config.get("max_turns", 12)):
            response = await local.ask()
            if response.get("code_py"):
                try:
                    await execute_fixture_code(response["code_py"], {"context": ctx.config.get("long_context", ""),
                        "llm_query": llm_query, "answer": answer, "scope": scope, "tool": tool}, namespace)
                except (ValueError, SyntaxError, NameError, KeyError, TypeError) as exc:
                    local.append("tool", "REPL_ERROR: " + type(exc).__name__)
                else:
                    local.append("tool", "REPL_OK")
            else:
                # Common-task adapter exposes the same tools to a normalized action.
                for call in response.get("calls", []):
                    await local.tool(call)
                if response.get("kind") == "final":
                    answer.update(ready=True, content=response.get("value", response.get("text", "")))
            if answer["ready"]:
                return answer["content"]
        raise ValueError("ITERATION_LIMIT")

    try:
        value = await complete(str(ctx.messages[-1]["content"]), 0, "root")
    except ValueError as exc:
        if str(exc) != "ITERATION_LIMIT":
            raise
        return ctx.finish("turn_limit")
    return ctx.finish("completed", answer=value)
