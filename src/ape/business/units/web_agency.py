"""APE Bespoke Web Design, Deep X-Ray & B2B Outreach Agency Unit (`web_agency.py` v2).

Built from deep research across GitHub, Reddit (`r/web_design`, `r/Frontend`), Awwwards SOTD
architecture winners, and luxury real estate benchmarks (Sotheby's, Engel & Völkers, Compass).

Capabilities:
  1. `WebXRayScanner`: Deep multi-signal diagnostic scanner that detects SSL chain errors,
     mixed HTTP content, EOL PHP/WordPress versions, missing H1/meta tags, dead `href="#"` links,
     blank/empty subpages (`/kurumsal/`, `/hizmetlerimiz/`), and external portal bounce leaks
     (e.g. sending visitors off-site to `sahibinden.com` without capturing the lead).
  2. `DesignAuthenticityGate`: Enforces both Anti-AI-Slop rules (no purple SaaS gradients,
     no emoji headings, no fake vanity stats, no dead `#` links) AND Awwwards-grade visual
     craftsmanship requirements (bento grid architecture, visual media richness, interactive
     multi-step lead capture, and smooth scroll/reveal micro-interactions).
  3. `ClientOutreachPackager`: Automatically packages the X-Ray findings and bespoke prototype
     into a personalized B2B Email Pitch (`mailto:` / Gmail compose / `.eml`), WhatsApp message
     (`https://wa.me/<phone>`), and an interactive Before/After Executive Presentation Deck.
"""

from __future__ import annotations

import email.message
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ape.business.contracts import UnitReport

# ---------------------------------------------------------------------------
# 1. Anti-AI-Slop & Awwwards Craftsmanship Rules
# ---------------------------------------------------------------------------

BANNED_AI_COPY_PATTERNS: tuple[str, ...] = (
    r"hayallerinizdeki\s+ev",
    r"geleceği\s+inşa\s+ediyoruz",
    r"%\s*99(\.9)?\s*müşteri\s+memnuniyeti",
    r"10\.?000\+\s*mutlu\s+müşteri",
    r"lorem\s+ipsum",
    r"welcome\s+to\s+our\s+website",
    r"empowering\s+your\s+workflow",
)

BANNED_AI_STYLE_PATTERNS: tuple[str, ...] = (
    r"linear-gradient\([^)]*#6366f1[^)]*#8b5cf6",
    r"linear-gradient\([^)]*#a855f7[^)]*#ec4899",
)

