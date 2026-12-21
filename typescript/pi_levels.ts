// The small teaching loops share only the fixture IO with the full experiment.
import {readFileSync} from "node:fs";
import {makeContext, type Context, type Result, type Case} from "./core.ts";
import {run as faithful} from "./pi.ts";

async function minimal(ctx: Context): Promise<Result> {
  while (true) {
    const calls = (await ctx.ask()).calls ?? [];
    if (!calls.length) return ctx.finish("completed");
    for (const call of calls) await ctx.tool(call);
  }
}

async function structured(ctx: Context): Promise<Result> {
  const steering = (ctx.config.steering ??= []) as string[];
  const follow = (ctx.config.follow_up ??= []) as string[];
  while (true) {
    while (true) {
      if (steering.length) ctx.append("user", steering.shift()!);
      const response = await ctx.ask();
      if (["error", "aborted"].includes(response.stop ?? "")) return ctx.finish("interrupted");
      const calls = response.calls ?? [];
      for (const call of calls) await ctx.tool(call);
      if (!calls.length && !steering.length) break;
    }
    if (!follow.length) return ctx.finish("completed");
    ctx.append("user", follow.shift()!);
  }
}

const loops = {minimal, structured, faithful};
const input: {level: keyof typeof loops; scenario: Case}[] = JSON.parse(readFileSync(0, "utf8"));
const results = [];
for (const {level, scenario} of input) results.push(await loops[level](makeContext(scenario)));
process.stdout.write(JSON.stringify(results));
