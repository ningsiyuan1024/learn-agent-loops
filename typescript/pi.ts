// Pi: nested steering/tool loop, outer follow-up loop, source-ordered persistence.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context, finishTurn?: (ctx: Context, response: Awaited<ReturnType<Context["ask"]>>) => "continue" | "end" | undefined): Promise<Result> {
  const steering = (ctx.config.steering ??= []) as string[];
  const followUp = (ctx.config.follow_up ??= []) as string[];
  let injected = false, turns = 0;
  ctx.emit("run.start");
  while (true) {
    let decision: "continue" | "end" | undefined;
    while (true) {
      if (ctx.cancelled) return ctx.finish("cancelled");
      if (turns >= Number(ctx.config.max_turns ?? 12)) return ctx.finish("turn_limit");
      // Snapshot before emitting events so newly queued messages wait for the next turn.
      const count = ctx.config.steering_mode === "all" ? steering.length : 1;
      for (const text of steering.splice(0, count)) {
        ctx.append("user", text);
        ctx.emit("steering", {text});
      }
      turns++; ctx.emit("turn.start", {turn: turns});
      const response = await ctx.ask(), calls = response.calls ?? [], stop = response.stop ?? "stop";
      if (["error", "aborted"].includes(stop) || ctx.cancelled) {
        ctx.emit("finish_turn", {turn: turns});
        ctx.emit("turn.end", {turn: turns}); return ctx.finish(stop === "error" ? "model_error" : "cancelled");
      }
      if (stop === "length") {
        for (const call of calls) {
          const message = `Tool call "${call.name}" was not executed: the response hit the output token limit, ` +
            "so its arguments may be truncated. Re-issue the tool call with complete arguments.";
          ctx.append("tool", message, {id: call.id, name: call.name, error: true});
          ctx.emit("tool.skipped", {id: call.id});
        }
      } else if (ctx.config.parallel !== false && !calls.some(c => (ctx.config.sequential_tools as string[] ?? []).includes(c.name))) {
        const results = await Promise.all(calls.map(call => ctx.tool(call, false)));
        for (const result of results) ctx.append("tool", result.value, {id: result.id, error: result.error});
      } else {
        for (const call of calls) {
          if (ctx.cancelled) ctx.append("tool", "CANCELLED", {id: call.id, error: true});
          else await ctx.tool(call);
        }
      }
      decision = finishTurn?.(ctx, response);
      ctx.emit("finish_turn", {turn: turns}); ctx.emit("turn.end", {turn: turns});
      if (decision === "end" || ctx.config.end_after_turn) return ctx.finish("hook_end", {steering_remaining: steering, follow_up_remaining: followUp});
      if (ctx.cancelled) return ctx.finish("cancelled");
      if (calls.length && !injected) { steering.push(...(ctx.config.steering_after_tools as string[] ?? [])); injected = true; }
      if (calls.length || steering.length) continue;
      break;
    }
    if (!followUp.length) {
      if (decision === "continue") continue;
      return ctx.finish("completed");
    }
    const count = ctx.config.follow_up_mode === "all" ? followUp.length : 1;
    for (const text of followUp.splice(0, count)) {
      ctx.append("user", text);
      ctx.emit("follow_up", {text});
    }
  }
}
