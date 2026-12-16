"""Pluggable LLM client interface.

The production path for this project is a *stand-in*: no paid LLM API
key is needed and no real LLM is called. ``RuleBasedStandInClient``
implements the same interface a real LLM client would, so it can be
swapped for ``OpenAICompatibleClient`` without changing the API layer
or the evaluation harness. Evaluation numbers in this repo measure
the stand-in's extraction *policies* (prompt v1 vs v2), NOT a real LLM.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Protocol


MODEL_NAME = "rule-based-stand-in-v1"


class LLMClient(Protocol):
    """Minimal interface: send a prompt, get raw text back."""

    def complete(self, prompt: str) -> str: ...


class RuleBasedStandInClient:
    """Deterministic stand-in for an LLM.

    It does NOT call any model. It runs the rule-based extractor from
    ``app.extractor`` and returns its result serialised as JSON text,
    in the shape a real LLM asked for JSON would return. Labelled
    everywhere as a stand-in so its evaluation numbers are never
    mistaken for LLM performance.
    """

    MODEL_NAME = MODEL_NAME

    def __init__(self, prompt_version: str = "v2"):
        from app.extractor import extract_fields

        self.prompt_version = prompt_version
        self._extract = extract_fields

    def complete(self, prompt: str) -> str:
        # The prompt carries the note after a marker; the stand-in
        # extracts from the note text with the policy for its version.
        note_text = prompt.split("NOTE:\n", 1)[-1] if "NOTE:\n" in prompt else prompt
        result = self._extract(note_text, prompt_version=self.prompt_version)
        return json.dumps(result["fields"])


class OpenAICompatibleClient:
    """Optional real-LLM client (NOT used by default, NOT tested here).

    Talks to any OpenAI-compatible ``/chat/completions`` endpoint.
    Requires ``LLM_API_KEY`` and ``LLM_BASE_URL`` in the environment;
    no key is stored in this repo. Kept intentionally small: it is a
    swap-in point, not a supported production path for this portfolio.
    """

    def __init__(self, model: str | None = None):
        self.api_key = os.environ.get("LLM_API_KEY", "")
        self.base_url = os.environ.get(
            "LLM_BASE_URL", "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model or os.environ.get("LLM_MODEL", "gpt-4o-mini")
        if not self.api_key:
            raise RuntimeError(
                "LLM_API_KEY is not set; cannot use OpenAICompatibleClient. "
                "Use RuleBasedStandInClient (the default) instead."
            )

    def complete(self, prompt: str) -> str:
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            }
        ).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.load(resp)
        return payload["choices"][0]["message"]["content"]
