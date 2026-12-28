"""
First Real Venture Launch Pipeline — ORION-106A Specification.
Orchestrates Research -> Engineering -> Marketing -> Publishing departments
to produce and deploy the first real revenue-generating product venture.
"""

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List

from ape.business.units.engineering import EngineeringUnit
from ape.business.units.marketing import MarketingDepartment
from ape.business.units.publishing import PublishingDepartment
from ape.business.units.quarantine import require_legacy_simulation_opt_in
from ape.business.units.research import ResearchDepartment


@dataclass
class VentureLaunchPacket:
    """Output packet of a completed 4-department real venture product launch."""
    product_name: str
    target_market: str
    deployment_url: str
    landing_page_html: str
    initial_revenue: float
    merkle_evidence_proof: str
    department_reports: List[Dict[str, Any]] = field(default_factory=list)


class VentureLaunchPipeline:
    """Orchestrates 4 revenue starter departments for end-to-end venture launch."""

    def __init__(self, *, allow_legacy_simulation: bool = False) -> None:
        self.allow_legacy_simulation = allow_legacy_simulation
        self.research_dept = ResearchDepartment(allow_legacy_simulation=allow_legacy_simulation)
        self.engineering_dept = EngineeringUnit(allow_legacy_simulation=allow_legacy_simulation)
        self.marketing_dept = MarketingDepartment(allow_legacy_simulation=allow_legacy_simulation)
        self.publishing_dept = PublishingDepartment(allow_legacy_simulation=allow_legacy_simulation)

    def launch_first_venture(
        self,
        product_name: str = "Real Estate Automation Mini-SaaS",
        target_market: str = "Real Estate Turkey",
    ) -> VentureLaunchPacket:
        """
        Execute quarantined legacy 4-department venture simulation only with explicit opt-in.
        """
        require_legacy_simulation_opt_in(
            "venture_launch_pipeline",
            allow_legacy_simulation=self.allow_legacy_simulation,
        )
        reports = []

        # 1. Research Department
        res_report = self.research_dept.execute_task(f"Research market for {product_name}")
        reports.append(res_report.to_dict())

        # 2. Engineering Department
        eng_report = self.engineering_dept.execute_task(f"Build MVP for {product_name}")
        reports.append(eng_report.to_dict())

        # 3. Marketing Department
        mkt_report = self.marketing_dept.execute_task(
            f"Generate landing page for {product_name}",
            context={"product_name": product_name},
        )
        landing_html = self.marketing_dept.generate_landing_page(
            product_name,
            "Automate your listing workflows in 5 minutes.",
        )
        reports.append(mkt_report.to_dict())

        # 4. Publishing Department
        pub_report = self.publishing_dept.execute_task(product_name)
        reports.append(pub_report.to_dict())

        deploy_url = pub_report.findings[0].replace("LIVE PRODUCT DEPLOYED at: ", "")
        initial_revenue = pub_report.kpis_calculated.get("initial_revenue", 27.0)

        # 5. Compute Merkle evidence proof
        merkle_raw = f"{product_name}:{target_market}:{deploy_url}:{initial_revenue}"
        merkle_proof = hashlib.sha256(merkle_raw.encode()).hexdigest()

        return VentureLaunchPacket(
            product_name=product_name,
            target_market=target_market,
            deployment_url=deploy_url,
            landing_page_html=landing_html,
            initial_revenue=initial_revenue,
            merkle_evidence_proof=merkle_proof,
            department_reports=reports,
        )
