"""APE Holding Büyüme ve Sosyal Dağıtım Birimi (`GrowthDistributionUnit`).

İlkeler:
  - Sabit/uydurma KPI üretmez (SPEC-0012 / SPEC-0017); tüm metrikler girişimin
    gerçek `social_queue.db` veritabanından hesaplanır.
  - Ajanlar yalnızca `DRAFT` taslak oluşturabilir; Şef onayı olmadan yayın yasaktır.
  - `EditorialBrandVoiceGate` tüm metinlerde sıfır emoji ve sıfır AI klişesi zorlar.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ape.business.contracts import UnitReport
from ape.business.units.base import BaseBusinessUnit
from ape.growth.db import enqueue_draft, list_posts
from ape.growth.registry import VentureGrowthProfile, VentureGrowthRegistry


class GrowthDistributionUnit(BaseBusinessUnit):
    """Tüm APE Holding ürünleri için ortak büyüme, onay kuyruğu ve analitik birimi."""

    slug = "growth"

    def __init__(self) -> None:
        super().__init__(
            name="growth_distribution_unit",
            objectives=[
                "Multi-Venture Queue Isolation",
                "Editorial Brand Voice Enforcement",
                "Chef-Approved Distribution",
                "Verified Real KPI Reporting",
            ],
            kpis=[
                "published_count",
                "approved_count",
                "pending_chef_approval_count",
                "failed_count",
            ],
        )

    def _resolve_profile(self, context: dict[str, Any]) -> VentureGrowthProfile:
        profile = context.get("venture_profile")
        if isinstance(profile, VentureGrowthProfile):
            return profile
        registry_path = context.get("registry_path")
        venture_id = str(context.get("venture_id") or "").strip()
        if registry_path and venture_id:
            return VentureGrowthRegistry(Path(registry_path)).get(venture_id)
        raise ValueError(
            "GrowthDistributionUnit için 'venture_profile' veya ('registry_path' + 'venture_id') zorunludur."
        )

    def execute_task(self, task_description: str, context: dict[str, Any] | None = None) -> UnitReport:
        ctx = context or {}
        profile = self._resolve_profile(ctx)
        findings: list[str] = [f"Görev: {task_description}", f"Girişim: {profile.brand_name} ({profile.venture_id})"]
        artifacts: list[str] = []

        draft_spec = ctx.get("draft_spec")
        if isinstance(draft_spec, dict):
            created = enqueue_draft(
                profile.db_path,
                workspace_dir=profile.workspace_dir,
                slug=str(draft_spec["slug"]),
                platform=str(draft_spec["platform"]),
                media_path=draft_spec["media_path"],
                title=str(draft_spec["title"]),
                caption_with_utm=str(draft_spec["caption_with_utm"]),
                scheduled_at_utc=str(draft_spec["scheduled_at_utc"]),
                hook_variant=str(draft_spec.get("hook_variant") or ""),
                r2_public_url=draft_spec.get("r2_public_url"),
                enforce_brand_voice=True,
            )
            artifacts.append(f"{profile.venture_id}:post#{created['id']}:{created['status']}")
            findings.append(f"Yeni taslak eklendi: #{created['id']} ({created['platform']}, durum: {created['status']})")

        posts = list_posts(profile.db_path, limit=500)
        kpis = {
            "published_count": float(sum(1 for p in posts if p["status"] == "PUBLISHED")),
            "approved_count": float(sum(1 for p in posts if p["status"] == "APPROVED")),
            "pending_chef_approval_count": float(
                sum(1 for p in posts if p["status"] == "PENDING_CHEF_APPROVAL")
            ),
            "failed_count": float(sum(1 for p in posts if p["status"] == "FAILED")),
        }

        return UnitReport(
            unit_name=self.name,
            objectives_met=list(self.objectives),
            kpis_calculated=kpis,
            artifacts_produced=artifacts,
            status="COMPLETED",
            findings=findings,
        )
