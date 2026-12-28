"""
Marketing Department — ORION-106A Specification.
Generates landing page HTML, ad copywriting, and sales conversion assets.
"""

from typing import Any, Dict

from ape.business.contracts import UnitReport
from ape.business.units.base import BaseBusinessUnit
from ape.business.units.quarantine import require_legacy_simulation_opt_in


class MarketingDepartment(BaseBusinessUnit):
    """LEGACY SIMULATION — Quarantined per SPEC-0012."""

    slug = "marketing"
    is_legacy_simulation = True

    def __init__(self, *, allow_legacy_simulation: bool = False) -> None:
        super().__init__(
            name="marketing_department",
            objectives=["Landing Page Generation", "Copywriting", "CTA Conversion"],
            kpis=["conversion_rate_estimate", "copy_score"],
        )
        self.allow_legacy_simulation = allow_legacy_simulation

    def generate_landing_page(self, product_name: str, tagline: str) -> str:
        """Generate high-converting landing page HTML payload."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{product_name} — {tagline}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0b0f19; color: #f3f4f6; padding: 3rem; text-align: center; }}
    h1 {{ font-size: 2.5rem; background: linear-gradient(135deg, #6366f1, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .cta {{ background: #6366f1; color: white; border: none; padding: 1rem 2rem; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 1.1rem; }}
  </style>
</head>
<body>
  <h1>{product_name}</h1>
  <p>{tagline}</p>
  <br>
  <button class="cta">Get Started Now</button>
</body>
</html>"""

    def execute_task(self, task_description: str, context: Dict[str, Any] = None) -> UnitReport:
        """Execute quarantined legacy marketing simulation only with explicit opt-in."""
        context = context or {}
        allow_sim = bool(context.get("allow_legacy_simulation", self.allow_legacy_simulation))
        require_legacy_simulation_opt_in(self.name, allow_legacy_simulation=allow_sim)
        product_name = context.get("product_name", "Real Estate Automation Mini-SaaS")
        landing_html = self.generate_landing_page(product_name, "Automate your listing workflows in 5 minutes.")

        findings = [
            f"Landing Page HTML generated for '{product_name}'",
            "Sales Copy: 'Automate your listing workflows in 5 minutes.'",
            "Call to Action: High-converting instant checkout CTA included.",
        ]
        from ape.business.artifacts import MarketingArtifactBundle
        bundle = MarketingArtifactBundle.create(product_name, landing_html)
        artifacts = [f.relative_path for f in bundle.files]

        return UnitReport(
            unit_name=self.name,
            objectives_met=self.objectives,
            kpis_calculated={"conversion_rate_estimate": 14.5, "copy_score": 96.0},
            artifacts_produced=artifacts,
            status="COMPLETED",
            findings=findings,
        )
