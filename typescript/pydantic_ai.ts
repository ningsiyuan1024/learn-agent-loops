// Pydantic AI control contract; intentionally one small injected output schema.
import {Context, type Result} from "./core.ts";
export async function run(ctx: Context): Promise<Result> {
  let outputRetries = 0; const toolRetries: Record<string, number> = {};
  for (let turn = 0; turn < Number(ctx.config.max_turns ?? 12); turn++) {
    const response = await ctx.ask(), calls = response.calls ?? [];
    for (const call of calls) {
      const result = await ctx.tool(call);
      if (result.error) {
        toolRetries[call.name] = (toolRetries[call.name] ?? 0) + 1;
        if (toolRetries[call.name] > Number(ctx.config.tool_retries ?? 1)) return ctx.finish("tool_retry_limit");
      } else toolRetries[call.name] = 0;
    }
    if (calls.length) continue;
    const value = response.value as Record<string, unknown> | null | undefined;
    const valid = !!value && !Array.isArray(value) && typeof value.answer === "number";
    ctx.emit("output.validated", {valid});
    if (valid) return ctx.finish("completed", {output: value});
    outputRetries++;
    if (outputRetries > Number(ctx.config.output_retries ?? 2)) return ctx.finish("output_retry_limit");
    ctx.append("user", "OUTPUT_VALIDATION: expected {answer: number}"); ctx.emit("output.retry", {attempt: outputRetries});
  }
  return ctx.finish("turn_limit");
}
