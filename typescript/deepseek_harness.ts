// DeepSeek: append-only session log is the input to every context projection.
import {Context, type Message, type Result} from "./core.ts";
type Entry = {type: "message"; message: Message} | {type: "turn.end"; reason: string};
export async function run(ctx: Context): Promise<Result> {
  const journal: Entry[] = structuredClone(ctx.config.journal as Entry[] ?? ctx.messages.map(message => ({type: "message" as const, message})));
  const inbox = [...(ctx.config.inbox as string[] ?? [])];
  const nextTurn = [...(ctx.config.next_turn as string[] ?? [])];
  for (let step = 0; step < Number(ctx.config.max_turns ?? 12); step++) {
    if (ctx.cancelled) { journal.push({type: "turn.end", reason: "cancelled"}); return ctx.finish("cancelled", {journal}); }
    if (inbox.length) { const text = inbox.shift()!; journal.push({type: "message", message: {role: "user", content: text}}); ctx.emit("inbox.claimed", {text}); }
    ctx.messages = journal.filter((e): e is Extract<Entry, {type: "message"}> => e.type === "message").map(e => structuredClone(e.message));
    ctx.emit("context.projected", {step, entries: journal.length}); const response = await ctx.ask();
    journal.push({type: "message", message: structuredClone(ctx.messages.at(-1)!)});
    for (const call of response.calls ?? []) { await ctx.tool(call); journal.push({type: "message", message: structuredClone(ctx.messages.at(-1)!)}); }
    if (!response.calls?.length && !inbox.length && nextTurn.length) {
      const text = nextTurn.shift()!; journal.push({type: "message", message: {role: "user", content: text}}); ctx.emit("inbox.next_turn", {text}); continue;
    }
    if (!response.calls?.length && !inbox.length) { journal.push({type: "turn.end", reason: "completed"}); return ctx.finish("completed", {journal}); }
  }
  return ctx.finish("turn_limit", {journal});
}
