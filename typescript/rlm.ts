// RLM: separate child contexts, depth-limited fallback, REPL answer readiness.
import {Context, executeFixtureCode, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  const maxDepth = Number(ctx.config.max_depth ?? 1);
  const complete = async (prompt: string, depth: number, agent: string): Promise<unknown> => {
    const local = new Context(ctx.model, ctx.world, ctx.config); local.agent = agent; local.events = ctx.events;
    local.append("user", prompt);
    if (depth === 0) ctx.messages = local.messages;
    if (depth >= maxDepth) { ctx.emit("depth.fallback", {depth}); return (await local.ask()).text ?? ""; }
    const answer: {ready: boolean; content: unknown} = {ready: false, content: null}; const scope = {}, namespace = {}; let callNumber = 0;
    const tool = async (name: string, args: Record<string, unknown>) => { const result = await local.tool({id: `repl-${depth}-${++callNumber}`, name, args}); if (result.error) throw new Error(String(result.value)); return result.value; };
    const llm_query = async (text: string) => { ctx.emit("subcall.start", {depth: depth + 1}); const value = await complete(text, depth + 1, agent + "/child"); ctx.emit("subcall.end", {depth: depth + 1}); return value; };
    for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
      const response = await local.ask();
      if (response.code_ts) {
        try { await executeFixtureCode(response.code_ts, {context: ctx.config.long_context ?? "", llm_query, answer, scope, tool}, namespace); local.append("tool", "REPL_OK"); }
        catch (error) { const name = (error as Error).name; const kind = ({Error: "ValueError", ReferenceError: "NameError"} as Record<string, string>)[name] ?? name; local.append("tool", `REPL_ERROR: ${kind}`); }
      } else {
        for (const call of response.calls ?? []) await local.tool(call);
        if (response.kind === "final") { answer.ready = true; answer.content = response.value ?? response.text ?? ""; }
      }
      if (answer.ready) return answer.content;
    }
    throw new Error("ITERATION_LIMIT");
  };
  try { return ctx.finish("completed", {answer: await complete(String(ctx.messages.at(-1)!.content), 0, "root")}); }
  catch (error) { if ((error as Error).message !== "ITERATION_LIMIT") throw error; return ctx.finish("turn_limit"); }
}
