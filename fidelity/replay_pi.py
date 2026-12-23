"""Compare live reproductions to archived Pi observations without loading upstream code."""
import json
from pathlib import Path
import sys

from compare_pi import compare_projection, json_digest, run

ROOT = Path(__file__).resolve().parents[1]


def check(report):
    folder = ROOT / "fidelity/pi"
    lock = json.loads((folder / "source-lock.json").read_text(encoding="utf-8"))
    if report["native_source"] != lock:
        raise ValueError("Native source lock changed. Regenerate the native observations.")
    probes = json.loads((folder / "probes.json").read_text(encoding="utf-8"))
    if report.get("probe_inputs_sha256") != json_digest(probes):
        raise ValueError("Pi probe digest missing or inputs changed. Run python fidelity/compare_pi.py "
                         "with the pinned native sources to regenerate the observations.")
    archived = [case["original"]["projection"] for case in report["cases"]]
    if report.get("native_projections_sha256") != json_digest(archived):
        raise ValueError("Native projections changed. Regenerate the native observations.")
    names = [c["name"] for c in probes]
    if not names or len(set(names)) != len(names) or names != [c["name"] for c in report["cases"]]:
        raise ValueError("Missing, duplicated or reordered native probes")
    commands = {
        "python": [sys.executable, "fidelity/pi/reproduction.py"],
        "typescript": ["node", "--import", (folder.parent / "deny-network.mjs").as_uri(),
                       "fidelity/pi/reproduction.mjs"],
    }
    errors = []
    for language, command in commands.items():
        for case, actual in zip(report["cases"], run(command), strict=True):
            name = case["name"]
            native = case["original"]
            if actual["name"] != name or native["name"] != name:
                raise ValueError(f"Probe order mismatch at {name}")
            delta = compare_projection(native["projection"], actual["projection"])
            if delta:
                errors.append(f"{name}/{language}: {json.dumps(delta, ensure_ascii=False)}")
            if name == "finish_turn_continue":
                requests = actual["raw"]["requests"]
                if len(requests) != 2 or requests[1]["messages"][-1].get("content") != "first":
                    errors.append(f"{name}/{language}: missing prior reply")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"PASS: {len(names)} archived projections x 2 languages. No native execution.")


if __name__ == "__main__":
    check(json.loads((ROOT / "reports/fidelity-pi-probe.json").read_text(encoding="utf-8")))
