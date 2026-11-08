// Probe the existing TS reproduction without masking policy differences.
import {readFileSync} from 'node:fs';
import {makeContext} from '../../typescript/core.ts';
import {run} from '../../typescript/pi.ts';
const cases = JSON.parse(readFileSync(new URL('probes.json', import.meta.url), 'utf8'));
const rows = [];
for (const scenario of cases) {
  const result = await run(makeContext(scenario));
  const projection = {
    request_count: result.requests.length,
    request_user_messages: result.requests.map(r => r.messages.filter(m => m.role === 'user').map(m => m.content)),
    effects: result.effects,
    tool_result_messages: result.messages.filter(m => m.role === 'tool').map(m => ({id: m.id, text: m.content, error: m.error})),
    final_user_messages: result.messages.filter(m => m.role === 'user').map(m => m.content),
  };
  rows.push({name: scenario.name, projection, raw: result});
}
process.stdout.write(JSON.stringify(rows));
