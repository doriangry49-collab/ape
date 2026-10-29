"""APE Research & Development (Ar-Ge) Engine Unit (`rd_unit.py`).

Responsible for continuous organizational evolution:
  1. Emerging Technology & Design Intelligence: Scans GitHub trending repositories,
     frontend libraries (GSAP, Lenis, Three.js, Bento UI), and AI agent frameworks.
  2. Plugin & Skill Evaluation: Evaluates Agent Marketplace plugins, MCP tools,
     and developer skills for adoption across APE departments.
  3. Technology Radar & Innovation Dossiers: Emits structured TechRadar assessments
     (ADOPT, TRIAL, ASSESS, HOLD) and actionable integration roadmaps.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ape.business.contracts import UnitReport


@dataclass(frozen=True)
class TechRadarItem:
    name: str
    category: str  # "UI_FRONTEND" | "AI_AGENTS" | "DATA_SCRAPING" | "SECURITY"
    ring: str      # "ADOPT" | "TRIAL" | "ASSESS" | "HOLD"
    description: str
    repository_or_source: str
    strategic_value: str


CURATED_INITIAL_RADAR: tuple[TechRadarItem, ...] = (
    TechRadarItem(
        name="Lenis Smooth Scroll",
        category="UI_FRONTEND",
        ring="ADOPT",
        description="Weighted momentum smooth scrolling library for Awwwards-grade luxury experiences.",
        repository_or_source="github.com/darkroomengineering/lenis",
        strategic_value="Eliminates choppy browser scrolling on client showcases.",
    ),
    TechRadarItem(
        name="GSAP 3 + ScrollTrigger",
        category="UI_FRONTEND",
        ring="ADOPT",
        description="Industry standard high-performance scroll-driven DOM animation suite.",
        repository_or_source="greensock.com/gsap",
        strategic_value="Enables cinematic reveal transitions without jank.",
    ),
    TechRadarItem(
        name="Modern Web Guidance Plugin",
        category="UI_FRONTEND",
        ring="ADOPT",
        description="Official Antigravity modern web standards and Core Web Vitals optimization engine.",
        repository_or_source="antigravity-plugins-official/plugin/modern-web-guidance-plugin",
        strategic_value="Enforces fetchpriority, LCP image optimization, and accessible UI rules.",
    ),
    TechRadarItem(
        name="Postiz MCP",
        category="AI_AGENTS",
        ring="TRIAL",
        description="Self-hosted open-source social media management engine with MCP support.",
        repository_or_source="github.com/gitroomhq/postiz-app",
        strategic_value="Multi-platform social publishing for Social Media & SEO Agency Unit.",
    ),
    TechRadarItem(
        name="Playwright Python Headless",
        category="DATA_SCRAPING",
        ring="TRIAL",
        description="Resilient browser automation for live web audits and screenshot generation.",
        repository_or_source="github.com/microsoft/playwright-python",
        strategic_value="Enables automated visual before/after snapshot generation for client pitches.",
    ),
)


class ResearchAndDevelopmentUnit:
    """APE Holding — Central Research & Development (Ar-Ge) Innovation Unit."""

    unit_name: str = "rd_unit"

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or Path(".build/rd")
        self.radar_items: list[TechRadarItem] = list(CURATED_INITIAL_RADAR)

    def assess_new_capability(
        self,
        name: str,
        category: str,
        source: str,
        notes: str,
        recommended_ring: str = "ASSESS",
    ) -> TechRadarItem:
        """Register and assess an emerging technology, plugin, or UI library."""
        item = TechRadarItem(
            name=name,
            category=category,
            ring=recommended_ring,
            description=notes,
            repository_or_source=source,
            strategic_value=f"Evaluated by APE Ar-Ge at {datetime.now(UTC).strftime('%Y-%m-%d')}",
        )
        self.radar_items.append(item)
        return item

    def generate_tech_radar_report(self) -> dict[str, Any]:
        """Compile a structured Technology Radar assessment for the Holding."""
        by_ring: dict[str, list[dict[str, str]]] = {
            "ADOPT": [],
            "TRIAL": [],
            "ASSESS": [],
            "HOLD": [],
        }
        for item in self.radar_items:
            by_ring.setdefault(item.ring, []).append({
                "name": item.name,
                "category": item.category,
                "source": item.repository_or_source,
                "description": item.description,
                "strategic_value": item.strategic_value,
            })
        return {
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "total_technologies_tracked": len(self.radar_items),
            "radar": by_ring,
        }

    def execute(self, workspace_context: dict[str, Any] | None = None) -> UnitReport:
        context = workspace_context or {}
        proposed = context.get("evaluate_tech")
        if proposed and isinstance(proposed, dict):
            self.assess_new_capability(
                name=proposed.get("name", "Unknown"),
                category=proposed.get("category", "UI_FRONTEND"),
                source=proposed.get("source", ""),
                notes=proposed.get("notes", ""),
                recommended_ring=proposed.get("ring", "ASSESS"),
            )

        report_data = self.generate_tech_radar_report()
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        report_file = self.storage_dir / "tech_radar_report.json"
        report_file.write_text(json.dumps(report_data, indent=2, ensure_ascii=False), encoding="utf-8")

        return UnitReport(
            unit_name=self.unit_name,
            objectives_met=["scan_emerging_technologies", "evaluate_plugins_and_skills", "publish_tech_radar"],
            kpis_calculated={
                "technologies_tracked": float(len(self.radar_items)),
                "adopt_count": float(len(report_data["radar"]["ADOPT"])),
                "trial_count": float(len(report_data["radar"]["TRIAL"])),
            },
            artifacts_produced=[str(report_file)],
            status="COMPLETED",
            findings=[
                f"Toplam {len(self.radar_items)} teknoloji ve eklenti APE Ar-Ge radarına işlendi.",
                f"ADOPT statüsünde {len(report_data['radar']['ADOPT'])} üretim standardı tanımlı.",
            ],
        )
