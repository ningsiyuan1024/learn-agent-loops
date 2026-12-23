"""Qualify the comparator, replay inputs and network guard, not native conformance."""
import hashlib
import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'fidelity'))
import compare_pi as module
import replay_pi


class ReplayInputTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(replay_pi, 'ROOT', folder))
        self.probes = folder / 'fidelity/pi/probes.json'
        self.probes.parent.mkdir(parents=True)
        self.probes.with_name('source-lock.json').write_text('{}', encoding='utf-8')
        self.script = '[{"name":"plain_answer","script":[{"text":"done"},{"text":"next"}]}]'
        self.probes.write_text(self.script, encoding='utf-8')
        native = {'name': 'plain_answer', 'projection': {'request_count': 1}}
        self.report = {'native_source': {}, 'probe_inputs_sha256': hashlib.sha256(self.script.encode()).hexdigest(),
                       'native_projections_sha256': module.json_digest([native['projection']]),
                       'cases': [{'name': 'plain_answer', 'original': native}]}
        self.adapter = self.enterContext(patch.object(replay_pi, 'run', return_value=[native]))

    def test_rejects_changed_native_projection(self):
        self.report["cases"][0]["original"]["projection"]["request_count"] = 2
        with self.assertRaisesRegex(ValueError, "Native projections changed"):
            replay_pi.check(self.report)
        self.adapter.assert_not_called()

    def test_rejects_missing_input_digest_before_adapters(self):
        del self.report['probe_inputs_sha256']
        with self.assertRaises(ValueError):
            replay_pi.check(self.report)
        self.adapter.assert_not_called()

    def test_rejects_changed_reply_or_script_order_under_same_name(self):
        for script in (self.script.replace('done', 'changed reply'),
                       self.script.replace('{"text":"done"},{"text":"next"}', '{"text":"next"},{"text":"done"}')):
            with self.subTest(script=script):
                self.probes.write_text(script, encoding='utf-8')
                with self.assertRaises(ValueError):
                    replay_pi.check(self.report)
                self.adapter.assert_not_called()

    def test_accepts_formatting_and_object_key_reordering(self):
        case, = json.loads(self.script)
        self.probes.write_text(json.dumps([dict(reversed(case.items()))], indent=4), encoding='utf-8')
        replay_pi.check(self.report)
        self.assertEqual(self.adapter.call_count, 2)


class ProbeHarnessTests(unittest.TestCase):
    def test_comparator_rejects_semantic_changes_and_schema_loss(self):
        base = {'request_count': 1, 'error_text': 'original error', 'messages': ['a', 'b']}
        self.assertEqual(module.compare_projection(base, dict(base)), {})
        mutants = [dict(base, request_count=2), dict(base, error_text='ERROR'),
                   dict(base, messages=['b', 'a']), {'request_count': 1}, dict(base, unexpected=True)]
        for mutant in mutants:
            with self.subTest(mutant=mutant):
                self.assertTrue(module.compare_projection(base, mutant))

    def test_network_is_blocked_before_model_library_import(self):
        code = """
import net from 'node:net';
let blocked = 0;
try { await fetch('https://example.invalid'); } catch(e) { if(e.message === 'FIDELITY_NETWORK_DISABLED') blocked++; }
try { net.connect({host:'example.invalid',port:443}); } catch(e) { if(e.message === 'FIDELITY_NETWORK_DISABLED') blocked++; }
if(blocked !== 2) throw new Error('NETWORK_GUARD_FAILED');
"""
        result = subprocess.run(['node', '--import', (ROOT / 'fidelity/deny-network.mjs').as_uri(), '--input-type=module', '-e', code], cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
