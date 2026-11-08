// Behavioral reference from public documentation; no proprietary source used.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  const decisions = ctx.config.permissions as Record<string, string> ?? {};
  const gates = [...(ctx.config.stop_gate as string[] ?? [])];
  for (let turn = 0; turn < Number(ctx.config.max_turns ?? 12); turn++) {
    if (ctx.cancelled) return ctx.finish("cancelled");
    const response = await ctx.ask(), calls = response.calls ?? [];
    if (ctx.cancelled) return ctx.finish("cancelled");
    for (const call of calls) {
      if (ctx.cancelled) return ctx.finish("cancelled");
      const decision = decisions[call.name] ?? "allow";
      ctx.emit("permission", {id: call.id, decision});
      if (decision === "ask") return ctx.finish("approval_required", {pending: call});
      if (decision === "deny") { ctx.append("tool", "DENIED", {id: call.id, error: true}); continue; }
      await ctx.tool(call);
    }
    if (calls.length) continue;
    const verdict = gates.shift() ?? "end"; ctx.emit("stop_hook", {verdict});
    if (verdict === "end") return ctx.finish("completed");
    ctx.append("user", "Stop hook: verify the task before finishing");
  }
  return ctx.finish("turn_limit");
}
