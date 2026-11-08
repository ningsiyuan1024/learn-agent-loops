// Independent implementations, shared only through IO/type primitives.
import {run as pi} from "./pi.ts";
import {run as claude_code} from "./claude_code.ts";
import {run as opencode} from "./opencode.ts";
import {run as codex} from "./codex.ts";
import {run as gemini_cli} from "./gemini_cli.ts";
import {run as aider} from "./aider.ts";
import {run as mini_swe_agent} from "./mini_swe_agent.ts";
import {run as openhands} from "./openhands.ts";
import {run as deepseek_harness} from "./deepseek_harness.ts";
import {run as smolagents} from "./smolagents.ts";
import {run as pydantic_ai} from "./pydantic_ai.ts";
import {run as openai_agents} from "./openai_agents.ts";
import {run as letta} from "./letta.ts";
import {run as rlm} from "./rlm.ts";
import {run as google_adk} from "./google_adk.ts";
import {run as ag2} from "./ag2.ts";
import {run as metagpt} from "./metagpt.ts";
import {run as langgraph} from "./langgraph.ts";
import {run as llamaindex} from "./llamaindex.ts";
import {run as mastra} from "./mastra.ts";
import type {Loop} from "./core.ts";
export const LOOPS: Record<string, Loop> = {pi, claude_code, opencode, codex, gemini_cli,
  aider, mini_swe_agent, openhands, deepseek_harness, smolagents, pydantic_ai,
  openai_agents, letta, rlm, google_adk, ag2, metagpt, langgraph, llamaindex, mastra};
