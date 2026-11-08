// Shared IO primitives; each loop owns its control flow and stopping decisions.
import {createContext, isContext, runInContext} from "node:vm";
export type Call = { id: string; name: string; args?: Record<string, unknown> };
export type Turn = {
  text?: string; calls?: Call[]; raise?: string; stop?: string; kind?: string;
  target?: string; value?: unknown; patch?: string; code_py?: string; code_ts?: string;
  action?: string; route?: string; memory?: Record<string, string>; accept?: boolean;
  context?: string; final?: boolean; [key: string]: unknown;
};
export type Message = { role: string; content: unknown; [key: string]: unknown };
export type Event = { type: string; [key: string]: unknown };
export type Result = {
  reason: string; messages: Message[]; events: Event[]; effects: Call[];
  files: Record<string, string>; memory: Record<string, string>;
  requests: { agent: string; messages: Message[] }[]; [key: string]: unknown;
};
export type Config = Record<string, unknown>;
export type Case = { id: string; name: string; script: Turn[]; prompt?: string;
  files?: Record<string, string>; memory?: Record<string, string>; config?: Config;
  expect?: Record<string, unknown> };

export class ModelFailure extends Error {}
export class ScriptedModel {
  script: Turn[];
  requests: { agent: string; messages: Message[] }[] = [];
  cursor = 0;
  constructor(script: Turn[]) { this.script = structuredClone(script); }
  async respond(messages: Message[], agent = "main"): Promise<Turn> {
    this.requests.push({ agent, messages: structuredClone(messages) });
    if (this.cursor >= this.script.length) throw new Error("MODEL_SCRIPT_EXHAUSTED");
    const turn = structuredClone(this.script[this.cursor++]);
    if (turn.raise) throw new ModelFailure(turn.raise);
    return turn;
  }
}

export class Gate {
  promise: Promise<void>;
  open!: () => void;
  constructor() { this.promise = new Promise<void>(resolve => { this.open = resolve; }); }
}
export class World {
  files: Record<string, string>;
  memory: Record<string, string>;
  effects: Call[] = [];
  gates = new Map<string, Gate>();
  constructor(files: Record<string, string> = {}, memory: Record<string, string> = {}) {
    this.files = structuredClone(files); this.memory = structuredClone(memory);
  }
  gate(name: string): Gate {
    if (!this.gates.has(name)) this.gates.set(name, new Gate());
    return this.gates.get(name)!;
  }
  async execute(call: Call, cancelled: () => boolean = () => false): Promise<unknown> {
    const args = call.args ?? {}, name = call.name;
    if (args.gate) await this.gate(String(args.gate)).promise;
    if (cancelled()) throw new Error("CANCELLED");
    if (!["echo", "add", "read", "write", "test", "fail", "remember", "recall"].includes(name))
      throw new Error("UNKNOWN_TOOL");
    if (name === "add" && [args.a, args.b].some(x => typeof x !== "number"))
      throw new Error("INVALID_ARGUMENTS");
    if (["read", "write"].includes(name) && typeof args.path !== "string")
      throw new Error("INVALID_ARGUMENTS");
    this.effects.push(structuredClone(call));
    if (name === "echo") return args.text ?? "";
    if (name === "add") return (args.a as number) + (args.b as number);
    if (name === "read") {
      if (!Object.hasOwn(this.files, args.path as string)) throw new Error("FILE_NOT_FOUND");
      return this.files[args.path as string];
    }
    if (name === "write") { this.files[args.path as string] = args.text as string; return "written"; }
    if (name === "test") {
      const config = JSON.parse(this.files["calculator.json"]) as {operation: string};
      const answer = config.operation === "add" ? 2 + 3 : 2 - 3;
      return {passed: answer === 5, actual: answer, expected: 5};
    }
    if (name === "remember") { this.memory[args.key as string] = args.value as string; return "remembered"; }
    if (name === "recall") return this.memory[args.key as string] ?? "";
    throw new Error("TOOL_ERROR");
  }
}

export class Context {
  model: ScriptedModel; world: World; config: Config;
  messages: Message[] = []; events: Event[] = []; agent = "main"; cancelled = false;
  onEvent?: (event: Event, context: Context) => void;
  constructor(model: ScriptedModel, world: World, config: Config = {}) {
    this.model = model; this.world = world; this.config = config;
  }
  emit(type: string, data: Record<string, unknown> = {}): void {
    const event = {type, ...data}; this.events.push(structuredClone(event)); this.onEvent?.(event, this);
  }
  append(role: string, content: unknown, data: Record<string, unknown> = {}): void {
    this.messages.push({role, content: structuredClone(content), ...structuredClone(data)});
  }
  async ask(): Promise<Turn> {
    this.emit("model.request", {agent: this.agent});
    const turn = await this.model.respond(this.messages, this.agent);
    this.append("assistant", turn.text ?? "", {turn});
    this.emit("model.response", {agent: this.agent});
    return turn;
  }
  async tool(call: Call, persist = true): Promise<{id: string; value: unknown; error: boolean}> {
    this.emit("tool.start", {id: call.id, name: call.name});
    let result: {id: string; value: unknown; error: boolean};
    try { result = {id: call.id, value: await this.world.execute(call, () => this.cancelled), error: false}; }
    catch (error) { result = {id: call.id, value: (error as Error).message, error: true}; }
    this.emit("tool.end", result);
    if (persist) this.append("tool", result.value, {id: result.id, error: result.error});
    return result;
  }
  finish(reason: string, data: Record<string, unknown> = {}): Result {
    this.emit("run.end", {reason});
    return {reason, messages: structuredClone(this.messages), events: structuredClone(this.events),
      effects: structuredClone(this.world.effects), files: structuredClone(this.world.files),
      memory: structuredClone(this.world.memory), requests: structuredClone(this.model.requests), ...structuredClone(data)};
  }
}

export async function executeFixtureCode(code: string, bindings: Record<string, unknown>, namespace: Record<string, unknown> = {}): Promise<unknown> {
  // TRUSTED repository fixture code only. This is not a security sandbox.
  Object.assign(namespace, bindings);
  if (!isContext(namespace)) createContext(namespace);
  // Fixture persistent names use assignment (x = ...); function-local let/const are local.
  return await runInContext(`(async () => { ${code}\n })()`, namespace, {timeout: 1000});
}
export function makeContext(test: Case): Context {
  const ctx = new Context(new ScriptedModel(test.script), new World(test.files, test.memory), structuredClone(test.config ?? {}));
  ctx.append("user", test.prompt ?? "Solve the task");
  return ctx;
}
export type Loop = (context: Context) => Promise<Result>;
