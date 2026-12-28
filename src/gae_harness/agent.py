import hashlib
import json
import shlex
from typing import Any

from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities
from harbor.agents.terminus_2.terminus_2 import Terminus2
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from .components import LocalMemory, SkillBank, TerminalCritic, TerminalPlanner
from .config import MEATerminalOptions, resolve_context_limit, resolve_reasoning_effort
from .llm_client import LocalLLMClient, estimate_tokens, extract_json_object


def truncate_output(text: str | None, max_chars: int) -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    head = int(max_chars * 0.4)
    tail = max_chars - head - 60
    omitted = len(text) - head - max(tail, 0)
    return f"{text[:head]}\n... [TRUNCATED {omitted} chars] ...\n{text[-max(tail, 0):]}"


def compact_history(system_msg: dict[str, str], pinned_user_msg: dict[str, str],
                    turns: list[dict[str, str]], budget_tokens: int,
                    chars_per_token: float = 2.8) -> list[dict[str, str]]:
    """Keep system + pinned task/memory message + as many recent turns as fit."""
    base = [system_msg, pinned_user_msg]
    kept: list[dict[str, str]] = []
    for msg in reversed(turns):
        candidate = base + [msg] + kept
        if estimate_tokens(candidate, chars_per_token) <= budget_tokens:
            kept.insert(0, msg)
        else:
            break
    if not kept and turns:
        latest = dict(turns[-1])
        avail_chars = max(500, (budget_tokens - estimate_tokens(base, chars_per_token)) * 2)
        latest["content"] = truncate_output(latest["content"], avail_chars)
        kept = [latest]
    return base + kept


