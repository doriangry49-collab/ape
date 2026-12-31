"""Multi-venture backward-compatibility tests for `ape.growth.b2b_outreach`."""

from __future__ import annotations

from pathlib import Path

from ape.growth.b2b_outreach import (
    build_utm_demo_url,
    compose_b2b_message,
    load_csv_leads,
    prepare_b2b_batch,
)
from ape.growth.registry import VentureGrowthProfile


def test_archframe_defaults_remain_unchanged() -> None:
    url = build_utm_demo_url("https://afstudio.com.tr", slug="ornek-ofis")
    assert url.startswith("https://afstudio.com.tr/sanal-mobilya?")
    assert "utm_campaign=top200" in url
    assert "utm_content=ornek-ofis" in url

    msg = compose_b2b_message(
        consultant_name="Ayse Yilmaz",
        office_name="Test Emlak",
        region="Gebze",
        demo_url=url,
    )
    assert "ArchFrame Studio" in msg
    assert "450 TL" in msg
    assert "portföyünüz" in msg


def test_catalogframe_multi_venture_batch_and_csv_schema(tmp_path: Path) -> None:
    # Verify actual repo Top-50 CSV template loads cleanly with expected 8 columns
    repo_csv = Path("docs/units/003-catalogframe/crm/top50_mobilya_dekor_sablon.csv")
    template_rows = load_csv_leads(repo_csv)
    assert len(template_rows) == 50
    expected_cols = {
        "sira",
        "oncelik_puani",
        "bolge",
        "ofis_adi",
        "yetkili_danisman",
        "telefon_whatsapp",
        "eposta",
        "profil_url",
    }
    assert set(template_rows[0].keys()) == expected_cols
    populated = [r for r in template_rows if r["ofis_adi"].strip() and r["yetkili_danisman"].strip()]
    assert len(populated) >= 10

    # Empty CSV rows must safely produce 0 queued items
    empty_csv = tmp_path / "empty_top50.csv"
    empty_csv.write_text(
        "sira,oncelik_puani,bolge,ofis_adi,yetkili_danisman,telefon_whatsapp,eposta,profil_url\n"
        "1,90,Inegol,,,,,\n",
        encoding="utf-8",
    )
    profile = VentureGrowthProfile(
        venture_id="catalogframe",
        brand_name="CatalogFrame Studio",
        site_domain="https://catalogframe.com.tr",
        workspace_dir=tmp_path,
        env_file=tmp_path / ".env",
        db_path=tmp_path / "social_queue.db",
        enabled_platforms=("instagram_reels",),
    )
    empty_res = prepare_b2b_batch(profile, csv_path=empty_csv, limit=5)
    assert empty_res["created_count"] == 0

    # Populated synthetic CSV row produces CatalogFrame copy (not ArchFrame copy)
    sample_csv = tmp_path / "sample_top50.csv"
    sample_csv.write_text(
        "sira,oncelik_puani,bolge,ofis_adi,yetkili_danisman,telefon_whatsapp,eposta,profil_url\n"
        "1,95,Inegol,Ornek Mobilya,Mehmet Demir,05321112233,info@ornekmobilya.example,https://example.com\n",
        encoding="utf-8",
    )
    res = prepare_b2b_batch(
        profile,
        csv_path=sample_csv,
        limit=5,
        demo_path="/#demo",
        utm_campaign="catalogframe_top50",
        brand_name="CatalogFrame Studio",
        portfolio_context="ürün kataloğunuz",
        value_prop="ürün ölçüsü ve dokusunu koruyarak katalog sahnesi üretir.",
        pricing_line="Başlangıç paketi 40 sahne (990 TL) ile denenebilir.",
        email_subject_template="{office} — Ürün Fotoğraflarında Katalog Sahneleme Örneği",
    )
    assert res["created_count"] == 1
    item = res["items"][0]
    assert item["demo_url"].startswith("https://catalogframe.com.tr/?utm_source=b2b_outreach")
    assert item["demo_url"].endswith("#demo")
    assert item["demo_url"].index("?") < item["demo_url"].index("#demo")
    assert "utm_campaign=catalogframe_top50" in item["demo_url"]
    assert "CatalogFrame Studio" in item["message_text"]
    assert "990 TL" in item["message_text"]
    assert "ArchFrame Studio" not in item["message_text"]
    assert "450 TL" not in item["message_text"]
    assert "Katalog%20Sahneleme" in item["mailto_link"]


def test_xray_scan_live_url_does_not_fabricate_empty_subpages(monkeypatch) -> None:
    import io
    import urllib.request

    from ape.business.units.web_agency import WebXRayScanner

    class _FakeResp(io.BytesIO):
        headers = {"Content-Type": "text/html; charset=utf-8"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda req, timeout=15.0, context=None: _FakeResp(
            b"<html><head><title>Test</title><meta name='description' content='ok'></head><body><h1>Test</h1></body></html>"
        ),
    )
    report = WebXRayScanner().scan_live_url("https://example.com/")
    assert report.empty_subpages == []
    assert all(f.code != "EMPTY_SUBPAGES" for f in report.findings)
    assert report.overall_score == 100
