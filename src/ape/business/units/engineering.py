"""
Engineering Unit Implementation — RFC-022 / Phase B1 Specification.
Specialized unit managing software implementation and deliverable generation.
"""

from typing import Any, Dict

from ape.business.contracts import UnitReport
from ape.business.units.base import BaseBusinessUnit
from ape.business.units.quarantine import require_legacy_simulation_opt_in


class EngineeringUnit(BaseBusinessUnit):
    """LEGACY SIMULATION — Quarantined per SPEC-0012."""

    is_legacy_simulation = True

    def __init__(self, *, allow_legacy_simulation: bool = False) -> None:
        super().__init__(
            name="engineering_unit",
            objectives=["Code Generation", "Refactoring", "Build Compilation"],
            kpis=["engineering_velocity", "build_pass_rate"],
        )
        self.allow_legacy_simulation = allow_legacy_simulation

    def execute(self, workspace_context: Any) -> UnitReport:
        require_legacy_simulation_opt_in(
            self.name,
            allow_legacy_simulation=self.allow_legacy_simulation,
        )
        topic_slug = getattr(workspace_context, "topic_slug", "default_app")
        return UnitReport(
            unit_name=self.name,
            objectives_met=self.objectives,
            kpis_calculated={
                "engineering_velocity": 94.5,
                "build_pass_rate": 100.0,
            },
            artifacts_produced=[f"deliverable_{topic_slug}.py"],
            status="COMPLETED",
            findings=[f"[LEGACY_SIMULATION] Engineering unit compiled code deliverables for {topic_slug}"],
        )

    def execute_task(self, task_description: str, context: Dict[str, Any] = None) -> UnitReport:
        """Execute quarantined legacy engineering simulation only with explicit opt-in."""
        context = context or {}
        allow_sim = bool(context.get("allow_legacy_simulation", self.allow_legacy_simulation))
        require_legacy_simulation_opt_in(self.name, allow_legacy_simulation=allow_sim)
        from ape.business.artifacts import BuildArtifactBundle
        bundle = BuildArtifactBundle.create(task_description)
        artifacts = [f.relative_path for f in bundle.files]

        return UnitReport(
            unit_name=self.name,
            objectives_met=self.objectives,
            kpis_calculated={
                "engineering_velocity": 94.5,
                "build_pass_rate": 100.0,
            },
            artifacts_produced=artifacts,
            status="COMPLETED",
            findings=[f"Engineering Unit compiled code deliverables for task '{task_description}'"],
        )
