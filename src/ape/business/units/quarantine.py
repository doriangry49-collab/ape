"""Legacy Simulation Quarantine Guard (SPEC-0012 / SPEC-0017).

Sabit/uydurma KPI veya hayali gelir (`27.0`, `94.5`, `96.0` vb.) üreten eski
departmanlar aktif holding akışından çıkarılmıştır. Açık `allow_legacy_simulation=True`
bayrağı verilmeden çağrıldıklarında fail-closed `SimulationQuarantinedError` yükseltirler.
"""

from __future__ import annotations

LEGACY_SIMULATION_UNITS: frozenset[str] = frozenset(
    {
        "publishing_department",
        "engineering_unit",
        "marketing_department",
        "qa_unit",
        "research_department",
        "execution_orchestrator",
        "venture_launch_pipeline",
    }
)


class SimulationQuarantinedError(RuntimeError):
    """Simülasyon/maket departmanı açık onay olmadan çalıştırılmaya çalışıldığında fırlatılır."""


def require_legacy_simulation_opt_in(
    unit_name: str,
    *,
    allow_legacy_simulation: bool = False,
) -> None:
    """Eski simülasyon birimlerinin aktif üretimde sessizce sahte metrik döndürmesini engeller."""
    if not allow_legacy_simulation:
        raise SimulationQuarantinedError(
            f"[SPEC-0012 QUARANTINE] '{unit_name}' sabit/simüle metrik üreten eski bir maket birimdir "
            "ve aktif APE Holding akışında karantinaya alınmıştır. Gerçek üretim için "
            "GrowthDistributionUnit, WebAgencyUnit veya LeadFinderEngine kullanın; yalnızca "
            "eski testler için açıkça allow_legacy_simulation=True geçin."
        )
