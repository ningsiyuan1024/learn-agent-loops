// Gate-controlled concurrency and JSON checkpoint recovery. No provider SDKs.
import assert from "node:assert/strict";
import {test} from "node:test";
import {Context, ScriptedModel, makeContext, type Call, type Case, type Event, type Message} from "../typescript/core.ts";
import {LOOPS} from "../typescript/registry.ts";
globalThis.fetch = async () => { throw new Error("NETWORK_DISABLED"); };
const call = (name = "echo", id = "a", args: Record<string, unknown> = {text: "ok"}): Call => ({id, name, args});
const context = (data: Omit<Case, "id" | "name">): Context => makeContext({id: "test", name: "test", ...data});
const copy = <T>(value: T): T => JSON.parse(JSON.stringify(value)) as T;

test("pi truncated read sends recovery instructions without executing", async () => {
  const result = await LOOPS.pi(context({script: [
    {stop: "length", calls: [call("read", "r", {path: "example"})]}, {text: "ok"}]}));
  assert.deepEqual(result.effects, []);
  const message = result.requests[1].messages.at(-1);
  assert.deepEqual(message, result.messages.at(-2));
  assert.deepEqual(message, {role: "tool", id: "r", name: "read", error: true,
    content: 'Tool call "read" was not executed: the response hit the output token limit, so its arguments may be truncated. Re-issue the tool call with complete arguments.'});
});

test("pi follow-up enters only after natural completion", async () => {
  for (const mode of [undefined, "one-at-a-time", "all"]) {
    const config = {follow_up: ["a", "b"], ...(mode ? {follow_up_mode: mode} : {})};
    const result = await LOOPS.pi(context({prompt: "task", config, script: Array(3).fill({text: "ok"})}));
    const users = result.requests.map(r => r.messages.filter(m => m.role === "user").map(m => m.content));
    const middle = mode === "all" ? [] : [["task", "a"]];
    assert.deepEqual(users, [["task"], ...middle, ["task", "a", "b"]]);
    assert.equal(result.reason, "completed");
  }
});

