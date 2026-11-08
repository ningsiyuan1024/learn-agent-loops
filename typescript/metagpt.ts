// MetaGPT SOP: subscribe by cause, deduplicate per role, publish to environment.
import {Context, type Result} from "./core.ts";
type Role = {name: string; watch: string[]; produces: string};
type News = {id: string; cause: string; text: string};
export async function run(ctx: Context): Promise<Result> {
  const roles = ctx.config.roles as Role[] ?? [{name: "worker", watch: ["task"], produces: "done"}];
  const bus: News[] = structuredClone(ctx.config.inbox as News[] ?? [{id: "initial", cause: "task", text: String(ctx.messages.at(-1)!.content)}]);
  const seen = new Map(roles.map(role => [role.name, new Set<string>()])); let actions = 0, generation = 0;
  while (actions < Number(ctx.config.max_turns ?? 12)) {
    let progressed = false;
    for (const role of roles) {
      const news = [...new Map(bus.filter(m => role.watch.includes(m.cause) && !seen.get(role.name)!.has(m.id)).map(m => [m.id, m])).values()];
      if (!news.length) continue;
      progressed = true; for (const message of news) seen.get(role.name)!.add(message.id);
      ctx.agent = role.name; ctx.append("user", news.map(m => m.text), {role_name: ctx.agent});
      ctx.emit("role.observe", {role: ctx.agent, ids: news.map(m => m.id)});
      const response = await ctx.ask(); actions++;
      for (const call of response.calls ?? []) await ctx.tool(call);
      const cause = response.calls?.length ? role.watch[0] : role.produces;
      bus.push({id: `message-${++generation}`, cause, text: response.text ?? ""});
      ctx.emit("role.publish", {role: ctx.agent, cause});
      if (actions >= Number(ctx.config.max_turns ?? 12)) break;
    }
    if (!progressed) return ctx.finish(actions ? "completed" : "idle", {bus});
  }
  return ctx.finish("turn_limit", {bus});
}
