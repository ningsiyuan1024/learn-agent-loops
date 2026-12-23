"""Run pinned mini-swe methods against scripted action outputs, without executing commands."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BASE = "https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/"
BLOBS = {
    "exceptions.py": "b11e404c98f62ace8c5c75b9a683105d49984a6c",
    "agents/default.py": "ca310e37d7c61888c576f73f5e1790ac769407b1",
    "environments/local.py": "2b12d33ec90c8db7bb8a36002ba09706be6e7f45",
}


def source(path):
    if len(sys.argv) == 2:
        raw = (Path(sys.argv[1]) / path).read_bytes()
    else:
        with urlopen(BASE + path, timeout=30) as response:
            raw = response.read()
    if hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != BLOBS[path]:
        raise ValueError(f"Unexpected upstream blob: {path}")
    return raw


def load_methods():
    namespace = {}
    exec(compile(source("exceptions.py"), "exceptions.py", "exec"), namespace)
    for path, owner, names in (
        ("agents/default.py", "DefaultAgent", {"run", "step", "query", "execute_actions"}),
        ("environments/local.py", "LocalEnvironment", {"_check_finished"}),
    ):
        tree = ast.parse(source(path))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner)
        methods = [m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name in names]
        exec(compile(ast.Module(body=methods, type_ignores=[]), path, "exec"), namespace)
    return namespace


def observe(methods, spec):
    events = []
    batches = iter(spec["steps"])

    def query(messages):
        events.append("query")
        return {"role": "assistant", "extra": {"actions": next(batches)}}

    def execute(output):
        events.append("action")
        methods["_check_finished"](env, output)
        return output

    def format_observations(message, outputs, variables):
        events.append("observe")
        return [{"role": "tool", "content": item["output"]} for item in outputs]

    env = SimpleNamespace(execute=execute)
    model = SimpleNamespace(format_message=dict, query=query, format_observation_messages=format_observations)
    config = SimpleNamespace(system_template="", instance_template="", step_limit=spec["step_limit"],
                             output_path=None, cost_limit=0, wall_time_limit_seconds=0)
    agent = SimpleNamespace(env=env, model=model, config=config, n_calls=0, cost=0, _start_time=0,
                            extra_template_vars={}, get_template_vars=dict,
                            save=lambda path: None, _render_template=str, handle_uncaught_exception=lambda e: None)
    agent.add_messages = lambda *messages: agent.messages.extend(messages)
    for name in ("step", "query", "execute_actions"):
        setattr(agent, name, methods[name].__get__(agent))
    result = methods["run"](agent)
    status = result["exit_status"]
    if status == "Submitted":
        events.append("submit")
        return events, status + " · " + result["submission"]
    if status == "LimitsExceeded":
        events.append("limit")
        return events, status
    raise ValueError(status)


def main():
    methods = load_methods()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    expected = [(c["id"], *observe(methods, c["input"])) for c in inputs]
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        raw = subprocess.check_output(cmd, cwd=HERE, input=json.dumps(inputs).encode(), timeout=30)
        actual = [(row["id"], [e["kind"] for e in row["events"]], row["result"]) for row in json.loads(raw)]
        if actual != expected:
            raise AssertionError((cmd, expected, actual))
    print(f"PASS: {len(inputs)} upstream mini-swe submission decisions x 2 implementations")


if __name__ == "__main__":
    main()
