import {readFileSync} from "node:fs";

type Scenario = {id: string; input: {max_turns: number; steps: ({to: string} | {answer: string})[]}};
const routes = new Map([["前台", "账务"], ["账务", "复核"]]);

function run({id, input}: Scenario) {
  const events: {kind: string; detail: string}[] = [];
  let active = "前台";
  for (let i = 0; i < input.max_turns; i++) {
    const step = input.steps[i];
    events.push({kind: "request", detail: `第 ${i + 1} 次模型请求，由${active}发起。`});
    if ("answer" in step) {
      const result = `${active}答复：${step.answer}`;
      events.push({kind: "answer", detail: result});
      return {id, events, result};
    }
    if (routes.get(active) !== step.to) throw new Error(`没有从${active}到${step.to}的交接`);
    events.push({kind: "handoff", detail: `${active}把申请交给${step.to}。`});
    active = step.to;
  }
  events.push({kind: "limit", detail: `共享轮次已用完，未向${active}发起下一次请求。`});
  return {id, events, result: "MaxTurnsExceeded，未取得最终答复"};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8").replace(/^\uFEFF/, ""));
process.stdout.write(JSON.stringify(cases.map(run)));
