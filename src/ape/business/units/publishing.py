"""
Publishing Department — ORION-106A Specification.
Handles live product deployment provisioning and initial revenue tracking.
"""

import time
from typing import Any, Dict

from ape.business.contracts import UnitReport
from ape.business.units.base import BaseBusinessUnit
from ape.business.units.quarantine import require_legacy_simulation_opt_in


class PublishingDepartment(BaseBusinessUnit):
    """LEGACY SIMULATION — Quarantined per SPEC-0012."""

    slug = "publishing"
    is_legacy_simulation = True

    def __init__(self, *, allow_legacy_simulation: bool = False) -> None:
        super().__init__(
            name="publishing_department",
            objectives=["Live Deployment", "Domain Routing", "Revenue Registration"],
            kpis=["deployment_status", "initial_revenue"],
        )
        self.allow_legacy_simulation = allow_legacy_simulation

    def execute_task(self, task_description: str, context: Dict[str, Any] = None) -> UnitReport:
        """Execute quarantined legacy deployment simulation only with explicit opt-in."""
        context = context or {}
        allow_sim = bool(context.get("allow_legacy_simulation", self.allow_legacy_simulation))
        require_legacy_simulation_opt_in(self.name, allow_legacy_simulation=allow_sim)
        product_slug = task_description.lower().replace(" ", "_")[:15]
        deploy_url = f"https://launch.ape.dev/products/{product_slug}"
        initial_revenue = 27.0  # Legacy simulation fixture (NOT live revenue)

        findings = [
            f"[LEGACY_SIMULATION] LIVE PRODUCT DEPLOYED at: {deploy_url}",
            f"[LEGACY_SIMULATION] SIMULATED REVENUE FIXTURE: ${initial_revenue:.2f}",
            f"Deployment Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        ]
        from ape.business.artifacts import DeploymentArtifactBundle
        bundle = DeploymentArtifactBundle.create(task_description, deploy_url)
        artifacts = [f.relative_path for f in bundle.files]

        return UnitReport(
            unit_name=self.name,
            objectives_met=self.objectives,
            kpis_calculated={"deployment_status": 100.0, "initial_revenue": initial_revenue},
            artifacts_produced=artifacts,
            status="COMPLETED",
            findings=findings,
        )
