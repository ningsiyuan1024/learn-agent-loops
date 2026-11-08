# Coding-agent source audit

Audited on 2026-11-08. The JSON manifest pins repository commits and Git blob hashes. These are independently written teaching reproductions of selected mechanisms, not drop-in ports. Reading upstream tests is evidence for designing our contracts; it is not evidence that upstream tests or native differential checks have passed. The `.cache/upstream/coding/` inspection copies must remain untracked.

## Selection implications

- CC is a documentation-based behavioral reference and is explicitly separated from source-backed entries.
- Repository age is secondary to a concrete mechanism: Aider supplies bounded editing reflection; mini-swe supplies a small environment/observation control baseline.
- OpenCode's `runner/index.ts` is an interface. Read `runner/step.ts` together with `session/execution.ts`; do not present the interface as the complete implementation.
- Current mini-swe model adapters normalize actions and observation messages. A fixed single-bash-block parser is a teaching fixture, not a claim about the current `DefaultAgent` implementation.
- Mock verification proves our documented contracts on controlled inputs. It does not prove provider compatibility, native framework parity, security, concurrency safety for all schedules, or real task capability.

## pi agent core

Repository: https://github.com/earendil-works/pi. Pinned commit: `6e2222a8dda06e3d69fad46d630f152f5873567a`. License reported by repository metadata: MIT.

Read entries:

- [packages/agent/src/agent-loop.ts](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/src/agent-loop.ts) — Git blob `cfc9401e5581847f6d5a9bb1815ab0f0e663f2e5`

Preserve in the teaching control flow:

- Nested tool/steering loop inside follow-up loop.
- Truncated tool-call batches fail without execution.
- Parallel completion events preserve source-ordered transcript results.
- finishTurn can end or request one continuation.

Deterministic mock cases to implement:

- tool batch settles before queued steering is injected.
- follow-up starts after a natural stop.
- parallel completion order differs from transcript order.
- length stop produces errors without tool side effects.
- finishTurn:end keeps queues unconsumed.
- error/abort hard-exits despite continuation hook.

Excluded unless separately implemented and tested:

- Provider wire protocols and incomplete JSON parsing.
- Dynamic tool declarations and all upstream hooks unless individually implemented.
- Native API, upstream event schema compatibility, benchmark equivalence.

Upstream offline-test reading:

- [packages/agent/test/agent-loop.test.ts](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts)
- [packages/agent/test/agent.test.ts](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent.test.ts)

## Claude Code behavioral reference

Evidence: official public documentation only, observed on 2026-11-08. No claimed native source version.

Read entries:

