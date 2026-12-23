import {readFileSync} from "node:fs";

type Layer = Record<string, [string, number][]>;
type Scenario = {id: string; input: {width: number; levels: Layer[]}};

function solve({id, input}: Scenario) {
  let beam = [""];
  const events: {kind: string; detail: string}[] = [];
  for (const [depth, layer] of input.levels.entries()) {
    const proposals = beam.flatMap(parent => layer[parent || "入口"].map(([label, value]) => ({
      path: parent ? parent + "/" + label : label, value,
    })));
    events.push({kind: "expand", detail: `第 ${depth + 1} 层展开 ${beam.length} 条路径，生成 ${proposals.length} 个候选。`});

    const seen = new Set<string>();
    for (const candidate of proposals) {
      if (seen.has(candidate.path)) candidate.value = 0;
      seen.add(candidate.path);
    }
    const scores = proposals.map(({path, value}) => `${path}（${value}）`).join("、");
    events.push({kind: "score", detail: `按生成顺序评分：${scores}。`});

    beam = proposals.sort((a, b) => b.value - a.value).slice(0, input.width).map(c => c.path);
    events.push({kind: "keep", detail: `本层保留：${beam.join("、")}。`});
  }
  return {id, events, result: beam.join("、")};
}

const cases: Scenario[] = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(solve)));
