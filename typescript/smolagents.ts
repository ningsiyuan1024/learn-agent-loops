// CodeAgent: trusted code executor is replaceable; the loop owns observations/final answer.
import {Context, executeFixtureCode, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  const answer: {ready: boolean; value: unknown} = {ready: false, value: null};
  const state: Record<string, unknown> = {}, namespace: Record<string, unknown> = {}; let callNumber = 0;
  const tool = async (name: string, args: Record<string, unknown>) => {
    const result = await ctx.tool({id: `code-${++callNumber}`, name, args});
    if (result.error) throw new Error(String(result.value)); return result.value;
  };
  const final_answer = (value: unknown) => { answer.ready = true; answer.value = value; };
  for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
    ctx.emit("action_step", {step}); const response = await ctx.ask();
    if (response.kind === "final") final_answer(response.value ?? response.text ?? "");
    else if (response.code_ts) {
      try { await executeFixtureCode(response.code_ts, {tool, state, final_answer}, namespace); ctx.emit("code.executed"); }
      catch (error) {
        const name = (error as Error).name;
        const kind = ({Error: "ValueError", ReferenceError: "NameError"} as Record<string, string>)[name] ?? name;
        ctx.append("tool", `CODE_ERROR: ${kind}`); ctx.emit("code.error", {kind});
      }
    } else {
      for (const call of response.calls ?? []) await ctx.tool(call);
      if (!response.calls?.length) ctx.append("tool", "FORMAT_ERROR: expected code or final_answer");
    }
    if (answer.ready) return ctx.finish("completed", {answer: answer.value, state});
  }
  return ctx.finish("turn_limit", {state});
}
