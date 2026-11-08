"""Each entry imports an independently scheduled loop, not a flag on one engine."""
from . import (pi, claude_code, opencode, codex, gemini_cli, aider, mini_swe_agent,
              openhands, deepseek_harness, smolagents, pydantic_ai, openai_agents,
              letta, rlm, google_adk, ag2, metagpt, langgraph, llamaindex, mastra)

LOOPS = {module.__name__.rsplit(".", 1)[-1]: module.run for module in (
    pi, claude_code, opencode, codex, gemini_cli, aider, mini_swe_agent,
    openhands, deepseek_harness, smolagents, pydantic_ai, openai_agents,
    letta, rlm, google_adk, ag2, metagpt, langgraph, llamaindex, mastra)}
