"""Compare the teaching loops and optionally render the offline walkthrough."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PAGE = ROOT.parent / "artifacts" / "loop-lab.html"

# Each pair must differ in exactly the named input field.
PAIRS = {
    "vercel": ("approval-first", "missing-handler", "steps.0.approval"),
    "dspy": ("budget", "allow-finish", "max_iters"),
    "send": ("reverse", "conflict", "reducer"),
    "handoff": ("transfer", "limit", "max_turns"),
    "retry": ("other-success", "own-success", "calls.1.tool"),
    "submission": ("failure", "first-success", "steps.0.0.returncode"),
    "tot": ("narrow", "wide", "width"),
    "stalls": ("replan", "delegate", "max_stalls"),
    "adk": ("escalate", "continue", "agents.0.events.0.escalate"),
}
LABS = tuple(PAIRS)


def contrast(name, rows):
    left, right, path = PAIRS[name]
    rest, values = [], []
    for key in (left, right):
        row = next(c for c in rows if c["id"] == key)
        spec = deepcopy(row["input"])
        cursor = spec
        *prefix, field = path.split(".")
        for part in prefix:
            cursor = cursor[int(part)] if isinstance(cursor, list) else cursor[part]
        values.append(json.dumps(cursor.pop(field), ensure_ascii=False) if field in cursor else "未设置")
        rest.append(spec)
    if rest[0] != rest[1] or values[0] == values[1]:
        raise ValueError(f"{name}: comparison must isolate {path}")
    return {"ids": [left, right], "field": path, "values": values}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def execute(folder, command, inputs):
    proc = subprocess.run(command, input=json.dumps(inputs), encoding="utf-8", cwd=folder,
                          capture_output=True, timeout=30)
    if proc.returncode:
        raise RuntimeError(f"{folder.name} {command}: {proc.stderr}")
    return json.loads(proc.stdout)


def check(folder):
    meta, cases = read(folder / "meta.json"), read(folder / "cases.json")
    if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/blob/[a-f0-9]{40}/[^#]+#L\d+(-L\d+)?", meta["source"]):
        raise ValueError(f"{folder.name}: link to an immutable source and line range")
    if len(cases) < 3 or len({c["id"] for c in cases}) != len(cases):
        raise ValueError(f"{folder.name}: need at least three distinct examples")
    # Keep expected answers out of each runner's input.
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    py = execute(folder, [sys.executable, "-X", "utf8", "loop.py"], inputs)
    ts = execute(folder, ["node", "loop.ts"], inputs)
    rows = []
    for case, left, right in zip(cases, py, ts, strict=True):
        label = f'{folder.name}/{case["id"]}'
        if left != right or left["id"] != case["id"]:
            raise ValueError(f"{label}: runner mismatch\n{left}\n{right}")
        events = left["events"]
        if not events or not all(isinstance(e["detail"], str) and e["detail"] for e in events):
            raise ValueError(f"{label}: missing event details")
        actual = {"result": left["result"], "kinds": [e["kind"] for e in events]}
        if actual != case["expected"]:
            raise ValueError(f"{label}: expected {case['expected']}, got {actual}")
        rows.append({**{k: case[k] for k in ("title", "question", "input", "lesson")}, **left})
    return {"id": folder.name, **meta, "cases": rows, "contrast": contrast(folder.name, rows)}


def render(data):
    template = (ROOT / "viewer.html").read_text(encoding="utf-8")
    if template.count("__LABS__") != 1:
        raise ValueError("Missing or duplicated data slot")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("__LABS__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", choices=(*LABS, "all"), default="all", nargs="?")
    parser.add_argument("--case", help="show the input and trace of one case by ID")
    parser.add_argument("--json", action="store_true", help="emit the verified walkthrough data")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true", help="regenerate the offline HTML")
    action.add_argument("--check", action="store_true", help="ensure the HTML matches live traces")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if (args.write or args.check) and (args.lab != "all" or args.case):
        parser.error("Page generation and verification require all cases")
    data = [check(ROOT / name) for name in LABS if args.lab in ("all", name)]
    if args.write:
        PAGE.parent.mkdir(exist_ok=True)
        PAGE.write_text(render(data), encoding="utf-8", newline="\n")
    if args.check and PAGE.read_text(encoding="utf-8") != render(data):
        raise SystemExit("Stale walkthrough. Review the changes and run python labs/run.py --write")
    if args.case:
        for lab in data:
            lab["cases"] = [c for c in lab["cases"] if c["id"] == args.case]
        data = [lab for lab in data if lab["cases"]]
        if not data:
            parser.error("Unknown case. Run without --case for the list.")
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    for lab in data:
        for case in lab["cases"]:
            print(f'{lab["id"]}/{case["id"]}  {case["title"]}')
            if args.case:
                print(json.dumps(case["input"], ensure_ascii=False, indent=2))
                for step, event in enumerate(case["events"], 1):
                    print(f'  {step}. {event["kind"]}  {event["detail"]}')
                print(case["result"], case["lesson"])
    print(f'PASS: {sum(len(lab["cases"]) for lab in data)} teaching cases, Python + TypeScript')


if __name__ == "__main__":
    main()
