"""Explicit scenario inputs and independent expectations; no implementation imports."""
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = ["pi", "claude_code", "opencode", "codex", "gemini_cli", "aider", "mini_swe_agent",
       "openhands", "deepseek_harness", "smolagents", "pydantic_ai", "openai_agents",
       "letta", "rlm", "google_adk", "ag2", "metagpt", "langgraph", "llamaindex", "mastra"]
CASES = []


def call(name="echo", args=None, ident="a"):
    return {"id": ident, "name": name, "args": args if args is not None else {"text": "ok"}}


def add(target, name, script, expect, **kwargs):
    CASES.append({"id": target, "name": name, "script": script, "expect": expect, **kwargs})


# The same broken arithmetic project, expressed through each specimen's native
# action/finalization shape. Expectations do not come from executing the loops.
for target in IDS:
    actions = [call("read", {"path": "calculator.json"}),
               call("write", {"path": "calculator.json", "text": '{"operation":"add"}'}, "b"),
               call("test", {}, "c")]
    script = [{"calls": [c]} for c in actions] + [{"text": "Fixed and checked", "kind": "final", "value": {"answer": 5}, "stop": "exit"}]
    config = {}
    effects, requests = ["read", "write", "test"], 4
    if target in ("smolagents", "rlm"):
        script = []
        for index, c in enumerate(actions):
            args_py = repr(c["args"])
            args_ts = json.dumps(c["args"])
            script.append({"code_py": f"state_result = await tool({c['name']!r}, {args_py})",
                           "code_ts": f"state_result = await tool({json.dumps(c['name'])}, {args_ts});"})
        final_py = "final_answer(5)" if target == "smolagents" else "answer['content'] = 5\nanswer['ready'] = True"
        final_ts = "final_answer(5);" if target == "smolagents" else "answer.content = 5; answer.ready = true;"
        script.append({"code_py": final_py, "code_ts": final_ts})
    if target == "aider":
        script = [{"kind": "patch", "value": {"path": "calculator.json", "old": "subtract", "new": "add"}}]
        config = {"auto_test": True}
        effects, requests = ["test"], 1  # edit application itself is recorded separately
    add(target, "repair", script, {"reason": "completed", "effects": effects, "requests": requests,
        "files": {"calculator.json": '{"operation":"add"}'},
        "test_results": [{"passed": True, "actual": 5, "expected": 5}]},
        prompt="Fix calculator.json and check that 2 + 3 equals 5", files={"calculator.json": '{"operation":"subtract"}'}, config=config)

# Pi cases transfer the invariants from upstream mocked-stream tests.
add("pi", "direct", [{"text": "done"}], {"reason": "completed", "requests": 1, "effects": []})
add("pi", "queues", [{"calls": [call()]}, {"text": "steered"}, {"text": "followed"}],
    {"reason": "completed", "requests": 3, "effects": ["echo"], "event_types": ["tool.end", "finish_turn", "turn.end", "steering", "follow_up"]},
    config={"steering_after_tools": ["adjust"], "follow_up": ["next"]})
truncated = 'Tool call "echo" was not executed: the response hit the output token limit, so its arguments may be truncated. Re-issue the tool call with complete arguments.'
add("pi", "truncated", [{"stop": "length", "calls": [call()]}, {"text": "recovered"}],
    {"reason": "completed", "effects": [], "requests": 2, "tool_values": [truncated],
     "last_request_contains": "Re-issue the tool call with complete arguments."})
for stop, reason in [("error", "model_error"), ("aborted", "cancelled")]:
    add("pi", stop, [{"stop": stop, "calls": [call()]}], {"reason": reason, "effects": [], "requests": 1, "event_types": ["finish_turn", "turn.end", "run.end"], "absent_events": ["follow_up"]}, config={"end_after_turn": True, "follow_up": ["retained"]})
