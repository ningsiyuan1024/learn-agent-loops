// Mastra: ordered inner workflow, outer continuation predicate, serialized stage cursor.
import {Context, type Message, type Turn, type Result} from "./core.ts";
const STAGES = ["model", "tools", "mapping", "background", "signals", "complete", "goal"];
type Snapshot = {stage: number; iteration: number; response: Turn; messages: Message[]; signals: string[]; goals: string[]; signal_added: boolean};
export async function run(ctx: Context): Promise<Result> {
  const saved = ctx.config.resume as Snapshot | undefined;
  let stage = saved?.stage ?? 0, iteration = saved?.iteration ?? 0, response = structuredClone(saved?.response ?? {});
  if (saved) ctx.messages = structuredClone(saved.messages);
  const signals = [...(saved?.signals ?? ctx.config.signals as string[] ?? [])];
  const goals = [...(saved?.goals ?? ctx.config.goals as string[] ?? [])];
  let skipPause = !!saved, signalAdded = saved?.signal_added ?? false;
  while (iteration < Number(ctx.config.max_turns ?? 12)) {
    const name = STAGES[stage];
    if (ctx.config.pause_before === name && !skipPause) {
      const snapshot: Snapshot = {stage, iteration, response: structuredClone(response), messages: structuredClone(ctx.messages), signals, goals, signal_added: signalAdded};
      return ctx.finish("suspended", {snapshot});
    }
    skipPause = false; ctx.emit("workflow.stage", {stage: name, iteration});
    if (name === "model") response = await ctx.ask();
    else if (name === "tools") { for (const call of response.calls ?? []) await ctx.tool(call); }
    else if (name === "signals") { signalAdded = signals.length > 0; while (signals.length) ctx.append("user", signals.shift()!); }
    else if (name === "complete") { if (ctx.config.tripwire || response.stop === "tripwire") return ctx.finish("tripwire"); }
    else if (name === "goal") {
      const verdict = goals.shift() ?? "done"; ctx.emit("continuation.decided", {verdict});
      if (!response.calls?.length && !signalAdded && verdict !== "continue") return ctx.finish("completed");
    }
    stage++; if (stage === STAGES.length) { stage = 0; iteration++; }
  }
  return ctx.finish("turn_limit");
}
