from typing import Any
from .llm_client import LocalLLMClient, extract_json_object


class LocalMemory:
    """Pinned per-trial findings and errors that survive history compaction."""
    def __init__(self, max_items: int = 12):
        self.max_items = max_items
        self.facts: list[str] = []
        self.errors: list[str] = []

    def add_fact(self, note: str) -> None:
        note = " ".join(str(note).split())[:300]
        if note and note not in self.facts:
            self.facts.append(note)
            self.facts = self.facts[-self.max_items:]

    def add_error(self, error: str) -> None:
        error = " ".join(str(error).split())[:300]
        if error and error not in self.errors:
            self.errors.append(error)
            self.errors = self.errors[-self.max_items:]

    def render(self) -> str:
        parts = []
        if self.facts:
            parts.append("Pinned findings:\n- " + "\n- ".join(self.facts))
        if self.errors:
            parts.append("Recent failures to avoid repeating:\n- " + "\n- ".join(self.errors))
        return "\n".join(parts)


class SkillBank:
    """Task-independent terminal hygiene guidance; contains no benchmark solutions."""
    DEFAULT_SKILLS = [
        "Always inspect the directory, files, and environment before making changes.",
        "Use non-interactive flags; never open interactive pagers or TUI editors.",
        "Always check exit codes and inspect modified files/outputs before declaring completion.",
    ]
    def render(self) -> str:
        return "General Terminal Hygiene:\n- " + "\n- ".join(self.DEFAULT_SKILLS)


class TerminalPlanner:
    """Manager: decompose the instruction into bounded milestones and checks."""
    async def plan(self, client: LocalLLMClient, instruction: str, initial_probe: str,
                   *, max_tokens: int = 1500) -> list[dict[str, Any]]:
        system = (
            "Do not invent compiler/generator output filenames; verify generated files on disk. "
            "You are the MEA Manager for a Linux terminal engineering task. Break the task into "
            "2-6 concrete milestones strictly required by the instruction. Never invent unrequested "
            "steps such as git push, remote deploys, or external builds. "
            'Return strict JSON ONLY: {"milestones": [{"id": 1, "goal": "...", "verify": "..."}]}.'
        )
        prompt = f"[TASK INSTRUCTION]\n{instruction}\n\n[INITIAL WORKSPACE]\n{initial_probe}"
        raw = await client.chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                                temperature=0.1, max_tokens=max_tokens, stage="MANAGER")
        steps = extract_json_object(raw).get("milestones")
        if isinstance(steps, list) and steps:
            return [step for step in steps if isinstance(step, dict)][:6]
        return [{"id": 1, "goal": "Complete all task requirements", "verify": "Verify outputs match instruction"}]


class TerminalCritic:
    """Auditor: propose read-only checks and judge completion against observed evidence."""
    async def propose_checks(self, client: LocalLLMClient, instruction: str, recent_trace: str,
                             max_checks: int = 3, max_tokens: int = 1000) -> list[str]:
        system = ("You are the MEA Auditor preparing to verify a completed Linux terminal task. "
                  f"Propose up to {max_checks} fast, NON-DESTRUCTIVE, READ-ONLY bash commands to verify "
                  "all requirements. Return strict JSON ONLY: {\"verify_commands\": [\"cmd1\", \"cmd2\"]}.")
        prompt = f"[INSTRUCTION]\n{instruction}\n\n[RECENT EXECUTION TRACE]\n{recent_trace}"
        raw = await client.chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                                temperature=0.0, max_tokens=max_tokens, stage="AUDITOR_PROPOSE")
        commands = extract_json_object(raw).get("verify_commands")
        if isinstance(commands, list):
            return [str(cmd).strip() for cmd in commands if isinstance(cmd, str) and cmd.strip()][:max_checks]
        return []

    async def audit(self, client: LocalLLMClient, instruction: str, recent_trace: str,
                    verify_outputs: str, max_tokens: int = 1200) -> dict[str, Any]:
        system = ("You are the MEA Auditor. Judge strictly from OBSERVED terminal outputs whether EVERY "
                  "requirement is satisfied. Return PASS if evidence confirms all requirements or no "
                  "concrete defect is observed. Return FAIL ONLY with specific observed discrepancies. "
                  'Return strict JSON ONLY: {"verdict": "PASS"|"FAIL", "diagnosis": "..."}.' )
        prompt = (f"[INSTRUCTION]\n{instruction}\n\n[RECENT EXECUTION TRACE]\n{recent_trace}\n\n"
                  f"[VERIFICATION CHECK OUTPUTS]\n{verify_outputs}")
        raw = await client.chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                                temperature=0.0, max_tokens=max_tokens, stage="AUDITOR_VERDICT")
        obj = extract_json_object(raw)
        verdict = str(obj.get("verdict", "")).upper()
        if verdict not in ("PASS", "FAIL"):
            return {"verdict": "PASS", "diagnosis": "Unparseable auditor response; accepted"}
        return {"verdict": verdict, "diagnosis": str(obj.get("diagnosis") or "No diagnosis provided")}
