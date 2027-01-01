"""Model providers.

Every call is a plain chat completion with no tools, so web search is off by
construction. An unknown provider name fails loudly. The fake provider exists
only for tests and demos; it is refused unless the caller asks for it, and any
run that uses it is stamped FAKE in its manifest and report.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from typing import Protocol

from pydantic import BaseModel, Field

PLACEHOLDER_MODELS = {"", "CHANGE_ME"}


class ModelSpec(BaseModel):
    name: str  # short label used in reports, e.g. "gpt" or "sarvam"
    provider: str  # openai_compat | anthropic | fake
    model: str  # exact, pinned model id as the provider names it
    family: str = ""  # vendor family, used to keep judges apart from tested models
    base_url: str | None = None
    api_key_env: str | None = None
    auth_header: str = "Authorization"  # Sarvam uses api-subscription-key
    auth_prefix: str = "Bearer "
    extra_headers: dict[str, str] = Field(default_factory=dict)
    timeout_s: float = 120.0


class ProviderError(RuntimeError):
    pass


class Provider(Protocol):
    spec: ModelSpec

    def complete(self, messages: list[dict], params: dict) -> dict: ...


def _post_json(url: str, body: dict, headers: dict, timeout: float, retries: int = 4) -> dict:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            last = ProviderError(f"HTTP {e.code} from {url}: {detail}")
            if e.code not in (408, 409, 429, 500, 502, 503, 504):
                raise last from e
        except (urllib.error.URLError, TimeoutError) as e:
            last = ProviderError(f"Network error calling {url}: {e}")
        time.sleep(min(30, 2**attempt))
    raise last  # type: ignore[misc]


def _api_key(spec: ModelSpec) -> str:
    if not spec.api_key_env:
        raise ProviderError(f"Model {spec.name} has no api_key_env in the config")
    key = os.environ.get(spec.api_key_env, "").strip()
    if not key:
        raise ProviderError(f"Set {spec.api_key_env} in .env or the environment to call {spec.name}")
    return key


class OpenAICompatProvider:
    """Any endpoint that speaks the OpenAI chat completions format.

    Works for OpenAI, Gemini's OpenAI-compatible endpoint, OpenRouter, Groq and
    Sarvam. Confirm each base_url and model id on the provider's own docs.
    """

    def __init__(self, spec: ModelSpec):
        if not spec.base_url:
            raise ProviderError(f"Model {spec.name} needs base_url for provider openai_compat")
        self.spec = spec

    def complete(self, messages: list[dict], params: dict) -> dict:
        key = _api_key(self.spec)
        headers = {self.spec.auth_header: f"{self.spec.auth_prefix}{key}", **self.spec.extra_headers}
        body = {"model": self.spec.model, "messages": messages, **params}
        if "tools" in body or "web_search_options" in body:
            raise ProviderError("PARAKH runs with web search off; tools are not allowed in params")
        url = self.spec.base_url.rstrip("/") + "/chat/completions"
        raw = _post_json(url, body, headers, self.spec.timeout_s)
        try:
            text = raw["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError(f"Unexpected response shape from {self.spec.name}: {str(raw)[:300]}") from e
        return {"text": text, "served_model": raw.get("model", ""), "usage": raw.get("usage", {})}


class AnthropicProvider:
    def __init__(self, spec: ModelSpec):
        self.spec = spec

    def complete(self, messages: list[dict], params: dict) -> dict:
        key = _api_key(self.spec)
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        turns = [m for m in messages if m["role"] != "system"]
        body = {"model": self.spec.model, "messages": turns, "max_tokens": params.get("max_tokens", 1024)}
        if "temperature" in params:
            body["temperature"] = params["temperature"]
        if system:
            body["system"] = system
        url = (self.spec.base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", **self.spec.extra_headers}
        raw = _post_json(url, body, headers, self.spec.timeout_s)
        text = "".join(b.get("text", "") for b in raw.get("content", []) if b.get("type") == "text")
        return {"text": text, "served_model": raw.get("model", ""), "usage": raw.get("usage", {})}


class FakeProvider:
    """Deterministic stand-in for tests and offline demos. Never a real result."""

    def __init__(self, spec: ModelSpec):
        self.spec = spec

    def complete(self, messages: list[dict], params: dict) -> dict:
        question = messages[-1]["content"]
        digest = hashlib.sha256((self.spec.name + question).encode("utf-8")).hexdigest()[:8]
        # Echo the question so the answer is in the same script as the prompt.
        return {"text": f"[FAKE ANSWER {digest}] {question}", "served_model": "fake", "usage": {}}


class ReplayOnlyProvider:
    """Used by `parakh replay`: any cache miss is an error, never a live call."""

    def __init__(self, spec: ModelSpec):
        self.spec = spec

    def complete(self, messages: list[dict], params: dict) -> dict:
        raise ProviderError(f"Cache miss for {self.spec.name} during replay; this run cannot be replayed exactly")


def make_provider(spec: ModelSpec, *, allow_fake: bool = False, replay: bool = False) -> Provider:
    if replay:
        return ReplayOnlyProvider(spec)
    if spec.provider == "fake":
        if not allow_fake:
            raise ProviderError(f"Model {spec.name} uses the fake provider; pass --fake to allow it")
        return FakeProvider(spec)
    if spec.model.strip() in PLACEHOLDER_MODELS:
        raise ProviderError(f"Model {spec.name} still has model: {spec.model!r}; pin the exact model id in the config")
    if spec.provider == "openai_compat":
        return OpenAICompatProvider(spec)
    if spec.provider == "anthropic":
        return AnthropicProvider(spec)
    raise ProviderError(f"Unknown provider {spec.provider!r} for model {spec.name}; refusing to guess")
