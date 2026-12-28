"""APE Holding Ortak Büyüme Birimi CLI (`ape growth ...`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from ape.growth.adapters.instagram_graph import InstagramGraphAdapter
from ape.growth.adapters.youtube_shorts import YouTubeShortsAdapter
from ape.growth.b2b_outreach import list_b2b_queue, prepare_b2b_batch
from ape.growth.db import list_posts
from ape.growth.holding_report import build_holding_weekly_report
from ape.growth.registry import VentureGrowthProfile, VentureGrowthRegistry, default_registry_path
from ape.growth.worker import run_all_ventures_tick, run_venture_due_posts

growth_app = typer.Typer(help="APE Holding ortak büyüme ve sosyal dağıtım birimi")


def _build_default_adapters(profile: VentureGrowthProfile) -> dict[str, object]:
    yt = YouTubeShortsAdapter(profile.workspace_dir, env_file=profile.env_file)
    ig = InstagramGraphAdapter(profile.workspace_dir, env_file=profile.env_file)
    return {
        "youtube_shorts": yt,
        "instagram_reels": ig,
        "instagram_post": ig,
    }


def _resolve_registry(registry: Optional[Path]) -> VentureGrowthRegistry:
    path = registry.resolve() if registry is not None else default_registry_path()
    return VentureGrowthRegistry(path)


@growth_app.command("ventures")
def list_ventures_cmd(
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """Kayıtlı tüm APE girişimlerini ve kuyruk/anahtar durumlarını listeler."""
    reg = _resolve_registry(registry)
    profiles = reg.list_ventures()
    rows = []
    for p in profiles:
        posts = list_posts(p.db_path, limit=500) if p.db_path.is_file() else []
        rows.append(
            {
                "venture_id": p.venture_id,
                "brand_name": p.brand_name,
                "site_domain": p.site_domain,
                "enabled_platforms": list(p.enabled_platforms),
                "pending_chef_approval": sum(1 for x in posts if x["status"] == "PENDING_CHEF_APPROVAL"),
                "approved": sum(1 for x in posts if x["status"] == "APPROVED"),
                "published": sum(1 for x in posts if x["status"] == "PUBLISHED"),
                "failed": sum(1 for x in posts if x["status"] == "FAILED"),
                "env_health": p.env_health(),
            }
        )
    typer.echo(json.dumps({"ok": True, "count": len(rows), "ventures": rows}, ensure_ascii=False, indent=2))


@growth_app.command("init-venture")
def init_venture_cmd(
    venture_id: str = typer.Option(..., "--id", help="Girişim kısa kimliği (örn. yat_vitrin)"),
    brand_name: str = typer.Option(..., "--name", help="Marka adı"),
    workspace_dir: Path = typer.Option(..., "--dir", help="Girişim çalışma dizini"),
    site_domain: str = typer.Option(..., "--domain", help="https:// alan adı"),
    ga4_id: str = typer.Option("", "--ga4-id", help="GA4 Measurement ID (opsiyonel)"),
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """Yeni bir APE girişimini kayıt defterine ekler, DB ve .env şablonunu hazırlar."""
    reg = _resolve_registry(registry)
    try:
        profile = reg.register_venture(
            venture_id=venture_id,
            brand_name=brand_name,
            site_domain=site_domain,
            workspace_dir=workspace_dir,
            ga4_measurement_id=ga4_id,
            create_scaffold=True,
        )
    except ValueError as exc:
        typer.echo(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        raise typer.Exit(code=2) from exc

    typer.echo(
        json.dumps(
            {
                "ok": True,
                "venture_id": profile.venture_id,
                "brand_name": profile.brand_name,
                "db_path": str(profile.db_path),
                "env_example": str(profile.workspace_dir / ".env.growth.example"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


@growth_app.command("tick")
def tick_cmd(
    venture: Optional[str] = typer.Option(None, "--venture", help="Yalnızca tek girişim kimliği"),
    all_ventures: bool = typer.Option(False, "--all", help="Tüm girişimleri çalıştır"),
    dry_run: bool = typer.Option(False, "--dry-run", help="DB değiştirmeden yayına hazır kayıtları raporla"),
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """Onaylı ve zamanı gelmiş gönderileri girişim izolasyonu ile işler."""
    if not venture and not all_ventures:
        typer.echo(json.dumps({"ok": False, "error": "--venture ID veya --all belirtilmelidir."}, ensure_ascii=False))
        raise typer.Exit(code=2)

    reg = _resolve_registry(registry)
    if venture:
        try:
            profile = reg.get(venture)
        except KeyError as exc:
            typer.echo(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            raise typer.Exit(code=2) from exc
        rep = run_venture_due_posts(
            profile,
            dry_run=dry_run,
            adapters=_build_default_adapters(profile),
        )
        ok = len(rep["failed"]) == 0
        typer.echo(json.dumps({"ok": ok, **rep}, ensure_ascii=False, indent=2))
        if not ok:
            raise typer.Exit(code=1)
        return

    rep = run_all_ventures_tick(
        reg,
        dry_run=dry_run,
        adapters_factory=_build_default_adapters,
    )
    typer.echo(json.dumps(rep, ensure_ascii=False, indent=2))
    if not rep["ok"]:
        raise typer.Exit(code=1)


@growth_app.command("weekly-report")
def weekly_report_cmd(
    days: int = typer.Option(7, "--days", help="Rapor penceresi (gün)"),
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """Tüm kayıtlı girişimler için birleşik haftalık büyüme karnesini üretir."""
    reg = _resolve_registry(registry)
    rep = build_holding_weekly_report(reg, days=days)
    typer.echo(rep["markdown"])


@growth_app.command("b2b-batch")
def b2b_batch_cmd(
    venture: str = typer.Option("archframe", "--venture", help="Girişim kimliği"),
    limit: int = typer.Option(10, "--limit", help="Üretilecek maksimum B2B erişim paketi"),
    csv_path: Optional[Path] = typer.Option(None, "--csv", help="Özel CRM CSV yolu"),
    scan_xray: bool = typer.Option(False, "--scan-xray", help="WebXRayScanner çalıştır"),
    send_telegram: bool = typer.Option(False, "--send-telegram", help="Şef onayına Telegram üzerinden ilet"),
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """Top-200 CRM listesinden mükerrer olmayan B2B erişim paketleri üretir."""
    reg = _resolve_registry(registry)
    try:
        profile = reg.get(venture)
    except KeyError as exc:
        typer.echo(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(code=2) from exc
    rep = prepare_b2b_batch(
        profile,
        csv_path=csv_path,
        limit=limit,
        scan_xray=scan_xray,
        send_telegram=send_telegram,
    )
    summary = {k: v for k, v in rep.items() if k != "items"}
    typer.echo(json.dumps(summary, ensure_ascii=False, indent=2))
    if not rep["ok"]:
        raise typer.Exit(code=1)


@growth_app.command("b2b-list")
def b2b_list_cmd(
    venture: str = typer.Option("archframe", "--venture", help="Girişim kimliği"),
    limit: int = typer.Option(20, "--limit", help="Listelenecek maksimum kayıt"),
    registry: Optional[Path] = typer.Option(None, "--registry", help="ventures_growth.yaml yolu"),
) -> None:
    """B2B erişim kuyruğundaki kayıtları listeler."""
    reg = _resolve_registry(registry)
    try:
        profile = reg.get(venture)
    except KeyError as exc:
        typer.echo(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(code=2) from exc
    rows = list_b2b_queue(profile.db_path, limit=limit)
    compact = [
        {
            "id": r["id"],
            "sira": r["sira"],
            "oncelik_puani": r["oncelik_puani"],
            "bolge": r["bolge"],
            "ofis_adi": r["ofis_adi"],
            "yetkili_danisman": r["yetkili_danisman"],
            "status": r["status"],
            "telegram_message_id": r["telegram_message_id"],
        }
        for r in rows
    ]
    typer.echo(json.dumps({"ok": True, "count": len(compact), "items": compact}, ensure_ascii=False, indent=2))
