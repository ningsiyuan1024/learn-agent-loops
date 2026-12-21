"""Gate-driven scheduling and serialized recovery regressions; no sleeps or real LLMs."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from loop_lab.core import Context, ScriptedModel, World, make_context
from loop_lab.registry import LOOPS


def call(name="echo", ident="a", **args):
    return {"id": ident, "name": name, "args": args or {"text": "ok"}}


class SchedulingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.network = patch.object(socket.socket, "connect", side_effect=AssertionError("NETWORK_DISABLED"))
        self.network.start()

    def tearDown(self):
        self.network.stop()

    async def test_pi_truncated_read(self):
        result = await LOOPS["pi"](make_context({"script": [
            {"stop": "length", "calls": [call("read", "r", path="example")]}, {"text": "ok"}]}))
        self.assertEqual(result["effects"], [])
        message = result["requests"][1]["messages"][-1]
        self.assertEqual(message, result["messages"][-2])
        self.assertEqual(message, {"role": "tool", "id": "r", "name": "read", "error": True,
                                   "content": 'Tool call "read" was not executed: the response hit the output token limit, so its arguments may be truncated. Re-issue the tool call with complete arguments.'})

    async def test_pi_follow_up_admission(self):
        for mode in (None, "one-at-a-time", "all"):
            with self.subTest(mode=mode):
                config = {"follow_up": ["a", "b"]}
                if mode:
                    config["follow_up_mode"] = mode
                result = await LOOPS["pi"](make_context({
                    "prompt": "task", "config": config, "script": [{"text": "ok"}] * 3}))
                users = [[m["content"] for m in r["messages"] if m["role"] == "user"]
                         for r in result["requests"]]
                middle = [] if mode == "all" else [["task", "a"]]
                self.assertEqual(users, [["task"], *middle, ["task", "a", "b"]])
                self.assertEqual(result["reason"], "completed")

    async def test_pi_steering_admission_per_request(self):
        first = ["task", "steer-1"]
        both = [*first, "steer-2"]
        for mode, expected in [(None, [first, both]), ("one-at-a-time", [first, both]), ("all", [both])]:
            with self.subTest(mode=mode):
                config = {"steering": ["steer-1", "steer-2"]}
                if mode is not None:
                    config["steering_mode"] = mode
                ctx = make_context({"prompt": "task", "config": config,
                                    "script": [{"text": "first"}, {"text": "second"}]})
                result = await LOOPS["pi"](ctx)
                users = [[m["content"] for m in r["messages"] if m["role"] == "user"]
                         for r in result["requests"]]
                self.assertEqual(users, expected)
                self.assertEqual(result["reason"], "completed")

    async def test_pi_steering_all_takes_a_snapshot(self):
        ctx = make_context({"config": {"steering": ["a", "b"], "steering_mode": "all"},
                            "script": [{"text": "first"}, {"text": "second"}]})

        def enqueue(event, current):
            if event["type"] == "steering" and event["text"] == "a":
                current.config["steering"].append("late")

        ctx.on_event = enqueue
        result = await LOOPS["pi"](ctx)
        self.assertEqual([[m["content"] for m in r["messages"][1:]] for r in result["requests"]],
                         [["a", "b"], ["a", "b", "first", "late"]])

    async def test_pi_steering_keeps_pending_messages_on_end(self):
        ctx = make_context({"config": {"steering": ["a", "b", "c"], "end_after_turn": True},
                            "script": [{"text": "first"}]})
        result = await LOOPS["pi"](ctx)
        self.assertEqual(result["reason"], "hook_end")
        self.assertEqual(result["steering_remaining"], ["b", "c"])

    async def test_pi_parallel_completion_vs_transcript_and_steering(self):
        ctx = make_context({"script": [{"calls": [call(ident="a", text="A", gate="hold"), call(ident="b", text="B")]}, {"text": "done"}]})
        hook_roles = []

        def observer(event, current):
            if event["type"] == "tool.start" and event["id"] == "a":
                current.config["steering"].append("adjust")
            if event["type"] == "tool.end" and event["id"] == "b":
                self.assertNotIn("adjust", [m["content"] for m in current.messages])
                current.world.gates["hold"].set()
            if event["type"] == "finish_turn":
                hook_roles.append([m["role"] for m in current.messages])
        ctx.on_event = observer
        result = await asyncio.wait_for(LOOPS["pi"](ctx), 2)
        self.assertEqual([e["id"] for e in result["events"] if e["type"] == "tool.end"], ["b", "a"])
        self.assertEqual([m["id"] for m in result["messages"] if m["role"] == "tool"], ["a", "b"])
        self.assertEqual(hook_roles[0], ["user", "assistant", "tool", "tool"])
        self.assertIn("adjust", json.dumps(result["requests"][1]))

    async def test_pi_sequential_declaration_overrides_parallel_default(self):
        ctx = make_context({"script": [{"calls": [call(ident="a"), call("add", "b", a=2, b=3)]}, {"text": "done"}], "config": {"sequential_tools": ["add"]}})
        result = await LOOPS["pi"](ctx)
        types = [(e["type"], e.get("id")) for e in result["events"] if e["type"].startswith("tool.")]
        self.assertEqual(types, [("tool.start", "a"), ("tool.end", "a"), ("tool.start", "b"), ("tool.end", "b")])

    async def test_cancel_at_model_boundary_has_no_effect(self):
        for target in ["pi", "claude_code", "codex", "opencode"]:
            with self.subTest(target=target):
                ctx = make_context({"script": [{"calls": [call("write", path="x", text="bad")]}]})
                ctx.on_event = lambda e, c: setattr(c, "cancelled", True) if e["type"] == "model.response" else None
                result = await LOOPS[target](ctx)
                self.assertEqual(result["reason"], "cancelled")
                self.assertEqual(result["effects"], [])

    async def test_pi_cancel_between_tools_preserves_result_pairing(self):
        ctx = make_context({"script": [{"calls": [call(ident="a"), call("write", "b", path="x", text="bad")]}], "config": {"parallel": False}})
        ctx.on_event = lambda e, c: setattr(c, "cancelled", True) if e["type"] == "tool.end" else None
        result = await LOOPS["pi"](ctx)
        self.assertEqual(result["reason"], "cancelled")
        self.assertEqual([x["name"] for x in result["effects"]], ["echo"])
        self.assertEqual([m["id"] for m in result["messages"] if m["role"] == "tool"], ["a", "b"])

    async def test_aider_cancel_before_direct_edit(self):
        ctx = make_context({"script": [{"kind": "patch", "value": {"path": "x", "old": "bad", "new": "good"}}], "files": {"x": "bad"}})
        ctx.on_event = lambda e, c: setattr(c, "cancelled", True) if e["type"] == "model.response" else None
        done = await LOOPS["aider"](ctx)
        self.assertEqual(done["reason"], "cancelled")
        self.assertEqual(done["files"]["x"], "bad")

    async def test_sdk_serialized_approval_resume_does_not_replay_effects(self):
        first = make_context({"script": [{"calls": [call(ident="a"), call("write", "b", path="x", text="ok")]}], "config": {"approval_tools": ["write"]}})
        paused = await LOOPS["openai_agents"](first)
        self.assertEqual(paused["reason"], "approval_required")
        snapshot = json.loads(json.dumps(paused["snapshot"]))
        second = Context(ScriptedModel([{"text": "done"}]), first.world, {"resume": snapshot, "approval_tools": ["write"], "approval_decision": "allow"})
        done = await LOOPS["openai_agents"](second)
        self.assertEqual([x["name"] for x in done["effects"]], ["echo", "write"])
        self.assertEqual(len(done["requests"]), 1)
        self.assertEqual(done["requests"][0]["messages"][-1]["id"], "b")

    async def test_langgraph_checkpoint_resumes_at_tools(self):
        first = make_context({"script": [{"calls": [call()]}], "config": {"interrupt_before": ["tools"]}})
        paused = await LOOPS["langgraph"](first)
        snapshot = json.loads(json.dumps(paused["snapshot"]))
        second = Context(ScriptedModel([{"text": "done"}]), first.world, {"resume": snapshot})
        done = await LOOPS["langgraph"](second)
        self.assertEqual(len(done["requests"]), 1)
        self.assertEqual([x["name"] for x in done["effects"]], ["echo"])
        self.assertEqual(done["events"][0], {"type": "graph.node", "node": "tools"})

    async def test_mastra_resume_after_signal_drain_preserves_continuation(self):
        first = make_context({"script": [{"text": "done?"}], "config": {"signals": ["queued"], "pause_before": "complete"}})
        paused = await LOOPS["mastra"](first)
        snapshot = json.loads(json.dumps(paused["snapshot"]))
        second = Context(ScriptedModel([{"text": "done"}]), first.world, {"resume": snapshot})
        done = await LOOPS["mastra"](second)
        self.assertEqual(done["reason"], "completed")
        self.assertEqual(len(done["requests"]), 1)
        self.assertIn("queued", json.dumps(done["requests"][0]))

    async def test_openhands_pending_action_resume_without_resampling(self):
        first = make_context({"script": [{"calls": [call()]}], "config": {"confirmation": "ask"}})
        paused = await LOOPS["openhands"](first)
        second = Context(ScriptedModel([{"text": "done"}]), first.world, {"pending_actions": json.loads(json.dumps(paused["pending_actions"]))}, messages=deepcopy(paused["messages"]))
        done = await LOOPS["openhands"](second)
        self.assertEqual([x["name"] for x in done["effects"]], ["echo"])
        self.assertEqual(len(done["requests"]), 1)
        self.assertEqual(done["events"][0]["type"], "actions.resume")

    async def test_rlm_recursive_environments_are_isolated(self):
        root = "x = 'parent'\nchild = await llm_query('child')\nanswer['content'] = {'parent': x, 'child': child}\nanswer['ready'] = True"
        child = "x = 'child'\nanswer['content'] = x\nanswer['ready'] = True"
        ctx = make_context({"script": [{"code_py": root}, {"code_py": child}], "config": {"max_depth": 2}})
        result = await LOOPS["rlm"](ctx)
        self.assertEqual(result["answer"], {"parent": "parent", "child": "child"})
        self.assertGreater(len(result["messages"]), 1)

    async def test_llama_fanin_waits_for_every_tool(self):
        ctx = make_context({"script": [{"calls": [call(ident="a", gate="hold", text="A"), call(ident="b", text="B")]}, {"text": "done"}]})
        def observer(e, c):
            if e["type"] == "tool.end" and e["id"] == "b":
                self.assertEqual(len(c.model.requests), 1)
                c.world.gates["hold"].set()
        ctx.on_event = observer
        done = await asyncio.wait_for(LOOPS["llamaindex"](ctx), 2)
        self.assertEqual(sum(m["role"] == "tool" for m in done["requests"][1]["messages"]), 2)

    async def test_adk_fast_successor_runs_before_slow_sibling_finishes(self):
        ctx = make_context({"script": [], "config": {"start": "start", "nodes": {n: "pass" for n in ["start", "slow", "fast", "after"]}, "edges": [{"from": a, "to": b} for a, b in [("start", "slow"), ("start", "fast"), ("fast", "after")]], "node_gates": {"slow": "hold"}}})
        def observer(e, c):
            if e == {"type": "node.start", "node": "after"}:
                self.assertNotIn({"type": "node.done", "node": "slow"}, c.events)
                c.world.gates["hold"].set()
        ctx.on_event = observer
        done = await asyncio.wait_for(LOOPS["google_adk"](ctx), 2)
        self.assertEqual(done["reason"], "completed")

    async def test_adk_limit_settles_started_work_before_return(self):
        ctx = make_context({"script": [], "config": {"start": "start", "nodes": {n: "pass" for n in ["start", "a", "b"]}, "edges": [{"from": "start", "to": x} for x in ["a", "b"]], "max_nodes": 2, "node_gates": {"a": "hold"}}})
        done = await asyncio.wait_for(LOOPS["google_adk"](ctx), 2)
        self.assertEqual(done["reason"], "node_limit")
        before = deepcopy(ctx.events)
        ctx.world.gates.setdefault("hold", asyncio.Event()).set()
        await asyncio.sleep(0)  # yield once, not a timing-based ordering assertion
        self.assertEqual(ctx.events, before)

    async def test_llama_event_limit_cleans_up_blocked_tools(self):
        ctx = make_context({"script": [{"calls": [call(gate="hold")]}], "config": {"max_events": 1}})
        done = await asyncio.wait_for(LOOPS["llamaindex"](ctx), 2)
        self.assertEqual(done["reason"], "event_limit")
        self.assertEqual(done["effects"], [])

    async def test_script_exhaustion_is_a_failure(self):
        with self.assertRaisesRegex(AssertionError, "MODEL_SCRIPT_EXHAUSTED"):
            await LOOPS["pi"](make_context({"script": []}))


if __name__ == "__main__":
    unittest.main()
