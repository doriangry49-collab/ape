"""
Research Department — ORION-106A Specification.
Scans market pain points, competitor offerings, and target market opportunities.
"""

from typing import Any, Dict

from ape.business.contracts import UnitReport
from ape.business.units.base import BaseBusinessUnit
from ape.business.units.quarantine import require_legacy_simulation_opt_in


class ResearchDepartment(BaseBusinessUnit):
    """LEGACY SIMULATION — Quarantined per SPEC-0012."""

    slug = "research"
    is_legacy_simulation = True

    def __init__(self, *, allow_legacy_simulation: bool = False) -> None:
        super().__init__(
            name="research_department",
            objectives=["Market Scan", "Competitor Analysis", "Pain Point Extraction"],
            kpis=["research_confidence", "market_readiness"],
        )
        self.allow_legacy_simulation = allow_legacy_simulation

    def execute_task(self, task_description: str, context: Dict[str, Any] = None) -> UnitReport:
        """Execute quarantined legacy market research simulation only with explicit opt-in."""
        context = context or {}
        allow_sim = bool(context.get("allow_legacy_simulation", self.allow_legacy_simulation))
        require_legacy_simulation_opt_in(self.name, allow_legacy_simulation=allow_sim)
        findings = [
            f"[LEGACY_SIMULATION] Market Pain Point Analyzed for: '{task_description}'",
            "Competitor Density: Medium (3 primary alternatives)",
            "Target Market Sentiment: High demand for automated workflow solutions.",
        ]
        from ape.business.artifacts import ResearchArtifactBundle
        bundle = ResearchArtifactBundle.create(
            topic=task_description,
            competitors=["Competitor A", "Competitor B"],
            pain_points=["High manual effort", "Slow turnaround time"],
        )
        artifacts = [f.relative_path for f in bundle.files]

        return UnitReport(
            unit_name=self.name,
            objectives_met=self.objectives,
            kpis_calculated={"confidence_score": 94.0, "market_readiness": 90.0},
            artifacts_produced=artifacts,
            status="COMPLETED",
            findings=findings,
        )
