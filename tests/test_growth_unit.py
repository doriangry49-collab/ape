"""Kapsamlı test paketi: APE Holding Büyüme Birimi (`ape.growth` + `GrowthDistributionUnit`)."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from ape.business.units import GrowthDistributionUnit
from ape.cli import app
from ape.growth import (
    EditorialBrandVoiceGate,
    VentureGrowthProfile,
    VentureGrowthRegistry,
    approve_post,
    claim_due_approved_posts,
    enqueue_draft,
    get_post,
    mark_published,
    reject_post,
    run_all_ventures_tick,
    run_venture_due_posts,
    save_metric_snapshot,
    submit_for_approval,
)
from ape.growth.adapters.base import PublishResult, SocialAdapterError, mask_secrets

VALID_TITLE = "Boş Daireyi Sade Biçimde Sunun"
VALID_CAPTION = (
    "Duvar ve pencere mimarisi korunur. "
    "İncele: https://afstudio.com.tr/sanal-mobilya?utm_source=youtube&utm_medium=shorts&utm_campaign=reel1"
)


def _past_iso(minutes: int = 10) -> str:
    return (datetime.now(UTC) - timedelta(minutes=minutes)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _make_media(ws: Path, rel: str = "media/reel.mp4") -> Path:
    target = ws / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"mp4-bytes")
    return target


def test_editorial_brand_voice_gate() -> None:
    gate = EditorialBrandVoiceGate()

    assert gate.check_social_post(title=VALID_TITLE, caption_with_utm=VALID_CAPTION).passed is True

    # Emoji reddi
    res_emoji = gate.check_social_post(title="Başlık \U0001f3e0", caption_with_utm=VALID_CAPTION)
    assert res_emoji.passed is False
    assert "EMOJI_FORBIDDEN_IN_TITLE" in res_emoji.violations

    # AI klişesi reddi
    res_cliche = gate.check_social_post(
        title="Hayallerinizdeki ev burada",
        caption_with_utm=VALID_CAPTION,
    )
    assert res_cliche.passed is False
    assert any(v.startswith("AI_CLICHE_FORBIDDEN:") for v in res_cliche.violations)

    # UTM eksikliği reddi
    res_utm = gate.check_social_post(
        title=VALID_TITLE,
        caption_with_utm="İncele: https://afstudio.com.tr/sanal-mobilya",
    )
    assert res_utm.passed is False
    assert "MISSING_UTM_PARAMETERS" in res_utm.violations


def test_venture_registry_scaffold_and_secret_rejection(tmp_path: Path) -> None:
    reg_path = tmp_path / "ventures_growth.yaml"
    reg = VentureGrowthRegistry(reg_path)

    ws_a = tmp_path / "archframe"
    ws_b = tmp_path / "yat_vitrin"
    prof_a = reg.register_venture(
        venture_id="archframe",
        brand_name="ArchFrame Studio",
        site_domain="https://afstudio.com.tr",
        workspace_dir=ws_a,
        ga4_measurement_id="G-MTB2VW4MGY",
    )
    prof_b = reg.register_venture(
        venture_id="yat_vitrin",
        brand_name="Yat Vitrin Studio",
        site_domain="https://yatvitrin.com",
        workspace_dir=ws_b,
    )

    assert prof_a.db_path != prof_b.db_path
    assert prof_a.env_file != prof_b.env_file
    assert prof_a.db_path.is_file()
    assert (ws_a / ".env.growth.example").is_file()
    assert [v.venture_id for v in reg.list_ventures()] == ["archframe", "yat_vitrin"]

    # YAML içinde gizli anahtar tutulması fail-closed reddedilir
    bad_yaml = tmp_path / "bad_ventures.yaml"
    bad_yaml.write_text(
        yaml.safe_dump(
            {
                "ventures": {
                    "leaky": {
                        "brand_name": "Leaky",
                        "site_domain": "https://example.com",
                        "workspace_dir": str(ws_a),
                        "telegram_bot_token": "should-never-be-here",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="gizli anahtar"):
        VentureGrowthRegistry(bad_yaml).list_ventures()


def test_path_containment_and_chef_approval_lock(tmp_path: Path) -> None:
    reg = VentureGrowthRegistry(tmp_path / "ventures_growth.yaml")
    ws = tmp_path / "venture_a"
    profile = reg.register_venture(
        venture_id="venture_a",
        brand_name="Venture A",
        site_domain="https://example.com",
        workspace_dir=ws,
    )
    _make_media(ws)

    # Path traversal engellenir
    with pytest.raises(ValueError, match="dışına taşıyor"):
        enqueue_draft(
            profile.db_path,
            workspace_dir=profile.workspace_dir,
            slug="bad_path",
            platform="youtube_shorts",
            media_path="../secret.mp4",
            title=VALID_TITLE,
            caption_with_utm=VALID_CAPTION,
            scheduled_at_utc=_past_iso(),
        )

    # DRAFT / PENDING / REJECTED yayınlanamaz
    p = enqueue_draft(
        profile.db_path,
        workspace_dir=profile.workspace_dir,
        slug="safe_post",
        platform="youtube_shorts",
        media_path="media/reel.mp4",
        title=VALID_TITLE,
        caption_with_utm=VALID_CAPTION,
        scheduled_at_utc=_past_iso(),
    )
    assert run_venture_due_posts(profile, dry_run=True)["due_count"] == 0
    submit_for_approval(profile.db_path, p["id"])
    assert run_venture_due_posts(profile, dry_run=True)["due_count"] == 0

    with pytest.raises(ValueError, match="Yetkisiz onay aktörü"):
        approve_post(profile.db_path, p["id"], actor="ai_agent")

    reject_post(profile.db_path, p["id"], reason="Metin yenilenecek")
    assert run_venture_due_posts(profile, dry_run=True)["due_count"] == 0


def test_multi_venture_fault_isolation_and_secret_masking(tmp_path: Path) -> None:
    reg = VentureGrowthRegistry(tmp_path / "ventures_growth.yaml")
    ws_a = tmp_path / "alpha"
    ws_b = tmp_path / "beta"
    prof_a = reg.register_venture(
        venture_id="alpha",
        brand_name="Alpha Studio",
        site_domain="https://alpha.example.com",
        workspace_dir=ws_a,
    )
    prof_b = reg.register_venture(
        venture_id="beta",
        brand_name="Beta Studio",
        site_domain="https://beta.example.com",
        workspace_dir=ws_b,
    )
    _make_media(ws_a)
    _make_media(ws_b)

    pa = enqueue_draft(
        prof_a.db_path,
        workspace_dir=ws_a,
        slug="alpha_reel",
        platform="youtube_shorts",
        media_path="media/reel.mp4",
        title=VALID_TITLE,
        caption_with_utm=VALID_CAPTION,
        scheduled_at_utc=_past_iso(),
    )
    submit_for_approval(prof_a.db_path, pa["id"])
    approve_post(prof_a.db_path, pa["id"], actor="chef_admin")

    pb = enqueue_draft(
        prof_b.db_path,
        workspace_dir=ws_b,
        slug="beta_reel",
        platform="youtube_shorts",
        media_path="media/reel.mp4",
        title=VALID_TITLE,
        caption_with_utm=VALID_CAPTION,
        scheduled_at_utc=_past_iso(),
    )
    submit_for_approval(prof_b.db_path, pb["id"])
    approve_post(prof_b.db_path, pb["id"], actor="chef_telegram")

    class _FailAdapter:
        platform_name = "youtube_shorts"

        def publish(self, post: dict[str, Any], *, on_container_created: Any = None) -> PublishResult:
            del post, on_container_created
            raise SocialAdapterError(
                "HTTP 401 access_token=MYSECRETTOKEN",
                code="HTTP_401",
                platform="youtube_shorts",
                detail="bot123456:ABCDEF_SECRET",
            )

    class _OkAdapter:
        platform_name = "youtube_shorts"

        def publish(self, post: dict[str, Any], *, on_container_created: Any = None) -> PublishResult:
            del post, on_container_created
            return PublishResult(
                platform="youtube_shorts",
                external_post_id="beta_vid_001",
                published_at_utc=_past_iso(0),
            )

    def _factory(profile: VentureGrowthProfile) -> dict[str, Any]:
        if profile.venture_id == "alpha":
            return {"youtube_shorts": _FailAdapter()}
        return {"youtube_shorts": _OkAdapter()}

    rep = run_all_ventures_tick(reg, adapters_factory=_factory)
    assert rep["ok"] is False
    assert rep["venture_count"] == 2

    row_a = get_post(prof_a.db_path, pa["id"])
    row_b = get_post(prof_b.db_path, pb["id"])
    assert row_a is not None and row_a["status"] == "FAILED"
    assert "MYSECRETTOKEN" not in (row_a["last_error"] or "")
    assert "ABCDEF_SECRET" not in (row_a["last_error"] or "")
    assert "bot<REDACTED>" in mask_secrets("bot123456:ABCDEF_SECRET")
    assert row_b is not None and row_b["status"] == "PUBLISHED"
    assert row_b["external_post_id"] == "beta_vid_001"


def test_growth_distribution_unit_real_kpis_only(tmp_path: Path) -> None:
    reg = VentureGrowthRegistry(tmp_path / "ventures_growth.yaml")
    ws = tmp_path / "arch"
    profile = reg.register_venture(
        venture_id="arch",
        brand_name="ArchFrame Studio",
        site_domain="https://afstudio.com.tr",
        workspace_dir=ws,
    )
    _make_media(ws)

    unit = GrowthDistributionUnit()
    empty_report = unit.execute_task("Durum özeti", {"venture_profile": profile})
    assert empty_report.status == "COMPLETED"
    assert empty_report.kpis_calculated == {
        "published_count": 0.0,
        "approved_count": 0.0,
        "pending_chef_approval_count": 0.0,
        "failed_count": 0.0,
    }

    with_draft = unit.execute_task(
        "Yeni taslak ekle",
        {
            "venture_profile": profile,
            "draft_spec": {
                "slug": "salon_sunum",
                "platform": "instagram_reels",
                "media_path": "media/reel.mp4",
                "title": VALID_TITLE,
                "caption_with_utm": VALID_CAPTION,
                "scheduled_at_utc": _past_iso(),
                "hook_variant": "sade_mimari",
            },
        },
    )
    assert len(with_draft.artifacts_produced) == 1
    assert ":DRAFT" in with_draft.artifacts_produced[0]
    assert with_draft.kpis_calculated["published_count"] == 0.0


def test_ape_growth_cli_end_to_end(tmp_path: Path) -> None:
    runner = CliRunner()
    reg_path = tmp_path / "ventures_growth.yaml"
    ws = tmp_path / "yat_vitrin"
    _make_media(ws)

    res_init = runner.invoke(
        app,
        [
            "growth",
            "init-venture",
            "--id",
            "yat_vitrin",
            "--name",
            "Yat Vitrin Studio",
            "--dir",
            str(ws),
            "--domain",
            "https://yatvitrin.com",
            "--registry",
            str(reg_path),
        ],
    )
    assert res_init.exit_code == 0, res_init.output
    init_data = json.loads(res_init.output)
    assert init_data["ok"] is True

    profile = VentureGrowthRegistry(reg_path).get("yat_vitrin")
    p = enqueue_draft(
        profile.db_path,
        workspace_dir=ws,
        slug="yat_reel1",
        platform="youtube_shorts",
        media_path="media/reel.mp4",
        title="Tekne İlan Sunumu",
        caption_with_utm="İncele: https://yatvitrin.com?utm_source=youtube&utm_medium=shorts&utm_campaign=yat_reel1",
        scheduled_at_utc=_past_iso(),
        hook_variant="tekne_sunum",
    )
    submit_for_approval(profile.db_path, p["id"])
    approve_post(profile.db_path, p["id"], actor="chef_admin")
    claim_due_approved_posts(profile.db_path)
    mark_published(profile.db_path, p["id"], external_post_id="yat_vid_77")
    save_metric_snapshot(
        profile.db_path,
        post_id=p["id"],
        platform="youtube_shorts",
        availability_status="OK",
        views=150,
        ga4_sessions=8,
        ga4_key_events=1,
    )

    res_list = runner.invoke(app, ["growth", "ventures", "--registry", str(reg_path)])
    assert res_list.exit_code == 0, res_list.output
    list_data = json.loads(res_list.output)
    assert list_data["count"] == 1
    assert list_data["ventures"][0]["published"] == 1

    res_tick = runner.invoke(app, ["growth", "tick", "--all", "--dry-run", "--registry", str(reg_path)])
    assert res_tick.exit_code == 0, res_tick.output
    assert json.loads(res_tick.output)["ok"] is True

    res_rep = runner.invoke(app, ["growth", "weekly-report", "--days", "7", "--registry", str(reg_path)])
    assert res_rep.exit_code == 0, res_rep.output
    assert "Yat Vitrin Studio" in res_rep.output
    assert "tekne_sunum" in res_rep.output
    assert not re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", res_rep.output)
