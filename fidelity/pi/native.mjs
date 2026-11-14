// Run original, byte-verified Agent/runAgentLoop with only model IO and tools doubled.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createAssistantMessageEventStream} from '@earendil-works/pi-ai';
import {obj, str} from '@earendil-works/pi-schema';

const root = new URL('../', import.meta.url);
const lock = JSON.parse(readFileSync(new URL('source-lock.json', import.meta.url), 'utf8'));
for (const entry of lock.files) {
  const data = readFileSync(new URL(`.cache/pi/${entry.path}`, root));
  const hash = createHash('sha1').update(`blob ${data.length}\0`).update(data).digest('hex');
  if (hash !== entry.sha) throw new Error(`ORIGINAL_SOURCE_CHANGED: ${entry.path}`);
}
const {Agent} = await import(new URL('.cache/pi/packages/agent/src/agent.ts', root).href);
const cases = JSON.parse(readFileSync(new URL('probes.json', import.meta.url), 'utf8'));
const usage = {input: 0, output: 0, cacheRead: 0, cacheWrite: 0, totalTokens: 0,
  cost: {input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0}};
const model = {id: 'scripted', name: 'scripted', api: 'openai-responses', provider: 'openai',
  baseUrl: 'https://example.invalid', reasoning: false, input: ['text'],
  cost: {input: 0, output: 0, cacheRead: 0, cacheWrite: 0}, contextWindow: 8192, maxTokens: 2048};
const copy = value => JSON.parse(JSON.stringify(value));
const text = content => typeof content === 'string' ? content : content.filter(c => c.type === 'text').map(c => c.text).join('');
const output = [];

for (const scenario of cases) {
  const requests = [], events = [], effects = [], hookDecisions = [];
  let cursor = 0, scriptExhausted = false, hookCount = 0;
  const catalog = {echo: {name: 'echo', label: 'Echo', description: 'Echo text',
    parameters: obj({text: str()}),
    async execute(id, args) { effects.push({id, name: 'echo', args: copy(args)}); return {content: [{type: 'text', text: args.text}], details: {}}; },
  }, read: {name: 'read', label: 'Read', description: 'Read fixture file', parameters: obj({path: str()}),
    async execute(id, args) {
      effects.push({id, name: 'read', args: copy(args)});
      if (!Object.hasOwn(scenario.files ?? {}, args.path)) throw new Error('FILE_NOT_FOUND');
      return {content: [{type: 'text', text: scenario.files[args.path]}], details: {}};
    },
  }};
  const tools = (scenario.tools ?? []).map(name => catalog[name]);
  const agent = new Agent({initialState: {model, tools},
    ...(scenario.config.steering_mode ? {steeringMode: scenario.config.steering_mode} : {}),
    ...(scenario.config.follow_up_mode ? {followUpMode: scenario.config.follow_up_mode} : {}),
    ...(scenario.config.finish_continue_once ? {finishTurn() {
      const decision = hookCount++ === 0 ? {action: 'continue'} : undefined;
      hookDecisions.push(decision ?? null); return decision;
    }} : {}),
    streamFn(_model, context, options) {
      requests.push(copy(context));
      const stream = createAssistantMessageEventStream();
      const turn = scenario.script[cursor++];
      if (!turn) { scriptExhausted = true; throw new Error('MODEL_SCRIPT_EXHAUSTED'); }
      const content = [...(turn.text === undefined ? [] : [{type: 'text', text: turn.text}]),
        ...(turn.calls ?? []).map(c => ({type: 'toolCall', id: c.id, name: c.name, arguments: c.args}))];
      const stopReason = turn.stop ?? (turn.calls?.length ? 'toolUse' : 'stop');
      const message = {role: 'assistant', content, api: model.api, provider: model.provider,
        model: model.id, usage, stopReason, timestamp: 0};
      queueMicrotask(() => stream.push({type: 'done', reason: stopReason, message}));
      return stream;
    },
  });
  agent.subscribe(event => { events.push(copy(event)); });
  for (const value of scenario.config.steering ?? []) agent.steer({role: 'user', content: value, timestamp: 0});
  for (const value of scenario.config.follow_up ?? []) agent.followUp({role: 'user', content: value, timestamp: 0});
  await agent.prompt(scenario.prompt);
  if (scriptExhausted) throw new Error(`INVALID_PROBE: script exhausted in original/${scenario.name}`);
  const messages = copy(agent.state.messages);
  // This deliberately limited projection cannot certify full native equivalence.
  const projection = {
    request_count: requests.length,
    request_user_messages: requests.map(r => r.messages.filter(m => m.role === 'user').map(m => text(m.content))),
    request_tool_results: requests.map(r => r.messages.filter(m => m.role === "toolResult").map(m => text(m.content))),
    effects,
    tool_result_messages: messages.filter(m => m.role === 'toolResult').map(m => ({id: m.toolCallId, text: text(m.content), error: m.isError})),
    final_user_messages: messages.filter(m => m.role === 'user').map(m => text(m.content)),
  };
  output.push({name: scenario.name, projection, raw: {requests, events, messages, hookDecisions,
    has_queued_messages: agent.hasQueuedMessages(), next_queued_messages: copy(agent.peekQueuedMessages())}});
}
process.stdout.write(JSON.stringify(output));
