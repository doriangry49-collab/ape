"""Unit tests for APE Holding Research & Development (Ar-Ge) Unit."""

import json
from pathlib import Path

from ape.business.units.rd_unit import CURATED_INITIAL_RADAR, ResearchAndDevelopmentUnit


def test_rd_unit_initialization_has_curated_radar(tmp_path: Path) -> None:
    unit = ResearchAndDevelopmentUnit(storage_dir=tmp_path)
    assert len(unit.radar_items) == len(CURATED_INITIAL_RADAR)
    names = {item.name for item in unit.radar_items}
    assert "Modern Web Guidance Plugin" in names
    assert "Lenis Smooth Scroll" in names
    assert "GSAP 3 + ScrollTrigger" in names


def test_assess_new_capability(tmp_path: Path) -> None:
    unit = ResearchAndDevelopmentUnit(storage_dir=tmp_path)
    item = unit.assess_new_capability(
        name="Tailwind CSS v4",
        category="UI_FRONTEND",
        source="github.com/tailwindlabs/tailwindcss",
        notes="High-speed engine with CSS-first configuration.",
        recommended_ring="TRIAL",
    )
    assert item.name == "Tailwind CSS v4"
    assert item.ring == "TRIAL"
    assert len(unit.radar_items) == len(CURATED_INITIAL_RADAR) + 1


def test_generate_tech_radar_report(tmp_path: Path) -> None:
    unit = ResearchAndDevelopmentUnit(storage_dir=tmp_path)
    report = unit.generate_tech_radar_report()
    assert "radar" in report
    assert "ADOPT" in report["radar"]
    assert len(report["radar"]["ADOPT"]) >= 3
    assert report["total_technologies_tracked"] >= len(CURATED_INITIAL_RADAR)


def test_execute_lifecycle_creates_report_file(tmp_path: Path) -> None:
    unit = ResearchAndDevelopmentUnit(storage_dir=tmp_path)
    res = unit.execute(
        workspace_context={
            "evaluate_tech": {
                "name": "Bento Grid System",
                "category": "UI_FRONTEND",
                "source": "Awwwards / Bespoke",
                "notes": "Information-dense modular cards for real estate showcases.",
                "ring": "ADOPT",
            }
        }
    )
    assert res.status == "COMPLETED"
    assert res.unit_name == "rd_unit"
    assert "scan_emerging_technologies" in res.objectives_met

    report_file = tmp_path / "tech_radar_report.json"
    assert report_file.exists()
    data = json.loads(report_file.read_text(encoding="utf-8"))
    assert data["total_technologies_tracked"] == len(CURATED_INITIAL_RADAR) + 1
    adopt_names = [i["name"] for i in data["radar"]["ADOPT"]]
    assert "Bento Grid System" in adopt_names

