// Letta: committed memory is projected; reflection follows transcript append.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let steps = 0;
  for (let turn = 0; turn < Number(ctx.config.max_turns ?? 12); turn++) {
    if (ctx.config.memfs !== false) {
      ctx.messages = [{role: "system", content: structuredClone(ctx.world.memory)}, ...ctx.messages.filter(m => m.role !== "system")];
      ctx.emit("memory.projected", {keys: Object.keys(ctx.world.memory).sort()});
    }
    const response = await ctx.ask(); steps++;
    for (const call of response.calls ?? []) await ctx.tool(call);
    if (response.calls?.length) continue;
    ctx.emit("transcript.appended", {steps});
    const compaction = Boolean(ctx.config.compaction_pending); delete ctx.config.compaction_pending;
    ctx.emit("reflection.trigger_consumed", {compaction});
    const enabled = ctx.config.memfs !== false && (ctx.config.reflection ?? "off") !== "off";
    const due = ctx.config.reflection === "compaction-event" ? compaction : steps >= Number(ctx.config.reflect_after ?? 2);
    if (enabled && due) {
      ctx.emit("reflection.started"); Object.assign(ctx.world.memory, ctx.config.reflection_memory ?? {});
      ctx.emit("memory.committed", {keys: Object.keys(ctx.world.memory).sort()});
    }
    return ctx.finish("completed", {steps});
  }
  return ctx.finish("turn_limit");
}
