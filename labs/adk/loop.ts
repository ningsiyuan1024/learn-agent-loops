import {readFileSync} from "node:fs";

type Output = {text: string; escalate?: boolean; pause?: boolean};
type Scenario = {
  id: string;
  input: {
    max_iterations: number;
    agents: {name: string; events: Output[]}[];
    resume?: {times_looped: number; current_sub_agent: string};
  };
};

function run({id, input}: Scenario) {
  const events: {kind: string; detail: string}[] = [];
  let saved = input.resume;
  let start = Math.max(0, input.agents.findIndex(a => a.name === saved?.current_sub_agent));
  let escalated = false;

  for (let round = saved?.times_looped ?? 0; round < input.max_iterations && !escalated; round++) {
    for (const agent of input.agents.slice(start)) {
      if (!saved) events.push({kind: "cursor", detail: `第 ${round + 1} 轮，记录当前子 Agent「${agent.name}」。`});
      saved = undefined;
      let paused = false;
      for (const item of agent.events) {
        const kind = item.escalate ? "signal" : item.pause ? "pending" : "message";
        events.push({kind, detail: `${agent.name}：${item.text}`});
        escalated ||= !!item.escalate;
        paused ||= !!item.pause;
      }
      if (paused) return {id, events, result: "暂停，保留当前进度"};
      if (escalated) break;
    }
    start = 0;
    events.push({kind: "reset", detail: "清除子 Agent 的运行状态。"});
  }
  events.push({kind: "end", detail: "记录 LoopAgent 结束事件。"});
  return {id, events, result: escalated ? "子 Agent 请求退出" : "达到轮次上限"};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(run)));
