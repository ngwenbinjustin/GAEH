# Architecture and execution flow

## Experimental arms

`VanillaTerminalAgent` and `MEATerminalAgent` share `_BaseTerminalAgent`, the same terminal execution interface, JSON action protocol, command timeout, output truncation, context management, and LLM client. The MEA flag gates the augmentation components so the baseline does not receive those interventions.

## Manager–Executor–Auditor flow

1. **Workspace probe:** `setup()` / `_probe_workspace()` records `pwd`, `whoami`, and `ls -la`.
2. **Manager:** `TerminalPlanner.plan()` receives the task and probe and returns 2–6 milestone objects (`id`, `goal`, `verify`). It falls back to a single generic milestone if parsing fails.
3. **Executor:** the shared loop requests a JSON action, parses `command` or compatible `cmd`, executes it through Harbor's environment, and appends the observation.
4. **Memory:** `LocalMemory` stores short successful findings and errors, then pins them into the next user context.
5. **Skills:** `SkillBank.render()` injects task-independent terminal hygiene rules.
6. **Stagnation / repair:** repeated command outcomes or malformed JSON can trigger a bounded repair prompt; the default maximum is 2 repairs.
7. **Auditor:** `TerminalCritic.propose_checks()` asks for read-only verification commands. `audit()` judges the observed trace and outputs. A concrete FAIL diagnosis is sent back for repair.
8. **Telemetry:** the agent writes `mea_trajectory.json` containing metadata, command trace, and LLM call summaries.

## Key helpers

- `truncate_output()` retains the head and tail of oversized output.
- `compact_history()` preserves system and pinned messages while retaining recent turns within an estimated token budget.
- `strip_thinking()` handles Gemma, `<think>`, and Harmony channel markers.
- `extract_json_object()` accepts direct JSON, fenced JSON, or an outer-brace extraction attempt.
- `resolve_context_limit()` and `resolve_reasoning_effort()` apply model-profile defaults.

## Important limitation

The Auditor's prompt requests read-only checks, but generated command execution is not made safe by that prompt. Isolation, resource controls, filesystem boundaries, network policy, and credential minimization must be enforced by the runtime environment.
