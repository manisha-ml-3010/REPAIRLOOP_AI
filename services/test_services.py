"""Unit checks verifying all four RepairLoop AI services against knowledge_base/."""

from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path
from typing import Optional, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from PIL import Image

from services.cost_service import estimate_repair_cost
from services.image_service import (
    MAX_IMAGE_BYTES,
    preprocess_image_for_vision,
    validate_image_bytes,
)
from services.retrieval_service import (
    load_devices,
    load_documents,
    load_parts,
    load_repair_guides,
    retrieve_resources,
)
from services.sustainability_service import calculate_sustainability_impact


def _make_image_bytes(
    fmt: str = "PNG",
    size: Tuple[int, int] = (200, 100),
    exif_orientation: Optional[int] = None,
) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(30, 144, 255))
    if exif_orientation is not None and fmt == "JPEG":
        exif = img.getexif()
        exif[274] = exif_orientation
        img.save(buf, format=fmt, exif=exif.tobytes())
    else:
        img.save(buf, format=fmt)
    return buf.getvalue()


class TestKnowledgeBaseAndServices(unittest.TestCase):
    def test_knowledge_base_loaders(self) -> None:
        devices = load_devices()
        parts = load_parts()
        guides = load_repair_guides()
        docs = load_documents()

        self.assertGreaterEqual(len(devices), 10)
        self.assertGreaterEqual(len(parts), 15)
        self.assertGreaterEqual(len(guides), 3)
        self.assertGreaterEqual(len(docs), 3)

        valid_statuses = {"verified", "likely", "unknown", "incompatible"}
        observed_statuses = {p["compatibility_status"] for p in parts}
        self.assertTrue(observed_statuses.issubset(valid_statuses))
        self.assertEqual(observed_statuses, valid_statuses)

    def test_image_service_validation_and_preprocessing(self) -> None:
        # 1. Valid PNG
        png_bytes = _make_image_bytes("PNG", (120, 80))
        res = validate_image_bytes(png_bytes, content_type="image/png")
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["confirmed_facts"]["detected_format"], "PNG")

        # 2. Unsupported MIME type
        bad_mime = validate_image_bytes(png_bytes, content_type="text/plain")
        self.assertFalse(bad_mime["is_valid"])
        self.assertEqual(bad_mime["http_status_hint"], 400)

        # 3. Empty bytes
        empty_res = validate_image_bytes(b"", content_type="image/png")
        self.assertFalse(empty_res["is_valid"])
        self.assertEqual(empty_res["http_status_hint"], 400)

        # 4. Oversized
        oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (MAX_IMAGE_BYTES + 1))
        big_res = validate_image_bytes(oversized, content_type="image/png")
        self.assertFalse(big_res["is_valid"])
        self.assertEqual(big_res["http_status_hint"], 413)

        # 5. Corrupted image
        corrupt_res = validate_image_bytes(b"not-a-valid-image", content_type="image/jpeg")
        self.assertFalse(corrupt_res["is_valid"])
        self.assertEqual(corrupt_res["http_status_hint"], 400)

        # 6. EXIF rotation (Orientation=6 swaps 2400x1200 -> 1200x2400) + resize to max 1024
        rotated_jpg = _make_image_bytes("JPEG", (2400, 1200), exif_orientation=6)
        prep = preprocess_image_for_vision(rotated_jpg, content_type="image/jpeg", max_dimension=1024, include_base64=True)
        self.assertTrue(prep["is_valid"])
        self.assertTrue(prep["confirmed_facts"]["exif_transpose_needed"])
        self.assertTrue(prep["preprocessed_image"]["resized"])
        self.assertEqual(prep["preprocessed_image"]["width_px"], 512)
        self.assertEqual(prep["preprocessed_image"]["height_px"], 1024)
        self.assertIn("base64_data", prep["preprocessed_image"])

        # 7. Missing image file path
        missing = preprocess_image_for_vision("nonexistent_device_photo.jpg")
        self.assertFalse(missing["is_valid"])
        self.assertEqual(missing["http_status_hint"], 404)

    def test_retrieval_service_known_and_unknown_models(self) -> None:
        known = retrieve_resources(
            query_text="Apple iPhone 13 smartphone cracked screen OLED",
            user_input={
                "device_category": "smartphone",
                "brand": "Apple",
                "model": "iPhone 13",
                "symptom_text": "Cracked OLED display",
            },
        )
        self.assertGreaterEqual(len(known["repair_guides"]), 1)
        self.assertEqual(known["repair_guides"][0]["guide_id"], 1)
        self.assertGreaterEqual(len(known["compatible_parts"]), 1)
        self.assertTrue(any(p["compatibility_status"] == "verified" for p in known["compatible_parts"]))
        self.assertTrue(any(p["compatibility_status"] == "incompatible" for p in known["compatible_parts"]))
        self.assertGreaterEqual(len(known["documents"]), 1)

        unknown = retrieve_resources(
            query_text="Motorola Moto G cracked screen",
            user_input={
                "device_category": "smartphone",
                "brand": "Motorola",
                "model": "Moto G",
                "symptom_text": "Shattered screen",
            },
        )
        self.assertEqual(unknown["compatible_parts"], [])
        self.assertTrue(any("unknown" in w.lower() for w in unknown["warnings"]))

    def test_cost_service_deterministic_and_no_fabrication(self) -> None:
        us_est = estimate_repair_cost(
            device_category="Smartphone",
            brand="Apple",
            model="iPhone 13",
            issue_categories=["Display / Digitizer"],
            region="US",
        )
        self.assertEqual(us_est["currency"], "USD")
        self.assertEqual(us_est["compatibility_status"], "verified")
        self.assertEqual(us_est["part_cost_range"]["min"], 119.99)
        self.assertEqual(us_est["min_cost"], 164.99)
        self.assertEqual(us_est["max_cost"], 204.99)
        self.assertEqual(us_est["date_checked"], "2026-12-10")

        in_est = estimate_repair_cost(
            device_category="Laptop",
            brand="Lenovo",
            model="ThinkPad T14 Gen 2",
            issue_categories=["Power / Battery"],
            region="IN",
        )
        self.assertEqual(in_est["currency"], "INR")
        self.assertEqual(in_est["compatibility_status"], "verified")
        self.assertEqual(in_est["min_cost"], 6100.0)
        self.assertEqual(in_est["max_cost"], 6900.0)

        unknown_est = estimate_repair_cost(
            device_category="Smartphone",
            brand="Motorola",
            model="Moto G",
            issue_categories=["Display / Digitizer"],
        )
        self.assertIsNone(unknown_est["min_cost"])
        self.assertIsNone(unknown_est["max_cost"])
        self.assertEqual(unknown_est["compatibility_status"], "unknown")
        self.assertIsNotNone(unknown_est["labor_cost_range"])

    def test_sustainability_service_scenarios_and_provenance(self) -> None:
        phone = calculate_sustainability_impact(
            device_category="Smartphone",
            brand="Apple",
            model="iPhone 13",
        )
        self.assertEqual(phone["device_mass_diverted_kg"]["value"], 0.174)
        self.assertFalse(phone["device_mass_diverted_kg"]["is_estimate"])
        self.assertEqual(phone["repair_co2e_saved_kg"]["value"], 52.0)
        self.assertEqual(phone["repair_co2e_saved_kg"]["units"], "kg CO2e")

        for scenario_key in ("repair", "reuse", "recycle"):
            sc = phone["scenario_comparison"][scenario_key]
            for metric_name in ("ewaste_mass_diverted", "carbon_footprint_avoided"):
                metric = sc[metric_name]
                self.assertIn("units", metric)
                self.assertIn("method", metric)
                self.assertIn("source", metric)
                self.assertTrue(len(metric["assumptions"]) > 0)

        fallback_laptop = calculate_sustainability_impact(
            device_category="Laptop",
            brand="UnknownBrand",
            model="UnknownModel",
        )
        self.assertEqual(fallback_laptop["device_mass_diverted_kg"]["value"], 1.45)
        self.assertTrue(fallback_laptop["device_mass_diverted_kg"]["is_estimate"])
        self.assertTrue(any("devices.csv" in w for w in fallback_laptop["warnings"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
