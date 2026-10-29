from pathlib import Path

from ape.business.units.web_agency import (
    ClientOutreachPackager,
    DesignAuthenticityGate,
    WebAgencyUnit,
    WebXRayScanner,
)


def test_xray_scanner_detects_all_8_lokal_gayrimenkul_issues() -> None:
    scanner = WebXRayScanner()
    sample_old_html = """
    <!DOCTYPE html>
    <html>
    <head>
      <title>Lokal Gayrimenkul - Gebze</title>
      <meta name="generator" content="WordPress 5.2.21" />
    </head>
    <body>
      <nav>
        <a href="https://lokalgayrimenkul.sahibinden.com/satilik">Satılık Konut</a>
        <a href="https://lokalgayrimenkul.sahibinden.com/kiralik">Kiralık Konut</a>
      </nav>
      <h2>GAYRİMENKULÜNÜZÜ SATALIM</h2>
      <a href="#">Gayrimenkul Satış İşlemleri</a>
      <a href="#">Portföy Değerlendirme Hizmetleri</a>
      <img src="http://lokalgayrimenkul.com/wp-content/uploads/2018/02/Remax@Contact.png" />
      <footer>Copyright © 2018-2019 / Lokal Gayrimenkul</footer>
    </body>
    </html>
    """
    headers = {
        "x-powered-by": "PHP/7.4.33",
        "x-pingback": "https://lokalgayrimenkul.com/xmlrpc.php",
    }
    report = scanner.analyze_html(
        url="https://lokalgayrimenkul.com/",
        html=sample_old_html,
        headers=headers,
        ssl_valid=False,
        ssl_error="unable to get local issuer certificate",
        empty_subpages=["/kurumsal/", "/hizmetlerimiz/"],
    )

    codes = {f.code for f in report.findings}
    assert "SSL_CHAIN_INVALID" in codes
    assert "MIXED_HTTP_CONTENT" in codes
    assert "EOL_PHP_RUNTIME" in codes
    assert "LEGACY_CMS_VERSION" in codes
    assert "MISSING_H1_HEADING" in codes
    assert "MISSING_META_DESCRIPTION" in codes
    assert "DEAD_SERVICE_LINKS" in codes
    assert "PORTAL_BOUNCE_LEAK" in codes
    assert "EMPTY_SUBPAGES" in codes
    assert "STALE_COPYRIGHT_YEAR" in codes
    assert report.overall_score <= 20


def test_design_authenticity_gate_rejects_ai_slop_and_flat_pages() -> None:
    gate = DesignAuthenticityGate()
    ai_slop_html = """
    <html>
    <head><title>Emlak</title></head>
    <body style="background: linear-gradient(90deg, #6366f1, #8b5cf6)">
      <h2>🚀 Hayallerinizdeki Ev Burada!</h2>
      <p>%99 müşteri memnuniyeti ve 10.000+ mutlu müşteri.</p>
      <a href="#">Detaylar</a>
    </body>
    </html>
    """
    res = gate.validate_html(
        ai_slop_html,
        required_local_facts=["Mutlukent", "721 1 888"],
        require_visual_craft=True,
    )
    assert not res.passed
    assert any("AI_SLOP_COPY" in v for v in res.violations)
    assert any("AI_SLOP_GRADIENT" in v for v in res.violations)
    assert any("AI_SLOP_EMOJI_HEADING" in v for v in res.violations)
    assert any("FLAT_DESIGN_NO_IMAGERY" in v for v in res.violations)


def test_web_agency_unit_approves_v3_luxury_bento_and_builds_outreach(tmp_path: Path) -> None:
    unit = WebAgencyUnit()
    v3_path = (
        Path(__file__).resolve().parent.parent.parent
        / "sports-engine"
        / "output"
        / "lokalgayrimenkul"
        / "index.html"
    )
    html_v3 = v3_path.read_text(encoding="utf-8")

    rep = unit.execute(
        {
            "target_url": "https://lokalgayrimenkul.com/",
            "redesign_html": html_v3,
            "require_visual_craft": True,
            "required_local_facts": [
                "Issıkgöl Cd. No:210 B/10",
                "0 (262) 721 1 888",
                "0 (545) 889 21 83",
            ],
        }
    )
    assert rep.status == "COMPLETED"
    assert rep.kpis_calculated["authenticity_score"] == 100.0
    assert rep.kpis_calculated["authenticity_passed"] == 1.0

    # Test B2B outreach packaging for sboysan@gmail.com and 0545 8892183
    scanner = WebXRayScanner()
    xray_rep = scanner.analyze_html(
        url="https://lokalgayrimenkul.com/",
        html="<html><title>Lokal</title></html>",
        headers={"x-powered-by": "PHP/7.4.33"},
        ssl_valid=False,
        empty_subpages=["/kurumsal/", "/hizmetlerimiz/"],
    )
    packager = ClientOutreachPackager()
    pkg = packager.build_package(
        prospect_name="Lokal Gayrimenkul",
        report=xray_rep,
        recipient_email="sboysan@gmail.com",
        recipient_phone="0545 8892183",
        live_demo_url="http://localhost:8765/lokalgayrimenkul/index.html",
        presentation_url="http://localhost:8765/lokalgayrimenkul/sunum.html",
        output_dir=tmp_path,
    )
    assert pkg.recipient_phone_e164 == "+905458892183"
    assert "905458892183" in pkg.whatsapp_url
    assert "sboysan%40gmail.com" in pkg.gmail_compose_url
    assert Path(pkg.eml_file_path).exists()
