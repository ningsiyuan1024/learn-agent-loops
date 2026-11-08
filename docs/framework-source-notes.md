# Framework loop source audit

Audit date: 2026-11-08. Pinned source and test blob identities are in [sources-frameworks.json](sources-frameworks.json).

This audit inspected primary source at pinned commits. It did not execute upstream test suites. Mock cases below are proposals to validate compact teaching implementations; the repository must not describe them as proving full native equivalence.

The 11 targets are concrete execution specimens, not 11 mutually exclusive loop paradigms. LangChain create_agent assembles LangGraph, Letta uses pi-ai provider adapters, and LlamaIndex agents use the separate Workflows runtime. Shared ancestry is recorded rather than hidden.

## Implementation-critical findings

- **Google ADK:** LoopAgent is deprecated at the pinned revision. Prefer the current Workflow trigger scheduler for the main specimen, and keep LoopAgent only as a labelled historical comparison. Workflow._run_impl performs SETUP, _run_loop, FINALIZE. Each node completion produces triggers for successors; explicit route tags suppress DEFAULT, while untagged edges always fire.
- **Letta:** ProviderTurnExecutor.execute is a single-turn provider-stream adapter, not the entire agent loop. The loop is in useConversationLoop/processConversation. Memory projection and post-turn reflection supply the selected distinction.
- **AG2:** Current ag2 is Network Hub + typed channels. Classic GroupChat/ConversableAgent moved to ag2ai/ag2-classic. A current Network specimen must not be documented using Classic speaker-selector internals.
- **LangChain versus LlamaIndex:** Current LangChain tools_to_model ends only when ALL executed client tools are return_direct. LlamaIndex aggregate_tool_results can stop on ANY non-error return_direct result. A mixed direct/non-direct batch is a useful differentiating test.
- **RLM:** Current completion detection is a REPL result final_answer (the environment sets answer["content"] and answer["ready"]), not an arbitrary textual FINAL marker. At a recursion-depth cap it calls a plain LM. On iteration exhaustion the upstream implementation asks for a fallback answer, so an explicit teaching limit result is a documented divergence.
- **Mastra:** Root GitHub license metadata reports NOASSERTION because the repository combines licenses. LICENSE.md explicitly assigns Apache-2.0 outside ee/ directories. The inspected loop-builder is outside ee/.
- **MetaGPT:** Pinned HEAD's last commit is 2026-01-21. Treat this as a mature/historical SOP implementation rather than evidence of current rapid maintenance.

## smolagents CodeAgent

Core: MultiStepAgent._run_stream; CodeAgent._step_stream.

The model produces a code action. The executor returns output, logs and is_final_answer. ActionStep stores the generated program, tool-call identity, observations and errors. A model-caused AgentError is stored and the loop continues; AgentGenerationError escapes. Optional periodic planning occurs before action steps. At max_steps, upstream produces a fallback final answer.

Mock contracts worth preserving:

1. Code/executor state persists between steps.
2. An execution/parsing failure appears in later model input.
3. Only the executor's final-answer signal ends the action loop.
4. Output and step-budget failure are distinguishable.

The source's Python interpreter is substantial. A teaching executor may be injected or implement an explicitly small instruction set; a finite interpreter must not claim arbitrary Python/JavaScript execution.

## Pydantic AI

Core: GraphAgentState.consume_output_retry; UserPromptNode; ModelRequestNode; CallToolsNode.

A proposed final answer still passes output validation. Rejected output increments a run-wide retry counter and supplies RetryFeedbackPart. Tool retry counts belong to ToolManager and are distinct from output retry counts. Interleaving a successful tool call must not silently reset the output retry budget.

The implementation can use a small JSON output schema and injected validator to exhibit the retry control flow. It should not claim to reimplement Pydantic's coercion, unions or streaming validation.

Verified test examples include test_result_pydantic_model_retry, test_output_validator_retries, and test_tool_retry_budget_survives_interleaved_tool_calls.

## OpenAI Agents SDK

Core: AgentRunner._run_impl and run_internal/run_loop.py; related TS Runner in packages/agents-core/src/run.ts.

The runner distinguishes next-run, handoff, final-output and interruption steps. Handoff updates the active agent while preserving a logical run. Approval creates a pending interruption; resume resolves that pending work from run state rather than replaying all previous model/tool work.

For a teaching implementation, explicitly represent active_agent, pending calls, approval decisions, message history and turn count. Test that an unapproved call causes no side effect, and approval after a serialized pause does not rerun completed calls. Full SDK RunState compatibility and hosted MCP approval identities remain out of scope.

## Letta Code

Core loop: useConversationLoop/processConversation in src/cli/app/use-conversation-loop.ts. Selected surrounding controls: compileLocalSystemPrompt and maybeLaunchPostTurnReflection.

The provider executor translates provider tool-call events into approval-request messages, then the conversation loop executes approved tools and sends returns. The local prompt compiler projects committed MemFS state and deferred memory metadata. Dirty working-tree memory is not equivalent to committed memory.

