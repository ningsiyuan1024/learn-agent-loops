import {readFileSync} from "node:fs";

type Decision = ({invalid: true} | {tool: "lookup"; key: string} | {tool: "finish"}) & {after?: string};
type Scenario = {
  id: string;
  input: {max_iters: number; decisions: Decision[]; orders: Record<string, string>};
};
type Observation = {tool: "lookup" | "finish"; observation: string};

function run({id, input}: Scenario) {
  const trajectory: Observation[] = [];
  const events: {kind: string; detail: string}[] = [];
  const emit = (kind: string, detail: string) => events.push({kind, detail});

  let i = 0;
  for (; i < input.max_iters; i++) {
    const action = input.decisions[i];
    const previous = trajectory.at(-1)?.observation ?? "无";
    emit("predict", `第 ${i + 1} 轮，上一条观察为「${previous}」。`);
    if (action.after !== undefined && action.after !== previous) {
      throw new Error("剧本要求的上一条观察未到达");
    }
    if ("invalid" in action) {
      emit("invalid", "模型选择未通过校验，本轮没有工具调用或观察。");
      break;
    }
    const {tool} = action;
    let observation: string;
    if (tool === "finish") {
      observation = "Completed.";
      emit("finish", "finish 返回 Completed.，写入轨迹后停止选工具。");
    } else if (tool === "lookup") {
      const {key} = action;
      emit("lookup", `查询订单 ${key} 的配送状态。`);
      if (Object.hasOwn(input.orders, key)) {
        observation = input.orders[key];
        emit("observe", observation);
      } else {
        observation = `查询失败，未找到订单 ${key}`;
        emit("error", observation);
      }
    } else {
      throw new Error("未定义的剧本工具");
    }
    trajectory.push({tool, observation});
    if (tool === "finish") break;
  }
  if (i === input.max_iters) emit("limit", "已用完选工具的轮次。");

  emit("extract", `提取器读取 ${trajectory.length} 条观察，生成最终答复。`);
  const facts = trajectory.filter(item => item.tool === "lookup").map(item => item.observation);
  return {id, events, result: facts.join("；") || "暂无订单信息"};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(run)));