class _BaseTerminalAgent(BaseAgent):
    """Shared Harbor BaseAgent infrastructure for fair Vanilla vs MEA comparison."""
    capabilities = AgentCapabilities(base_url=True, reasoning_effort=True)
    MODEL_CONNECTION = Terminus2.MODEL_CONNECTION
    options_model = MEATerminalOptions
    options: MEATerminalOptions
    _use_mea: bool = False

    def version(self) -> str | None:
        return "0.1.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        self._initial_probe = await self._probe_workspace(environment)

    async def _probe_workspace(self, environment: BaseEnvironment) -> str:
        result = await environment.exec("pwd && whoami && ls -la",
                                        timeout_sec=min(30, self.options.command_timeout_sec))
        output = (result.stdout or "") + ("\nSTDERR:\n" + result.stderr if result.stderr else "")
        return truncate_output(output.strip(), 3000)

    async def _exec_formatted(self, environment: BaseEnvironment, command: str) -> tuple[int, str]:
        try:
            result = await environment.exec(command, timeout_sec=self.options.command_timeout_sec)
            rc = result.return_code
            chunks = []
            if result.stdout:
                chunks.append(f"STDOUT:\n{result.stdout.rstrip()}")
            if result.stderr:
                chunks.append(f"STDERR:\n{result.stderr.rstrip()}")
            body = "\n".join(chunks) if chunks else "<no output>"
            return rc, truncate_output(f"[exit_code={rc}]\n{body}", self.options.max_output_chars)
        except Exception as exc:
            return -1, f"[execution_error: {type(exc).__name__}: {exc}]"

    def _served_model_id(self) -> str:
        return self._parsed_model_name or self.model_name or "local-slm"

    def _resolved_base_url(self) -> str:
        return self._execution_base_url or self._base_url or "http://127.0.0.1:8000/v1"

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        model_id = self._served_model_id()
        base_url = self._resolved_base_url()
        ctx_limit = resolve_context_limit(model_id, self.options.context_limit_tokens)
        reasoning_effort = resolve_reasoning_effort(model_id, self.options.reasoning_effort,
                                                     self.options.disable_thinking)
        history_budget = max(2048, ctx_limit - self.options.max_completion_tokens - 2048)
        client = LocalLLMClient(base_url=base_url, model=model_id,
                                max_retries=self.options.max_api_retries,
                                reasoning_effort=reasoning_effort)
        initial_probe = getattr(self, "_initial_probe", None) or await self._probe_workspace(environment)
        turns: list[dict[str, str]] = []
        trace_log: list[dict[str, Any]] = []
        memory = LocalMemory()
        plan: list[dict[str, Any]] = []
        repairs = n_turns = 0
        stagnated = False
        last_sig: str | None = None
        repeat_count = 0
        try:
            if self._use_mea and self.options.planning:
                plan = await TerminalPlanner().plan(client, instruction, initial_probe)
            system_content = (
                "You are an autonomous Linux terminal agent solving a task inside a container.\n"
                "At each step, respond with strict JSON ONLY (no prose outside JSON):\n"
                '{"thought": "brief reasoning", "command": "bash command to run", "done": false}\n'
                "When all requirements are verified complete, respond with:\n"
                '{"thought": "brief verification summary", "command": "", "done": true}\n'
                "Rules: Standard Linux bash only (tools like apply_patch are NOT installed; edit files with python3, cat <<'EOF', sed, or patch). Never run interactive editors/pagers. Keep commands concise and inspect outputs."
            )
            if self._use_mea and self.options.skills:
                system_content += "\n\n" + SkillBank().render()
            system_msg = {"role": "system", "content": system_content}

            def build_pinned_msg() -> dict[str, str]:
                parts = [f"[TASK INSTRUCTION]\n{instruction}", f"[INITIAL WORKSPACE]\n{initial_probe}"]
                if plan:
                    parts.append("[MEA IMPLEMENTATION PLAN]\n" + json.dumps(plan, indent=2))
                if self._use_mea and self.options.memory:
                    rendered = memory.render()
                    if rendered:
                        parts.append("[MEA LOCAL MEMORY]\n" + rendered)
                return {"role": "user", "content": "\n\n".join(parts)}

            critic = TerminalCritic()
            invalid_json_streak = 0
            while True:
                if self.options.max_turns is not None and n_turns >= self.options.max_turns:
                    break
                n_turns += 1
                stage_name = "EXECUTOR" if repairs == 0 else f"REPAIR_{repairs}"
                raw = None
                for ctx_try in range(3):
                    budget_now = max(2048, int(history_budget * (0.7 ** ctx_try)))
                    messages = compact_history(system_msg, build_pinned_msg(), turns,
                                                budget_now, client.chars_per_token)
                    try:
                        raw = await client.chat(messages, temperature=self.options.temperature,
                                                max_tokens=self.options.max_completion_tokens,
                                                stage=stage_name)
                        break
                    except Exception as exc:
                        err = str(exc).lower()
                        if ctx_try < 2 and any(term in err for term in ("context", "exceeds", "maximum context", "400")):
                            turns = turns[len(turns) // 2:] if len(turns) > 2 else []
                            continue
                        raise
                assert raw is not None
                action = extract_json_object(raw)
                raw_cmd = action.get("command")
                if not raw_cmd and "cmd" in action:
                    value = action.get("cmd")
                    if isinstance(value, list) and value:
                        if len(value) >= 3 and value[0] in ("bash", "sh", "/bin/bash", "/bin/sh") and value[1] in ("-c", "-lc"):
                            raw_cmd = value[2]
                        else:
                            raw_cmd = shlex.join(str(part) for part in value)
                    elif isinstance(value, str):
                        raw_cmd = value
                cmd = str(raw_cmd or "").strip()
                done = bool(action.get("done", False))

                if not action or (not cmd and not done):
                    invalid_json_streak += 1
                    turns.append({"role": "assistant", "content": raw[:1000]})
                    turns.append({"role": "user", "content":
                        'Invalid format. Respond with strict JSON ONLY: {"thought": "...", "command": "...", "done": false} or {"thought": "...", "command": "", "done": true}.'})
                    if invalid_json_streak >= 4:
                        stagnated = True
                        if self._use_mea and self.options.critic and repairs < self.options.max_repairs:
                            repairs += 1
                            invalid_json_streak = 0
                            turns.append({"role": "user", "content":
                                f"[MEA HARNESS WARNING - REPAIR {repairs}/{self.options.max_repairs}]\nRepeated JSON parsing/truncation failure. Be concise and return only valid JSON."})
                            continue
                        break
                    continue
                invalid_json_streak = 0

                if cmd:
                    rc, obs = await self._exec_formatted(environment, cmd)
                    turns.append({"role": "assistant", "content": json.dumps(action)})
                    turns.append({"role": "user", "content": f"Command output:\n{obs}"})
                    trace_log.append({"turn": n_turns, "command": cmd, "rc": rc, "output": obs})
                    if self._use_mea and self.options.memory:
                        if rc != 0:
                            memory.add_error(f"`{cmd[:60]}` (rc={rc}): {obs[:120].strip()}")
                        else:
                            clean = obs.replace("\n", " ").strip()[:100] if obs.strip() else "Success"
                            memory.add_fact(f"`{cmd[:50]}` -> {clean}")
                    signature = hashlib.sha256(f"{cmd}\n{rc}\n{obs[:500]}".encode()).hexdigest()
                    if signature == last_sig or rc != 0:
                        repeat_count += 1
                    else:
                        last_sig = signature
                        repeat_count = 1
                    if repeat_count >= self.options.max_consecutive_stagnation:
                        stagnated = True
                        if self._use_mea and self.options.critic and repairs < self.options.max_repairs:
                            repairs += 1
                            repeat_count = 0
                            turns.append({"role": "user", "content":
                                f"[MEA HARNESS WARNING - REPAIR {repairs}/{self.options.max_repairs}]\nRepeated commands or consecutive command failures. Inspect evidence and change approach; do not repeat the failing command verbatim."})
                            continue
                        break
                    is_test_tool = any(tool in cmd for tool in ("pytest", "python -m unittest", "make test", "ctest", "cargo test"))
                    if rc == 0 and is_test_tool and self._use_mea and self.options.critic:
                        recent = "\n".join(f"$ {item.get('command') or ('[critic_verify] ' + item.get('critic_check', ''))}\n{item['output'][:800]}" for item in trace_log[-6:])
                        verdict = await critic.audit(client, instruction, recent, obs)
                        if str(verdict.get("verdict", "")).upper() == "PASS":
                            done = True
                            break
                    if not done:
                        continue

                if self._use_mea and self.options.critic and repairs < self.options.max_repairs:
                    recent = "\n".join(f"$ {item.get('command') or ('[critic_verify] ' + item.get('critic_check', ''))}\n{item['output'][:800]}" for item in trace_log[-6:])
                    checks = await critic.propose_checks(client, instruction, recent,
                                                         max_checks=self.options.critic_verify_commands)
                    verify_blocks = []
                    for check in checks:
                        v_rc, v_obs = await self._exec_formatted(environment, check)
                        verify_blocks.append(f"$ {check}\n{v_obs}")
                        trace_log.append({"turn": n_turns, "critic_check": check, "rc": v_rc, "output": v_obs})
                    verify_text = "\n\n".join(verify_blocks) if verify_blocks else "<no extra checks run>"
                    verdict = await critic.audit(client, instruction, recent, verify_text)
                    if verdict.get("verdict") == "FAIL":
                        repairs += 1
                        if self.options.memory:
                            memory.add_error(f"Auditor FAIL #{repairs}: {verdict.get('diagnosis', 'Check failed')}")
                        turns.append({"role": "assistant", "content": json.dumps(action)})
                        turns.append({"role": "user", "content":
                            f"[MEA AUDITOR REJECTED COMPLETION - REPAIR {repairs}/{self.options.max_repairs}]\nDiagnosis: {verdict.get('diagnosis', 'Acceptance criteria not met')}\nVerification outputs:\n{truncate_output(verify_text, 2500)}\nFix the remaining issues and verify before setting done=true."})
                        continue
                break
        finally:
            await client.aclose()
            context.n_input_tokens = client.input_tokens
            context.n_output_tokens = client.output_tokens
            context.n_cache_tokens = client.cached_tokens
            context.metadata = {"agent_mode": "mea" if self._use_mea else "vanilla", "model": model_id,
                "context_limit_tokens": ctx_limit, "reasoning_effort": reasoning_effort,
                "turns": n_turns, "repairs": repairs, "stagnated": stagnated,
                "llm_calls": client.calls, "plan": plan, "memory_facts": memory.facts,
                "memory_errors": memory.errors}
            try:
                self.logs_dir.mkdir(parents=True, exist_ok=True)
                (self.logs_dir / "mea_trajectory.json").write_text(json.dumps(
                    {"metadata": context.metadata, "trace": trace_log, "llm_calls": client.call_logs}, indent=2))
            except Exception:
                pass


class VanillaTerminalAgent(_BaseTerminalAgent):
    _use_mea = False
    @staticmethod
    def name() -> str:
        return "vanilla-terminal"


class MEATerminalAgent(_BaseTerminalAgent):
    _use_mea = True
    @staticmethod
    def name() -> str:
        return "mea-terminal"
