"""Çoklu girişim (multi-venture) hata izolasyonlu dağıtım motoru."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from ape.growth.adapters.base import PublishResult, SocialAdapterError, SocialPublisherAdapter
from ape.growth.db import (
    claim_due_approved_posts,
    init_db,
    list_posts,
    mark_failed,
    mark_published,
    normalize_utc_iso,
    save_external_container_id,
    utc_now_iso,
)
from ape.growth.registry import VentureGrowthProfile, VentureGrowthRegistry

logger = logging.getLogger("APEGrowthWorker")


def run_venture_due_posts(
    profile: VentureGrowthProfile,
    *,
    dry_run: bool = False,
    now_utc: str | None = None,
    adapters: dict[str, SocialPublisherAdapter] | None = None,
) -> dict[str, Any]:
    """Tek bir girişim için yalnızca Şef onaylı ve zamanı gelmiş gönderileri işler."""
    init_db(profile.db_path)
    cutoff = normalize_utc_iso(now_utc) if now_utc else utc_now_iso()

    if dry_run:
        approved = list_posts(profile.db_path, status="APPROVED", limit=500)
        due = [
            p
            for p in approved
            if p.get("approved_by_chef_at")
            and str(p["approved_by_chef_at"]).strip()
            and str(p["scheduled_at_utc"]) <= cutoff
        ]
        return {
            "venture_id": profile.venture_id,
            "dry_run": True,
            "cutoff_utc": cutoff,
            "due_count": len(due),
            "due_posts": [
                {"id": p["id"], "platform": p["platform"], "slug": p["slug"], "scheduled_at_utc": p["scheduled_at_utc"]}
                for p in due
            ],
            "published": [],
            "failed": [],
        }

    claimed = claim_due_approved_posts(profile.db_path, now_utc=cutoff)
    active_adapters = adapters or {}
    published: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []

    for post in claimed:
        post_id = int(post["id"])
        platform = str(post["platform"])
        adapter = active_adapters.get(platform)
        if adapter is None:
            err_msg = f"[{platform}:NO_ADAPTER] '{profile.venture_id}' için adaptör tanımlı değil."
            failed.append(mark_failed(profile.db_path, post_id, error_text=err_msg))
            continue

        def _on_container(container_id: str, _pid: int = post_id) -> None:
            save_external_container_id(profile.db_path, _pid, container_id)

        try:
            result: PublishResult = adapter.publish(post, on_container_created=_on_container)
            if not str(result.external_post_id or "").strip():
                raise SocialAdapterError(
                    "Adaptör boş external_post_id döndürdü.",
                    code="EMPTY_EXTERNAL_POST_ID",
                    platform=platform,
                    retryable=False,
                )
            published.append(
                mark_published(
                    profile.db_path,
                    post_id,
                    external_post_id=result.external_post_id,
                    external_container_id=result.external_container_id,
                )
            )
        except SocialAdapterError as exc:
            err_text = exc.to_record_text()
            logger.error("Girişim=%s id=%s adaptör hatası: %s", profile.venture_id, post_id, err_text)
            failed.append(mark_failed(profile.db_path, post_id, error_text=err_text))
        except Exception as exc:
            err_text = f"[{platform}:UNEXPECTED_{type(exc).__name__}] {exc}"
            logger.exception("Girişim=%s id=%s beklenmeyen hata", profile.venture_id, post_id)
            failed.append(mark_failed(profile.db_path, post_id, error_text=err_text))

    return {
        "venture_id": profile.venture_id,
        "dry_run": False,
        "cutoff_utc": cutoff,
        "due_count": len(claimed),
        "published": published,
        "failed": failed,
    }


def run_all_ventures_tick(
    registry: VentureGrowthRegistry,
    *,
    dry_run: bool = False,
    now_utc: str | None = None,
    adapters_factory: Callable[[VentureGrowthProfile], dict[str, SocialPublisherAdapter]] | None = None,
) -> dict[str, Any]:
    """Kayıtlı tüm girişimleri hata izolasyonu ile sırayla çalıştırır.

    Bir girişimdeki yapılandırma veya API hatası diğer girişimleri durdurmaz.
    """
    profiles = registry.list_ventures()
    results: list[dict[str, Any]] = []
    venture_errors: list[dict[str, str]] = []

    for profile in profiles:
        try:
            adapters = adapters_factory(profile) if adapters_factory is not None else None
            res = run_venture_due_posts(profile, dry_run=dry_run, now_utc=now_utc, adapters=adapters)
            results.append(res)
        except Exception as exc:
            logger.exception("Girişim tick hatası venture_id=%s", profile.venture_id)
            venture_errors.append(
                {
                    "venture_id": profile.venture_id,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )

    return {
        "ok": len(venture_errors) == 0 and all(len(r["failed"]) == 0 for r in results),
        "dry_run": dry_run,
        "venture_count": len(profiles),
        "results": results,
        "venture_errors": venture_errors,
    }
