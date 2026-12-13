"""Smoke tests for RepairLoop AI Streamlit frontend modules, mock fallbacks, and PDF/QR exports."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.api_client import RepairLoopAPIClient
from utils.exporters import generate_local_pdf, generate_local_qr
from utils.mock_data import SAMPLE_SCENARIOS, build_mock_report


def run_smoke_tests() -> None:
    client = RepairLoopAPIClient(base_url="http://127.0.0.1:59999", timeout=0.5)
    assert client.check_health() is False

    for label, scenario in SAMPLE_SCENARIOS.items():
        report, used_mock = client.submit_analysis(
            category=scenario["category"],
            brand_model=scenario["brand_model"],
            symptoms=scenario["symptoms"],
            image_bytes=b"fake-image-bytes",
            image_name="test.jpg",
        )
        assert used_mock is True, f"Expected mock fallback for {label}"
        assert report["category"] == scenario["category"]
        assert len(report["visible_observations"]) >= 1
        assert len(report["unconfirmed_faults"]) >= 1
        assert len(report["recommended_checks"]) >= 1
        assert len(report["comparison"]) == 3
        assert report["repair_option"]["date_checked"] == "2026-12-10"

        pdf_bytes, pdf_mock = client.export_pdf(report)
        assert pdf_mock is True
        assert pdf_bytes.startswith(b"%PDF")

        qr_bytes, qr_mock = client.export_qr(report)
        assert qr_mock is True
        assert qr_bytes.startswith(b"\x89PNG")

    # Verify clarification triggers and clears
    missing_model_report = build_mock_report("Smartphones", "", "USB-C port loose")
    assert missing_model_report["needs_clarification"] is True
    clarified_report = build_mock_report(
        "Smartphones",
        "",
        "USB-C port loose",
        clarifications={"confirmed_model": "Google Pixel 8", "battery_swollen": "No"},
    )
    assert clarified_report["needs_clarification"] is False
    assert clarified_report["brand_model"] == "Google Pixel 8"

    # Verify parts & guides endpoints fallback
    parts, parts_mock = client.get_parts(status="verified")
    assert parts_mock is True
    assert all(p["compatibility_status"] == "verified" for p in parts)

    guides, guides_mock = client.get_guides(category="Laptops")
    assert guides_mock is True
    assert all(g["category"] == "Laptops" for g in guides)

    print("API_AND_EXPORT_CHECKS_PASSED", flush=True)

    # Verify Streamlit AppTest can render main app, submit intake, and navigate multipage views
    from streamlit.testing.v1 import AppTest

    def _assert_no_indented_html_blocks(app_test: AppTest, page_label: str) -> None:
        for md in app_test.markdown:
            val = md.value or ""
            stripped = val.lstrip()
            if stripped.startswith("<") and not stripped.startswith("<style>"):
                for line_no, line in enumerate(val.splitlines(), 1):
                    assert line.strip() != "", f"Blank line inside HTML block on {page_label} line {line_no}: {val[:120]!r}"
                    assert not line.startswith("    "), (
                        f"4+ leading spaces inside HTML block on {page_label} line {line_no} (triggers Markdown code block): {line!r}"
                    )

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception, f"AppTest exception in app.py: {at.exception}"
    _assert_no_indented_html_blocks(at, "app.py (initial)")

    # Select a sample scenario and submit the form on app.py
    at.selectbox[0].select("Smartphone — Lifting Back Glass (Thermal Hazard Demo)").run()
    assert not at.exception, f"AppTest exception after sample select: {at.exception}"
    at.button[0].click().run()
    assert not at.exception, f"AppTest exception after form submit: {at.exception}"
    assert at.session_state["current_report"] is not None, "Expected current_report in session_state after submit"
    _assert_no_indented_html_blocks(at, "app.py (report)")

    # Verify multipage navigation from app.py
    at.switch_page("pages/1_History.py").run()
    assert not at.exception, f"AppTest exception in pages/1_History.py: {at.exception}"
    _assert_no_indented_html_blocks(at, "pages/1_History.py")

    at.switch_page("pages/2_Knowledge_Base.py").run()
    assert not at.exception, f"AppTest exception in pages/2_Knowledge_Base.py: {at.exception}"
    _assert_no_indented_html_blocks(at, "pages/2_Knowledge_Base.py")

    # Also verify standalone page execution does not crash
    for page_file in ["pages/1_History.py", "pages/2_Knowledge_Base.py"]:
        page_at = AppTest.from_file(str(ROOT / page_file), default_timeout=20)
        page_at.run()
        assert not page_at.exception, f"Standalone AppTest exception in {page_file}: {page_at.exception}"
        _assert_no_indented_html_blocks(page_at, f"{page_file} (standalone)")

    print("ALL_SMOKE_TESTS_PASSED", flush=True)


if __name__ == "__main__":
    run_smoke_tests()
