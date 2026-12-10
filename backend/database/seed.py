from __future__ import annotations

from backend.database.connection import SessionLocal, init_db
from backend.database.models import Device, Guide, Part


def seed_database() -> None:
    """Populate SQLite with clearly marked sample_demo smartphone and laptop records."""
    init_db()
    db = SessionLocal()
    try:
        if db.query(Device).count() == 0:
            db.add_all(
                [
                    Device(
                        category="smartphone",
                        brand="Apple",
                        model="iPhone 13",
                        release_year=2021,
                        source="sample_demo",
                    ),
                    Device(
                        category="laptop",
                        brand="Lenovo",
                        model="ThinkPad T14 Gen 2",
                        release_year=2021,
                        source="sample_demo",
                    ),
                ]
            )

        if db.query(Part).count() == 0:
            db.add_all(
                [
                    Part(
                        device_model="iPhone 13",
                        part_name="OLED Display Assembly (Sample)",
                        compatibility_status="verified",
                        price=119.99,
                        currency="USD",
                        supplier="Sample Parts Catalog",
                        source="sample_demo",
                        date_checked="2026-12-10",
                    ),
                    Part(
                        device_model="iPhone 13",
                        part_name="Replacement Li-Ion Battery (Sample)",
                        compatibility_status="likely",
                        price=34.50,
                        currency="USD",
                        supplier="Sample Parts Catalog",
                        source="sample_demo",
                        date_checked="2026-12-10",
                    ),
                    Part(
                        device_model="ThinkPad T14 Gen 2",
                        part_name="50Wh Internal Battery (Sample)",
                        compatibility_status="verified",
                        price=64.00,
                        currency="USD",
                        supplier="Sample Parts Catalog",
                        source="sample_demo",
                        date_checked="2026-12-10",
                    ),
                ]
            )

        if db.query(Guide).count() == 0:
            db.add_all(
                [
                    Guide(
                        device_model="iPhone 13",
                        issue="Cracked OLED screen",
                        procedure_summary="Power off device, remove pentalobe screws, heat display adhesive, disconnect battery and display flex cables, transfer Face ID sensor carefully.",
                        source_url="https://example.invalid/sample_demo/iphone13-screen",
                        date_checked="2026-12-10",
                    ),
                    Guide(
                        device_model="ThinkPad T14 Gen 2",
                        issue="Battery not holding charge",
                        procedure_summary="Disable built-in battery in BIOS, remove bottom cover screws, disconnect battery cable, swap 50Wh battery pack.",
                        source_url="https://example.invalid/sample_demo/t14-battery",
                        date_checked="2026-12-10",
                    ),
                ]
            )

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    print("Seeded sample_demo records into SQLite.")