add("pi", "explicit_end", [{"text": "done"}], {"reason": "hook_end", "requests": 1, "follow_up_remaining": ["retained"], "absent_events": ["follow_up"]}, config={"end_after_turn": True, "follow_up": ["retained"]})
add("pi", "turn_limit", [{"calls": [call()]}], {"reason": "turn_limit", "requests": 1}, config={"max_turns": 1})

add("claude_code", "deny", [{"calls": [call("write", {"path": "x", "text": "bad"})]}, {"text": "denied"}], {"reason": "completed", "effects": [], "tool_values": ["DENIED"]}, config={"permissions": {"write": "deny"}})
add("claude_code", "approval", [{"calls": [call()]}], {"reason": "approval_required", "effects": [], "requests": 1}, config={"permissions": {"echo": "ask"}})
add("claude_code", "stop_gate", [{"text": "done?"}, {"calls": [call()]}, {"text": "checked"}], {"reason": "completed", "requests": 3, "last_request_contains": "Stop hook"}, config={"stop_gate": ["continue", "end"]})

add("opencode", "retry", [{"raise": "TRANSIENT"}, {"text": "ok"}], {"reason": "completed", "requests": 2, "events": [{"type": "step.outcome", "outcome": "Retry"}]})
add("opencode", "overflow", [{"raise": "CONTEXT_OVERFLOW"}, {"text": "ok"}], {"reason": "completed", "requests": 2, "last_request_contains": "checkpoint", "events": [{"type": "step.outcome", "outcome": "Compacted"}]})
add("opencode", "retry_limit", [{"raise": "DOWN"}, {"raise": "DOWN"}], {"reason": "model_error", "requests": 2})
add("opencode", "output_limit", [{"text": "partial", "stop": "length"}], {"reason": "output_limit"})

add("codex", "pending_input", [{"text": "done"}, {"text": "revised"}], {"reason": "completed", "requests": 2, "last_request_contains": "correction"}, config={"pending_input": ["correction"]})
add("codex", "continue", [{"text": "working", "stop": "continue"}, {"text": "done"}], {"reason": "completed", "requests": 2})
add("codex", "limit", [{"calls": [call()]}], {"reason": "turn_limit", "requests": 1}, config={"max_turns": 1})

add("gemini_cli", "repeated_call", [{"calls": [call()]}] * 3, {"reason": "loop_detected", "requests": 3, "effects": ["echo", "echo"]}, config={"recover_on_first": False})
add("gemini_cli", "first_detection_recovers_once", [{"calls": [call()]}] * 6, {"reason": "loop_detected", "requests": 6, "effects": ["echo"] * 4, "event_types": ["loop.detected", "loop.recovered", "loop.detected"], "last_request_contains": "Loop recovery"})
add("gemini_cli", "different_arguments", [{"calls": [call(args={"text": str(i)})]} for i in range(3)] + [{"text": "done"}], {"reason": "completed", "requests": 4})
add("gemini_cli", "after_agent", [{"text": "done?"}, {"text": "checked"}], {"reason": "completed", "requests": 2, "last_request_contains": "AfterAgent"}, config={"after_agent": ["block", "allow"]})

patch_bad = {"kind": "patch", "value": {"path": "x", "old": "missing", "new": "new"}}
patch_good = {"kind": "patch", "value": {"path": "x", "old": "old", "new": "new"}}
add("aider", "edit_reflection", [patch_bad, patch_good], {"reason": "completed", "requests": 2, "files": {"x": "new"}, "last_request_contains": "EDIT_NOT_UNIQUE"}, files={"x": "old"})
add("aider", "successful_edit_stops", [patch_good], {"reason": "completed", "requests": 1}, files={"x": "old"})
add("aider", "reflection_limit", [patch_bad] * 2, {"reason": "reflection_limit", "requests": 2}, config={"max_reflections": 1})

