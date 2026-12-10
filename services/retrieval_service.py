"""Local hybrid knowledge-base retrieval service for RepairLoop AI.

Used by:
- ``agents/resource_agent.py`` via ``retrieve_resources(query_text=..., user_input=...)``.
- ``backend/routes/resources.py`` via ``load_devices``, ``load_parts``, ``load_repair_guides``, ``load_documents``.
- ``services/cost_service.py`` and ``services/sustainability_service.py`` for KB data loading.
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

from pydantic import BaseModel, Field

from services._schemas import CompatibilityPolicy, DEFAULT_KB_DIR

_VALID_COMPATIBILITY = set(CompatibilityPolicy.VALID_STATUSES)
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "in", "is", "it", "not", "of", "on", "or", "that", "the", "this", "to", "with",
}


class RetrievalResponse(BaseModel):
    """Structured hybrid search output aligned with AgentOutputContract."""

    query_text: str
    device_matches: List[Dict[str, Any]] = Field(default_factory=list)
    repair_guides: List[Dict[str, Any]] = Field(default_factory=list)
    compatible_parts: List[Dict[str, Any]] = Field(default_factory=list)
    documents: List[Dict[str, Any]] = Field(default_factory=list)
    service_options: List[Dict[str, Any]] = Field(default_factory=list)
    recycling_options: List[Dict[str, Any]] = Field(default_factory=list)
    confirmed_facts: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str = "Moderate"


def _resolve_kb_dir(kb_dir: Optional[Union[str, Path]]) -> Path:
    return Path(kb_dir) if kb_dir is not None else DEFAULT_KB_DIR


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if t not in _STOPWORDS and len(t) > 1]


def _char_ngrams(text: str, n: int = 3) -> Counter[str]:
    cleaned = re.sub(r"\s+", " ", text.lower()).strip()
    if len(cleaned) < n:
        return Counter([cleaned]) if cleaned else Counter()
    return Counter(cleaned[i : i + n] for i in range(len(cleaned) - n + 1))


def _cosine_similarity(c1: Counter[str], c2: Counter[str]) -> float:
    if not c1 or not c2:
        return 0.0
    common = set(c1) & set(c2)
    dot = sum(c1[k] * c2[k] for k in common)
    norm1 = math.sqrt(sum(v * v for v in c1.values()))
    norm2 = math.sqrt(sum(v * v for v in c2.values()))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return dot / (norm1 * norm2)


def _hybrid_score(
    query: str,
    candidate_text: str,
    boost_phrases: Iterable[str] = (),
) -> float:
    """Combine keyword token overlap, character n-gram cosine similarity, and phrase boosts."""
    q_tokens = set(_tokenize(query))
    c_tokens = set(_tokenize(candidate_text))
    if not q_tokens or not c_tokens:
        return 0.0

    overlap = len(q_tokens & c_tokens) / max(len(q_tokens), 1)
    ngram_sim = _cosine_similarity(_char_ngrams(query), _char_ngrams(candidate_text))

    lower_candidate = candidate_text.lower()
    phrase_bonus = 0.0
    for phrase in boost_phrases:
        p = phrase.strip().lower()
        if p and p in lower_candidate:
            phrase_bonus += 0.30

    return round(min(1.0, 0.55 * overlap + 0.30 * ngram_sim + phrase_bonus), 4)


def _normalize_compatibility(status: Optional[str]) -> str:
    if status and status.strip().lower() in _VALID_COMPATIBILITY:
        return status.strip().lower()
    return "unknown"


def _parse_frontmatter(raw_text: str) -> Tuple[Dict[str, Any], str]:
    """Parse optional YAML frontmatter from a Markdown file."""
    if not raw_text.startswith("---"):
        return {}, raw_text.strip()

    parts = raw_text.split("---", 2)
    if len(parts) < 3:
        return {}, raw_text.strip()

    fm_text, body = parts[1].strip(), parts[2].strip()
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(fm_text)
        if isinstance(loaded, dict):
            return loaded, body
    except Exception:
        pass

    meta: Dict[str, Any] = {}
    current_list_key: Optional[str] = None
    for line in fm_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key:
            meta.setdefault(current_list_key, []).append(stripped[2:].strip().strip('"').strip("'"))
            continue
        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if val == "":
                meta[key] = []
                current_list_key = key
            else:
                meta[key] = int(val) if val.isdigit() else val
                current_list_key = None
    return meta, body


def _model_matches(target_model: str, candidate_model: str) -> bool:
    """Check whether a KB device_model plausibly refers to the requested model."""
    t = target_model.strip().lower()
    c = candidate_model.strip().lower()
    if not t or not c:
        return False
    if t in c or c in t:
        return True
    t_tokens = set(_tokenize(t))
    c_tokens = set(_tokenize(c))
    if not t_tokens or not c_tokens:
        return False
    overlap = len(t_tokens & c_tokens) / len(t_tokens)
    return overlap >= 0.75


def load_devices(kb_dir: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Load curated device records from ``knowledge_base/devices.csv``."""
    path = _resolve_kb_dir(kb_dir) / "devices.csv"
    if not path.exists():
        return []
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append(
                {
                    "device_id": int(row["device_id"]) if str(row.get("device_id", "")).isdigit() else row.get("device_id"),
                    "category": (row.get("category") or "").strip().lower(),
                    "brand": (row.get("brand") or "").strip(),
                    "model": (row.get("model") or "").strip(),
                    "release_year": int(row["release_year"]) if str(row.get("release_year", "")).isdigit() else None,
                    "typical_mass_kg": float(row["typical_mass_kg"]) if row.get("typical_mass_kg") else None,
                    "source": (row.get("source") or "sample_demo").strip(),
                    "date_checked": (row.get("date_checked") or "").strip(),
                }
            )
    return rows


