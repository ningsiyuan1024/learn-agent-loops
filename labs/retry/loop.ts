import {readFileSync} from "node:fs";

type Call = {tool: "pack" | "quote"; qty: number | string};
type Scenario = {id: string; input: {retries: number; calls: Call[]}};

function run({id, input}: Scenario) {
  const attempts = new Map<string, number>();
  const events: {kind: string; detail: string}[] = [];
  const effects: string[] = [];

  for (const [index, {tool, qty}] of input.calls.entries()) {
    events.push({kind: "request", detail: `第 ${index + 1} 轮，模型请求 ${tool}(qty=${JSON.stringify(qty)})。`});
    const value = typeof qty === "string" && /^[0-9]+$/.test(qty) ? Number(qty) : qty;
    if (!Number.isInteger(value)) {
      const prior = attempts.get(tool) ?? 0;
      if (prior >= input.retries) {
        events.push({kind: "abort", detail: `${tool} 已用完重试次数，终止运行。`});
        return {id, events, result: "UnexpectedModelBehavior"};
      }
      attempts.set(tool, prior + 1);
      events.push({kind: "retry", detail: `${tool} 第 ${prior + 1} 次校验失败，反馈给模型，工具未执行。`});
      continue;
    }

    attempts.delete(tool);
    effects.push(`${tool}(${value})`);
    events.push({kind: "execute", detail: `${tool} 收到整数 ${value}，执行成功，清除本工具的失败计数。`});
  }

  events.push({kind: "answer", detail: "模型返回文本，结束运行。"});
  return {id, events, result: "实际执行：" + effects.join("、")};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(run)));
