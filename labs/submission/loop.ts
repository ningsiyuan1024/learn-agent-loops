import {readFileSync} from "node:fs";

type Action = {output: string; returncode: number};
type Scenario = {id: string; input: {step_limit: number; steps: Action[][]}};
const marker = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT";

function run({id, input}: Scenario) {
  const events: {kind: string; detail: string}[] = [];
  const emit = (kind: string, detail: string) => events.push({kind, detail});
  let count = 0;
  while (true) {
    if (input.step_limit > 0 && count >= input.step_limit) {
      emit("limit", `已请求 ${count} 次，在下一次查询前触发步数上限。`);
      return {id, events, result: "LimitsExceeded"};
    }
    if (count === input.steps.length) throw new Error("剧本耗尽，未提交且未触发上限");
    const actions = input.steps[count++];
    emit("query", `第 ${count} 次请求返回 ${actions.length} 个动作。`);
    for (const [index, {output, returncode}] of actions.entries()) {
      const text = output.replace(/^[\p{White_Space}\x1c-\x1f]+/u, "");
      const end = /\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/.exec(text);
      const first = text.slice(0, end?.index).replace(/[\p{White_Space}\x1c-\x1f]+$/u, "");
      emit("action", `动作 ${index + 1} 的退出码为 ${returncode}，首行为「${first}」。`);
      if (first === marker && returncode === 0) {
        emit("submit", "环境触发 Submitted，立即写入退出消息，跳过本批剩余动作。");
        const body = end ? text.slice(end.index + end[0].length) : "";
        return {id, events, result: "Submitted · " + body};
      }
    }
    emit("observe", `本批 ${actions.length} 份输出交给观察格式化器。`);
  }
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(run)));
