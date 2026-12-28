from pydantic import Field
from harbor.agents.options import AgentOptions

MODEL_PROFILES: dict[str, dict] = {
    "qwen3.8-27b-gguf": {"context_limit_tokens": 32768, "default_reasoning_effort": None, "thinking_style": "qwen38"},
    "gemma-4-26b-gguf": {"context_limit_tokens": 32768, "default_reasoning_effort": None, "thinking_style": "gemma4"},
    "local-slm": {"context_limit_tokens": 32768, "default_reasoning_effort": "low", "thinking_style": "gpt_oss"},
    "gpt-oss-20b": {"context_limit_tokens": 32768, "default_reasoning_effort": "low", "thinking_style": "gpt_oss"},
}


class MEATerminalOptions(AgentOptions):
    """Options shared by VanillaTerminalAgent and MEATerminalAgent."""
    max_turns: int | None = Field(default=None, description="Optional turn cap; None uses Harbor task timeout.")
    command_timeout_sec: int = Field(default=120, description="Per-command execution timeout inside container.")
    max_output_chars: int = Field(default=8000, description="Maximum retained command-output characters.")
    context_limit_tokens: int | None = Field(default=None, description="Model/server context limit; auto-detected if unset.")
    max_completion_tokens: int = Field(default=2048)
    temperature: float = Field(default=0.0)
    disable_thinking: bool = Field(default=True)
    max_api_retries: int = Field(default=3)
    max_consecutive_stagnation: int = Field(default=5, description="Stop/repair after repeated identical command outcomes.")
    planning: bool = Field(default=True)
    critic: bool = Field(default=True)
    memory: bool = Field(default=True)
    skills: bool = Field(default=True)
    max_repairs: int = Field(default=2)
    critic_verify_commands: int = Field(default=3)


def resolve_context_limit(model_name: str | None, override: int | None) -> int:
    if override is not None and override > 0:
        return override
    if model_name:
        key = model_name.split("/")[-1].lower()
        for prefix, profile in MODEL_PROFILES.items():
            if prefix in key:
                return int(profile["context_limit_tokens"])
    return 16384


def resolve_reasoning_effort(model_name: str | None, explicit: str | None, disable_thinking: bool) -> str | None:
    if explicit is not None:
        return explicit
    if not disable_thinking:
        return None
    if model_name:
        key = model_name.split("/")[-1].lower()
        for prefix, profile in MODEL_PROFILES.items():
            if prefix in key:
                return profile["default_reasoning_effort"]
    return None
