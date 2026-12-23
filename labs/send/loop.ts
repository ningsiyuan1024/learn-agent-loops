import {readFileSync} from "node:fs";

type Batch = {jobs: string[]; finish: number[]};
type Scenario = {id: string; input: {reducer: "append" | "last"; batches: Batch[]}};
type Step = {kind: string; detail: string};

function display(items: string[]): string {
  return items.join("、") || "空";
}

function run({id, input}: Scenario) {
  const {reducer, batches} = input;
  if (reducer !== "append" && reducer !== "last") throw new Error("unknown reducer");
  let reports: string[] = [];
  const events: Step[] = [];

  for (const [wave, {jobs, finish}] of batches.entries()) {
    if (finish.length !== jobs.length || new Set(finish).size !== jobs.length ||
        finish.some(i => !Number.isInteger(i) || i < 0 || i >= jobs.length)) {
      throw new Error("finish must be a permutation of job indices");
    }
    const packets = jobs.map(item => ({item, snapshot: [...reports]}));
    events.push({kind: "send", detail: `第 ${wave + 1} 批派发 ${packets.length} 个核查任务。`});
    if (!packets.length) {
      events.push({kind: "idle", detail: "没有核查任务，汇总节点未触发。"});
      break;
    }

    const pending: string[][] = [];
    for (const index of finish) {
      const {item, snapshot} = packets[index];
      pending[index] = [item];
      events.push({kind: "finish", detail: `任务 ${index} 核查完${item}，派发时的清单为「${display(snapshot)}」。`});
    }

    events.push({kind: "barrier", detail: `本批收到 ${pending.length} 份写入，按派发序号提交。`});
    if (reducer === "last" && pending.length > 1) {
      events.push({kind: "conflict", detail: "LastValue 同一步收到多份写入，更新失败。"});
      return {id, events, result: "InvalidUpdateError，未进入本批汇总"};
    }
    reports = reducer === "append" ? reports.concat(...pending) : pending[0];
    events.push({kind: "join", detail: `下一步只汇总一次，清单为「${display(reports)}」。`});
  }
  return {id, events, result: `最终清单为「${display(reports)}」`};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8").replace(/^\uFEFF/, ""));
process.stdout.write(JSON.stringify(cases.map(run)));
