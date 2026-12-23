"""Execute three pinned Magentic-One methods with a scripted ledger and recorded bus."""
import ast
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as Record
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/microsoft/autogen/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py"
BLOB = "176789257ba792c7b7b0151d002730dacd0bb7b2"


def original_methods():
    if len(sys.argv) == 2:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != BLOB:
        raise ValueError("Unexpected Magentic-One source blob")
    cls = next(n for n in ast.parse(data).body if isinstance(n, ast.ClassDef)
               and n.name == "MagenticOneOrchestrator")
    names = {"_orchestrate_step", "_update_task_ledger", "_reenter_outer_loop"}
    methods = [n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name in names]
    namespace = dict.fromkeys(
        "CancellationToken UserMessage AssistantMessage GroupChatReset AgentId TextMessage "
        "GroupChatMessage DefaultTopicId GroupChatAgentResponse Response GroupChatRequestPublish".split(),
        Record,
    )
    namespace.update(json=json, extract_json_from_str=lambda content: [json.loads(content)])
    exec(compile(ast.Module(body=methods, type_ignores=[]), URL, "exec"), namespace)
    return {name: namespace[name] for name in names}


async def observe(spec, methods):
    ledger = iter(spec["ledger"])
    participants = ["客服", "财务"]
    kinds, scores, speakers, resets = [], [], [], []

    async def model(messages, **kwargs):
        prompt = messages[-1].content
        if prompt == "facts":
            kinds.extend(["score", "update"])
            scores.append(team._n_stalls)
            return Record(content="new facts")
        if prompt == "plan":
            return Record(content="new plan")
        entry = next(ledger)
        kinds.append("assess")
        answers = dict(is_request_satisfied=entry.get("done", False), is_progress_being_made=entry["progress"],
                       is_in_loop=entry["loop"], next_speaker=entry["speaker"], instruction_or_question="核查")
        return Record(content=json.dumps({k: {"answer": v, "reason": entry["note"]} for k, v in answers.items()}))

    async def publish(message, topic_id, **kwargs):
        if topic_id.type in participants:
            kinds.extend(["score", "dispatch"])
            scores.append(team._n_stalls)
            speakers.append(topic_id.type)
        elif topic_id.type == "team" and message.response.chat_message.content == "new plan":
            if resets != participants or team._facts != "new facts":
                raise AssertionError("Replan broadcast without facts and participant resets")
            resets.clear()
            kinds.append("restart")

    async def reset(message, recipient, **kwargs):
        resets.append(recipient.type)

    async def finish(reason, token):
        kinds.append("finish")

    async def ignore(*args):
        pass

    team = Record(
        _n_rounds=0, _max_turns=None, _n_stalls=0, _max_stalls=spec["max_stalls"],
        _task="退款核查", _team_description="", _facts="", _plan="", _max_json_retries=1,
        _model_client=Record(model_info={}, create=model), _get_compatible_context=lambda ctx: ctx,
        _thread_to_context=list, _get_progress_ledger_prompt=lambda *_: "assess",
        _get_task_ledger_facts_update_prompt=lambda *_: "facts", _get_task_ledger_plan_update_prompt=lambda *_: "plan",
        _get_task_ledger_full_prompt=lambda task, team, facts, plan: plan,
        _name="manager", id=Record(key="room"), _participant_names=participants,
        _participant_name_to_topic_type={name: name for name in participants},
        _emit_team_events=False, _runtime=Record(send_message=reset), _message_thread=[],
        _output_message_queue=asyncio.Queue(), _output_topic_type="output", _group_topic_type="team",
        _log_message=ignore, update_message_thread=ignore, publish_message=publish, _prepare_final_answer=finish,
    )
    for name, method in methods.items():
        setattr(team, name, method.__get__(team))
    while not kinds or kinds[-1] != "finish":
        await team._orchestrate_step(None)
    result = f"重规划 {kinds.count('restart')} 次，派发 {len(speakers)} 次，停滞计数 {team._n_stalls}"
    return kinds, [f"停滞计数变为 {n}。" for n in scores], [f"交给{name}继续核查。" for name in speakers], result


async def main():
    methods = original_methods()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    inputs = [{"id": c["id"], "input": c["input"]} for c in cases]
    expected = {c["id"]: await observe(c["input"], methods) for c in inputs}
    for command in ([sys.executable, "loop.py"], ["node", "loop.ts"]):
        rows = json.loads(subprocess.check_output(command, input=json.dumps(inputs).encode(), cwd=HERE, timeout=30))
        for case, row in zip(inputs, rows, strict=True):
            events = row["events"]
            actual = ([e["kind"] for e in events], [e["detail"] for e in events if e["kind"] == "score"],
                      [e["detail"] for e in events if e["kind"] == "dispatch"], row["result"])
            if row["id"] != case["id"] or actual != expected[case["id"]]:
                raise AssertionError((command, case["id"], expected[case["id"]], actual))
    print(f"PASS: {len(cases)} upstream Magentic-One decisions x 2 implementations")


if __name__ == "__main__":
    asyncio.run(main())
