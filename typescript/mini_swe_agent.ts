// mini-swe current normalized actions -> environment observations -> explicit exit.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let consecutiveErrors = 0;
  for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
    if (ctx.cancelled) return ctx.finish("cancelled");
    ctx.emit("environment.query", {step}); const response = await ctx.ask();
    if (response.stop === "exit") { ctx.append("exit", response.text ?? ""); return ctx.finish("completed"); }
    const actions = response.calls ?? [];
    if (!actions.length) {
      consecutiveErrors++; ctx.append("user", "FORMAT_ERROR: expected an action or explicit exit");
      ctx.emit("format.retry", {attempt: consecutiveErrors});
      if (consecutiveErrors >= Number(ctx.config.format_retries ?? 2)) return ctx.finish("format_error");
      continue;
    }
    consecutiveErrors = 0;
    for (const action of actions) await ctx.tool(action);
    ctx.emit("observation.formatted", {count: actions.length});
  }
  return ctx.finish("turn_limit");
}
