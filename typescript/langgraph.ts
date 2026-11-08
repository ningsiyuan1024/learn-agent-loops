// LangChain factory subset: explicit model/tools/END edges, next-node checkpoints.
import {Context, type Call, type Message, type Result} from "./core.ts";
type Snapshot = {next_node: string; pending: Call[]; messages: Message[]};
export async function run(ctx: Context): Promise<Result> {
  const state = ctx.config.resume as Snapshot | undefined;
  let node = state?.next_node ?? "model", pending = [...(state?.pending ?? [])], skipInterrupt = !!state;
  if (state) ctx.messages = structuredClone(state.messages);
  const direct = ctx.config.return_direct as string[] ?? [];
  for (let step = 0; step < Number(ctx.config.max_nodes ?? 30); step++) {
    if (node === "END") return ctx.finish("completed");
    if ((ctx.config.interrupt_before as string[] ?? []).includes(node) && !skipInterrupt) {
      const snapshot: Snapshot = {next_node: node, pending: structuredClone(pending), messages: structuredClone(ctx.messages)};
      return ctx.finish("interrupted", {snapshot});
    }
    skipInterrupt = false; ctx.emit("graph.node", {node});
    if (node === "model") { const response = await ctx.ask(); pending = [...(response.calls ?? [])]; node = pending.length ? "tools" : "END"; }
    else if (node === "tools") {
      for (const call of pending) await ctx.tool(call);
      const allDirect = pending.length > 0 && pending.every(c => direct.includes(c.name));
      node = allDirect ? "END" : "model"; pending = [];
      if (allDirect) ctx.emit("graph.return_direct");
    } else throw new Error("UNKNOWN_NODE");
  }
  return ctx.finish("node_limit");
}
