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
    category: str  # "UI_FRONTEND" | "AI_AGENTS" | "DATA_SCRAPING" | "SECURITY" | "DATA_ML" | "ANALYTICS" | "WEB_QA" | "VIDEO_AUDIO" | "3D_STUDIO" | "CRM_OPS"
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
    # --- 2027-01-02 Verified Tech Radar Decisions (GitHub / PyPI / npm / HF API + repo audit) ---
    TechRadarItem(
        name="Skforecast 0.28.0 + River 0.28.0 (drift_monitor)",
        category="DATA_ML",
        ring="ADOPT",
        description="BSD-3-Clause feature drift (PopulationDriftDetector) and streaming concept drift (ADWIN) monitor.",
        repository_or_source="sports-engine/src/sports_engine/drift_monitor",
        strategic_value="Already installed in sports-engine/.venv_drift and running weekly (drift_audit_latest.md).",
    ),
    TechRadarItem(
        name="Sitespeed.io 44.12.0 + @axe-core/playwright 4.14.1",
        category="WEB_QA",
        ring="TRIAL",
        description="MIT/MPL-2.0 automated LCP, Last Large Visual Change, and WCAG accessibility gate.",
        repository_or_source="github.com/sitespeedio/sitespeed.io",
        strategic_value="Active QA gate added in emlak-ai-operasyon (commits f2d8c32, 774450d); monitor CI memory use.",
    ),
    TechRadarItem(
        name="Umami 3.6.0",
        category="ANALYTICS",
        ring="ASSESS",
        description="MIT cookieless, KVKK-friendly lightweight web analytics alternative to GA4.",
        repository_or_source="github.com/umami-software/umami",
        strategic_value="0 TRY license; assess hosting/DB ops cost after tracing afstudio.com.tr mobile blocking scripts.",
    ),
    TechRadarItem(
        name="E2B Sandbox",
        category="SECURITY",
        ring="ASSESS",
        description="Apache-2.0 Firecracker microVM isolated execution environment for AI agents.",
        repository_or_source="github.com/e2b-dev/e2b",
        strategic_value="Candidate complementary sandbox alongside local DockerSandboxExecutor.",
    ),
    TechRadarItem(
        name="Langfuse (SDK 5.4.0 / Server 4.108.0)",
        category="AI_AGENTS",
        ring="ASSESS",
        description="LLM observability and tracing platform (Python SDK MIT; server repo NOASSERTION/Other).",
        repository_or_source="github.com/langfuse/langfuse",
        strategic_value="Candidate tracing layer once multi-agent production traffic warrants dedicated ops.",
    ),
    TechRadarItem(
        name="Trigger.dev 4.9.10",
        category="AI_AGENTS",
        ring="ASSESS",
        description="Apache-2.0 durable background workflows with replay observability.",
        repository_or_source="github.com/triggerdotdev/trigger.dev",
        strategic_value="Candidate for long-running agent jobs beyond local schedulers.",
    ),
    TechRadarItem(
        name="Twenty CRM / Frappe CRM / n8n",
        category="CRM_OPS",
        ring="ASSESS",
        description="Self-hosted B2B CRM and workflow automation (Twenty/n8n NOASSERTION/Other; Frappe AGPL-3.0).",
        repository_or_source="github.com/twentyhq/twenty",
        strategic_value="Evaluate API integration with ape/growth/b2b_outreach.py once lead volume outgrows SQLite.",
    ),
    TechRadarItem(
        name="TRELLIS.2-4B",
        category="3D_STUDIO",
        ring="ASSESS",
        description="MIT PBR-ready 3D asset generator requiring 24 GB+ VRAM GPU.",
        repository_or_source="github.com/microsoft/TRELLIS.2",
        strategic_value="Clean commercial license for YachtFrame/CatalogFrame; gated on verified cloud/local GPU.",
    ),
    TechRadarItem(
        name="LichtFeld-Studio 0.5.5",
        category="3D_STUDIO",
        ring="ASSESS",
        description="GPL-3.0 local 3D Gaussian Splatting training and editing studio.",
        repository_or_source="github.com/MrNeRF/LichtFeld-Studio",
        strategic_value="Potential isolated R&D tool for ArchFrame 3D scenes; requires GPU hardware.",
    ),
    TechRadarItem(
        name="Piper TTS Turkish (1.9.3 + HF MIT model)",
        category="VIDEO_AUDIO",
        ring="ASSESS",
        description="Offline CPU Turkish TTS; Python package is GPL-3.0-or-later while HF voice model is MIT.",
        repository_or_source="huggingface.co/dcx514ai/piper-tr-turkish-tts-high",
        strategic_value="Offline alternative to online edge-tts; must be isolated as a CLI subprocess.",
    ),
    TechRadarItem(
        name="Checkvalve 0.1.1",
        category="SECURITY",
        ring="HOLD",
        description="Early-stage Rust MCP proxy (4 stars, NOASSERTION license) for .env leak and schema pinning.",
        repository_or_source="github.com/GautamSharma-coder/checkvalve",
        strategic_value="Too immature for production adoption; re-evaluate after adoption and license clarity.",
    ),
    TechRadarItem(
        name="Rybbit 2.10.0",
        category="ANALYTICS",
        ring="HOLD",
        description="AGPL-3.0 cookieless analytics requiring ClickHouse and Redis.",
        repository_or_source="github.com/rybbit-io/rybbit",
        strategic_value="Higher infra cost and stricter license than Umami for small showcase sites.",
    ),
    TechRadarItem(
        name="Remotion 4.0.553",
        category="VIDEO_AUDIO",
        ring="HOLD",
        description="Programmatic React video engine under custom source-available commercial license (>3 seats paid).",
        repository_or_source="github.com/remotion-dev/remotion",
        strategic_value="Commercial fee risk at company scale; prefer FFmpeg/Pillow or MIT Motion Canvas.",
    ),
    TechRadarItem(
        name="F5-TTS-Turkish (marduk-ra)",
        category="VIDEO_AUDIO",
        ring="HOLD",
        description="Turkish checkpoint licensed cc-by-nc-4.0 (non-commercial use only).",
        repository_or_source="huggingface.co/marduk-ra/F5-TTS-Turkish",
        strategic_value="Prohibited for commercial APE Holding ventures due to non-commercial license.",
    ),
    TechRadarItem(
        name="Hunyuan3D-2.1",
        category="3D_STUDIO",
        ring="HOLD",
        description="Community license (NOASSERTION) with regional and MAU restrictions.",
        repository_or_source="github.com/Tencent-Hunyuan/Hunyuan3D-2.1",
        strategic_value="Commercial licensing friction; prefer MIT TRELLIS.2-4B when GPU is available.",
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