- [official-doc/how-claude-code-works](https://code.claude.com/docs/en/how-claude-code-works)

Preserve in the teaching control flow:

- Context gathering, actions and verification feed subsequent decisions.
- Queued user corrections are consumed after active tool calls finish.
- Interrupt stops active work and awaits user instruction.
- Permission decisions precede requested effects.

Deterministic mock cases to implement:

- denied action causes no tool side effect.
- queued correction appears after tool batch before next request.
- interrupt ends run before a later tool starts.
- verification failure leads to another model step.

Excluded unless separately implemented and tested:

- Undocumented native loop control flow.
- Claims of exact Claude Code implementation or event compatibility.
- Native cancellation and permission enforcement guarantees.

## OpenCode session runner

Repository: https://github.com/anomalyco/opencode. Pinned commit: `ece56ca58419083275f2a2a81ac28d05f4a1b89b`. License reported by repository metadata: MIT.

Read entries:

- [packages/core/src/session/runner/index.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/runner/index.ts) — Git blob `9f32886248b33237f0f0735961be84fcd57fbeb1`
- [packages/core/src/session/runner/step.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/runner/step.ts) — Git blob `4fa3178277e8328b66687a976bc0e58c9c1d5e82`
- [packages/core/src/session/execution.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/src/session/execution.ts) — Git blob `ce11a7a0f97dc235bcd351eca3e60ebc02a02588`

Preserve in the teaching control flow:

- Step outcome union separates completion, retry, compaction and output limits.
- Provider and local tool activity publish lifecycle facts.
- Interruption settles tool and step records.
- Execution coalesces process-local drains.

Deterministic mock cases to implement:

- retry appends failure evidence before next attempt.
- interrupted tool retains terminal failure state.
- compaction outcome schedules a replacement model request.
- no success event follows provider failure.

Excluded unless separately implemented and tested:

- Effect runtime and durable store semantics.
- Complete Location movement and reload protocol.
- Provider adapters and application UI.

Upstream offline-test reading:

- [packages/core/test/session-runner-tool-events.test.ts](https://github.com/anomalyco/opencode/blob/ece56ca58419083275f2a2a81ac28d05f4a1b89b/packages/core/test/session-runner-tool-events.test.ts)

## Codex CLI turn loop

Repository: https://github.com/openai/codex. Pinned commit: `c9b4267c370a755da12ec1c8648c2451163212b7`. License reported by repository metadata: Apache-2.0.

Read entries:

- [codex-rs/core/src/session/turn.rs](https://github.com/openai/codex/blob/c9b4267c370a755da12ec1c8648c2451163212b7/codex-rs/core/src/session/turn.rs) — Git blob `1fdf62faca3d396b4f1b6b7c64d879f99be7b2e9`
- [codex-rs/core/src/session/input_queue.rs](https://github.com/openai/codex/blob/c9b4267c370a755da12ec1c8648c2451163212b7/codex-rs/core/src/session/input_queue.rs) — Git blob `955491e708aaaaf5d066a873b713a99fb69e6e9c`

Preserve in the teaching control flow:

- run_turn samples until neither model work nor pending input remains.
- Pending input distinguishes user steering and agent mail.
- Stop hooks can add continuation input at proposed termination.
- Cancellation token participates in sampling and task execution.

Deterministic mock cases to implement:

- tool follow-up keeps sampling active.
- pending user input prevents natural turn completion.
- blocking stop hook yields one extra request.
- queued agent mail drains in delivery order.

Excluded unless separately implemented and tested:

- Responses transport and Rust task scheduler.
- All approvals, permissions, sandbox and process guarantees.
- Complete async compaction and mailbox causality.

Upstream offline-test reading:

- [codex-rs/core/src/session/input_queue.rs](https://github.com/openai/codex/blob/c9b4267c370a755da12ec1c8648c2451163212b7/codex-rs/core/src/session/input_queue.rs)

## Gemini CLI

Repository: https://github.com/google-gemini/gemini-cli. Pinned commit: `62bab5b232c15b925d31e655ce844ab939c882b7`. License reported by repository metadata: Apache-2.0.

Read entries:

- [packages/core/src/core/client.ts](https://github.com/google-gemini/gemini-cli/blob/62bab5b232c15b925d31e655ce844ab939c882b7/packages/core/src/core/client.ts) — Git blob `a65e3c3a95e52c3eb16fcfa657533946147fa610`
- [packages/core/src/services/loopDetectionService.ts](https://github.com/google-gemini/gemini-cli/blob/62bab5b232c15b925d31e655ce844ab939c882b7/packages/core/src/services/loopDetectionService.ts) — Git blob `62c693aef1ff76a8456ac2439030541ffc456f31`

Preserve in the teaching control flow:

- Streaming processTurn and bounded continuation.
- Repeated tool calls and cyclic/text patterns feed loop detection.
- First detected loop may recover; later detection ends sequence.
- Before/after agent hooks can stop or request continuation.

Deterministic mock cases to implement:

- repeated identical tool calls trigger configured detector.
- different arguments do not falsely match an identical-call fixture.
- first detection recovers, repeated detection stops.
- turn limit terminates without another request.

Excluded unless separately implemented and tested:

- Production detector thresholds, model-assisted detection and every text/code-fence heuristic.
- Google provider protocol and routing.
- Full context-management pipeline.

Upstream offline-test reading:

- [packages/core/src/services/loopDetectionService.test.ts](https://github.com/google-gemini/gemini-cli/blob/62bab5b232c15b925d31e655ce844ab939c882b7/packages/core/src/services/loopDetectionService.test.ts)

## Aider Coder

Repository: https://github.com/Aider-AI/aider. Pinned commit: `5dc9490bb35f9729ef2c95d00a19ccd30c26339c`. License reported by repository metadata: Apache-2.0.

Read entries:

- [aider/coders/base_coder.py](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/coders/base_coder.py) — Git blob `56613782b02e756085d930554b8f9deeadeebb28`

Preserve in the teaching control flow:

- run_one repeats send_message when reflected_message is set.
- Reflection count bounds automatic repair attempts.
- Edit application and configured lint/test feedback can drive another model request.

Deterministic mock cases to implement:

- failed edit or verification becomes next model-visible feedback.
- successful verification ends reflection.
- reflection limit stops before extra generation.
- partial response does not erase earlier message history.

Excluded unless separately implemented and tested:

- Full edit parsers and fuzzy matching.
- Repository map, git commits, provider integrations.
- Production shell execution and edit safety.

Upstream offline-test reading:

- [tests/basic/test_coder.py](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/tests/basic/test_coder.py)

## mini-swe-agent DefaultAgent

Repository: https://github.com/SWE-agent/mini-swe-agent. Pinned commit: `04d809ceab9df28f9adaed044884180159172930`. License reported by repository metadata: MIT.

Read entries:

- [src/minisweagent/agents/default.py](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/src/minisweagent/agents/default.py) — Git blob `ca310e37d7c61888c576f73f5e1790ac769407b1`

Preserve in the teaching control flow:

- step composes query and execute_actions.
- Actions are normalized model extras and observations are formatted back into history.
- run handles format errors and stops on an exit-role message.
- Step, cost and wall-time checks occur before another query.

Deterministic mock cases to implement:

- environment observation is present in next request.
- exit observation ends run without another model query.
- consecutive format failures hit dedicated budget.
- step limit blocks another query.

Excluded unless separately implemented and tested:

- Real shell/container environment and parser details.
- Cost accounting for provider-specific payloads.
- All save formats and timestamps.

Upstream offline-test reading:

- [tests/agents/test_default.py](https://github.com/SWE-agent/mini-swe-agent/blob/04d809ceab9df28f9adaed044884180159172930/tests/agents/test_default.py)

## OpenHands Software Agent SDK

Repository: https://github.com/OpenHands/software-agent-sdk. Pinned commit: `51ad22388a154d48353fac7a82cfd5255dbeefc1`. License reported by repository metadata: MIT.

Read entries:

- [openhands-sdk/openhands/sdk/agent/agent.py](https://github.com/OpenHands/software-agent-sdk/blob/51ad22388a154d48353fac7a82cfd5255dbeefc1/openhands-sdk/openhands/sdk/agent/agent.py) — Git blob `294dd9bf23a2675c75c082cbb628087de7788c13`

Preserve in the teaching control flow:

- Unmatched pending action events execute before new model sampling.
- Confirmation pauses an action batch and later resumes it.
- Action/observation pairs are conversation state.
- Finish actions truncate later work in a batch.

Deterministic mock cases to implement:

- waiting confirmation does not execute pending action.
- approved pending action executes without resampling.
- rejected action creates observation without side effect.
- finish action prevents later batch actions.

Excluded unless separately implemented and tested:

- Remote server and durable event-tree implementation.
- Security analyzer validity and operating-system isolation.
- Full condensation, critics and parallel tool executor.

Upstream offline-test reading:

- [tests/sdk/conversation/local/test_confirmation_mode.py](https://github.com/OpenHands/software-agent-sdk/blob/51ad22388a154d48353fac7a82cfd5255dbeefc1/tests/sdk/conversation/local/test_confirmation_mode.py)

## DeepSeek Harness ReactLoopAgent

Repository: https://github.com/deepseek-ai/deepseek-harness. Pinned commit: `fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159`. License reported by repository metadata: MIT.

Read entries:

- [packages/core/agent-loop/src/agent.ts](https://github.com/deepseek-ai/deepseek-harness/blob/fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159/packages/core/agent-loop/src/agent.ts) — Git blob `c4daa50c47c13fb86b94466774dfcac32b214076`

Preserve in the teaching control flow:

- Model requests reconstruct from session log and projected context.
- Inbox separates next-step and next-turn messages.
- Step/turn boundaries and assistant attempts are recorded.
- Recovery closes outstanding tool results on a failed step.

Deterministic mock cases to implement:

- next-step input is consumed before next-turn input.
- successful assistant attempt is committed once.
- failed attempt settles before retry.
- cancelled step closes pending tool records.

Excluded unless separately implemented and tested:

- Cordis plugin container and full event-sourced storage.
- Exact dense stream frames, surface projections and admission lifecycle.
- All retry/cache/cancellation causality contracts.

Upstream offline-test reading:

- [packages/core/agent-loop/tests/loop.spec.ts](https://github.com/deepseek-ai/deepseek-harness/blob/fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159/packages/core/agent-loop/tests/loop.spec.ts)
- [packages/core/agent-loop/tests/inbox.spec.ts](https://github.com/deepseek-ai/deepseek-harness/blob/fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159/packages/core/agent-loop/tests/inbox.spec.ts)
- [packages/core/agent-loop/tests/mock-adapter.ts](https://github.com/deepseek-ai/deepseek-harness/blob/fcc0ad462172522aaf5c93a7b2e01f6b9f0b0159/packages/core/agent-loop/tests/mock-adapter.ts)

## Pi mock patterns worth transferring

The following are exact test locations at the pinned snapshot; descriptions below are paraphrases. Prefer deferred promises or explicit scheduling gates to timing-only sleeps.

- **Truncated arguments** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L456). Return a length-ended assistant with otherwise schema-valid tool arguments, then a plain answer. Assert zero tool executions, one error result, and a later request carrying that error.
- **Parallel completion and persisted ordering** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L668). Hold the first tool behind a promise and let the second settle first. Assert end events follow completion order but model-visible tool results stay in original call order.
- **Steering after the complete batch** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L762). Expose queued input after the first tool starts. Assert both tools execute before the new user message is injected; the next request contains that message.
- **finishTurn boundary** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L1108). Record tool-result message emission, hook invocation, and turn end. Assert that exact ordering and inspect hook-visible completed context.
- **Hard exits win over continuation** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L1162). Return an error/aborted assistant while the hook asks to continue. Assert one request and no follow-up polling.
- **Explicit end preserves queued messages** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent-loop.test.ts#L1217). Ask to end in finishTurn and retain pending inputs. Assert queue callbacks and next-turn preparation are not called.
- **Active agent and cancellation** — [test location](https://github.com/earendil-works/pi/blob/6e2222a8dda06e3d69fad46d630f152f5873567a/packages/agent/test/agent.test.ts#L710). Gate a fake stream, attempt a concurrent prompt, then abort through the captured signal. Assert concurrency rejection and eventual settlement rather than an abandoned promise.

Pi has further tool declaration, hook mutation, model conversion, and context preparation behavior. A reproduction must list which are actually implemented. Do not advertise complete Pi equivalence from the cases above.