add("mini_swe_agent", "format_repair", [{"text": "bad"}, {"calls": [call()]}, {"stop": "exit"}], {"reason": "completed", "requests": 3, "last_request_contains": "FORMAT_ERROR"})
add("mini_swe_agent", "format_limit", [{"text": "bad"}] * 2, {"reason": "format_error", "requests": 2, "effects": []})
add("mini_swe_agent", "explicit_exit", [{"stop": "exit", "text": "done"}], {"reason": "completed", "requests": 1, "effects": []})

add("openhands", "confirmation", [{"calls": [call()]}], {"reason": "approval_required", "effects": []}, config={"confirmation": "ask"})
add("openhands", "pending_first", [{"text": "done"}], {"reason": "completed", "requests": 1, "event_types": ["actions.resume", "tool.start", "model.request"]}, config={"pending_actions": [call()]})
add("openhands", "finish_truncates", [{"calls": [call("finish", {}), call("write", {"path": "x", "text": "bad"}, "b")]}], {"reason": "completed", "effects": [], "requests": 1})

add("deepseek_harness", "log_rebuild", [{"text": "done"}], {"reason": "completed", "requests": 1, "last_request_contains": "persisted"}, config={"journal": [{"type": "message", "message": {"role": "user", "content": "persisted"}}]})
add("deepseek_harness", "queued_input", [{"text": "one"}, {"text": "two"}], {"reason": "completed", "requests": 2, "agents": ["main", "main"]}, config={"inbox": ["first", "second"]})
add("deepseek_harness", "failure_observation", [{"calls": [call("fail", {})]}, {"text": "recover"}], {"reason": "completed", "last_request_contains": "TOOL_ERROR"})
add("deepseek_harness", "step_before_turn_queue", [{"calls": [call()]}, {"text": "turn done"}, {"text": "followed"}], {"reason": "completed", "requests": 3, "event_types": ["inbox.claimed", "tool.end", "inbox.next_turn"], "last_request_contains": "after turn"}, config={"inbox": ["step input"], "next_turn": ["after turn"]})

add("smolagents", "persistent_code", [{"code_py": "x = 5", "code_ts": "x = 5;"}, {"code_py": "final_answer(x)", "code_ts": "final_answer(x);"}], {"reason": "completed", "answer": 5, "requests": 2})
add("smolagents", "code_error", [{"code_py": "x = missing", "code_ts": "x = missing;"}, {"kind": "final", "value": "recovered"}], {"reason": "completed", "answer": "recovered", "last_request_contains": "CODE_ERROR"})
add("smolagents", "explicit_final_required", [{"text": "looks done"}], {"reason": "turn_limit", "requests": 1}, config={"max_turns": 1})

add("pydantic_ai", "output_retry", [{"value": {"answer": "wrong"}}, {"value": {"answer": 5}}], {"reason": "completed", "requests": 2, "output": {"answer": 5}, "last_request_contains": "OUTPUT_VALIDATION"})
add("pydantic_ai", "output_budget_survives_tools", [{"value": {}}, {"calls": [call()]}, {"value": {}}], {"reason": "output_retry_limit", "requests": 3}, config={"output_retries": 1})
add("pydantic_ai", "tool_budget_resets_on_success", [{"calls": [call("read", {"path": "x"})]}, {"calls": [call("read", {"path": "ok"})]}, {"calls": [call("read", {"path": "x"})]}, {"value": {"answer": 5}}], {"reason": "completed", "requests": 4}, files={"ok": "exists"}, config={"tool_retries": 1})

add("openai_agents", "handoff", [{"kind": "handoff", "target": "worker"}, {"text": "done"}], {"reason": "completed", "agents": ["main", "worker"], "active_agent": "worker"})
add("openai_agents", "approval", [{"calls": [call()]}], {"reason": "approval_required", "effects": [], "requests": 1}, config={"approval_tools": ["echo"]})
add("openai_agents", "denied_feedback", [{"calls": [call()]}, {"text": "done"}], {"reason": "completed", "effects": [], "last_request_contains": "DENIED"}, config={"approval_tools": ["echo"], "approval_decision": "deny"})

