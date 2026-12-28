import asyncio
import json
import os
import re
import time
from typing import Any

import httpx
from openai import AsyncOpenAI


def strip_thinking(text: str) -> str:
    """Remove Gemma channel thoughts, <think> blocks, and Harmony analysis channels."""
    if not text:
        return ""
    cleaned = text
    cleaned = re.sub(r"<\|channel>thought\b.*?<channel\|>", "", cleaned, flags=re.S)
    cleaned = re.sub(r"<\|channel>thought\b.*$", "", cleaned, flags=re.S)
    cleaned = cleaned.replace("<channel|>", "")
    cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.S | re.I)
    cleaned = re.sub(r"</?think>", "", cleaned, flags=re.I)
    if "<|channel|>final" in cleaned:
        cleaned = cleaned.split("<|channel|>final", 1)[-1]
        cleaned = re.sub(r"^(?:<\|constrain\|>[^\n<]*)?(?:<\|message\|>)?", "", cleaned)
        cleaned = cleaned.replace("<|return|>", "").replace("<|end|>", "")
    else:
        cleaned = re.sub(r"<\|channel\|>analysis\b.*?(<\|end\|>|<\|start\|>assistant|$)", "", cleaned, flags=re.S)
    return cleaned.strip()


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract a JSON object from model output after stripping model-specific thought markers."""
    cleaned = strip_thinking(text)
    if not cleaned:
        return {}
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except (ValueError, TypeError):
        pass
    blocks = re.findall(r"```(?:json)?\s*\n?(\{.*?\})\s*```", cleaned, flags=re.S | re.I)
    for block in reversed(blocks):
        try:
            obj = json.loads(block)
            if isinstance(obj, dict):
                return obj
        except (ValueError, TypeError):
            continue
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(cleaned[start:end + 1])
            if isinstance(obj, dict):
                return obj
        except (ValueError, TypeError):
            pass
    return {}


def estimate_tokens(messages: list[dict[str, Any]], *args: Any, **kwargs: Any) -> int:
    total_chars = sum(len(str(message.get("content", ""))) for message in messages)
    return (total_chars // 2) + 16 * len(messages) + 128


class LocalLLMClient:
    """Async OpenAI-compatible client for local llama-server/vLLM endpoints."""
    def __init__(self, base_url: str, model: str, api_key: str | None = None,
                 max_retries: int = 3, reasoning_effort: str | None = None):
        self.base_url = base_url
        self.model = model
        self.max_retries = max_retries
        self.reasoning_effort = reasoning_effort
        self._http = httpx.AsyncClient(trust_env=False, timeout=240.0)
        self._client = AsyncOpenAI(api_key=api_key or os.getenv("GEA_NSCC_API_KEY", "EMPTY"),
                                   base_url=base_url, http_client=self._http, max_retries=0)
        self.input_tokens = self.output_tokens = self.cached_tokens = self.calls = 0
        self.chars_per_token = 2.8
        self.call_logs: list[dict[str, Any]] = []

    async def aclose(self) -> None:
        await self._http.aclose()

    async def chat(self, messages: list[dict[str, str]], *, temperature: float = 0.0,
                   max_tokens: int = 2048, stage: str = "AGENT") -> str:
        use_reasoning = self.reasoning_effort is not None
        for attempt in range(self.max_retries):
            started = time.perf_counter()
            kwargs: dict[str, Any] = {
                "model": self.model, "messages": messages,
                "temperature": min(0.6, temperature + 0.2 * attempt) if attempt else temperature,
                "max_tokens": max_tokens,
            }
            if use_reasoning and self.reasoning_effort is not None:
                kwargs["reasoning_effort"] = self.reasoning_effort
            try:
                response = await self._client.chat.completions.create(**kwargs)
                message = response.choices[0].message
                content = message.content or ""
                reasoning = getattr(message, "reasoning_content", "") or ""
                if not reasoning and getattr(message, "model_extra", None):
                    reasoning = message.model_extra.get("reasoning_content", "") or ""
                raw_text = content if content.strip() else reasoning
                usage = response.usage
                prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
                completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
                details = getattr(usage, "prompt_tokens_details", None)
                cached = int(getattr(details, "cached_tokens", 0) or 0) if details else 0
                sent_chars = sum(len(str(m.get("content", ""))) for m in messages)
                if prompt_tokens > 200 and sent_chars > 200:
                    observed = (sent_chars / prompt_tokens) * 0.90
                    self.chars_per_token = max(1.5, min(3.3, observed))
                self.calls += 1
                self.input_tokens += prompt_tokens
                self.output_tokens += completion_tokens
                self.cached_tokens += cached
                self.call_logs.append({"stage": stage, "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "seconds": round(time.perf_counter() - started, 3), "raw_response": raw_text[:4000]})
                return raw_text
            except Exception as exc:
                error = str(exc).lower()
                if use_reasoning and any(term in error for term in ("reasoning_effort", "400", "unexpected")):
                    use_reasoning = False
                    continue
                if attempt + 1 == self.max_retries:
                    raise
                if not any(term in error for term in ("429", "500", "502", "503", "504", "timeout", "connection")):
                    raise
                await asyncio.sleep(min(20, 2 ** attempt * 2))
        raise RuntimeError("Unreachable retry loop")
