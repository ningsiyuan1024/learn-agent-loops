"""Qualify only the limited probe comparator/network guard, not native conformance."""
import importlib.util
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('compare_pi', ROOT / 'fidelity/compare_pi.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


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
