"""Shared IO primitives. Scheduling and stop decisions belong to each loop module."""
from __future__ import annotations

import ast
import asyncio
from copy import deepcopy
from dataclasses import dataclass, field
import inspect
import json
from typing import Any, Awaitable, Callable


class ModelFailure(Exception):
    pass


@dataclass
class ScriptedModel:
    """A finite response script; exhaustion is a test failure, never a final answer."""
    script: list[dict]
    requests: list[dict] = field(default_factory=list)
    cursor: int = 0

    async def respond(self, messages: list[dict], agent: str = "main") -> dict:
        self.requests.append({"agent": agent, "messages": deepcopy(messages)})
        if self.cursor >= len(self.script):
            raise AssertionError("MODEL_SCRIPT_EXHAUSTED")
        turn = deepcopy(self.script[self.cursor])
        self.cursor += 1
        if turn.get("raise"):
            raise ModelFailure(str(turn["raise"]))
        return turn


@dataclass
class World:
    """A deterministic filesystem/tool double. No shell, network, keys, or real files."""
    files: dict[str, str] = field(default_factory=dict)
    effects: list[dict] = field(default_factory=list)
    gates: dict[str, asyncio.Event] = field(default_factory=dict)
    memory: dict[str, str] = field(default_factory=dict)

    async def execute(self, call: dict, cancelled: Callable[[], bool] = lambda: False) -> Any:
        # An explicit scheduling checkpoint matches Promise-based fixture IO.
        await asyncio.sleep(0)
        name, args = call["name"], call.get("args", {})
        if args.get("gate"):
            await self.gates.setdefault(args["gate"], asyncio.Event()).wait()
        if cancelled():
            raise ValueError("CANCELLED")
        if name not in {"echo", "add", "read", "write", "test", "fail", "remember", "recall"}:
            raise ValueError("UNKNOWN_TOOL")
        if name == "add" and any(type(args.get(k)) not in (int, float) for k in ("a", "b")):
            raise ValueError("INVALID_ARGUMENTS")
        if name in {"read", "write"} and not isinstance(args.get("path"), str):
            raise ValueError("INVALID_ARGUMENTS")
        self.effects.append(deepcopy(call))
        if name == "echo":
            return args.get("text", "")
        if name == "add":
            return args["a"] + args["b"]
        if name == "read":
            if args["path"] not in self.files:
                raise ValueError("FILE_NOT_FOUND")
            return self.files[args["path"]]
        if name == "write":
            self.files[args["path"]] = args["text"]
            return "written"
        if name == "test":
            config = json.loads(self.files["calculator.json"])
            answer = 2 + 3 if config["operation"] == "add" else 2 - 3
            return {"passed": answer == 5, "actual": answer, "expected": 5}
        if name == "remember":
            self.memory[args["key"]] = args["value"]
            return "remembered"
        if name == "recall":
            return self.memory.get(args["key"], "")
        raise ValueError("TOOL_ERROR")


@dataclass
class Context:
    model: ScriptedModel
    world: World
    config: dict = field(default_factory=dict)
    messages: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    agent: str = "main"
    cancelled: bool = False
    on_event: Callable[[dict, "Context"], None] | None = None

    def emit(self, event_type: str, **data: Any) -> None:
        event = {"type": event_type, **data}
        self.events.append(deepcopy(event))
        if self.on_event:
            self.on_event(event, self)

    def append(self, role: str, content: Any, **data: Any) -> None:
        self.messages.append({"role": role, "content": deepcopy(content), **deepcopy(data)})

    async def ask(self) -> dict:
        """Record only IO; this helper makes no continue/stop decision."""
        self.emit("model.request", agent=self.agent)
        turn = await self.model.respond(self.messages, self.agent)
        self.append("assistant", turn.get("text", ""), turn=turn)
        self.emit("model.response", agent=self.agent)
        return turn

    async def tool(self, call: dict, *, persist: bool = True) -> dict:
        self.emit("tool.start", id=call["id"], name=call["name"])
        try:
            value = await self.world.execute(call, lambda: self.cancelled)
            result = {"id": call["id"], "value": value, "error": False}
        except asyncio.CancelledError:
            result = {"id": call["id"], "value": "CANCELLED", "error": True}
        except (ValueError, KeyError, TypeError) as exc:
            result = {"id": call["id"], "value": str(exc), "error": True}
        self.emit("tool.end", **result)
        if persist:
            self.append("tool", result["value"], id=result["id"], error=result["error"])
        return result

    def finish(self, reason: str, **data: Any) -> dict:
        self.emit("run.end", reason=reason)
        return {"reason": reason, "messages": deepcopy(self.messages),
                "events": deepcopy(self.events), "effects": deepcopy(self.world.effects),
                "files": deepcopy(self.world.files), "memory": deepcopy(self.world.memory),
                "requests": deepcopy(self.model.requests), **deepcopy(data)}


async def execute_fixture_code(code: str, bindings: dict, namespace: dict | None = None) -> dict:
    """Execute TRUSTED repository fixtures, not a sandbox for arbitrary model code.

    Top-level await permits real code-to-tool and recursive-model calls. This
    adapter is deliberately replaceable by an isolated executor in production.
    """
    if namespace is None:
        namespace = {}
    namespace.update({"__builtins__": {"str": str, "len": len, "sum": sum, "range": range}, **bindings})
    compiled = compile(code, "<trusted-fixture>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    pending = eval(compiled, namespace)
    if inspect.isawaitable(pending):
        await pending
    return {k: v for k, v in namespace.items() if k != "__builtins__" and k not in bindings}


def make_context(case: dict) -> Context:
    ctx = Context(ScriptedModel(deepcopy(case["script"])),
                  World(deepcopy(case.get("files", {})), memory=deepcopy(case.get("memory", {}))),
                  deepcopy(case.get("config", {})))
    ctx.append("user", case.get("prompt", "Solve the task"))
    return ctx