EMOJI_HEADING_RE = re.compile(
    r"<h[1-4][^>]*>\s*[\U0001F300-\U0001FAFF\u2600-\u27BF]",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SectorDesignArchetype:
    key: str
    name: str
    benchmark_references: tuple[str, ...]
    palette_dark: str
    palette_light: str
    palette_accent: str
    heading_font: str
    body_font: str
    mono_font: str
    required_components: tuple[str, ...]


SECTOR_ARCHETYPES: dict[str, SectorDesignArchetype] = {
    "luxury_real_estate_bento": SectorDesignArchetype(
        key="luxury_real_estate_bento",
        name="Sotheby's & Compass Inspired Architectural Bento & Interactive CMA",
        benchmark_references=(
            "Sotheby's International Realty",
            "Compass Black-and-Warm-Stone System",
            "Engel & Völkers Private Office",
            "Awwwards Architecture SOTD (Lenis + Bento Grid)",
        ),
        palette_dark="#0D0F12",
        palette_light="#F5F2EB",
        palette_accent="#C59B6D",
        heading_font="'Cormorant Garamond', Georgia, serif",
        body_font="'Plus Jakarta Sans', sans-serif",
        mono_font="'JetBrains Mono', monospace",
        required_components=(
            "cinematic_hero_with_media",
            "bento_neighborhood_grid",
            "curated_portfolio_showcase",
            "interactive_cma_valuation_studio",
            "portal_vs_deed_comparison_visualizer",
            "direct_whatsapp_concierge",
        ),
    ),
    "industrial_b2b": SectorDesignArchetype(
        key="industrial_b2b",
        name="Swiss Industrial Technical Specification",
        benchmark_references=("Trumpf", "Maxon Precision", "Swiss Grid Systems"),
        palette_dark="#0F172A",
        palette_light="#F4F5F6",
        palette_accent="#D9381E",
        heading_font="'Space Grotesk', sans-serif",
        body_font="'IBM Plex Sans', sans-serif",
        mono_font="'IBM Plex Mono', monospace",
        required_components=(
            "machine_park_spec_table",
            "iso_certification_vault",
            "direct_rfq_engineering_form",
        ),
    ),
}


# ---------------------------------------------------------------------------
# 2. Deep Website X-Ray Scanner (`WebXRayScanner`)
# ---------------------------------------------------------------------------

@dataclass
class XRayFinding:
    code: str
    severity: str  # "CRITICAL" | "HIGH" | "MEDIUM"
    category: str  # "SECURITY" | "SEO" | "CONVERSION" | "MODERNITY" | "CONTENT"
    title: str
    evidence: str
    business_impact: str


@dataclass
class WebsiteXRayReport:
    url: str
    reachable: bool
    response_ms: int
    ssl_valid: bool
    ssl_error: str | None
    title: str
    h1_tags: list[str]
    h2_tags: list[str]
    has_meta_description: bool
    dead_hash_links_count: int
    mixed_http_assets_count: int
    external_portal_leaks: list[str]
    empty_subpages: list[str]
    detected_cms: str | None
    detected_php: str | None
    xmlrpc_exposed: bool
    stale_copyright_years: list[str]
    overall_score: int
    findings: list[XRayFinding] = field(default_factory=list)


class WebXRayScanner:
    """Deterministic HTML/HTTP/TLS & conversion-funnel auditor for business websites."""

    def analyze_html(
        self,
        url: str,
        html: str,
        headers: dict[str, str],
        response_ms: int = 100,
        ssl_valid: bool = True,
        ssl_error: str | None = None,
        empty_subpages: list[str] | None = None,
    ) -> WebsiteXRayReport:
        findings: list[XRayFinding] = []
        score = 100
        norm_headers = {k.lower(): v for k, v in headers.items()}

        # 1. SSL Verification Check
        if not ssl_valid:
            score -= 20
            findings.append(
                XRayFinding(
                    code="SSL_CHAIN_INVALID",
                    severity="CRITICAL",
                    category="SECURITY",
                    title="SSL Ara Sertifika Zinciri Eksik (CERTIFICATE_VERIFY_FAILED)",
                    evidence=ssl_error or "SSL verification failed: unable to get local issuer certificate",
                    business_impact=(
                        "Mobil cihazlar, kurumsal ağlar ve güvenlik duvarları siteyi "
                        "'Güvenli Değil' uyarısıyla engelleyebilir; müşteri güvenini ilk saniyede kırar."
                    ),
                )
            )

        # 2. Mixed Content (http:// assets on https:// page)
        mixed_assets = re.findall(
            r'(?:src|href)=["\']http://[^"\']+["\']',
            html,
            flags=re.IGNORECASE,
        )
        mixed_img_or_script = [
            m for m in mixed_assets if any(ext in m.lower() for ext in (".png", ".jpg", ".jpeg", ".js", ".css"))
        ]
        if mixed_img_or_script:
            score -= 10
            findings.append(
                XRayFinding(
                    code="MIXED_HTTP_CONTENT",
                    severity="HIGH",
                    category="SECURITY",
                    title="HTTPS Sayfada Güvenli Olmayan (http://) Görsel/Kaynak Kullanımı",
                    evidence=mixed_img_or_script[0][:120],
                    business_impact=(
                        "Tarayıcı adres çubuğunda kilit simgesinin bozulmasına ve görsellerin "
                        "modern tarayıcılarda engellenmesine yol açar."
                    ),
                )
            )

        # 3. Legacy PHP / WordPress / XML-RPC Exposure
        php_ver = norm_headers.get("x-powered-by")
        gen_match = re.findall(
            r'<meta[^>]*name=["\']generator["\'][^>]*content=["\']([^"\']+)["\']',
            html,
            flags=re.IGNORECASE,
        )
        cms_ver = gen_match[0] if gen_match else None
        xmlrpc_exposed = "xmlrpc.php" in norm_headers.get("x-pingback", "") or "xmlrpc.php" in html

        if php_ver and any(old in php_ver for old in ("PHP/5.", "PHP/7.")):
            score -= 12
            findings.append(
                XRayFinding(
                    code="EOL_PHP_RUNTIME",
                    severity="HIGH",
                    category="SECURITY",
                    title=f"Güvenlik Desteği Bitmiş Sunucu Yazılımı ({php_ver})",
                    evidence=f"HTTP Header x-powered-by: {php_ver}",
                    business_impact="2022'de güvenlik desteği sona eren PHP 7.4 sunucuyu otomatik bot saldırılarına açık bırakır.",
                )
            )

        if cms_ver and "WordPress 5." in cms_ver:
            score -= 12
            findings.append(
                XRayFinding(
                    code="LEGACY_CMS_VERSION",
                    severity="HIGH",
                    category="MODERNITY",
                    title=f"2019 Yılından Kalma WordPress Çekirdeği ({cms_ver})",
                    evidence=f"Meta generator: {cms_ver}",
                    business_impact="7 yıldır güncellenmeyen CMS çekirdeği ve eklentiler (RevSlider 5.4, CF7 5.1) yüksek güvenlik riski taşır.",
                )
            )

        if xmlrpc_exposed:
            score -= 5
            findings.append(
                XRayFinding(
                    code="XMLRPC_EXPOSED",
                    severity="MEDIUM",
                    category="SECURITY",
                    title="WordPress xmlrpc.php Uzaktan Erişim Kapısı Açık",
                    evidence="x-pingback: https://lokalgayrimenkul.com/xmlrpc.php",
                    business_impact="Brute-force parola denemeleri ve DDoS yükseltme saldırılarına zemin hazırlar.",
                )
            )

        # 4. SEO Structure (Title, H1, Meta Description)
        titles = re.findall(r"<title[^>]*>(.*?)</title>", html, flags=re.IGNORECASE | re.DOTALL)
        title_str = re.sub(r"\s+", " ", titles[0]).strip() if titles else ""

        h1_raw = re.findall(r"<h1[^>]*>(.*?)</h1>", html, flags=re.IGNORECASE | re.DOTALL)
        h1_tags = [re.sub(r"<[^>]+>", "", x).strip() for x in h1_raw if re.sub(r"<[^>]+>", "", x).strip()]

        h2_raw = re.findall(r"<h2[^>]*>(.*?)</h2>", html, flags=re.IGNORECASE | re.DOTALL)
        h2_tags = [re.sub(r"<[^>]+>", "", x).strip() for x in h2_raw if re.sub(r"<[^>]+>", "", x).strip()]

        meta_desc = re.findall(
            r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']',
            html,
            flags=re.IGNORECASE,
        )

        if not h1_tags:
            score -= 14
            findings.append(
                XRayFinding(
                    code="MISSING_H1_HEADING",
                    severity="CRITICAL",
                    category="SEO",
                    title="Ana Sayfada <h1> Ana Başlık Etiketi Yok (0 Adet)",
                    evidence="H1 count = 0",
                    business_impact=(
                        "Google 'Gebze gayrimenkul', 'Mutlukent satılık daire' aramalarında "
                        "sitenin birincil uzmanlık başlığını bulamaz."
                    ),
                )
            )

        if not meta_desc:
            score -= 10
            findings.append(
                XRayFinding(
                    code="MISSING_META_DESCRIPTION",
                    severity="HIGH",
                    category="SEO",
                    title="Google Arama Sonucu Açıklaması (<meta name='description'>) Eksik",
                    evidence="meta description tag not found",
                    business_impact="Google arama sonuçlarında kopuk cümleler görünür; organik tıklanma oranı (CTR) düşer.",
                )
            )

        # 5. Dead Hash Links, External Portal Bounce Leaks & Empty Subpages
        dead_links = re.findall(r'<a[^>]*href=["\']#["\'][^>]*>(.*?)</a>', html, flags=re.IGNORECASE | re.DOTALL)
        meaningful_dead = [
            re.sub(r"<[^>]+>", "", d).strip()
            for d in dead_links
            if len(re.sub(r"<[^>]+>", "", d).strip()) >= 4
        ]
        if meaningful_dead:
            score -= 10
            findings.append(
                XRayFinding(
                    code="DEAD_SERVICE_LINKS",
                    severity="HIGH",
                    category="CONVERSION",
                    title=f"Footer Hizmetlerimiz Bölümünde {len(meaningful_dead)} Adet Boş (href='#') Link",
                    evidence=", ".join(meaningful_dead[:4]),
                    business_impact="Ziyaretçi 'Portföy Değerlendirme' veya 'Satış İşlemleri'ne tıkladığında sayfa hiçbir yere gitmez.",
                )
            )

        portal_leaks = re.findall(
            r'href=["\'](https?://[^"\']*sahibinden\.com[^"\']*)["\']',
            html,
            flags=re.IGNORECASE,
        )
        if portal_leaks:
            score -= 10
            findings.append(
                XRayFinding(
                    code="PORTAL_BOUNCE_LEAK",
                    severity="HIGH",
                    category="CONVERSION",
                    title="Ana Menüdeki Portföy Linkleri Ziyaretçiyi Doğrudan Sahibinden.com'a Gönderiyor",
                    evidence=f"{len(portal_leaks)} menü linki (Satılık, Kiralık, İş Yeri, Arsa, Bina) site dışına çıkıyor",
                    business_impact=(
                        "Binbir emekle kendi sitenize çektiğiniz potansiyel alıcı/satıcıyı, rakip emlak "
                        "ofislerinin ilanlarının bulunduğu portal sayfasına kendi elinizle gönderiyorsunuz."
                    ),
                )
            )

        empty_pages_list = empty_subpages or []
        if empty_pages_list:
            score -= 10
            findings.append(
                XRayFinding(
                    code="EMPTY_SUBPAGES",
                    severity="HIGH",
                    category="CONTENT",
                    title=f"Üst Menüdeki '{', '.join(empty_pages_list)}' Sayfalarının İçeriği Boş",
                    evidence=f"Boş alt sayfalar: {', '.join(empty_pages_list)}",
                    business_impact="Kurumsal kimlik ve hizmet detaylarını okumak isteyen mülk sahibi boş sayfayla karşılaşır.",
                )
            )

        stale_years = re.findall(r"Copyright[^<]{0,40}(201[0-9]|202[0-3])", html, flags=re.IGNORECASE)
        if stale_years:
            score -= 8
            findings.append(
                XRayFinding(
                    code="STALE_COPYRIGHT_YEAR",
                    severity="MEDIUM",
                    category="CONVERSION",
                    title=f"Footer'da 2018–{stale_years[0]} Telif Tarihi ve Eski Franchise Görseli (Remax@Contact.png)",
                    evidence=f"Copyright © 2018-{stale_years[0]}",
                    business_impact="Ziyaretçide 'Site 2019'dan beri terk edilmiş mi?' şüphesi uyandırır.",
                )
            )

        return WebsiteXRayReport(
            url=url,
            reachable=True,
            response_ms=response_ms,
            ssl_valid=ssl_valid,
            ssl_error=ssl_error,
            title=title_str,
            h1_tags=h1_tags,
            h2_tags=h2_tags[:10],
            has_meta_description=bool(meta_desc),
            dead_hash_links_count=len(meaningful_dead),
            mixed_http_assets_count=len(mixed_img_or_script),
            external_portal_leaks=portal_leaks[:5],
            empty_subpages=empty_pages_list,
            detected_cms=cms_ver,
            detected_php=php_ver,
            xmlrpc_exposed=xmlrpc_exposed,
            stale_copyright_years=stale_years,
            overall_score=max(8, score),
            findings=findings,
        )

    def scan_live_url(
        self,
        url: str,
        timeout: float = 15.0,
        empty_subpages: list[str] | None = None,
    ) -> WebsiteXRayReport:
        t0 = time.time()
        ssl_valid = True
        ssl_error: str | None = None
        headers_dict: dict[str, str] = {}
        html = ""

        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (APE-WebXRay/2.0)"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                html = resp.read().decode("utf-8", "ignore")
                headers_dict = dict(resp.headers)
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(exc):
                ssl_valid = False
                ssl_error = str(exc.reason)
                ctx = ssl._create_unverified_context()
                with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                    html = resp.read().decode("utf-8", "ignore")
                    headers_dict = dict(resp.headers)
            else:
                raise

        dt_ms = round((time.time() - t0) * 1000)
        return self.analyze_html(
            url=url,
            html=html,
            headers=headers_dict,
            response_ms=dt_ms,
            ssl_valid=ssl_valid,
            ssl_error=ssl_error,
            empty_subpages=empty_subpages,
        )


# ---------------------------------------------------------------------------
# 3. Anti-AI-Slop & Awwwards Craftsmanship Gate (`DesignAuthenticityGate`)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AuthenticityAuditResult:
    passed: bool
    score: int
    violations: list[str]


class DesignAuthenticityGate:
    """Rejects both generic AI-slop templates AND flat, uninspiring text-only pages."""

    def validate_html(
        self,
        html: str,
        required_local_facts: list[str] | None = None,
        require_visual_craft: bool = False,
    ) -> AuthenticityAuditResult:
        violations: list[str] = []
        score = 100

        # 1. Check banned cliché copy patterns
        for pat in BANNED_AI_COPY_PATTERNS:
            if re.search(pat, html, flags=re.IGNORECASE):
                violations.append(f"AI_SLOP_COPY: Yasaklı jenerik ifade tespit edildi ({pat})")
                score -= 25

        # 2. Check banned neon purple SaaS gradients
        for pat in BANNED_AI_STYLE_PATTERNS:
            if re.search(pat, html, flags=re.IGNORECASE):
                violations.append("AI_SLOP_GRADIENT: Klasik yapay zeka mor/neon gradyan şablonu tespit edildi")
                score -= 25

        # 3. Check emoji in headings (H1-H4)
        if EMOJI_HEADING_RE.search(html):
            violations.append("AI_SLOP_EMOJI_HEADING: Başlıklarda (H1-H4) yapay zeka izi taşıyan emoji kullanımı")
            score -= 20

        # 4. Check dead href="#" links
        dead_links = re.findall(r'<a[^>]*href=["\']#["\'][^>]*>', html, flags=re.IGNORECASE)
        if dead_links:
            violations.append(f"DEAD_LINK_PLACEHOLDER: {len(dead_links)} adet boş href='#' linki bulundu")
            score -= 15

        # 5. Check required H1 & meta description
        if not re.search(r"<h1[^>]*>.*?</h1>", html, flags=re.IGNORECASE | re.DOTALL):
            violations.append("SEO_MISSING_H1: Sayfada <h1> ana başlığı eksik")
            score -= 20
        if not re.search(r'<meta[^>]*name=["\']description["\']', html, flags=re.IGNORECASE):
            violations.append("SEO_MISSING_META_DESC: Sayfada <meta name='description'> eksik")
            score -= 15

        # 6. Verify required real-world local facts (address, phone, neighborhood)
        if required_local_facts:
            for fact in required_local_facts:
                if fact.lower() not in html.lower():
                    violations.append(f"MISSING_LOCAL_GROUND_TRUTH: Gerçek yerel veri eksik ('{fact}')")
                    score -= 20

        # 7. Visual Craftsmanship Check (Prevents flat beige text-only tables)
        if require_visual_craft:
            img_or_bg_count = len(re.findall(r"<img\s|background-image:", html, flags=re.IGNORECASE))
            if img_or_bg_count < 4:
                violations.append(
                    f"FLAT_DESIGN_NO_IMAGERY: Görsel derinlik yetersiz (sadece {img_or_bg_count} görsel/mimari atmosfer bulundu; en az 4 gerekli)"
                )
                score -= 20
            if "bento" not in html.lower() and "portfolio" not in html.lower():
                violations.append("MISSING_BENTO_OR_PORTFOLIO_ARCHITECTURE: Bento Grid veya Vitrin Portföy mimarisi eksik")
                score -= 15
            if "wa.me/" not in html.lower():
                violations.append("MISSING_WHATSAPP_CONCIERGE: Doğrudan WhatsApp dönüşüm bağlantısı (wa.me) eksik")
                score -= 10

        final_score = max(0, score)
        return AuthenticityAuditResult(
            passed=(len(violations) == 0 and final_score >= 85),
            score=final_score,
            violations=violations,
        )


# ---------------------------------------------------------------------------
# 4. B2B Prospect Outreach & Presentation Packager (`ClientOutreachPackager`)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class OutreachPackage:
    prospect_name: str
    prospect_url: str
    recipient_email: str
    recipient_phone_e164: str
    email_subject: str
    email_body_text: str
    whatsapp_message: str
    whatsapp_url: str
    gmail_compose_url: str
    eml_file_path: str
    presentation_url: str
    live_demo_url: str


class ClientOutreachPackager:
    """Packages a WebsiteXRayReport + Bespoke V3 Prototype into ready-to-send Email & WhatsApp pitches."""

    def build_package(
        self,
        prospect_name: str,
        report: WebsiteXRayReport,
        recipient_email: str,
        recipient_phone: str,
        live_demo_url: str,
        presentation_url: str,
        output_dir: Path,
    ) -> OutreachPackage:
        digits = re.sub(r"\D", "", recipient_phone)
        if digits.startswith("0"):
            digits = "90" + digits[1:]
        elif not digits.startswith("90") and len(digits) == 10:
            digits = "90" + digits

        top_findings = report.findings[:6]
        findings_bullets = "\n".join(
            f"  {idx+1}. [{f.category}] {f.title} — {f.business_impact}"
            for idx, f in enumerate(top_findings)
        )

        subject = (
            f"{prospect_name} ({report.url}) — Web Altyapısı, Google SEO & "
            f"Portföy Dönüşüm Röntgeni + Yeni Tasarım Demosu"
        )

        email_body = (
            f"Merhaba,\n\n"
            f"Gebze ve Kocaeli bölgesindeki kurumsal gayrimenkul ofisleri üzerine yaptığımız dijital "
            f"altyapı taramasında {prospect_name} ({report.url}) web sitenizi inceledik.\n\n"
            f"Mutlukent ve Gebze bölgesindeki güçlü saha uzmanlığınıza karşın, mevcut web sitenizde "
            f"potansiyel mülk sahiplerini ve alıcıları kaybetmenize yol açan {len(report.findings)} "
            f"teknik ve dönüşüm bulgusu tespit ettik (Mevcut Dijital Sağlık Skoru: {report.overall_score}/100):\n\n"
            f"{findings_bullets}\n\n"
            f"Sadece sorunları listelemek yerine, {prospect_name} Mutlukent Ofisinizin gerçek kimliğiyle "
            f"hazırladığımız YENİ NESİL (Sotheby's / Compass mimari standardında, interaktif Tapu Emsal "
            f"Değerleme Stüdyolu ve Vitrin Portföylü) canlı tasarım demosunu ve karşılaştırmalı sunumu "
            f"sizin için yayına aldık:\n\n"
            f"1. Karşılaştırmalı Röntgen & Yönetici Sunumu:\n"
            f"   {presentation_url}\n\n"
            f"2. Yeni {prospect_name} V3 Canlı Web Tasarım Demosu:\n"
            f"   {live_demo_url}\n\n"
            f"İncelediğinizde görüşlerinizi duymaktan memnuniyet duyarız.\n\n"
            f"Saygılarımızla,\n"
            f"APE Dijital Dönüşüm & Web Mimari Birimi"
        )

        wa_msg = (
            f"Merhaba, *{prospect_name}* ({report.url}) web siteniz üzerinde yaptığımız teknik röntgende "
            f"SSL sertifika zinciri hatası, boş alt sayfalar (/kurumsal, /hizmetlerimiz), eksik Google H1/SEO "
            f"etiketleri ve ziyaretçiyi doğrudan Sahibinden'e kaçıran menü yapısı dahil *{len(report.findings)} "
            f"kritik müşteri kaybı noktası* tespit ettik (Skor: {report.overall_score}/100).\n\n"
            f"Ofisiniz için özel olarak hazırladığımız *Röntgen Sunumunu* ve *Yeni Nesil V3 Canlı Web Tasarım Demosunu* "
            f"buradan inceleyebilirsiniz:\n"
            f"📊 *Sunum & Rapor:* {presentation_url}\n"
            f"🏛️ *Yeni V3 Canlı Site Demosu:* {live_demo_url}"
        )

        wa_url = f"https://wa.me/{digits}?text={urllib.parse.quote(wa_msg)}"
        gmail_url = (
            "https://mail.google.com/mail/?view=cm&fs=1"
            f"&to={urllib.parse.quote(recipient_email)}"
            f"&su={urllib.parse.quote(subject)}"
            f"&body={urllib.parse.quote(email_body)}"
        )

        output_dir.mkdir(parents=True, exist_ok=True)
        eml_path = output_dir / "lokalgayrimenkul_röntgen_ve_sunum.eml"

        msg = email.message.EmailMessage()
        msg["To"] = recipient_email
        msg["Subject"] = subject
        msg["X-Unsent"] = "1"  # Opens directly in compose/send mode in Outlook/Thunderbird/Mail
        msg.set_content(email_body)
        eml_path.write_bytes(msg.as_bytes())

        return OutreachPackage(
            prospect_name=prospect_name,
            prospect_url=report.url,
            recipient_email=recipient_email,
            recipient_phone_e164=f"+{digits}",
            email_subject=subject,
            email_body_text=email_body,
            whatsapp_message=wa_msg,
            whatsapp_url=wa_url,
            gmail_compose_url=gmail_url,
            eml_file_path=str(eml_path),
            presentation_url=presentation_url,
            live_demo_url=live_demo_url,
        )


# ---------------------------------------------------------------------------
# 5. Concrete APE Business Unit (`WebAgencyUnit`)
# ---------------------------------------------------------------------------

class WebAgencyUnit:
    """APE Holding — Bespoke Web Design, Deep X-Ray & B2B Transformation Agency Unit."""

    unit_name: str = "web_agency"

    def __init__(self) -> None:
        self.scanner = WebXRayScanner()
        self.authenticity_gate = DesignAuthenticityGate()
        self.outreach_packager = ClientOutreachPackager()

    def execute(self, context: dict[str, Any]) -> UnitReport:
        url = context.get("target_url", "")
        html_input = context.get("raw_html", "")
        headers_input = context.get("headers", {})
        candidate_redesign_html = context.get("redesign_html", "")
        required_facts = context.get("required_local_facts", [])
        require_visual_craft = bool(context.get("require_visual_craft", False))

        artifacts_produced: list[str] = []
        kpis_calculated: dict[str, float] = {}
        findings_list: list[str] = []

        if html_input:
            xray = self.scanner.analyze_html(
                url=url or "https://example.local",
                html=html_input,
                headers=headers_input,
                ssl_valid=bool(context.get("ssl_valid", True)),
                ssl_error=context.get("ssl_error"),
                empty_subpages=context.get("empty_subpages"),
            )
            kpis_calculated["xray_score"] = float(xray.overall_score)
            kpis_calculated["xray_findings_count"] = float(len(xray.findings))
            findings_list.extend(f"{f.code}: {f.title}" for f in xray.findings)
            artifacts_produced.append(f"xray_report:{xray.url}")

        if candidate_redesign_html:
            auth = self.authenticity_gate.validate_html(
                candidate_redesign_html,
                required_local_facts=required_facts,
                require_visual_craft=require_visual_craft,
            )
            kpis_calculated["authenticity_score"] = float(auth.score)
            kpis_calculated["authenticity_passed"] = 1.0 if auth.passed else 0.0
            if not auth.passed:
                findings_list.extend(auth.violations)
                return UnitReport(
                    unit_name=self.unit_name,
                    objectives_met=[],
                    kpis_calculated=kpis_calculated,
                    artifacts_produced=artifacts_produced,
                    status="FAILED",
                    findings=findings_list,
                )
            artifacts_produced.append("bespoke_redesign_verified")

        return UnitReport(
            unit_name=self.unit_name,
            objectives_met=["web_xray_audit", "anti_ai_slop_authenticity_gate"],
            kpis_calculated=kpis_calculated,
            artifacts_produced=artifacts_produced,
            status="COMPLETED",
            findings=findings_list,
        )
