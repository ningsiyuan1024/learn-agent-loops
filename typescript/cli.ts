import {readFileSync} from "node:fs";
import {parseArgs} from "node:util";
import {makeContext, type Case} from "./core.ts";
import {LOOPS} from "./registry.ts";
const {values, positionals} = parseArgs({allowPositionals: true, options: {
  case: {type: "string", default: "repair"}, all: {type: "boolean"}, list: {type: "boolean"}, json: {type: "boolean"},
}});
const cases = JSON.parse(readFileSync(new URL("../fixtures/scenarios.json", import.meta.url), "utf8")) as Case[];
if (values.list) {
  for (const id of Object.keys(LOOPS)) console.log(`${id}: ${cases.filter(c => c.id === id).map(c => c.name).join(", ")}`);
} else {
  const targets = values.all ? Object.keys(LOOPS) : [positionals[0] ?? "pi"];
  const results = [];
  for (const id of targets) {
    const scenario = cases.find(c => c.id === id && c.name === values.case);
    if (!scenario || !LOOPS[id]) throw new Error(`Unknown loop/case ${id}/${values.case}; use --list`);
    const result = await LOOPS[id](makeContext(scenario)); results.push({id, case: scenario.name, result});
    if (!values.json) {
      console.log(`\n${id} / ${scenario.name} [offline scripted model]`);
      for (const [index, event] of result.events.entries()) {
        const {type, ...data} = event;
        console.log(`  ${String(index + 1).padStart(2, "0")} ${type.padEnd(25)} ${JSON.stringify(data)}`);
      }
      console.log(`  => ${result.reason} | model requests=${result.requests.length} | tool effects=${result.effects.length}`);
    }
  }
  if (values.json) console.log(JSON.stringify(results, null, 2));
}
