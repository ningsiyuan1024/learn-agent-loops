// OpenCode: tagged step outcomes, retry, overflow recovery, in-memory event records.
import {Context, ModelFailure, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let retries = 0;
  for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
    if (ctx.cancelled) return ctx.finish("cancelled");
    ctx.emit("step.started", {step});
    let response;
    try { response = await ctx.ask(); }
    catch (error) {
      if (!(error instanceof ModelFailure)) throw error;
      if (error.message === "CONTEXT_OVERFLOW" && !ctx.config.compacted) {
        ctx.config.compacted = true;
        ctx.messages = [{role: "system", content: "checkpoint"}, ...ctx.messages.slice(-1)];
        ctx.emit("step.outcome", {outcome: "Compacted"}); continue;
      }
      if (retries < Number(ctx.config.retries ?? 1)) { retries++; ctx.emit("step.outcome", {outcome: "Retry"}); continue; }
      return ctx.finish("model_error");
    }
    if (ctx.cancelled) { ctx.emit("step.outcome", {outcome: "Interrupted"}); return ctx.finish("cancelled"); }
    const calls = response.calls ?? [];
    const results = await Promise.all(calls.map(call => ctx.tool(call, false)));
    for (const result of results) ctx.append("tool", result.value, {id: result.id, error: result.error});
    const outcome = response.stop === "length" ? "OutputLimit" : "Completed";
    ctx.emit("step.outcome", {outcome, needs_continuation: calls.length > 0});
    if (!calls.length) return ctx.finish(outcome === "OutputLimit" ? "output_limit" : "completed");
    retries = 0;
  }
  return ctx.finish("turn_limit");
}
