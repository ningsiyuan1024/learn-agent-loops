"""Run a selected offline demonstration from the repository root."""
import argparse
import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "python"))
from loop_lab.core import make_context
from loop_lab.registry import LOOPS


async def main():
    parser = argparse.ArgumentParser(description="20 source-guided loops, offline scripted model")
    parser.add_argument("loop", nargs="?", choices=LOOPS, default="pi")
    parser.add_argument("--case", default="repair", dest="case_name")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    cases = json.loads((ROOT / "fixtures/scenarios.json").read_text(encoding="utf-8"))
    if args.list:
        for target in LOOPS:
            print(target + ": " + ", ".join(c["name"] for c in cases if c["id"] == target))
        return
    targets = list(LOOPS) if args.all else [args.loop]
    results = []
    for target in targets:
        case = next((c for c in cases if c["id"] == target and c["name"] == args.case_name), None)
        if case is None:
            parser.error(f"No case {args.case_name!r} for {target}; use --list")
        result = await LOOPS[target](make_context(case))
        results.append({"id": target, "case": case["name"], "result": result})
        if not args.json:
            print(f"\n{target} / {case['name']} [offline scripted model]")
            for index, event in enumerate(result["events"], 1):
                fields = {k: v for k, v in event.items() if k != "type"}
                print(f"  {index:02} {event['type']:<25} {json.dumps(fields, ensure_ascii=False)}")
            print(f"  => {result['reason']} | model requests={len(result['requests'])} | tool effects={len(result['effects'])}")
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
