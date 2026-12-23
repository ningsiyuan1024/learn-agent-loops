import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {readFile} from "node:fs/promises";
import {stripTypeScriptTypes} from "node:module";
import {join} from "node:path";

const commit = "1e1b3211681e29995da2f3ed3fa7216c68f4484e";
const root = `https://raw.githubusercontent.com/vercel/ai/${commit}/packages/ai/src/generate-text`;
const blobs = {
  "is-tool-execution-allowed-finish-reason.ts": "ac2f07ffe2e1ea9dee8592c80fdff6e950a8043c",
  "stop-condition.ts": "c4d85d335e9091d222ddaa7703d9ec51cd4853c4",
  "execute-tools.ts": "6f68be1751acac73c07f3012cd924cf848537565",
  "stopped-by.ts": "ce88e70158ba1e872cf5b8232fc7f1308ffe5a65"
};
const directory = process.argv[2];

async function source(file) {
  let bytes;
  if (directory) {
    bytes = await readFile(join(directory, file));
  } else {
    const response = await fetch(`${root}/${file}`, {signal: AbortSignal.timeout(30000)});
    if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
    bytes = Buffer.from(await response.arrayBuffer());
  }
  const sha = createHash("sha1").update(`blob ${bytes.length}\0`).update(bytes).digest("hex");
  assert.equal(sha, blobs[file], `Git blob mismatch: ${file}`);
  const lines = bytes.toString("utf8").split("\n");
  // Only hasUnansweredToolCalls is needed from execute-tools.ts (lines 15–32).
  const selected = file === "execute-tools.ts" ? lines.slice(14, 32) : lines;
  return selected.filter(line => !line.startsWith("import ")).join("\n");
}

const parts = await Promise.all(Object.keys(blobs).map(source));
const js = stripTypeScriptTypes(parts.join("\n"));
const {decideNextStep, isStepCount, hasToolCall} = await import(
  "data:text/javascript;base64," + Buffer.from(js).toString("base64")
);

async function reference({id, input}) {
  const steps = [];
  let checks = 0;
  const rules = input.stopWhen ?? [{stepCount: 1}];
  const predicates = rules.map(rule => {
    const check = "stepCount" in rule ? isStepCount(rule.stepCount) : hasToolCall(rule.toolName);
    return options => {
      checks++;
      return check(options);
    };
  });
  for (const step of input.steps) {
    const toolCalls = (step.calls ?? []).map(c => ({toolName: c.name, toolCallId: c.id}));
    const outputs = (step.outputs ?? []).map(toolCallId => ({toolCallId}));
    const content = step.approval ? [{type: "tool-approval-request"}] : [];
    steps.push({finishReason: step.finish, toolCalls, content});
    const stop = await decideNextStep(steps, toolCalls, outputs, [], [], new Map(), undefined, predicates);
    if (stop) return {id, result: stop[0], steps: steps.length, checks};
  }
  throw new Error(`${id}: upstream helper requested another step after script exhaustion`);
}

const cwd = new URL("./", import.meta.url);
const cases = JSON.parse(await readFile(new URL("cases.json", cwd), "utf8"))
  .map(({id, input}) => ({id, input}));
assert.ok(cases.length, "No cases to compare");
const expected = await Promise.all(cases.map(reference));
for (const [command, file] of [[process.env.PYTHON || "python", "loop.py"], [process.execPath, "loop.ts"]]) {
  const rows = JSON.parse(execFileSync(command, [file], {
    cwd, input: JSON.stringify(cases), encoding: "utf8", timeout: 30000,
  }));
  const observed = rows.map(({id, result, events}) => ({
    id, result,
    steps: events.filter(e => e.kind === "step").length,
    checks: events.filter(e => e.kind === "check").length,
  }));
  assert.deepEqual(observed, expected);
  console.log(`PASS ${file} vs vercel/ai@${commit} decideNextStep`, observed);
}
