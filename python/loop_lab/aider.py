"""Aider: apply edits, reflect application/test failures, bound corrective attempts."""
from .core import Context


async def run(ctx: Context) -> dict:
    reflections = 0
    for _ in range(ctx.config.get("max_turns", 12)):
        if ctx.cancelled:
            return ctx.finish("cancelled")
        response = await ctx.ask()
        if ctx.cancelled:
            return ctx.finish("cancelled")
        failure = None
        patch = response.get("value") if response.get("kind") == "patch" else None
        if patch:
            original = ctx.world.files.get(patch["path"], "")
            if original.count(patch["old"]) != 1:
                failure = "EDIT_NOT_UNIQUE"
            else:
                ctx.world.files[patch["path"]] = original.replace(patch["old"], patch["new"], 1)
                ctx.emit("edit.applied", path=patch["path"])
        calls = response.get("calls", [])
        for call in calls:
            result = await ctx.tool(call)
            if result["error"] or (call["name"] == "test" and not result["value"]["passed"]):
                failure = "CHECK_FAILED"
        if patch and not failure and ctx.config.get("auto_test"):
            result = await ctx.tool({"id": "auto-test", "name": "test", "args": {}})
            if result["error"] or not result["value"]["passed"]:
                failure = "CHECK_FAILED"
        if failure:
            if reflections >= ctx.config.get("max_reflections", 2):
                return ctx.finish("reflection_limit")
            reflections += 1
            ctx.emit("reflection", error=failure, attempt=reflections)
            ctx.append("user", failure)
            continue
        return ctx.finish("completed")
    return ctx.finish("turn_limit")
