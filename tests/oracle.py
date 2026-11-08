"""Independent behavioral assertions over trace, effects and model-visible inputs."""
import json


def check(case, result):
    expected = case["expect"]
    assert result["reason"] == expected["reason"], (case["name"], result["reason"], expected["reason"])
    assert result["events"][-1] == {"type": "run.end", "reason": result["reason"]}
    assert sum(e["type"] == "run.end" for e in result["events"]) == 1
    if "effects" in expected:
        assert [c["name"] for c in result["effects"]] == expected["effects"]
    if "requests" in expected:
        assert len(result["requests"]) == expected["requests"]
    if "agents" in expected:
        assert [r["agent"] for r in result["requests"]] == expected["agents"]
    if "tool_values" in expected:
        assert [m["content"] for m in result["messages"] if m["role"] == "tool"] == expected["tool_values"]
    if "test_results" in expected:
        actual_checks = [m["content"] for m in result["messages"]
                         if m["role"] == "tool" and isinstance(m["content"], dict)
                         and "passed" in m["content"]]
        assert actual_checks == expected["test_results"], ("test_results", actual_checks)
    for key in ("files", "memory"):
        for name, value in expected.get(key, {}).items():
            assert result[key].get(name) == value, (key, name, result[key])
    for key in ("answer", "output", "direct", "active_agent", "follow_up_remaining"):
        if key in expected:
            assert result.get(key) == expected[key], (key, result.get(key), expected[key])
    if "last_request_contains" in expected:
        assert result["requests"]
        assert expected["last_request_contains"] in json.dumps(result["requests"][-1], ensure_ascii=False)
    event_types = [e["type"] for e in result["events"]]
    position = 0
    for wanted in expected.get("event_types", []):
        position = event_types.index(wanted, position) + 1
    for wanted in expected.get("events", []):
        assert any(all(e.get(k) == v for k, v in wanted.items()) for e in result["events"]), wanted
    for forbidden in expected.get("absent_events", []):
        assert forbidden not in event_types
    for counted in expected.get("event_matches", []):
        assert sum(all(e.get(k) == v for k, v in counted["match"].items()) for e in result["events"]) == counted["count"]
    if "absent_node" in expected:
        assert not any(e.get("node") == expected["absent_node"] for e in result["events"])
