"""Run the finite model scripts with no provider dependencies."""
import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from loop_lab.core import make_context
from loop_lab.registry import LOOPS


async def main():
    cases = json.loads((ROOT / "fixtures/scenarios.json").read_text(encoding="utf-8"))
    results = []
    for case in cases:
        result = await asyncio.wait_for(LOOPS[case["id"]](make_context(case)), timeout=5)
        results.append({"id": case["id"], "name": case["name"], "result": result})
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
