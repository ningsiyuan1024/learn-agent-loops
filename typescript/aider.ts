// Aider: application/test failures become reflected corrective messages.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let reflections = 0;
  for (let i = 0; i < Number(ctx.config.max_turns ?? 12); i++) {
    if (ctx.cancelled) return ctx.finish("cancelled");
    const response = await ctx.ask(); let failure: string | undefined;
    if (ctx.cancelled) return ctx.finish("cancelled");
    const patch = response.kind === "patch" ? response.value as {path: string; old: string; new: string} : undefined;
    if (patch) {
      const original = ctx.world.files[patch.path] ?? "";
      if (original.split(patch.old).length !== 2 || !patch.old) failure = "EDIT_NOT_UNIQUE";
      else { ctx.world.files[patch.path] = original.replace(patch.old, patch.new); ctx.emit("edit.applied", {path: patch.path}); }
    }
    const calls = response.calls ?? [];
    for (const call of calls) {
      const result = await ctx.tool(call);
      if (result.error || (call.name === "test" && !(result.value as {passed: boolean}).passed)) failure = "CHECK_FAILED";
    }
    if (patch && !failure && ctx.config.auto_test) {
      const result = await ctx.tool({id: "auto-test", name: "test", args: {}});
      if (result.error || !(result.value as {passed: boolean}).passed) failure = "CHECK_FAILED";
    }
    if (failure) {
      if (reflections >= Number(ctx.config.max_reflections ?? 2)) return ctx.finish("reflection_limit");
      reflections++; ctx.emit("reflection", {error: failure, attempt: reflections}); ctx.append("user", failure); continue;
    }
    return ctx.finish("completed");
  }
  return ctx.finish("turn_limit");
}
