// LlamaIndex agent workflow: typed-event fan-out and expected-count aggregation.
import {Context, type Call, type Result} from "./core.ts";
type ToolResult = {id: string; value: unknown; error: boolean};
type Item = {type: "AgentInput"} | {type: "ToolResult"; call: Call; result: ToolResult};
export async function run(ctx: Context): Promise<Result> {
  const queue: Item[] = [{type: "AgentInput"}]; let expected = 0;
  let results: Extract<Item, {type: "ToolResult"}>[] = [], tasks: Promise<void>[] = [];
  const direct = ctx.config.return_direct as string[] ?? [];
  const dispatch = async (call: Call) => { const result = await ctx.tool(call, false); queue.push({type: "ToolResult", call, result}); };
  for (let i = 0; i < Number(ctx.config.max_events ?? 100); i++) {
    if (!queue.length) { await Promise.all(tasks); tasks = []; }
    if (!queue.length) return ctx.finish("completed");
    const event = queue.shift()!; ctx.emit("workflow.event", {kind: event.type});
    if (event.type === "AgentInput") {
      const response = await ctx.ask(), calls = response.calls ?? [];
      if (!calls.length) return ctx.finish("completed");
      expected = calls.length; results = []; for (const call of calls) tasks.push(dispatch(call));
    } else {
      results.push(event); if (results.length !== expected) continue;
      for (const item of results) ctx.append("tool", item.result.value, {id: item.result.id, error: item.result.error});
      ctx.emit("tool_results.collected", {count: expected});
      if (results.some(item => direct.includes(item.call.name) && !item.result.error)) return ctx.finish("completed", {direct: true});
      queue.push({type: "AgentInput"});
    }
  }
  ctx.cancelled = true; for (const gate of ctx.world.gates.values()) gate.open();
  await Promise.all(tasks); return ctx.finish("event_limit");
}