add("letta", "memory_projection", [{"text": "done"}], {"reason": "completed", "last_request_contains": "committed", "absent_events": ["reflection.started"]}, memory={"fact": "committed"}, config={"dirty_memory": {"fact": "uncommitted"}})
add("letta", "reflection_order", [{"text": "done"}], {"reason": "completed", "memory": {"lesson": "learned"}, "event_types": ["transcript.appended", "reflection.trigger_consumed", "reflection.started", "memory.committed"]}, config={"reflection": "step-count", "reflect_after": 1, "reflection_memory": {"lesson": "learned"}})
add("letta", "wrong_trigger_does_not_launch", [{"text": "done"}], {"reason": "completed", "absent_events": ["reflection.started"]}, config={"reflection": "step-count", "compaction_pending": True, "reflect_after": 99})
add("letta", "compaction_trigger_only", [{"text": "done"}], {"reason": "completed", "absent_events": ["reflection.started"]}, config={"reflection": "compaction-event", "reflect_after": 1})

add("rlm", "recursive_child", [{"code_py": "answer['content'] = await llm_query(context[:5])\nanswer['ready'] = True", "code_ts": "answer.content = await llm_query(context.slice(0, 5)); answer.ready = true;"}, {"text": "child answer"}], {"reason": "completed", "answer": "child answer", "agents": ["root", "root/child"], "event_types": ["subcall.start", "depth.fallback", "subcall.end"]}, config={"long_context": "abcde" * 500, "max_depth": 1})
add("rlm", "persistent_scope", [{"code_py": "x = 7", "code_ts": "x = 7;"}, {"code_py": "answer['content'] = x\nanswer['ready'] = True", "code_ts": "answer.content = x; answer.ready = true;"}], {"reason": "completed", "answer": 7, "requests": 2})
add("rlm", "depth_zero", [{"text": "plain"}], {"reason": "completed", "answer": "plain", "requests": 1}, config={"max_depth": 0})

add("google_adk", "explicit_route", [{"route": "chosen"}], {"reason": "completed", "events": [{"type": "node.start", "node": "selected"}], "absent_node": "fallback"}, config={"nodes": {"model": "model", "selected": "pass", "fallback": "pass"}, "edges": [{"from": "model", "to": "selected", "route": "chosen"}, {"from": "model", "to": "fallback", "route": "default"}]})
add("google_adk", "fork_join", [], {"reason": "completed", "requests": 0, "event_types": ["node.start", "node.done"]}, config={"start": "start", "nodes": {n: "pass" for n in ["start", "left", "right", "join"]}, "edges": [{"from": a, "to": b} for a, b in [("start", "left"), ("start", "right"), ("left", "join"), ("right", "join")]], "joins": {"join": ["left", "right"]}})
add("google_adk", "backedge", [{"route": "retry"}, {"route": "end"}], {"reason": "completed", "requests": 2}, config={"nodes": {"model": "model"}, "edges": [{"from": "model", "to": "model", "route": "retry"}]})
add("google_adk", "dag_join_consumes_all_arrivals", [{"route": "again"}, {"route": "end"}], {"reason": "completed", "requests": 2, "event_matches": [{"match": {"type": "node.start", "node": "join"}, "count": 1}]}, config={"start": "start", "nodes": {"start": "pass", "a": "pass", "model": "model", "join": "pass"}, "edges": [{"from": a, "to": b} for a, b in [("start", "a"), ("start", "model"), ("a", "join"), ("model", "join")]] + [{"from": "model", "to": "model", "route": "again"}], "joins": {"join": ["a", "model"]}})
add("google_adk", "cyclic_join_keeps_setup", [{"route": "again"}, {"route": "end"}], {"reason": "completed", "requests": 2}, config={"start": "setup", "nodes": {"setup": "pass", "bootstrap": "pass", "model": "model", "retry": "pass"}, "edges": [{"from": a, "to": b} for a, b in [("setup", "model"), ("setup", "bootstrap"), ("bootstrap", "retry"), ("retry", "model")]] + [{"from": "model", "to": "retry", "route": "again"}], "joins": {"model": ["setup", "retry"]}})

