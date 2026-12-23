import {readFileSync} from "node:fs";

type Rule = {stepCount: number} | {toolName: string};
type Step = {
  finish: "tool-calls" | "stop" | "length" | "content-filter" | "error" | "interrupted";
  calls?: {id: string; name: string}[];
  outputs?: string[];
  approval?: boolean;
};
type Scenario = {id: string; input: {stopWhen?: Rule[]; steps: Step[]}};
type Reason = "model" | "approval" | "tool-without-execute" | "stop-condition";

function replay({id, input}: Scenario) {
  const events: {kind: string; detail: string}[] = [];
  const rules = input.stopWhen ?? [{stepCount: 1}];
  const emit = (kind: string, detail: string) => events.push({kind, detail});
  function stop(result: Reason) {
    emit("stop", `循环结束，stoppedBy = ${result}。`);
    return {id, events, result};
  }

  for (const [index, step] of input.steps.entries()) {
    const {finish, calls = [], outputs = []} = step;
    const number = index + 1;
    emit("step", `第 ${number} 轮，模型返回 ${finish}。`);
    if (finish === "interrupted") return stop("model");

    const answered = new Set(outputs);
    const pending = calls.map(c => c.id).filter(key => !answered.has(key));
    if (pending.length) {
      emit("pending", `尚未收到调用 ${pending.join("、")} 的结果。`);
      if (finish !== "stop" && finish !== "tool-calls") return stop("model");
      return stop(step.approval ? "approval" : "tool-without-execute");
    }
    if (!calls.length && !outputs.length) {
      emit("idle", "没有工具调用或结果，也没有其他续跑信号。");
      return stop("model");
    }

    emit("ready", `已收到调用 ${outputs.join("、")} 的结果，可以判断是否续跑。`);
    const hits = rules.map(rule => {
      const label = "stepCount" in rule
        ? `isStepCount(${rule.stepCount})` : `hasToolCall("${rule.toolName}")`;
      const hit = "stepCount" in rule
        ? number === rule.stepCount : calls.some(c => c.name === rule.toolName);
      emit("check", `${label} ${hit ? "命中" : "未命中"}。`);
      return hit;
    });
    if (hits.some(Boolean)) return stop("stop-condition");
    emit("continue", "没有满足停止条件，再请求一次模型。");
  }
  throw new Error(`${id}: 模型剧本已耗尽，循环仍需要下一轮`);
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(replay)));
