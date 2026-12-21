"""Compare the documented Pi results with the checked-in native probe report."""
import argparse
from difflib import unified_diff
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/native-fidelity.md"
REPORT = ROOT / "reports/fidelity-pi-probe.json"
START = "<!-- pi-probes:start -->"
END = "<!-- pi-probes:end -->"


def render(report):
    cases = report["cases"]
    different = sum(any(c["status"] == "different" for c in case["comparisons"].values())
                    for case in cases)
    rows = [
        f'Pi `{report["native_source"]["commit"][:7]}` · {len(cases)} 个探针，'
        f'{different} 个存在差异。整体状态为 `{report["status"]}`。',
        "",
        "| 探针 | 原版请求数 | Python 请求数 | TS 请求数 | Python 判定 | TS 判定 |",
        "|---|---:|---:|---:|---|---|",
    ]
    for case in cases:
        counts = [str(case[key]["projection"]["request_count"])
                  for key in ("original", "python", "typescript")]
        statuses = [case["comparisons"][key]["status"] for key in ("python", "typescript")]
        rows.append("| " + " | ".join([f'`{case["name"]}`', *counts, *statuses]) + " |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only the marked table and summary")
    args = parser.parse_args()
    doc = DOC.read_text(encoding="utf-8")
    if doc.count(START) != 1 or doc.count(END) != 1 or doc.index(START) >= doc.index(END):
        parser.error("Expected one ordered pair of Pi probe markers")
    before, rest = doc.split(START)
    current, after = rest.split(END)
    expected = "\n" + render(json.loads(REPORT.read_text(encoding="utf-8"))) + "\n"
    if current == expected:
        return 0
    if args.write:
        DOC.write_text(before + START + expected + END + after, encoding="utf-8", newline="\n")
        return 0
    print("".join(unified_diff(current.splitlines(True), expected.splitlines(True),
                               fromfile=DOC.name, tofile=REPORT.name)))
    print("Review the report, then run python scripts/check_pi_docs.py --write")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
