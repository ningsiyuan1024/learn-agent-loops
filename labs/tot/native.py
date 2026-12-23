"""Compare teaching traces with the fixed propose/value/greedy branch of ToT."""
import ast
from contextlib import redirect_stdout
from functools import partial
import hashlib
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/princeton-nlp/tree-of-thought-llm/733b009f627f8e5c81c3e5461391d3aa3e0dd18f/src/tot/methods/bfs.py"
BLOB = "4675bb90804c071d3ce0fb4155a246ed3621ddd5"


def load_solver():
    if len(sys.argv) == 2:
        source = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            source = response.read()
    if hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() != BLOB:
        raise ValueError("Unexpected Tree of Thoughts source blob")
    names = {"solve", "get_values", "get_value", "get_proposals"}
    methods = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace = {"partial": partial, "itertools": itertools}
    exec(compile(ast.Module(body=methods, type_ignores=[]), URL, "exec"), namespace)
    return namespace


def path(text):
    return "/".join(text.splitlines())


def observe(namespace, spec):
    levels = spec["levels"]

    def scripted_gpt(prompt, **kwargs):
        stage, text = prompt
        labels = text.splitlines()
        if stage == "propose":
            children = levels[len(labels)][path(text) or "入口"]
            return ["\n".join(label for label, _ in children)]
        parent = "/".join(labels[:-1]) or "入口"
        children = levels[len(labels) - 1][parent]
        return [next(value for label, value in children if label == labels[-1])]

    namespace["gpt"] = scripted_gpt
    task = SimpleNamespace(steps=len(levels), get_input=lambda idx: "入口", value_cache={},
                           propose_prompt_wrap=lambda x, y: ("propose", y),
                           value_prompt_wrap=lambda x, y: ("value", y),
                           value_outputs_unwrap=lambda x, y, values: values[0])
    args = SimpleNamespace(backend="fixture", temperature=0, method_generate="propose",
                           method_evaluate="value", method_select="greedy",
                           n_evaluate_sample=1, n_select_sample=spec["width"])
    with redirect_stdout(io.StringIO()):
        paths, log = namespace["solve"](args, task, 0, to_print=False)
    events = []
    for row in log["steps"]:
        count = len(row["new_ys"])
        scores = "、".join(f"{path(y)}（{v}）" for y, v in zip(row["new_ys"], row["values"], strict=True))
        kept = "、".join(map(path, row["select_new_ys"]))
        events.extend([
            {"kind": "expand", "detail": f"第 {row['step'] + 1} 层展开 {len(row['ys'])} 条路径，生成 {count} 个候选。"},
            {"kind": "score", "detail": f"按生成顺序评分：{scores}。"},
            {"kind": "keep", "detail": f"本层保留：{kept}。"},
        ])
    return {"events": events, "result": "、".join(map(path, paths))}


def main():
    namespace = load_solver()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    expected = [{"id": c["id"], **observe(namespace, c["input"])} for c in inputs]
    for cmd in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        raw = subprocess.check_output(cmd, cwd=HERE, input=json.dumps(inputs).encode(), timeout=30)
        for actual, reference in zip(json.loads(raw), expected, strict=True):
            if actual != reference:
                raise AssertionError((cmd, reference, actual))
    print(f"PASS: {len(inputs)} Tree of Thoughts greedy search cases x 2 implementations")


if __name__ == "__main__":
    main()