At end_turn, the transcript delta is appended BEFORE reflection triggers are evaluated, so a step-count threshold includes the just-finished turn. The pending compaction trigger is consumed, including when reflection is off or MemFS unavailable. Post-turn reflection is a separate subagent activity; it does not magically modify history retroactively.

A compact mock can store committed memory in a plain snapshot and inject the reflection worker; actual git/Cloud synchronization is excluded.

## Recursive Language Models

Core: RLM.completion, _completion_turn, _subcall.

The long prompt is exposed to the REPL; the model reads small slices and can recursively query children. Each child has its own execution context. The next depth is checked before spawning a child; at the cap the child is a plain model call.

Completion is carried by the environment's final_answer result. The loop appends per-turn prompts, generated programs and observations. Timeout/error/budget limits and max_iterations are separate constraints.

A deterministic test can substitute the REPL with an injected program executor, but it must still test a real parent/child control-flow stack and distinguish local variables between those environments.

## Google ADK

Current core: Workflow._run_impl, _run_loop, _schedule_ready_nodes; Graph.get_next_pending_nodes.

Node completions emit route values and downstream triggers. The scheduler handles ready work and awaits FIRST_COMPLETED tasks. For cyclic graphs, joins must wait for predecessor run generations rather than treating an old arrival as a new one. Resume/replay uses a recorded sequence barrier; a simple in-memory queue is not the full replay engine.

A current minimal specimen can cover explicit/default routing, fan-out, fan-in and a backedge. Document which graph features and join-generation rules it supports. LoopAgent's older ordered-subagent repeat/escalate control is still present but deprecated.

## AG2 Network

Core: Hub; WorkflowAdapter.initial_state/fold/validate_send/on_accepted/expected_next.

A workflow channel folds substantive envelopes into state. Context-only updates do not advance turns. Packet context updates apply BEFORE next-speaker selection. Typed Finish is the strongest terminal intent; typed Handoff can directly select a target. Otherwise TransitionGraph selects the next participant. validate_send rejects a substantive out-of-turn sender. Explicit finish reason wins over max_turns.

This operates above an individual model/tool loop. A deterministic reproduction should exercise two scripted agents through the channel and expose envelopes and next-speaker state. Network auth/transport durability is excluded.

## MetaGPT

Core: Role._observe, Role._think, Role._act, Role.react, Role.run; Environment.publish_message/run.

Each role has an inbox and a watched set of causes. _observe filters irrelevant and already observed messages. A role with no news suspends. React mode determines action selection: model-driven react, by_order, or plan_and_act. Actions emit messages that the environment distributes to recipients. The environment advances non-idle roles.

For a compact SOP scenario, use two or three roles with explicit cause dependencies. Test that unrelated messages and duplicates do not trigger the next stage. A task list alone does not reproduce this message/cause routing.

## LangChain / LangGraph

Assembly: create_agent and its conditional edge functions. Runtime: LangGraph PregelLoop in the separately pinned related source.

model_to_tools routes only unhandled tool-call IDs. tools_to_model ends when all executed client-side tools return_direct, or a successful structured-output tool provides the answer; otherwise it routes back to the model. Middleware can explicitly jump to nodes.

The minimal specimen may present a model/tools/END graph and checkpoint next-node state. Production checkpoint stores, Pregel reducers, pending-write replay and exactly-once side effects require separate implementation and tests. A snapshot of messages alone is not a complete runtime checkpoint.

## LlamaIndex Workflows

Workflow definition: Workflow.run in llama-agents; actual agent stages: BaseWorkflowAgent in separately pinned llama_index.

Typed event subscriptions select steps. parse_agent_output records expected tool-call count and emits one ToolCall per requested action. aggregate_tool_results uses collect_events with that expected count; partial result arrival must not start the next model turn. A non-error return_direct result may stop the agent.

Choose this event-dispatch/fan-in mechanism as the specimen. Workflow.run itself delegates to a runtime, so a reproduction should be described as an event-loop teaching implementation, not an exact copy of Workflow.run.

## Mastra

Core: AgenticLoopBuilder.buildIterationWorkflow/buildContinuationPredicate/build.

The outer workflow uses dowhile(iteration, predicate). The inner iteration explicitly sequences model execution, call mapping/foreach, model mapping, background checking, signal drain, task-complete checking, and goal handling. A tripwire is terminal even if a hook requests continuation.

Main-loop and durable-loop variants share topology but differ in step construction, state and transport. Implementing an in-memory stage cursor demonstrates suspend/resume ordering; it does not prove durable runtime compatibility or crash safety. Eager execution during model streaming is opt-in at the loop boundary and deliberately excluded for durable execution.

## Mock evidence and limits

The pinned upstream tests include fake code agents, injected models, reflection triggers, route graphs, protocol state folding, and local workflow fixtures. They offer patterns for deterministic tests. This audit did not execute them and does not assert every referenced suite is offline.

For local validation, every target should assert explicit expected effects, state, next-model input and stop reason. Python/TS agreement alone can preserve the same bug; add independently written expectations. Source-based reproduction claims should map each supported behavior to a pinned source location and an actual local test.
