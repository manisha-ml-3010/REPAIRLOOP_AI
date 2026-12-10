from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

REPAIR_GUIDES_DIR = Path("knowledge_base/repair_guides")

_SAMPLE_GUIDES = {
    "sample_iphone13_screen.md": (
        "# [SAMPLE_DEMO] iPhone 13 OLED Screen Replacement\n\n"
        "- **Device**: iPhone 13 (smartphone)\n"
        "- **Issue**: Cracked or unresponsive OLED display\n"
        "- **Source**: sample_demo\n\n"
        "## Procedure Summary\n"
        "1. Power off the device and remove the two bottom pentalobe screws.\n"
        "2. Apply gentle heat around the display edges to soften adhesive.\n"
        "3. Disconnect battery and display flex cables before lifting the screen.\n"
        "4. Transfer the Face ID sensor assembly carefully to the replacement display.\n"
    ),
    "sample_thinkpad_t14_battery.md": (
        "# [SAMPLE_DEMO] ThinkPad T14 Gen 2 Battery Replacement\n\n"
        "- **Device**: Lenovo ThinkPad T14 Gen 2 (laptop)\n"
        "- **Issue**: Battery not holding charge or swollen cell\n"
        "- **Source**: sample_demo\n\n"
        "## Procedure Summary\n"
        "1. Enter BIOS and disable the built-in battery.\n"
        "2. Loosen the captive screws on the bottom cover and pry it open.\n"
        "3. Disconnect the battery cable and unscrew the 50Wh battery pack.\n"
        "4. Install the replacement battery and reconnect the cable.\n"
    ),
}


def ensure_sample_guides() -> None:
    """Create sample_demo markdown guides if knowledge_base/repair_guides/ does not exist."""
    if REPAIR_GUIDES_DIR.exists() and any(REPAIR_GUIDES_DIR.iterdir()):
        return
    REPAIR_GUIDES_DIR.mkdir(parents=True, exist_ok=True)
    for filename, content in _SAMPLE_GUIDES.items():
        (REPAIR_GUIDES_DIR / filename).write_text(content, encoding="utf-8")


def query_repair_guides(query_text: str, top_k: int = 3) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Query local markdown/text repair guides using LlamaIndex."""
    ensure_sample_guides()
    warnings: List[str] = []

    try:
        from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
    except ImportError:
        warnings.append("llama-index-core is not installed; skipping LlamaIndex query.")
        return [], warnings

    try:
        documents = SimpleDirectoryReader(str(REPAIR_GUIDES_DIR), recursive=True).load_data()
        if not documents:
            warnings.append("No readable documents found in knowledge_base/repair_guides/.")
            return [], warnings

        index = VectorStoreIndex.from_documents(documents)
        retriever = index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(query_text)
        results: List[Dict[str, Any]] = []
        for node in nodes:
            metadata = dict(node.metadata or {})
            results.append(
                {
                    "text": node.get_content(),
                    "score": getattr(node, "score", None),
                    "source": metadata.get("file_name") or metadata.get("file_path") or "knowledge_base/repair_guides",
                    "verification_status": "unverified_kb_excerpt",
                    "metadata": metadata,
                }
            )
        return results, warnings
    except Exception as exc:
        warnings.append(f"LlamaIndex query failed: {exc}")
        return [], warnings
