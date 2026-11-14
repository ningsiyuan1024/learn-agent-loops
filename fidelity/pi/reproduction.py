"""Probe the existing Python reproduction WITHOUT changing its policies."""
import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'python'))
from loop_lab.core import make_context
from loop_lab.pi import run


async def main():
    cases = json.loads((ROOT / 'fidelity/pi/probes.json').read_text(encoding='utf-8'))
    rows = []
    for case in cases:
        decisions = iter(["continue"])
        hook = (lambda ctx, response: next(decisions, None)) if case["config"].get("finish_continue_once") else None
        result = await run(make_context(case), finish_turn=hook)
        projection = {
            'request_count': len(result['requests']),
            'request_user_messages': [[m['content'] for m in r['messages'] if m['role'] == 'user'] for r in result['requests']],
            'request_tool_results': [[m['content'] for m in r['messages'] if m['role'] == 'tool'] for r in result['requests']],
            'effects': result['effects'],
            'tool_result_messages': [{'id': m['id'], 'text': m['content'], 'error': m['error']} for m in result['messages'] if m['role'] == 'tool'],
            'final_user_messages': [m['content'] for m in result['messages'] if m['role'] == 'user'],
        }
        rows.append({'name': case['name'], 'projection': projection, 'raw': result})
    print(json.dumps(rows))


if __name__ == '__main__':
    asyncio.run(main())
