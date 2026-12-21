"""Check explicit oracles, full dual-language trace equality, regression tests and pins."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from oracle import check


def command(args, include_stderr=False):
    result = subprocess.run(args, cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError(f"{args}:\n{result.stdout}\n{result.stderr}")
    return result.stdout + (result.stderr if include_stderr else "")


def main():
    command([sys.executable, "scripts/check_pi_docs.py"])
    command([sys.executable, "scripts/pi_levels.py"])
    print(command([sys.executable, "fidelity/replay_pi.py"]).strip())
    cases = json.loads((ROOT / "fixtures/scenarios.json").read_text(encoding="utf-8"))
    python_results = json.loads(command([sys.executable, "scripts/run_cases.py"]))
    ts_results = json.loads(command(["node", "typescript/run_cases.ts"]))
    assert len(cases) == len(python_results) == len(ts_results)
    rows = []
    oracle_negative_checks = 0
    for case, py, ts in zip(cases, python_results, ts_results):
        assert (py["id"], py["name"]) == (case["id"], case["name"]) == (ts["id"], ts["name"])
        try:
            check(case, py["result"])
            check(case, ts["result"])
            assert py == ts, "Python/TS full trace mismatch"
            if case["name"] == "repair":
                corrupted = deepcopy(py["result"])
                for message in corrupted["messages"]:
                    if message["role"] == "tool" and isinstance(message["content"], dict) and "passed" in message["content"]:
                        message["content"]["passed"] = False
                try:
                    check(case, corrupted)
                except AssertionError:
                    oracle_negative_checks += 1
                else:
                    raise AssertionError("Oracle accepted a failed repair check")
        except (AssertionError, ValueError) as exc:
            (ROOT / ".cache").mkdir(exist_ok=True)
            (ROOT / ".cache/failure.json").write_text(json.dumps({"case": case, "python": py, "typescript": ts}, ensure_ascii=False, indent=2), encoding="utf-8")
            raise AssertionError(f"{case['id']}/{case['name']}: {exc}") from exc
        rows.append({"id": case["id"], "case": case["name"], "python": "pass", "typescript": "pass", "parity": "pass"})
    counts = Counter(c["id"] for c in cases)
    assert len(counts) == 20 and min(counts.values()) >= 4
    assert oracle_negative_checks == 20
    coding = json.loads((ROOT / "docs/sources-coding.json").read_text(encoding="utf-8"))["entries"]
    frameworks = json.loads((ROOT / "docs/sources-frameworks.json").read_text(encoding="utf-8"))["targets"]
    entries = coding + frameworks
    assert len(entries) == 20 and {e["id"] for e in entries} == set(counts)
    for entry in entries:
        if entry["id"] == "claude_code":
            continue
        assert re.fullmatch(r"[a-f0-9]{40}", entry["commit"]), entry["id"]
        assert entry["files"]
        for source in entry["files"]:
            assert re.fullmatch(r"[a-f0-9]{40}", source["sha"])
            assert entry["commit"] in source["url"]
        assert (ROOT / "python/loop_lab" / f"{entry['id']}.py").is_file()
        assert (ROOT / "typescript" / f"{entry['id']}.ts").is_file()
    py_tests = command([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_python.py", "-v"], include_stderr=True)
    ts_tests = command(["node", "--test", "--test-reporter=tap", "tests/typescript.test.ts"])
    py_count = int(re.search(r"Ran (\d+) tests", py_tests).group(1))
    ts_count = int(re.search(r"# tests (\d+)", ts_tests).group(1))
    assert re.search(r"^OK$", py_tests, re.MULTILINE)
    assert re.search(r"# fail 0", ts_tests) and re.search(r"# skipped 0", ts_tests)
    compiler = ROOT / "node_modules/typescript/bin/tsc"
    typecheck = "not_run: npm ci --ignore-scripts to install compiler"
    if compiler.exists():
        command(["node", str(compiler), "--noEmit"])
        typecheck = "pass"
    report = {"scope": "selected teaching contracts; not native upstream equivalence", "loops": 20,
              "shared_cases": len(cases), "language_case_runs": 2 * len(cases),
              "full_trace_parity_cases": len(cases), "python_regressions": py_count, "typescript_regressions": ts_count,
              "oracle_negative_checks": oracle_negative_checks,
              "typescript_strict_typecheck": typecheck,
              "source_pinned": 19, "documentation_behavioral": 1, "cases": rows}
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (reports / "typescript-tests.txt").write_text(ts_tests.replace(str(ROOT), "<repo>"), encoding="utf-8")
    (reports / "python-tests.txt").write_text(py_tests.replace(str(ROOT), "<repo>"), encoding="utf-8")
    # Full repair traces are reviewable and contain only fixture data.
    repairs = [r for r in python_results if r["name"] == "repair"]
    (reports / "repair-traces.json").write_text(json.dumps(repairs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {len(cases)} explicit cases x 2 languages; {len(cases)} full-trace comparisons; {py_count + ts_count} scheduling/recovery regressions; {oracle_negative_checks} oracle-negative checks; 20 source records; typecheck={typecheck}")
    for target, count in counts.items():
        print(f"  {target}: {count} cases per language")


if __name__ == "__main__":
    main()