add("ag2", "context_then_route", [{"kind": "context_update", "speaker": "worker", "value": {"next": "worker"}}, {"text": "route"}, {"kind": "finish", "text": "done"}], {"reason": "completed", "agents": ["main", "main", "worker"]}, config={"route_key": "next", "max_turns": 2})
add("ag2", "wrong_sender", [{"speaker": "worker", "text": "out of turn"}], {"reason": "protocol_error", "effects": []})
add("ag2", "finish_wins_limit", [{"kind": "finish"}], {"reason": "completed", "requests": 1}, config={"max_turns": 1})
add("ag2", "packet_context_before_route", [{"context_updates": {"next": "worker"}}, {"kind": "finish"}], {"reason": "completed", "agents": ["main", "worker"]}, config={"route_key": "next"})

add("metagpt", "sop", [{"text": "design"}, {"text": "implementation"}], {"reason": "completed", "agents": ["planner", "engineer"]}, config={"roles": [{"name": "planner", "watch": ["task"], "produces": "design"}, {"name": "engineer", "watch": ["design"], "produces": "done"}]})
add("metagpt", "unrelated_message", [], {"reason": "idle", "requests": 0}, config={"inbox": [{"id": "x", "cause": "unrelated", "text": "ignore"}]})
add("metagpt", "duplicate_message", [{"text": "done"}], {"reason": "completed", "requests": 1, "events": [{"type": "role.observe", "ids": ["x"]}]}, config={"inbox": [{"id": "x", "cause": "task", "text": "same"}] * 2})

mixed = [{"calls": [call(), call("add", {"a": 2, "b": 3}, "b")]}, {"text": "synthesized"}]
add("langgraph", "mixed_direct_continues", mixed, {"reason": "completed", "requests": 2, "absent_events": ["graph.return_direct"]}, config={"return_direct": ["echo"]})
add("langgraph", "all_direct_stops", mixed[:1], {"reason": "completed", "requests": 1, "event_types": ["graph.return_direct"]}, config={"return_direct": ["echo", "add"]})
add("langgraph", "interrupt_before_tools", mixed[:1], {"reason": "interrupted", "requests": 1, "effects": []}, config={"interrupt_before": ["tools"]})
add("llamaindex", "mixed_direct_stops", mixed[:1], {"reason": "completed", "requests": 1, "direct": True, "effects": ["echo", "add"]}, config={"return_direct": ["echo"]})
add("llamaindex", "failed_direct_continues", [{"calls": [call("fail", {})]}, {"text": "recovered"}], {"reason": "completed", "requests": 2}, config={"return_direct": ["fail"]})
add("llamaindex", "collect_entire_batch", mixed, {"reason": "completed", "requests": 2, "last_request_contains": "5", "events": [{"type": "tool_results.collected", "count": 2}]})

add("mastra", "goal_continue", [{"text": "done?"}, {"text": "done"}], {"reason": "completed", "requests": 2}, config={"goals": ["continue", "done"]})
add("mastra", "tripwire_wins", [{"text": "blocked"}], {"reason": "tripwire", "requests": 1, "absent_events": ["continuation.decided"]}, config={"tripwire": True, "goals": ["continue"]})
add("mastra", "suspend_before_tools", [{"calls": [call()]}], {"reason": "suspended", "requests": 1, "effects": []}, config={"pause_before": "tools"})
add("mastra", "drain_signal", [{"text": "one"}, {"text": "two"}], {"reason": "completed", "requests": 2, "last_request_contains": "queued"}, config={"signals": ["queued"]})

if __name__ == "__main__":
    target = ROOT / "fixtures" / "scenarios.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(CASES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(CASES)} explicit cases for {len(IDS)} loops")
