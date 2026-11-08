// OpenHands: unmatched actions resume before any new model request.
import {Context, type Call, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let pending = [...(ctx.config.pending_actions as Call[] ?? [])];
  for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
    if (pending.length) ctx.emit("actions.resume", {count: pending.length});
    else {
      const response = await ctx.ask(); pending = [...(response.calls ?? [])];
      if (!pending.length) return ctx.finish("completed");
    }
    if (ctx.config.confirmation === "ask") {
      if (pending[0].name === "finish") { ctx.emit("action.finish"); return ctx.finish("completed"); }
      ctx.emit("confirmation.required", {count: pending.length}); return ctx.finish("approval_required", {pending_actions: pending});
    }
    for (const call of pending) {
      if (call.name === "finish") { ctx.emit("action.finish"); return ctx.finish("completed"); }
      if (ctx.config.confirmation === "deny") { ctx.append("tool", "DENIED", {id: call.id, error: true}); ctx.emit("action.rejected", {id: call.id}); }
      else await ctx.tool(call);
    }
    pending = [];
  }
  return ctx.finish("turn_limit");
}
