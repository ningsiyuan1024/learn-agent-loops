// Codex: active turn plus queued input, parallel-safe tools, explicit completion.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  const pending = [...(ctx.config.pending_input as string[] ?? [])]; ctx.emit("turn.started");
  for (let i = 0; i < Number(ctx.config.max_turns ?? 12); i++) {
    if (ctx.cancelled) { ctx.emit("turn.aborted"); return ctx.finish("cancelled"); }
    const response = await ctx.ask();
    if (ctx.cancelled) { ctx.emit("turn.aborted"); return ctx.finish("cancelled"); }
    const calls = response.calls ?? [];
    if (ctx.config.parallel) {
      const results = await Promise.all(calls.map(call => ctx.tool(call, false)));
      for (const result of results) ctx.append("tool", result.value, {id: result.id, error: result.error});
    } else for (const call of calls) await ctx.tool(call);
    if (pending.length) { const text = pending.shift()!; ctx.append("user", text); ctx.emit("input.accepted", {text}); continue; }
    if (calls.length || response.stop === "continue") continue;
    ctx.emit("turn.completed"); return ctx.finish("completed");
  }
  return ctx.finish("turn_limit");
}
