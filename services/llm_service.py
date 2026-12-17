"""Lightweight OmniRouter LLM gateway client (defaulting to groq/openai/gpt-oss-120b)."""

from __future__ import annotations

import logging
import os
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_OMNIROUTE_URL = "http://localhost:20128/v1"
DEFAULT_OMNIROUTE_MODEL = "groq/openai/gpt-oss-120b"


def generate_explainable_rationale(prompt: str, max_tokens: int = 512) -> Optional[str]:
    """
    Call OmniRouter's OpenAI-compatible chat completions endpoint using GPT OSS 120B.
    Returns None cleanly if no real key is configured or the gateway is unreachable.
    """
    load_dotenv(override=False)
    api_key = (os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key or api_key.startswith("your_"):
        return None

    base_url = (os.getenv("OMNIROUTE_BASE_URL") or os.getenv("OPENAI_BASE_URL") or DEFAULT_OMNIROUTE_URL).rstrip("/")
    model = (os.getenv("OMNIROUTE_MODEL") or os.getenv("LLM_MODEL") or DEFAULT_OMNIROUTE_MODEL).strip()

    try:
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are RepairLoop AI's circular electronics decision assistant. "
                            "Write a concise 2-sentence explanation grounded strictly in the provided facts. "
                            "Never invent prices, compatibility, or CO2e numbers."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": max_tokens,
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return None
        content = str(choices[0].get("message", {}).get("content", "")).strip()
        return content or None
    except Exception as exc:
        logger.debug("OmniRouter LLM call skipped (%s); using deterministic rationale.", exc)
        return None
