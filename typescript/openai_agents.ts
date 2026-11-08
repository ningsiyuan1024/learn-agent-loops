// Runner: handoff changes active agent; approval resume consumes only pending work.
import {Context, type Call, type Message, type Result} from "./core.ts";
export type RunState = {active_agent: string; messages: Message[]; pending: Call[]; turns: number};
export async function run(ctx: Context): Promise<Result> {
  const state = ctx.config.resume as RunState | undefined;
  let turns = 0, pending: Call[] = [];
  if (state) { ctx.agent = state.active_agent; ctx.messages = structuredClone(state.messages); pending = structuredClone(state.pending); turns = state.turns; ctx.emit("run.resumed", {agent: ctx.agent}); }
  while (true) {
    while (pending.length) {
      const call = pending[0];
      if ((ctx.config.approval_tools as string[] ?? []).includes(call.name)) {
        const decision = ctx.config.approval_decision ?? "ask";
        if (decision === "ask") {
          const snapshot: RunState = {active_agent: ctx.agent, messages: structuredClone(ctx.messages), pending: structuredClone(pending), turns};
          return ctx.finish("approval_required", {snapshot});
        }
        if (decision === "deny") { ctx.append("tool", "DENIED", {id: call.id, error: true}); pending.shift(); continue; }
      }
      await ctx.tool(call); pending.shift();
    }
    if (turns >= Number(ctx.config.max_turns ?? 12)) return ctx.finish("turn_limit");
    const response = await ctx.ask(); turns++;
    if (response.kind === "handoff") { const source = ctx.agent; ctx.agent = response.target!; ctx.emit("handoff", {source, target: ctx.agent}); continue; }
    pending = [...(response.calls ?? [])];
    if (!pending.length) return ctx.finish("completed", {active_agent: ctx.agent});
  }
}
