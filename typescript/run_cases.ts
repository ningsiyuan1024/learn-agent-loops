import {readFileSync} from "node:fs";
import {makeContext, type Case} from "./core.ts";
import {LOOPS} from "./registry.ts";
const cases = JSON.parse(readFileSync(new URL("../fixtures/scenarios.json", import.meta.url), "utf8")) as Case[];
const results = [];
for (const scenario of cases) results.push({id: scenario.id, name: scenario.name, result: await LOOPS[scenario.id](makeContext(scenario))});
process.stdout.write(JSON.stringify(results));
