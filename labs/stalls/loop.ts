import {readFileSync} from "node:fs";

type Entry = {note: string; done?: boolean; progress: boolean; loop: boolean; speaker: string};
type Scenario = {id: string; input: {max_stalls: number; ledger: Entry[]}};

function run({id, input}: Scenario) {
  const events: {kind: string; detail: string}[] = [];
  let stalls = 0, restarts = 0, sent = 0;
  for (const [index, entry] of input.ledger.entries()) {
    events.push({kind: "assess", detail: `第 ${index + 1} 次评估：${entry.note}。`});
    if (entry.done) {
      events.push({kind: "finish", detail: `任务已完成，停滞计数保持 ${stalls}。`});
      return {id, events, result: `重规划 ${restarts} 次，派发 ${sent} 次，停滞计数 ${stalls}`};
    }
    stalls = !entry.progress || entry.loop ? stalls + 1 : Math.max(0, stalls - 1);
    events.push({kind: "score", detail: `停滞计数变为 ${stalls}。`});
    if (stalls >= input.max_stalls) {
      restarts++;
      events.push({kind: "update", detail: "更新事实与计划，跳过本轮派发。"});
      events.push({kind: "restart", detail: "重置成员，广播新计划，再次评估。"});
    } else {
      sent++;
      events.push({kind: "dispatch", detail: `交给${entry.speaker}继续核查。`});
    }
  }
  throw new Error("Progress ledger exhausted before completion");
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8").replace(/^\uFEFF/, ""));
process.stdout.write(JSON.stringify(cases.map(run)));
