"""Execute the pinned ReAct.forward body with scripted adapters, without importing DSPy."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/stanfordnlp/dspy/6457efed1d172250b72f59e65c380d9557f85b68/dspy/predict/react.py"
BLOB = "ef240696e0fe523ca43e5a72269fe92ec6f610f1"


class ContextWindowExceededError(Exception):
    pass


def load_forward():
    if len(sys.argv) == 2:
        source = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            source = response.read()
    if hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() != BLOB:
        raise ValueError("Unexpected DSPy source blob")
    cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == "ReAct")
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "forward")
    namespace = dict(dspy=SimpleNamespace(Prediction=dict), ContextWindowExceededError=ContextWindowExceededError,
                     format_error_for_lm=lambda err, **_: str(err), logger=SimpleNamespace(warning=lambda _: None))
    exec(compile(ast.Module(body=[method], type_ignores=[]), URL, "exec"), namespace)
    return namespace["forward"]


def observe(forward, spec):
    decisions = iter(spec["decisions"])
    calls = []
    seen = []

    def invoke(stage, trajectory):
        calls.append(stage)
        observations = [value for key, value in trajectory.items() if key.startswith("observation_")]
        seen.append(observations)
        if stage == "extract":
            return {"observations": observations}
        action = next(decisions)
        if action.get("invalid"):
            raise ValueError("Invalid choice")
        args = {"key": action["key"]} if action["tool"] == "lookup" else {}
        return SimpleNamespace(next_thought="", next_tool_name=action["tool"], next_tool_args=args)

    runner = SimpleNamespace(max_iters=spec["max_iters"], react="predict", extract="extract",
                             tools={"lookup": lambda key: spec["orders"][key], "finish": lambda: "Completed."},
                             _call_with_potential_trajectory_truncation=invoke)
    result = forward(runner)
    trajectory = result["trajectory"]
    actions = [v for k, v in trajectory.items() if k.startswith("tool_name_")]
    observations = result["observations"]
    if any(row != observations[:i] for i, row in enumerate(seen)):
        raise AssertionError("Prior observations changed before the next prediction")
    return calls, actions, observations


def main():
    forward = load_forward()
    cases = json.loads((BASE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        raw = subprocess.check_output(cmd, cwd=BASE, input=json.dumps(inputs).encode(), timeout=30)
        for case, trace in zip(inputs, json.loads(raw), strict=True):
            calls, actions, observations = observe(forward, case["input"])
            kinds = [e["kind"] for e in trace["events"]]
            expected_calls = [k for k in kinds if k in ("predict", "extract")]
            expected_actions = [k for k in kinds if k in ("lookup", "finish")]
            expected_observations = [k for k in kinds if k in ("observe", "error", "finish")]
            observed = ["error" if value.startswith("Execution error in lookup:") else
                        "finish" if name == "finish" else "observe"
                        for name, value in zip(actions, observations, strict=True)]
            if (trace["id"], expected_calls, expected_actions, expected_observations) != (
                    case["id"], calls, actions, observed):
                raise AssertionError((case["id"], calls, actions, observations, trace))
    print(f"PASS: {len(cases)} DSPy forward cases x 2. Scripted predictor, tools and extractor.")


if __name__ == "__main__":
    main()
