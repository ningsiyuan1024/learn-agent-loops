"""Native reference experiment. --strict fails on gaps OR incomplete observations."""
import argparse
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FIDELITY = ROOT / 'fidelity'


def json_digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def run(command):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=60)
    if result.returncode:
        raise RuntimeError(f'Adapter failed ({command}): {result.stderr}')
    return json.loads(result.stdout)


def compare_projection(reference, actual):
    missing = {'field_missing': True}
    return {key: {'original': reference.get(key, missing), 'reproduction': actual.get(key, missing)}
            for key in sorted(reference.keys() | actual.keys())
            if key not in reference or key not in actual or json.dumps(reference[key], sort_keys=True) != json.dumps(actual[key], sort_keys=True)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--strict', action='store_true')
    args = parser.parse_args()
    probe_path = FIDELITY / 'pi/probes.json'
    probes = json.loads(probe_path.read_text(encoding='utf-8'))
    inputs_digest = json_digest(probes)
    preload = (FIDELITY / 'deny-network.mjs').as_uri()
    command = ['node', '--import', preload, 'fidelity/pi/native.mjs']
    original, repeat = run(command), run(command)
    python = run([sys.executable, 'fidelity/pi/reproduction.py'])
    ts = run(['node', '--import', preload, 'fidelity/pi/reproduction.mjs'])
    if json_digest(json.loads(probe_path.read_text(encoding='utf-8'))) != inputs_digest:
        raise ValueError('Pi probe inputs changed during execution. Run python fidelity/compare_pi.py again.')
    expected_names = [case['name'] for case in probes]
    for rows in (original, repeat, python, ts):
        assert [row['name'] for row in rows] == expected_names
    assert compare_projection({'nested': [True, False]}, {'nested': [1, 0]})
    cases = []
    for native, twice, py, js in zip(original, repeat, python, ts):
        assert native['name'] == twice['name'] == py['name'] == js['name']
        assert native['projection'] == twice['projection'], 'Native probe is nondeterministic'
        if native['name'] == 'finish_turn_continue':
            # A context-only continuation must carry the previous assistant reply.
            for row in (native, py, js):
                requests = row['raw']['requests']
                assert len(requests) == 2, 'finishTurn continuation lost or duplicated'
                history = requests[1]['messages']
                reply = history[-1]
                assert reply['role'] == 'assistant'
                expected_content = [{'type': 'text', 'text': 'first'}] if row is native else 'first'
                assert reply['content'] == expected_content
        corrupted = deepcopy(native['projection'])
        corrupted['request_count'] += 1
        assert 'request_count' in compare_projection(native['projection'], corrupted), 'Comparator did not detect negative control'
        comparisons = {}
        for language, actual in [('python', py), ('typescript', js)]:
            differences = compare_projection(native['projection'], actual['projection'])
            comparisons[language] = {'status': 'different' if differences else 'partial_match', 'differences': differences}
        cases.append({'name': native['name'], 'comparisons': comparisons,
                      'original': native, 'python': py, 'typescript': js})
    unobserved = ['full native model input incl. system/tool declarations and metadata',
                 'all native lifecycle events', 'hook contexts and decisions', 'stream protocol and options',
                 'complete agent state/queues', 'cancellation/concurrency schedules']
    status = 'different' if any(c['differences'] for case in cases for c in case['comparisons'].values()) else 'incomplete'
    qualification = {'original_projection_repeated': True, 'comparator_negative_controls': len(cases),
                     'adapter_semantic_mutation_suite': 'not_run', 'reproduction_mutation_suite': 'not_run'}
    reasons = []
    if status == 'different':
        reasons.append('observed_original_reproduction_differences')
    if unobserved:
        reasons.append('mandatory_observation_dimensions_incomplete')
    if qualification['adapter_semantic_mutation_suite'] != 'pass' or qualification['reproduction_mutation_suite'] != 'pass':
        reasons.append('semantic_mutation_qualification_not_run')
    accepted = not reasons
    if accepted:
        status = 'matched_for_contract'
    report = {'target': 'pi', 'status': status, 'native_source': json.loads((FIDELITY / 'pi/source-lock.json').read_text(encoding='utf-8')),
              'probe_inputs_sha256': inputs_digest,
              'native_projections_sha256': json_digest([case['original']['projection'] for case in cases]),
              'scope': 'Native-executed probes, LIMITED observable projection; no full-fidelity certification',
              'native_runs_per_case': 2, 'network': 'blocked before framework import',
              'source_blob_verification': 'performed before every native run',
              'qualification': qualification, 'acceptance': {'passed': accepted, 'reasons': reasons},
              'environment': {'python': sys.version.split()[0], 'node': subprocess.check_output(['node', '--version'], text=True).strip(),
                              'native_dependency_lock_sha256': hashlib.sha256((FIDELITY / 'package-lock.json').read_bytes()).hexdigest()},
              'required_but_not_yet_compared': unobserved, 'cases': cases}
    path = ROOT / 'reports/fidelity-pi-probe.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    coding = json.loads((ROOT / 'docs/sources-coding.json').read_text(encoding='utf-8'))['entries']
    frameworks = json.loads((ROOT / 'docs/sources-frameworks.json').read_text(encoding='utf-8'))['targets']
    targets = [{'id': entry['id'], 'status': status if entry['id'] == 'pi' else 'not_run',
                'evidence': 'native limited probes' if entry['id'] == 'pi' else
                            'official documentation only' if entry['id'] == 'claude_code' else 'source review only'}
               for entry in coding + frameworks]
    overall = {'required_targets': len(targets), 'matched_for_contract': sum(e['status'] == 'matched_for_contract' for e in targets),
               'native_execution_targets': 1, 'targets': targets}
    (ROOT / 'reports/native-fidelity-status.json').write_text(json.dumps(overall, indent=2) + '\n', encoding='utf-8')
    print('probe_inputs_sha256:', report['probe_inputs_sha256'])
    print('native_projections_sha256:', report['native_projections_sha256'])
    for case in cases:
        print(case['name'] + ': ' + ', '.join(f"{lang}={comparison['status']}" for lang, comparison in case['comparisons'].items()))
    print('Native fidelity:', status, ', '.join(reasons))
    if args.strict:
        return 0 if accepted else 1
    return 0  # Experiment completed, not a fidelity-pass verdict.


if __name__ == '__main__':
    raise SystemExit(main())
