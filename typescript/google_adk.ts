// Current ADK Workflow: FIRST_COMPLETED ready tasks, routes and consumable join arrivals.
import {Context, type Call, type Result} from "./core.ts";
type Edge = {from: string; to: string; route?: string};
export async function run(ctx: Context): Promise<Result> {
  const nodes = ctx.config.nodes as Record<string, string> ?? {model: "model", tools: "tools"};
  const edges = ctx.config.edges as Edge[] ?? [{from: "model", to: "tools", route: "tools"}, {from: "tools", to: "model"}];
  const joins = ctx.config.joins as Record<string, string[]> ?? {}, arrivals = new Map<string, number>();
  const ready = [String(ctx.config.start ?? "model")];
  const running = new Map<number, Promise<{id: number; node: string; route: string}>>();
  let scheduled = 0, pendingCalls: Call[] = [];
  if (Object.values(nodes).filter(kind => kind === "model").length > 1) throw new Error("TEACHING_SCOPE: one active model node");
  const reachable = (start: string, destination: string): boolean => {
    const visited = new Set<string>(), frontier = [start];
    while (frontier.length) { const node = frontier.pop()!; if (node === destination) return true; if (!visited.has(node)) { visited.add(node); frontier.push(...edges.filter(e => e.from === node).map(e => e.to)); } }
    return false;
  };
  const execute = async (node: string): Promise<string> => {
    ctx.emit("node.start", {node}); let route: string;
    if (nodes[node] === "model") { const response = await ctx.ask(); pendingCalls = response.calls ?? []; route = response.route ?? (pendingCalls.length ? "tools" : "end"); }
    else if (nodes[node] === "tools") { for (const call of pendingCalls) await ctx.tool(call); pendingCalls = []; route = "default"; }
    else { const gate = (ctx.config.node_gates as Record<string, string> | undefined)?.[node]; if (gate) await ctx.world.gate(gate).promise; if (ctx.cancelled) return "cancelled"; route = "default"; }
    ctx.emit("node.done", {node}); return route;
  };
  while (ready.length || running.size) {
    while (ready.length) {
      const node = ready.shift()!; const id = ++scheduled;
      if (scheduled > Number(ctx.config.max_nodes ?? 100)) {
        ctx.cancelled = true; for (const gate of ctx.world.gates.values()) gate.open();
        await Promise.all(running.values()); return ctx.finish("node_limit");
      }
      running.set(id, execute(node).then(route => ({id, node, route})));
    }
    const {id, node, route} = await Promise.race(running.values()); running.delete(id);
    const outgoing = edges.filter(e => e.from === node), explicit = outgoing.some(e => e.route === route);
    for (const edge of outgoing) {
      if (edge.route !== undefined && edge.route !== route && !(edge.route === "default" && !explicit)) continue;
      const target = edge.to; if (target === "END") continue;
      if (joins[target]) {
        const key = `${target}:${node}`; arrivals.set(key, 1);
        if (!joins[target].every(p => (arrivals.get(`${target}:${p}`) ?? 0) > 0)) continue;
        const onCycle = joins[target].some(p => reachable(target, p));
        for (const predecessor of joins[target]) { if (!onCycle || reachable(target, predecessor)) arrivals.set(`${target}:${predecessor}`, 0); }
      }
      ready.push(target);
    }
  }
  return ctx.finish("completed");
}
