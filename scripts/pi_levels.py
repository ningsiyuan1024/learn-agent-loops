"""Run one or all teaching loops on the same deterministic inputs, in both languages."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from loop_lab.core import make_context
from loop_lab.pi import run as faithful
from loop_lab.pi_levels import minimal, structured

LOOPS = {"minimal": minimal, "structured": structured, "faithful": faithful}


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", choices=[*LOOPS, "all"], nargs="?", default="all")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    probes = json.loads((ROOT / "fidelity/pi/probes.json").read_text(encoding="utf-8"))
    selected = {p["name"]: p for p in probes}
    expectations = {
        "read_hello": {key: [["Read hello.txt"]] * 2 for key in LOOPS},
        "followup_all_mode": {
            "minimal": [["task"]],
            "structured": [["task"], ["task", "follow-1"], ["task", "follow-1", "follow-2"]],
            "faithful": [["task"], ["task", "follow-1", "follow-2"]],
        },
        "default_steering_admission": {
            "minimal": [["task"]],
            "structured": [["task", "steer-1"], ["task", "steer-1", "steer-2"]],
            "faithful": [["task", "steer-1"], ["task", "steer-1", "steer-2"]],
        },
    }
    jobs = [{"level": level, "scenario": selected[name]} for name in expectations
            for level in LOOPS if args.level in ("all", level)]
    ts = subprocess.run(["node", "typescript/pi_levels.ts"], input=json.dumps(jobs), cwd=ROOT,
                        capture_output=True, encoding="utf-8", timeout=30)
    if ts.returncode:
        raise RuntimeError(ts.stderr)
    for job, other in zip(jobs, json.loads(ts.stdout), strict=True):
        level, case = job["level"], job["scenario"]
        name = case["name"]
        result = await LOOPS[level](make_context(case))
        if result != other or result["reason"] != "completed":
            raise AssertionError((level, name, result, other))
        users = [[m["content"] for m in r["messages"] if m["role"] == "user"]
                 for r in result["requests"]]
        if users != expectations[name][level]:
            raise AssertionError((level, name, users))
        if name == "read_hello":
            tools = [m["content"] for m in result["requests"][1]["messages"] if m["role"] == "tool"]
            if tools != ["hello from fixture"] or result["effects"] != case["script"][0]["calls"]:
                raise AssertionError((level, name, tools))
        print(f"{name:28} {level:12} {users}")
        if args.trace:
            print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
