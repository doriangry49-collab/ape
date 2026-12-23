"""APE Holding Birleşik Haftalık Büyüme Karnesi (sıfır emoji, sıfır uydurma metrik)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from ape.growth.db import list_latest_metrics_by_post, list_posts, utc_now_iso
from ape.growth.registry import VentureGrowthRegistry


def build_holding_weekly_report(
    registry: VentureGrowthRegistry,
    *,
    days: int = 7,
) -> dict[str, Any]:
    """Tüm kayıtlı girişimlerin gerçek kuyruk ve metrik durumunu tek raporda toplar."""
    cutoff = (
        (datetime.now(UTC) - timedelta(days=max(1, int(days))))
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    venture_summaries: list[dict[str, Any]] = []
    venture_errors: list[dict[str, str]] = []

    for profile in registry.list_ventures():
        try:
            all_posts = list_posts(profile.db_path, limit=500)
            latest_metrics = list_latest_metrics_by_post(profile.db_path)
            recent_published = [
                p
                for p in all_posts
                if p["status"] == "PUBLISHED"
                and str(p.get("updated_at_utc") or p.get("created_at_utc") or "") >= cutoff
            ]

            total_views = 0
            total_ga4_sessions = 0
            total_ga4_events = 0
            best_hook = ""
            best_views = -1
            for p in recent_published:
                m = latest_metrics.get(int(p["id"])) or {}
                v = int(m["views"]) if m.get("views") is not None else 0
                total_views += v
                total_ga4_sessions += int(m["ga4_sessions"]) if m.get("ga4_sessions") is not None else 0
                total_ga4_events += int(m["ga4_key_events"]) if m.get("ga4_key_events") is not None else 0
                if v > best_views:
                    best_views = v
                    best_hook = str(p.get("hook_variant") or p["slug"])

            venture_summaries.append(
                {
                    "venture_id": profile.venture_id,
                    "brand_name": profile.brand_name,
                    "site_domain": profile.site_domain,
                    "published_recent": len(recent_published),
                    "approved_pending_publish": sum(1 for p in all_posts if p["status"] == "APPROVED"),
                    "pending_chef_approval": sum(1 for p in all_posts if p["status"] == "PENDING_CHEF_APPROVAL"),
                    "failed_total": sum(1 for p in all_posts if p["status"] == "FAILED"),
                    "views_recent": total_views,
                    "ga4_sessions_recent": total_ga4_sessions,
                    "ga4_events_recent": total_ga4_events,
                    "top_hook": best_hook or "Veri yok",
                }
            )
        except Exception as exc:
            venture_errors.append(
                {"venture_id": profile.venture_id, "error": f"{type(exc).__name__}: {exc}"}
            )

    date_tag = datetime.now(UTC).strftime("%Y-%m-%d")
    lines = [
        f"# APE Holding — Haftalık Büyüme Karnesi ({date_tag})",
        "",
        f"Dönem: Son {days} gün | Girişim sayısı: {len(venture_summaries)}",
        "",
    ]
    if not venture_summaries:
        lines.append("Kayıtlı girişim bulunmuyor.")
    else:
        lines.extend(
            [
                "| Girişim | Yayınlanan | Onaylı Bekleyen | Şef Onayı Bekleyen | İzlenme | GA4 Oturum | GA4 Dönüşüm | Öne Çıkan Kanca |",
                "|---|---|---|---|---|---|---|---|",
            ]
        )
        for v in venture_summaries:
            lines.append(
                f"| {v['brand_name']} ({v['venture_id']}) | {v['published_recent']} | "
                f"{v['approved_pending_publish']} | {v['pending_chef_approval']} | "
                f"{v['views_recent']} | {v['ga4_sessions_recent']} | {v['ga4_events_recent']} | {v['top_hook']} |"
            )

    if venture_errors:
        lines.extend(["", "## Okuma Hataları", ""])
        for err in venture_errors:
            lines.append(f"- {err['venture_id']}: {err['error']}")

    return {
        "generated_at_utc": utc_now_iso(),
        "days": days,
        "venture_count": len(venture_summaries),
        "ventures": venture_summaries,
        "venture_errors": venture_errors,
        "markdown": "\n".join(lines) + "\n",
    }
