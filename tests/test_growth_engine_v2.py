"""Tests for APE Growth Engine v2: quarantine, adapters, telegram gate, analytics, and B2B outreach."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ape.business.orchestrator import ExecutionOrchestrator
from ape.business.registry import get_default_business_unit_registry
from ape.business.units import (
    EngineeringUnit,
    MarketingDepartment,
    PublishingDepartment,
    QAUnit,
    ResearchDepartment,
    SimulationQuarantinedError,
)
from ape.business.venture_launch import VentureLaunchPipeline
from ape.growth.adapters import (
    InstagramGraphAdapter,
    SocialAdapterError,
    YouTubeShortsAdapter,
    build_sigv4_headers,
    refresh_access_token,
    upload_file_to_r2,
)
from ape.growth.analytics import read_venture_revenue_summary
from ape.growth.b2b_outreach import (
    build_utm_demo_url,
    build_wa_link,
    list_b2b_queue,
    prepare_b2b_batch,
)
from ape.growth.db import enqueue_draft, init_db, submit_for_approval
from ape.growth.registry import VentureGrowthProfile
from ape.growth.telegram_gate import _build_approval_keyboard, process_telegram_update


def _make_profile(tmp_path: Path) -> VentureGrowthProfile:
    ws = tmp_path / "archframe_ws"
    ws.mkdir(parents=True, exist_ok=True)
    env_file = ws / ".env"
    env_file.write_text("", encoding="utf-8")
    db_path = ws / "data" / "social_queue.db"
    init_db(db_path)
    return VentureGrowthProfile(
        venture_id="archframe",
        brand_name="ArchFrame Studio",
        site_domain="https://afstudio.com.tr",
        workspace_dir=ws,
        env_file=env_file,
        db_path=db_path,
    )


def _mock_http_response(status: int, body: dict, headers: dict | None = None):
    resp = MagicMock()
    resp.status = status
    resp.getcode.return_value = status
    resp.headers = headers or {"Content-Type": "application/json"}
    resp.read.return_value = json.dumps(body).encode("utf-8")
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


def test_simulation_units_quarantined_by_default() -> None:
    with pytest.raises(SimulationQuarantinedError):
        PublishingDepartment().execute_task("test")
    with pytest.raises(SimulationQuarantinedError):
        EngineeringUnit().execute_task("test")
    with pytest.raises(SimulationQuarantinedError):
        EngineeringUnit().execute(object())
    with pytest.raises(SimulationQuarantinedError):
        MarketingDepartment().execute_task("test")
    with pytest.raises(SimulationQuarantinedError):
        QAUnit().execute(object())
    with pytest.raises(SimulationQuarantinedError):
        ResearchDepartment().execute_task("test")
    with pytest.raises(SimulationQuarantinedError):
        ExecutionOrchestrator().run_venture("test goal")
    with pytest.raises(SimulationQuarantinedError):
        VentureLaunchPipeline().launch_first_venture("test product")


def test_simulation_units_explicit_opt_in_marks_legacy() -> None:
    report = PublishingDepartment(allow_legacy_simulation=True).execute_task("test app")
    assert any("[LEGACY_SIMULATION]" in f for f in report.findings)


def test_default_registry_contains_only_real_growth_unit() -> None:
    reg = get_default_business_unit_registry()
    names = {u.name for u in reg.list_all_units()}
    assert "growth_distribution_unit" in names
    assert "publishing_department" not in names


def test_r2_sigv4_and_fail_closed(tmp_path: Path) -> None:
    headers = build_sigv4_headers(
        method="PUT",
        host="acc.r2.cloudflarestorage.com",
        canonical_uri="/bucket/test.jpg",
        access_key_id="AKIA",
        secret_access_key="SECRET",
        payload=b"abc",
        content_type="image/jpeg",
        now_utc=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
    )
    assert headers["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=AKIA/20261229/auto/s3/aws4_request")
    dummy_file = tmp_path / "a.jpg"
    dummy_file.write_bytes(b"img")
    with pytest.raises(SocialAdapterError) as exc:
        upload_file_to_r2(dummy_file, object_key="social/a.jpg", env_file=tmp_path / "empty.env")
    assert exc.value.code == "R2_NOT_CONFIGURED"


def test_youtube_and_instagram_fail_closed_when_unconfigured(tmp_path: Path) -> None:
    profile = _make_profile(tmp_path)
    yt = YouTubeShortsAdapter(profile.workspace_dir, env_file=profile.env_file, client_id="", client_secret="", refresh_token="")
    with pytest.raises(SocialAdapterError) as yt_exc:
        yt.publish({"media_path": "x.mp4", "title": "t", "caption_with_utm": "c"})
    assert yt_exc.value.code == "YOUTUBE_NOT_CONFIGURED"

    ig = InstagramGraphAdapter(profile.workspace_dir, env_file=profile.env_file, user_id="", access_token="")
    with pytest.raises(SocialAdapterError) as ig_exc:
        ig.publish({"platform": "instagram_reels", "media_path": "x.mp4", "caption_with_utm": "c"})
    assert ig_exc.value.code == "INSTAGRAM_NOT_CONFIGURED"


def test_youtube_refresh_token_expired_mapping() -> None:
    def opener(req, timeout=30):
        return _mock_http_response(200, {"error": "invalid_grant"})

    with pytest.raises(SocialAdapterError) as exc:
        refresh_access_token(
            client_id="cid",
            client_secret="csec",
            refresh_token="rt",
            opener=opener,
        )
    assert exc.value.code == "YOUTUBE_TOKEN_EXPIRED"


def test_telegram_gate_fail_closed_and_approval(tmp_path: Path) -> None:
    profile = _make_profile(tmp_path)
    media = profile.workspace_dir / "reel.mp4"
    media.write_bytes(b"0000")
    post = enqueue_draft(
        profile.db_path,
        workspace_dir=profile.workspace_dir,
        slug="archframe-test-01",
        platform="youtube_shorts",
        media_path="reel.mp4",
        title="Sanal Mobilya Örneği",
        caption_with_utm="Duvar ve pencere mimarisi korunur. https://afstudio.com.tr/sanal-mobilya?utm_source=youtube_shorts&utm_medium=social",
        scheduled_at_utc="2026-12-30T10:00:00Z",
    )
    submit_for_approval(profile.db_path, int(post["id"]))

    kb_text = json.dumps(_build_approval_keyboard(int(post["id"])), ensure_ascii=False)
    assert "Onayla" in kb_text

    # Unauthorized chat rejected
    unauth = process_telegram_update(
        profile.db_path,
        {
            "callback_query": {
                "id": "cb1",
                "data": f"approve:{post['id']}",
                "from": {"id": 999},
                "message": {"chat": {"id": 999}, "message_id": 10},
            }
        },
        allowed_chat_id="12345",
    )
    assert unauth["handled"] is False
    assert unauth["reason"] == "unauthorized_chat"

    # Authorized chef callback approved
    auth = process_telegram_update(
        profile.db_path,
        {
            "callback_query": {
                "id": "cb2",
                "data": f"approve:{post['id']}",
                "from": {"id": 12345},
                "message": {"chat": {"id": 12345}, "message_id": 10, "text": "preview"},
            }
        },
        allowed_chat_id="12345",
        bot_token="123:ABC",
        opener=lambda req, timeout=30: _mock_http_response(200, {"ok": True, "result": True}),
    )
    assert auth["handled"] is True
    assert auth["action"] == "approve"
    assert auth["post"]["status"] == "APPROVED"


def test_revenue_reader_missing_corrupt_and_valid(tmp_path: Path) -> None:
    profile = _make_profile(tmp_path)
    empty = read_venture_revenue_summary(profile)
    assert empty["source_status"] == "NO_LOCAL_RECORDS"
    assert empty["total_revenue_tl"] == 0.0

    (profile.workspace_dir / "odeme_siparisleri.json").write_text("{bad json", encoding="utf-8")
    corrupt = read_venture_revenue_summary(profile)
    assert corrupt["source_status"] == "ERROR"
    assert corrupt["errors"]

    (profile.workspace_dir / "odeme_siparisleri.json").write_text(
        json.dumps(
            {
                "ord1": {"status": "paid", "amount_tl": 450},
                "ord2": {"status": "refunded", "amount_tl": 1250},
            }
        ),
        encoding="utf-8",
    )
    (profile.workspace_dir / "kredi_kodlari.json").write_text(
        json.dumps(
            {
                "AF-PRO-SECRET": {
                    "code": "AF-PRO-SECRET",
                    "remaining_credits": 12,
                    "used_credits": 3,
                }
            }
        ),
        encoding="utf-8",
    )
    valid = read_venture_revenue_summary(profile)
    assert valid["source_status"] == "OK"
    assert valid["paid_orders_count"] == 1
    assert valid["total_revenue_tl"] == 450.0
    assert valid["active_credit_codes"] == 1
    assert "AF-PRO-SECRET" not in json.dumps(valid)


def test_b2b_batch_deduplicates_and_generates_links(tmp_path: Path) -> None:
    profile = _make_profile(tmp_path)
    csv_path = profile.workspace_dir / "crm.csv"
    csv_path.write_text(
        "sira,oncelik_puani,bolge,ofis_adi,yetkili_danisman,telefon_whatsapp,eposta,profil_url\n"
        "1,4500,Kocaeli,RE/MAX Dream,Ahmet Yilmaz,+90 530 115 90 31,ahmet@example.com,https://example.com\n"
        "2,4000,Istanbul,RE/MAX Eksen,Ayse Demir,0532 418 24 88,ayse@example.com,https://example.com\n",
        encoding="utf-8",
    )
    rep1 = prepare_b2b_batch(profile, csv_path=csv_path, limit=10, send_telegram=False)
    assert rep1["created_count"] == 2
    assert Path(rep1["report_path"]).is_file()
    assert rep1["items"][0]["wa_link"].startswith("https://wa.me/905301159031?text=")
    assert "utm_source=b2b_outreach" in rep1["items"][0]["demo_url"]
    assert rep1["items"][0]["mailto_link"].startswith("mailto:ahmet@example.com")

    # Second run skips existing contacts
    rep2 = prepare_b2b_batch(profile, csv_path=csv_path, limit=10, send_telegram=False)
    assert rep2["created_count"] == 0
    assert len(list_b2b_queue(profile.db_path)) == 2


def test_build_utm_demo_url_places_query_before_fragment() -> None:
    url = build_utm_demo_url(
        "https://catalog.afstudio.com.tr",
        slug="loda-mobilya",
        demo_path="/#demo",
        utm_campaign="catalogframe_top50_live",
    )
    assert url.startswith("https://catalog.afstudio.com.tr/?utm_source=b2b_outreach")
    assert url.endswith("#demo")
    assert url.index("?") < url.index("#demo")


def test_build_wa_link_allows_only_tr_mobile_numbers() -> None:
    assert build_wa_link("02165403623", "Merhaba") == ""
    assert build_wa_link("03124440101", "Merhaba") == ""
    assert build_wa_link("08502595050", "Merhaba") == ""
    assert build_wa_link("4441234", "Merhaba") == ""
    assert build_wa_link("0532 418 24 88", "Merhaba").startswith("https://wa.me/905324182488?text=")
    assert build_wa_link("+90 544 238 69 64", "Merhaba").startswith("https://wa.me/905442386964?text=")
