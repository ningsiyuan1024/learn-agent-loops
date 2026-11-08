// AG2 current Network, not Classic GroupChat: typed envelopes and channel state.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  const participants = ctx.config.participants as string[] ?? ["main", "worker"];
  ctx.agent = String(ctx.config.initial_speaker ?? participants[0]);
  const variables = {...(ctx.config.context as Record<string, unknown> ?? {})};
  const envelopes: {sender: string; text: string; turn: number}[] = []; let turns = 0;
  for (let step = 0; step < Number(ctx.config.max_steps ?? 24); step++) {
    const response = await ctx.ask(), sender = String(response.speaker ?? ctx.agent);
    if (!participants.includes(sender) || (response.kind !== "context_update" && sender !== ctx.agent)) { ctx.emit("protocol.rejected", {sender}); return ctx.finish("protocol_error", {envelopes}); }
    if (response.kind === "context_update") { Object.assign(variables, response.value); ctx.emit("channel.context", {context: {...variables}}); continue; }
    turns++; Object.assign(variables, response.context_updates ?? {}); envelopes.push({sender, text: response.text ?? "", turn: turns}); ctx.emit("envelope.accepted", {sender, turn: turns});
    for (const call of response.calls ?? []) await ctx.tool(call);
    if (response.kind === "finish") return ctx.finish("completed", {envelopes, context: variables});
    if (turns >= Number(ctx.config.max_turns ?? 12)) return ctx.finish("turn_limit", {envelopes, context: variables});
    const target = response.target ?? (ctx.config.route_key ? variables[String(ctx.config.route_key)] as string : undefined);
    if (target) {
      if (!participants.includes(target)) return ctx.finish("protocol_error", {envelopes});
      ctx.emit("channel.route", {source: ctx.agent, target}); ctx.agent = target;
    } else if (!response.calls?.length) return ctx.finish("completed", {envelopes, context: variables});
  }
  return ctx.finish("step_limit", {envelopes, context: variables});
}