test("pi steering admission per request", async () => {
  const first = ["task", "steer-1"], both = [...first, "steer-2"];
  for (const mode of [undefined, "one-at-a-time", "all"]) {
    const config = {steering: ["steer-1", "steer-2"], ...(mode ? {steering_mode: mode} : {})};
    const ctx = context({prompt: "task", config, script: [{text: "first"}, {text: "second"}]});
    const done = await LOOPS.pi(ctx);
    const users = done.requests.map(r => r.messages.filter(m => m.role === "user").map(m => m.content));
    assert.deepEqual(users, mode === "all" ? [both] : [first, both], mode ?? "default");
    assert.equal(done.reason, "completed");
  }
});
test("pi steering all takes a snapshot", async () => {
  const ctx = context({config: {steering: ["a", "b"], steering_mode: "all"},
    script: [{text: "first"}, {text: "second"}]});
  ctx.onEvent = (e, current) => {
    if (e.type === "steering" && e.text === "a") (current.config.steering as string[]).push("late");
  };
  const done = await LOOPS.pi(ctx);
  assert.deepEqual(done.requests.map(r => r.messages.slice(1).map(m => m.content)),
    [["a", "b"], ["a", "b", "first", "late"]]);
});
test("pi steering keeps pending messages on end", async () => {
  const ctx = context({config: {steering: ["a", "b", "c"], end_after_turn: true}, script: [{text: "first"}]});
  const done = await LOOPS.pi(ctx);
  assert.equal(done.reason, "hook_end");
  assert.deepEqual(done.steering_remaining, ["b", "c"]);
});
test("pi parallel completion vs transcript ordering and whole-batch steering", {timeout: 2000}, async () => {
  const ctx = context({script: [{calls: [call("echo", "a", {text: "A", gate: "hold"}), call("echo", "b", {text: "B"})]}, {text: "done"}]});
  const hookRoles: string[][] = [];
  ctx.onEvent = (e, current) => {
    if (e.type === "tool.start" && e.id === "a") (current.config.steering as string[]).push("adjust");
    if (e.type === "tool.end" && e.id === "b") { assert(!current.messages.some(m => m.content === "adjust")); current.world.gate("hold").open(); }
    if (e.type === "finish_turn") hookRoles.push(current.messages.map(m => m.role));
  };
  const done = await LOOPS.pi(ctx);
  assert.deepEqual(done.events.filter(e => e.type === "tool.end").map(e => e.id), ["b", "a"]);
  assert.deepEqual(done.messages.filter(m => m.role === "tool").map(m => m.id), ["a", "b"]);
  assert.deepEqual(hookRoles[0], ["user", "assistant", "tool", "tool"]);
  assert(JSON.stringify(done.requests[1]).includes("adjust"));
});
test("pi sequential declaration overrides parallel default", async () => {
  const ctx = context({script: [{calls: [call(), call("add", "b", {a: 2, b: 3})]}, {text: "done"}], config: {sequential_tools: ["add"]}});
  const done = await LOOPS.pi(ctx);
  assert.deepEqual(done.events.filter(e => e.type.startsWith("tool.")).map(e => [e.type, e.id]), [["tool.start", "a"], ["tool.end", "a"], ["tool.start", "b"], ["tool.end", "b"]]);
});
test("cancel at model boundary has no side effects", async () => {
  for (const id of ["pi", "claude_code", "codex", "opencode"]) {
    const ctx = context({script: [{calls: [call("write", "a", {path: "x", text: "bad"})]}]});
    ctx.onEvent = (e, current) => { if (e.type === "model.response") current.cancelled = true; };
    const done = await LOOPS[id](ctx); assert.equal(done.reason, "cancelled", id); assert.deepEqual(done.effects, []);
  }
});
test("pi cancel between tools keeps paired results and prevents later effect", async () => {
  const ctx = context({script: [{calls: [call(), call("write", "b", {path: "x", text: "bad"})]}], config: {parallel: false}});
  ctx.onEvent = (e, c) => { if (e.type === "tool.end") c.cancelled = true; };
  const done = await LOOPS.pi(ctx); assert.equal(done.reason, "cancelled");
  assert.deepEqual(done.effects.map(c => c.name), ["echo"]);
  assert.deepEqual(done.messages.filter(m => m.role === "tool").map(m => m.id), ["a", "b"]);
});
test("SDK serialized approval resumes only pending work", async () => {
  const first = context({script: [{calls: [call(), call("write", "b", {path: "x", text: "ok"})]}], config: {approval_tools: ["write"]}});
  const paused = await LOOPS.openai_agents(first); assert.equal(paused.reason, "approval_required");
  const second = new Context(new ScriptedModel([{text: "done"}]), first.world, {resume: copy(paused.snapshot), approval_tools: ["write"], approval_decision: "allow"});
  const done = await LOOPS.openai_agents(second);
  assert.deepEqual(done.effects.map(c => c.name), ["echo", "write"]); assert.equal(done.requests.length, 1);
  assert.equal(done.requests[0].messages.at(-1)!.id, "b");
});
test("Aider cancellation before direct edit preserves file", async () => {
  const ctx = context({script: [{kind: "patch", value: {path: "x", old: "bad", new: "good"}}], files: {x: "bad"}});
  ctx.onEvent = (e, c) => { if (e.type === "model.response") c.cancelled = true; };
  const done = await LOOPS.aider(ctx); assert.equal(done.reason, "cancelled"); assert.equal(done.files.x, "bad");
});
test("LangGraph checkpoint resumes at tools without resampling", async () => {
  const first = context({script: [{calls: [call()]}], config: {interrupt_before: ["tools"]}});
  const paused = await LOOPS.langgraph(first);
  const second = new Context(new ScriptedModel([{text: "done"}]), first.world, {resume: copy(paused.snapshot)});
  const done = await LOOPS.langgraph(second);
  assert.equal(done.requests.length, 1); assert.deepEqual(done.effects.map(c => c.name), ["echo"]);
  assert.deepEqual(done.events[0], {type: "graph.node", node: "tools"});
});
test("Mastra resume after signal drain preserves continuation", async () => {
  const first = context({script: [{text: "done?"}], config: {signals: ["queued"], pause_before: "complete"}});
  const paused = await LOOPS.mastra(first);
  const second = new Context(new ScriptedModel([{text: "done"}]), first.world, {resume: copy(paused.snapshot)});
  const done = await LOOPS.mastra(second);
  assert.equal(done.reason, "completed"); assert.equal(done.requests.length, 1); assert(JSON.stringify(done.requests[0]).includes("queued"));
});
test("OpenHands resumes unmatched action before new sampling", async () => {
  const first = context({script: [{calls: [call()]}], config: {confirmation: "ask"}});
  const paused = await LOOPS.openhands(first);
  const second = new Context(new ScriptedModel([{text: "done"}]), first.world, {pending_actions: copy(paused.pending_actions)});
  second.messages = copy(paused.messages);
  const done = await LOOPS.openhands(second);
  assert.deepEqual(done.effects.map(c => c.name), ["echo"]); assert.equal(done.requests.length, 1); assert.equal(done.events[0].type, "actions.resume");
});
test("RLM recursive environments isolate variables", async () => {
  const ctx = context({script: [{code_ts: "x = 'parent'; child = await llm_query('child'); answer.content = {parent: x, child}; answer.ready = true;"}, {code_ts: "x = 'child'; answer.content = x; answer.ready = true;"}], config: {max_depth: 2}});
  const done = await LOOPS.rlm(ctx); assert.deepEqual(done.answer, {parent: "parent", child: "child"}); assert(done.messages.length > 1);
});
test("LlamaIndex fan-in waits for all tool results", {timeout: 2000}, async () => {
  const ctx = context({script: [{calls: [call("echo", "a", {gate: "hold", text: "A"}), call("echo", "b", {text: "B"})]}, {text: "done"}]});
  ctx.onEvent = (e, c) => { if (e.type === "tool.end" && e.id === "b") { assert.equal(c.model.requests.length, 1); c.world.gate("hold").open(); } };
  const done = await LOOPS.llamaindex(ctx); assert.equal(done.requests[1].messages.filter(m => m.role === "tool").length, 2);
});
test("ADK fast successor runs before gated sibling finishes", {timeout: 2000}, async () => {
  const ctx = context({script: [], config: {start: "start", nodes: {start: "pass", slow: "pass", fast: "pass", after: "pass"}, edges: [{from: "start", to: "slow"}, {from: "start", to: "fast"}, {from: "fast", to: "after"}], node_gates: {slow: "hold"}}});
  ctx.onEvent = (e, c) => { if (e.type === "node.start" && e.node === "after") { assert(!c.events.some(x => x.type === "node.done" && x.node === "slow")); c.world.gate("hold").open(); } };
  assert.equal((await LOOPS.google_adk(ctx)).reason, "completed");
});
test("ADK limit settles tasks before terminal return", {timeout: 2000}, async () => {
  const ctx = context({script: [], config: {start: "start", nodes: {start: "pass", a: "pass", b: "pass"}, edges: [{from: "start", to: "a"}, {from: "start", to: "b"}], max_nodes: 2, node_gates: {a: "hold"}}});
  const done = await LOOPS.google_adk(ctx); assert.equal(done.reason, "node_limit");
  const before = copy(ctx.events); ctx.world.gate("hold").open(); await Promise.resolve(); assert.deepEqual(ctx.events, before);
});
test("LlamaIndex event limit settles blocked tools", {timeout: 2000}, async () => {
  const ctx = context({script: [{calls: [call("echo", "a", {gate: "hold"})]}], config: {max_events: 1}});
  const done = await LOOPS.llamaindex(ctx); assert.equal(done.reason, "event_limit"); assert.deepEqual(done.effects, []);
});
test("finite mock script exhaustion fails explicitly", async () => {
  await assert.rejects(LOOPS.pi(context({script: []})), /MODEL_SCRIPT_EXHAUSTED/);
});
