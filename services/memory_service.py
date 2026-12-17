"""Vectorize Hindsight memory integration with deterministic local fallback."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_HINDSIGHT_BASE_URL = "https://api.hindsight.vectorize.io"
_LOCAL_STORE_PATH = Path(__file__).resolve().parent.parent / "repairloop_memory_fallback.json"
_LOCAL_STORE_LOCK = threading.Lock()

try:
    from hindsight_client import Hindsight  # type: ignore
except ImportError:
    Hindsight = None  # type: ignore[assignment]


def _sanitize_bank_id(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw.strip().lower()).strip("-")
    return cleaned or "default"


def _load_local_store() -> Dict[str, List[Dict[str, Any]]]:
    if not _LOCAL_STORE_PATH.exists():
        return {}
    try:
        return json.loads(_LOCAL_STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_local_store(store: Dict[str, List[Dict[str, Any]]]) -> bool:
    try:
        _LOCAL_STORE_PATH.write_text(json.dumps(store, indent=2), encoding="utf-8")
        return True
    except Exception as exc:
        logger.warning("Failed to persist local memory fallback: %s", exc)
        return False


def _get_hindsight_config() -> tuple[Optional[str], str]:
    load_dotenv(override=False)
    api_key = os.getenv("HINDSIGHT_API_KEY", "").strip()
    if not api_key or api_key == "your_hindsight_api_key_here":
        return None, os.getenv("HINDSIGHT_BASE_URL", DEFAULT_HINDSIGHT_BASE_URL).rstrip("/")
    base_url = os.getenv("HINDSIGHT_BASE_URL", DEFAULT_HINDSIGHT_BASE_URL).rstrip("/")
    return api_key, base_url


def _hindsight_retain(bank_id: str, content: str, api_key: str, base_url: str) -> str:
    """Retain a memory item via SDK or Hindsight Cloud REST API."""
    if Hindsight is not None:
        with Hindsight(base_url=base_url, api_key=api_key) as client:
            client.retain(bank_id=bank_id, content=content)
        return "hindsight_sdk"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = httpx.post(
        f"{base_url}/v1/default/banks/{bank_id}/memories",
        headers=headers,
        json={"items": [{"content": content}]},
        timeout=8.0,
    )
    resp.raise_for_status()
    return "hindsight_rest"


def _hindsight_recall(bank_id: str, query: str, api_key: str, base_url: str) -> tuple[List[str], str]:
    """Recall relevant memories via SDK or Hindsight Cloud REST API."""
    if Hindsight is not None:
        with Hindsight(base_url=base_url, api_key=api_key) as client:
            res = client.recall(bank_id=bank_id, query=query)
        texts = [str(getattr(item, "text", item)) for item in getattr(res, "results", [])]
        return texts, "hindsight_sdk"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = httpx.post(
        f"{base_url}/v1/default/banks/{bank_id}/memories/recall",
        headers=headers,
        json={"query": query},
        timeout=8.0,
    )
    resp.raise_for_status()
    data = resp.json()
    results = data.get("results", []) if isinstance(data, dict) else []
    texts = [str(item.get("text") or item.get("content") or item) for item in results]
    return texts, "hindsight_rest"


def _extract_preferences(memories: List[str]) -> tuple[Optional[str], Optional[str]]:
    """Extract DIY skill level and budget preferences from recalled memory strings."""
    joined = " ".join(memories).lower()
    skill: Optional[str] = None
    budget: Optional[str] = None

    if "advanced diy" in joined or "experienced" in joined:
        skill = "Advanced DIY"
    elif "intermediate diy" in joined or "intermediate" in joined:
        skill = "Intermediate DIY"
    elif "beginner" in joined or "prefer technician" in joined or "professional" in joined:
        skill = "Beginner / Technician Preferred"

    if "budget" in joined or "low-cost" in joined or "aftermarket" in joined:
        budget = "Budget-Conscious"
    elif "oem" in joined or "premium" in joined:
        budget = "OEM / Quality-First"

    return skill, budget


def recall_user_and_device_memory(
    user_id: str,
    device_model: str,
    symptom_text: str,
) -> Dict[str, Any]:
    """
    Recall user repair history/preferences and device-model fault patterns from Hindsight.
    Falls back cleanly to local persistent memory when HINDSIGHT_API_KEY is unset.
    """
    uid = (user_id or "guest").strip()
    model_label = (device_model or "unknown-device").strip()
    user_bank = f"repairloop-user-{_sanitize_bank_id(uid)}"
    device_bank = f"repairloop-device-{_sanitize_bank_id(model_label)}"

    api_key, base_url = _get_hindsight_config()
    user_memories: List[str] = []
    device_memories: List[str] = []
    mode = "local_fallback"
    warnings: List[str] = []

    if api_key:
        try:
            user_memories, mode = _hindsight_recall(
                user_bank,
                f"Past repairs, DIY skill level, and budget preference for user {uid}",
                api_key,
                base_url,
            )
            if model_label and model_label.lower() != "unknown-device":
                device_memories, _ = _hindsight_recall(
                    device_bank,
                    f"Known fault patterns and compatible parts for {model_label}: {symptom_text}",
                    api_key,
                    base_url,
                )
        except Exception as exc:
            logger.warning("Hindsight recall failed, falling back to local store: %s", exc)
            warnings.append(f"Hindsight recall fallback activated: {exc}")
            mode = "local_fallback"

    if mode == "local_fallback":
        with _LOCAL_STORE_LOCK:
            store = _load_local_store()
            user_entries = store.get(user_bank, [])
            device_entries = store.get(device_bank, [])
        user_memories = [str(e.get("content", "")) for e in user_entries[-5:] if e.get("content")]
        device_memories = [str(e.get("content", "")) for e in device_entries[-5:] if e.get("content")]

    interaction_count = len(user_memories) + len(device_memories)
    skill, budget = _extract_preferences(user_memories)
    personalization_stage = (
        "Baseline (Interaction 1 — Generic Assessment)"
        if interaction_count == 0
        else f"Personalized ({interaction_count} Recalled Memories)"
    )

    summary_parts: List[str] = []
    if skill:
        summary_parts.append(f"Skill: {skill}")
    if budget:
        summary_parts.append(f"Budget: {budget}")
    if device_memories:
        summary_parts.append(f"{len(device_memories)} prior {model_label} pattern(s)")

    return {
        "memory_enabled": bool(api_key),
        "mode": mode,
        "user_id": uid,
        "device_model": model_label,
        "interaction_count": interaction_count,
        "personalization_stage": personalization_stage,
        "user_profile_memories": user_memories,
        "device_pattern_memories": device_memories,
        "preferred_skill_level": skill,
        "preferred_budget_tier": budget,
        "summary": "; ".join(summary_parts) if summary_parts else "No prior session history; baseline triage applied.",
        "warnings": warnings,
    }


def store_repair_outcome(
    user_id: str,
    analysis_result: Dict[str, Any],
    user_feedback: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Store completed assessment and optional user feedback into Hindsight memory
    (and local fallback store) so future interactions improve.
    """
    uid = (user_id or "guest").strip()
    user_input = analysis_result.get("user_input") or {}
    brand = str(user_input.get("brand") or "").strip()
    model = str(user_input.get("model") or "").strip()
    device_model = f"{brand} {model}".strip() or "unknown-device"
    symptom = str(user_input.get("symptom_text") or user_input.get("symptom_description") or "").strip()

    agents = analysis_result.get("agents") or {}
    decision_findings = (agents.get("decision") or {}).get("findings", {})
    rep_findings = (agents.get("repairability") or {}).get("findings", {})
    recommended = decision_findings.get("recommended_action", analysis_result.get("status", "UNKNOWN"))
    diy_level = rep_findings.get("diy_skill_level", "Intermediate")

    feedback_note = ""
    if user_feedback:
        feedback_note = f" User feedback: {json.dumps(user_feedback)}."

    user_content = (
        f"User {uid} analyzed {device_model} with symptoms '{symptom}'. "
        f"Recommended action: {recommended}. Assessed DIY level: {diy_level}.{feedback_note}"
    )
    device_content = (
        f"Device {device_model} presented symptoms '{symptom}'. "
        f"Outcome: {recommended}; DIY skill: {diy_level}.{feedback_note}"
    )

    user_bank = f"repairloop-user-{_sanitize_bank_id(uid)}"
    device_bank = f"repairloop-device-{_sanitize_bank_id(device_model)}"

    api_key, base_url = _get_hindsight_config()
    mode = "local_fallback"
    remote_stored = False
    warnings: List[str] = []

    if api_key:
        try:
            mode = _hindsight_retain(user_bank, user_content, api_key, base_url)
            if device_model != "unknown-device":
                _hindsight_retain(device_bank, device_content, api_key, base_url)
            remote_stored = True
        except Exception as exc:
            logger.warning("Hindsight retain failed, storing locally: %s", exc)
            warnings.append(f"Hindsight retain fallback activated: {exc}")
            mode = "local_fallback"

    with _LOCAL_STORE_LOCK:
        store = _load_local_store()
        store.setdefault(user_bank, []).append({"content": user_content, "analysis_id": analysis_result.get("analysis_id")})
        if device_model != "unknown-device":
            store.setdefault(device_bank, []).append({"content": device_content, "analysis_id": analysis_result.get("analysis_id")})
        local_saved = _save_local_store(store)

    if not local_saved:
        warnings.append("Local fallback memory file could not be written.")

    stored = remote_stored or local_saved
    return {
        "stored": stored,
        "mode": mode,
        "user_bank": user_bank,
        "device_bank": device_bank,
        "warnings": warnings,
    }
