// Gemini CLI: turn continuation, exact-call repetition approximation, after-agent hook.
import {Context, type Result} from "./core.ts";
function stable(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(stable).join(",")}]`;
  if (value && typeof value === "object") return `{${Object.keys(value).sort().map(k => `${JSON.stringify(k)}:${stable((value as Record<string, unknown>)[k])}`).join(",")}}`;
  return JSON.stringify(value);
}
export async function run(ctx: Context): Promise<Result> {
  let previous: string | undefined, repeated = 0;
  let recovered = false;
  const blocks = [...(ctx.config.after_agent as string[] ?? [])];
  for (let i = 0; i < Number(ctx.config.max_turns ?? 12); i++) {
    if (ctx.cancelled) return ctx.finish("cancelled");
    const response = await ctx.ask(), calls = response.calls ?? [];
    const fingerprint = stable(calls.map(c => ({name: c.name, ...(c.args === undefined ? {} : {args: c.args})})));
    repeated = calls.length && fingerprint === previous ? repeated + 1 : 1; previous = fingerprint;
    if (calls.length && repeated >= Number(ctx.config.repeat_limit ?? 3)) {
      ctx.emit("loop.detected", {count: repeated});
      if (ctx.config.recover_on_first !== false && !recovered) {
        recovered = true; previous = undefined; repeated = 0;
        ctx.append("user", "Loop recovery: reconsider the repeated action"); ctx.emit("loop.recovered"); continue;
      }
      return ctx.finish("loop_detected");
    }
    for (const call of calls) await ctx.tool(call);
    if (calls.length) continue;
    const decision = blocks.shift() ?? "allow"; ctx.emit("after_agent", {decision});
    if (decision === "block") { ctx.append("user", "AfterAgent: continue verification"); continue; }
    return ctx.finish("completed");
  }
  return ctx.finish("turn_limit");
}