def load_parts(kb_dir: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Load replacement part records from ``knowledge_base/parts.csv``."""
    path = _resolve_kb_dir(kb_dir) / "parts.csv"
    if not path.exists():
        return []
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            price_raw = (row.get("price") or "").strip()
            rows.append(
                {
                    "part_id": int(row["part_id"]) if str(row.get("part_id", "")).isdigit() else row.get("part_id"),
                    "device_model": (row.get("device_model") or "").strip(),
                    "part_name": (row.get("part_name") or "").strip(),
                    "compatibility_status": _normalize_compatibility(row.get("compatibility_status")),
                    "price": float(price_raw) if price_raw else None,
                    "currency": (row.get("currency") or "").strip() or None,
                    "region": (row.get("region") or "").strip() or None,
                    "supplier": (row.get("supplier") or "").strip() or None,
                    "supplier_url": (row.get("supplier_url") or "").strip() or None,
                    "source": (row.get("source") or "sample_demo").strip(),
                    "date_checked": (row.get("date_checked") or "").strip(),
                }
            )
    return rows


def load_repair_guides(kb_dir: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Load structured Markdown repair guides from ``knowledge_base/repair_guides/``."""
    guides_dir = _resolve_kb_dir(kb_dir) / "repair_guides"
    if not guides_dir.exists():
        return []
    guides: List[Dict[str, Any]] = []
    for md_path in sorted(guides_dir.rglob("*.md")):
        raw = md_path.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(raw)
        guides.append(
            {
                "guide_id": meta.get("guide_id", md_path.stem),
                "device_model": meta.get("device_model", ""),
                "device_category": meta.get("device_category", ""),
                "issue": meta.get("issue", ""),
                "procedure_summary": meta.get("procedure_summary", body[:300]),
                "skill_level": meta.get("skill_level", "Unspecified"),
                "safety_cautions": meta.get("safety_cautions", []),
                "source_url": meta.get("source_url", ""),
                "source": meta.get("source", "sample_demo"),
                "date_checked": str(meta.get("date_checked", "")),
                "verification_status": meta.get("verification_status", "sample_demo_curated"),
                "file_path": str(md_path.relative_to(_resolve_kb_dir(kb_dir).parent))
                if _resolve_kb_dir(kb_dir).parent in md_path.parents
                else str(md_path),
                "content": body,
            }
        )
    return guides


def load_documents(kb_dir: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Load circular economy reference Markdown/JSON docs from ``knowledge_base/documents/``."""
    docs_dir = _resolve_kb_dir(kb_dir) / "documents"
    if not docs_dir.exists():
        return []
    docs: List[Dict[str, Any]] = []
    for path in sorted(docs_dir.rglob("*")):
        if not path.is_file():
            continue
        rel_path = (
            str(path.relative_to(_resolve_kb_dir(kb_dir).parent))
            if _resolve_kb_dir(kb_dir).parent in path.parents
            else str(path)
        )
        if path.suffix.lower() == ".md":
            raw = path.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)
            docs.append(
                {
                    "doc_id": meta.get("doc_id", path.stem),
                    "title": meta.get("title", path.stem),
                    "format": "markdown",
                    "source": meta.get("source", "sample_demo"),
                    "date_checked": str(meta.get("date_checked", "")),
                    "verification_status": "sample_demo_reference",
                    "file_path": rel_path,
                    "content": body,
                }
            )
        elif path.suffix.lower() == ".json":
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            meta = data.get("metadata", {}) if isinstance(data, dict) else {}
            docs.append(
                {
                    "doc_id": path.stem,
                    "title": meta.get("description", path.stem),
                    "format": "json",
                    "source": meta.get("source", "sample_demo"),
                    "date_checked": str(meta.get("date_checked", "")),
                    "verification_status": "sample_demo_reference",
                    "file_path": rel_path,
                    "content": raw,
                    "parsed_json": data,
                }
            )
    return docs


def retrieve_resources(
    query_text: str = "",
    user_input: Optional[Dict[str, Any]] = None,
    top_k: int = 5,
    region: Optional[str] = None,
    kb_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Perform hybrid keyword + n-gram search across the local knowledge_base/.

    Never invents repair procedures or compatible parts when the catalog has no match.

    Args:
        query_text: Combined query string (brand, model, category, symptom text).
        user_input: Optional structured input dict (``device_category``, ``brand``, ``model``, ``symptom_text``).
        top_k: Maximum results to return per resource type.
        region: Optional region filter for parts (e.g., ``'US'``, ``'EU'``, ``'IN'``).
        kb_dir: Optional override path to the ``knowledge_base/`` directory.

    Returns:
        Structured dictionary containing ``device_matches``, ``repair_guides``,
        ``compatible_parts``, ``documents``, ``service_options``, ``recycling_options``,
        and explicit provenance fields.
    """
    user_input = user_input or {}
    brand = str(user_input.get("brand") or "").strip()
    model = str(user_input.get("model") or "").strip()
    device_category = str(user_input.get("device_category") or "").strip()
    symptom_text = str(user_input.get("symptom_text") or user_input.get("symptom_description") or "").strip()

    effective_query = query_text.strip() or " ".join(
        p for p in (brand, model, device_category, symptom_text) if p
    ).strip()

    boost_phrases = [p for p in (model, brand, device_category) if p]
    warnings: List[str] = []
    assumptions: List[str] = [
        "Knowledge base entries are marked 'sample_demo' starter data; verify exact sub-model/SKU and live supplier stock before ordering."
    ]
    evidence_sources: List[str] = []

    devices = load_devices(kb_dir)
    parts = load_parts(kb_dir)
    guides = load_repair_guides(kb_dir)
    documents = load_documents(kb_dir)

    # 1. Device matches
    device_matches: List[Dict[str, Any]] = []
    for dev in devices:
        dev_text = f"{dev['brand']} {dev['model']} {dev['category']} {dev['release_year']}"
        score = _hybrid_score(effective_query, dev_text, boost_phrases=boost_phrases)
        if model and _model_matches(model, dev["model"]):
            score = min(1.0, round(score + 0.35, 4))
        if score >= 0.15:
            device_matches.append({**dev, "verification_status": "sample_demo_catalog", "score": score})
    device_matches.sort(key=lambda x: x["score"], reverse=True)
    device_matches = device_matches[:top_k]
    if device_matches:
        evidence_sources.append("knowledge_base/devices.csv")

    # 2. Repair guide matches
    ranked_guides: List[Dict[str, Any]] = []
    for guide in guides:
        if model and guide.get("device_model") and not _model_matches(model, guide["device_model"]):
            # Allow category-matched guides only if model was NOT provided
            continue
        guide_text = (
            f"{guide['device_model']} {guide['device_category']} {guide['issue']} "
            f"{guide['procedure_summary']} {guide['content']}"
        )
        score = _hybrid_score(effective_query, guide_text, boost_phrases=boost_phrases)
        if score >= 0.12:
            ranked_guides.append(
                {
                    "guide_id": guide["guide_id"],
                    "device_model": guide["device_model"],
                    "device_category": guide["device_category"],
                    "issue": guide["issue"],
                    "procedure_summary": guide["procedure_summary"],
                    "skill_level": guide["skill_level"],
                    "safety_cautions": guide["safety_cautions"],
                    "source_url": guide["source_url"],
                    "source": guide["source"],
                    "date_checked": guide["date_checked"],
                    "verification_status": guide["verification_status"],
                    "file_path": guide["file_path"],
                    "score": score,
                }
            )
    ranked_guides.sort(key=lambda x: x["score"], reverse=True)
    ranked_guides = ranked_guides[:top_k]
    if ranked_guides:
        evidence_sources.append("knowledge_base/repair_guides/")
    else:
        warnings.append(
            "No exact model repair guide matched in knowledge_base/repair_guides/; no repair steps were invented."
        )

    # 3. Replacement parts matches (strictly grounded; never fabricated)
    matched_parts: List[Dict[str, Any]] = []
    if not model:
        warnings.append(
            "Device model not specified; exact part compatibility cannot be verified without brand and model."
        )
        assumptions.append("Parts lookup omitted because exact device model is missing.")
    else:
        for part in parts:
            if not _model_matches(model, part["device_model"]):
                continue
            if region and part.get("region") and part["region"].upper() != region.upper():
                continue
            part_text = f"{part['device_model']} {part['part_name']} {part['supplier']}"
            score = _hybrid_score(effective_query, part_text, boost_phrases=[model])
            matched_parts.append(
                {
                    **part,
                    "verification_status": part["compatibility_status"],
                    "score": max(score, 0.35),
                }
            )
        matched_parts.sort(key=lambda x: x["score"], reverse=True)
        matched_parts = matched_parts[:top_k]
        if matched_parts:
            evidence_sources.append("knowledge_base/parts.csv")
            if any(p["compatibility_status"] == "incompatible" for p in matched_parts):
                warnings.append(
                    "One or more catalog entries are explicitly flagged 'incompatible' for this device model; do not order incompatible parts."
                )
        else:
            warnings.append(
                f"No parts for model '{model}' found in knowledge_base/parts.csv; compatibility remains 'unknown'."
            )

    # 4. Reference documents (circular economy & recycling protocols)
    ranked_docs: List[Dict[str, Any]] = []
    for doc in documents:
        doc_text = f"{doc['title']} {doc['content'][:1200]}"
        score = _hybrid_score(effective_query or "recycle e-waste carbon", doc_text, boost_phrases=boost_phrases)
        ranked_docs.append(
            {
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "format": doc["format"],
                "source": doc["source"],
                "date_checked": doc["date_checked"],
                "verification_status": doc["verification_status"],
                "file_path": doc["file_path"],
                "excerpt": doc["content"][:320].strip(),
                "score": max(score, 0.10),
            }
        )
    ranked_docs.sort(key=lambda x: x["score"], reverse=True)
    ranked_docs = ranked_docs[:top_k]
    if ranked_docs:
        evidence_sources.append("knowledge_base/documents/")

    service_options = [
        {
            "option": "Authorized brand service center or qualified independent electronics technician",
            "recommended_when": "Required for swollen batteries, liquid damage, motherboard faults, or calibrated OEM parts.",
            "verification_status": "general_guidance",
            "source": "knowledge_base/repair_guides/ (safety guidance)",
        },
        {
            "option": "Guided DIY repair using verified model teardown guide and compatible parts",
            "recommended_when": "Suitable only when no thermal/liquid hazard is present and exact SKU compatibility is verified.",
            "verification_status": "sample_demo_guidance" if ranked_guides else "unverified",
            "source": "knowledge_base/repair_guides/" if ranked_guides else "general_guidance",
        },
    ]

    recycling_options = [
        {
            "name": "Certified E-Waste Recycler (R2v3 / e-Stewards / WEEE / Authorized PRO)",
            "protocol_summary": "Wipe personal data (NIST SP 800-88) if operable; never place swollen Li-Ion batteries in mail or curbside bins.",
            "verification_status": "sample_demo_reference",
            "source": "knowledge_base/documents/recycling_protocols.md",
            "date_checked": "2026-12-10",
        },
        {
            "name": "OEM Manufacturer Take-Back / Trade-In Program",
            "protocol_summary": "Verify regional take-back eligibility and remove activation/cloud locks prior to handoff.",
            "verification_status": "general_guidance",
            "source": "knowledge_base/documents/recycling_protocols.md",
            "date_checked": "2026-12-10",
        },
    ]

    if matched_parts and ranked_guides:
        confidence = "High (Demo KB) — matched curated repair guide and parts catalog entries."
    elif ranked_guides or matched_parts:
        confidence = "Moderate (Demo KB) — partial match found in local knowledge base; unverified fields remain marked."
    else:
        confidence = "Low — no model-specific guide or part found in local knowledge base."

    return RetrievalResponse(
        query_text=effective_query,
        device_matches=device_matches,
        repair_guides=ranked_guides,
        compatible_parts=matched_parts,
        documents=ranked_docs,
        service_options=service_options,
        recycling_options=recycling_options,
        confirmed_facts={
            "kb_device_match_count": len(device_matches),
            "kb_guide_match_count": len(ranked_guides),
            "kb_part_match_count": len(matched_parts),
            "kb_document_match_count": len(ranked_docs),
            "dataset_status": "sample_demo",
        },
        evidence_sources=list(dict.fromkeys(evidence_sources)) or ["knowledge_base/documents/recycling_protocols.md"],
        assumptions=assumptions,
        warnings=warnings,
        confidence_or_uncertainty=confidence,
    ).model_dump()
