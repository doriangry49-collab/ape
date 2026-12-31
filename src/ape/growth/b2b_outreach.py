"""APE B2B Top-200 Danışman X-Ray ve Erişim Paketleme Hattı (sıfır emoji, fail-closed).

İlkeler:
  - Mükerrer gönderimi `b2b_outreach_queue` SQLite tablosu (`UNIQUE(contact_key)`) ile engeller.
  - Tüm mesaj metinlerini `EditorialBrandVoiceGate` ile doğrular (sıfır emoji, sıfır AI klişesi).
  - Hiçbir mesaj Şef onayı olmadan otomatik gönderilmez; yalnızca tek tıkla açılan `wa.me` ve
    `mailto:` bağlantılı onay paketi üretir.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

from ape.growth.brand_voice_gate import EditorialBrandVoiceGate
from ape.growth.db import utc_now_iso
from ape.growth.registry import VentureGrowthProfile
from ape.growth.telegram_gate import notify_chef_result

_VOICE_GATE = EditorialBrandVoiceGate()

B2B_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS b2b_outreach_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_key TEXT NOT NULL UNIQUE,
    sira INTEGER NOT NULL DEFAULT 0,
    oncelik_puani INTEGER NOT NULL DEFAULT 0,
    bolge TEXT NOT NULL DEFAULT '',
    ofis_adi TEXT NOT NULL,
    yetkili_danisman TEXT NOT NULL,
    telefon_whatsapp TEXT NOT NULL DEFAULT '',
    eposta TEXT NOT NULL DEFAULT '',
    profil_url TEXT NOT NULL DEFAULT '',
    xray_summary TEXT NOT NULL DEFAULT '',
    demo_url TEXT NOT NULL,
    message_text TEXT NOT NULL,
    wa_link TEXT NOT NULL DEFAULT '',
    mailto_link TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'PENDING_CHEF_APPROVAL' CHECK (
        status IN ('PENDING_CHEF_APPROVAL', 'SENT_TO_TELEGRAM', 'APPROVED', 'SKIPPED')
    ),
    telegram_message_id INTEGER,
    created_at_utc TEXT NOT NULL
);
"""


def init_b2b_db(db_path: Path) -> None:
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(target)) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.executescript(B2B_SCHEMA_SQL)
        conn.commit()


def _slugify(value: str) -> str:
    clean = value.lower().strip()
    replacements = (("ç", "c"), ("ğ", "g"), ("ı", "i"), ("ö", "o"), ("ş", "s"), ("ü", "u"))
    for src, dst in replacements:
        clean = clean.replace(src, dst)
    clean = re.sub(r"[^a-z0-9]+", "-", clean).strip("-")
    return clean[:48] or "ofis"


def _normalize_tr_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D+", "", raw_phone or "")
    if not digits:
        return ""
    if digits.startswith("90") and len(digits) == 12:
        return digits
    if digits.startswith("0") and len(digits) == 11:
        return "9" + digits
    if digits.startswith("5") and len(digits) == 10:
        return "90" + digits
    return digits


def _contact_key(row: dict[str, str]) -> str:
    email = (row.get("eposta") or "").strip().lower()
    if email:
        return f"email:{email}"
    phone = _normalize_tr_phone(row.get("telefon_whatsapp") or "")
    if phone:
        return f"phone:{phone}"
    return f"name:{_slugify(row.get('ofis_adi', ''))}|{_slugify(row.get('yetkili_danisman', ''))}"


def build_utm_demo_url(
    site_domain: str,
    *,
    slug: str,
    demo_path: str = "/sanal-mobilya",
    utm_campaign: str = "top200",
) -> str:
    base = site_domain.rstrip("/")
    raw_path = demo_path if demo_path.startswith("/") else f"/{demo_path}"
    if "#" in raw_path:
        path_part, fragment = raw_path.split("#", 1)
        fragment_suffix = f"#{fragment}" if fragment else ""
    else:
        path_part, fragment_suffix = raw_path, ""
    if not path_part:
        path_part = "/"
    query = urlencode(
        {
            "utm_source": "b2b_outreach",
            "utm_medium": "whatsapp_email",
            "utm_campaign": utm_campaign,
            "utm_content": slug,
        }
    )
    return f"{base}{path_part}?{query}{fragment_suffix}"


def build_wa_link(raw_phone: str, message_text: str) -> str:
    """Yalnızca Türkiye cep telefonları (905xxxxxxxxx) için wa.me linki üretir.

    Sabit hatlar (02xx/03xx/04xx), 0850 ve 444 çağrı merkezi numaralarında boş döner;
    bu kayıtlarda yalnızca e-posta (mailto:) kanalı kullanılır.
    """
    digits = _normalize_tr_phone(raw_phone)
    if not (len(digits) == 12 and digits.startswith("905")):
        return ""
    return f"https://wa.me/{digits}?text={quote(message_text, safe='')}"


def build_mailto_link(email: str, subject: str, body: str) -> str:
    clean = (email or "").strip()
    if not clean or "@" not in clean:
        return ""
    return f"mailto:{clean}?subject={quote(subject, safe='')}&body={quote(body, safe='')}"


def compose_b2b_message(
    *,
    consultant_name: str,
    office_name: str,
    region: str,
    demo_url: str,
    xray_summary: str = "",
    brand_name: str = "ArchFrame Studio",
    value_prop: str = (
        "boş veya düşük ışıklı daire fotoğraflarında duvar, pencere ve zemin mimarisini "
        "koruyarak sanal mobilya yerleşimi ve HDR ışık iyileştirmesi üretir."
    ),
    pricing_line: str = (
        "Başlangıç paketi 15 kredi (450 TL) ile aylık taahhüt olmadan denenebilir. "
        "Dilerseniz mevcut bir ilan fotoğrafınız için ücretsiz tekil örnek hazırlayabiliriz."
    ),
    portfolio_context: str = "portföyünüz",
    notice_line: str = (
        "Not: Bu mesaj kamuya açık ofis iletişim bilgileriniz üzerinden tek seferlik "
        "bilgilendirme amacıyla hazırlanmıştır."
    ),
) -> str:
    """Sade, mimari ve editoryal Türkçe B2B erişim metni (sıfır emoji, sıfır AI klişesi)."""
    region_label = f"{region} bölgesindeki " if region else ""
    parts = [
        f"Merhaba {consultant_name},",
        "",
        f"{office_name} ({region_label}{portfolio_context}) için kısa bir bilgi paylaşmak istedim.",
        f"{brand_name}, {value_prop}",
    ]
    if xray_summary:
        parts.extend(["", f"Kısa teknik not: {xray_summary}"])
    parts.extend(
        [
            "",
            f"Örnek inceleme: {demo_url}",
            pricing_line,
            "",
            notice_line,
        ]
    )
    message = "\n".join(parts)
    voice_res = _VOICE_GATE.check_text(message, field_name="b2b_message")
    if not voice_res.passed:
        raise ValueError(f"Editoryal marka dili ihlali: {', '.join(voice_res.violations)}")
    return message


def load_csv_leads(csv_path: Path) -> list[dict[str, str]]:
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"B2B CRM dosyası bulunamadı: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = [dict(r) for r in reader if isinstance(r, dict)]
    return rows


def list_b2b_queue(db_path: Path, *, limit: int = 100) -> list[dict[str, Any]]:
    init_b2b_db(db_path)
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(
            "SELECT * FROM b2b_outreach_queue ORDER BY oncelik_puani DESC, sira ASC, id ASC LIMIT ?",
            (max(1, int(limit)),),
        )
        return [dict(r) for r in cur.fetchall()]


def _existing_contact_keys(db_path: Path) -> set[str]:
    with sqlite3.connect(str(db_path)) as conn:
        cur = conn.execute("SELECT contact_key FROM b2b_outreach_queue")
        return {str(r[0]) for r in cur.fetchall()}


def _run_optional_xray(profile_url: str) -> str:
    url = (profile_url or "").strip()
    if not url.startswith(("https://", "http://")):
        return ""
    try:
        from ape.business.units.web_agency import WebXRayScanner

        scanner = WebXRayScanner()
        report = scanner.scan_live_url(url, timeout=8.0)
        if not getattr(report, "reachable", True):
            return f"Web sitesi X-Ray erişilemedi ({getattr(report, 'ssl_error', None) or 'bağlantı hatası'})"
        findings = list(getattr(report, "findings", []) or [])
        score = getattr(report, "overall_score", None)
        if findings:
            first_title = str(getattr(findings[0], "title", findings[0]))[:130]
            return f"Web sitesi X-Ray skoru {score}/100 · İlk bulgu: {first_title}"
        return f"Web sitesi X-Ray skoru: {score if score is not None else 'bilinmiyor'}/100"
    except Exception as exc:
        return f"X-Ray erişim hatası ({type(exc).__name__}): {str(exc)[:100]}"


def _format_telegram_b2b_card(item: dict[str, Any]) -> str:
    lines = [
        f"B2B Erişim Paketi (#{item['id']} · Sıra {item['sira']} · Puan {item['oncelik_puani']})",
        f"Ofis: {item['ofis_adi']} ({item['bolge']})",
        f"Danışman: {item['yetkili_danisman']}",
        f"Telefon: {item['telefon_whatsapp'] or 'Yok'} · E-posta: {item['eposta'] or 'Yok'}",
    ]
    if item["xray_summary"]:
        lines.append(f"X-Ray: {item['xray_summary']}")
    lines.extend(
        [
            "",
            "Hazır Mesaj:",
            str(item["message_text"])[:1000],
            "",
            f"WhatsApp Tek Tık: {item['wa_link'] or 'Yok'}",
            f"E-posta Tek Tık: {item['mailto_link'] or 'Yok'}",
        ]
    )
    return "\n".join(lines)


def prepare_b2b_batch(
    profile: VentureGrowthProfile,
    *,
    csv_path: Path | None = None,
    limit: int = 10,
    scan_xray: bool = False,
    send_telegram: bool = False,
    bot_token: str | None = None,
    chat_id: str | None = None,
    opener: Any = None,
    demo_path: str = "/sanal-mobilya",
    utm_campaign: str = "top200",
    brand_name: str | None = None,
    value_prop: str | None = None,
    pricing_line: str | None = None,
    portfolio_context: str | None = None,
    email_subject_template: str | None = None,
) -> dict[str, Any]:
    """Top-200 CRM listesinden mükerrer olmayan N adet B2B erişim paketi üretir."""
    target_csv = (
        Path(csv_path).resolve()
        if csv_path is not None
        else (Path(profile.workspace_dir).resolve() / "oncelikli_top200_danisman.csv")
    )
    leads = load_csv_leads(target_csv)
    init_b2b_db(profile.db_path)
    existing = _existing_contact_keys(profile.db_path)

    created: list[dict[str, Any]] = []
    telegram_sent = 0
    telegram_errors: list[str] = []

    for row in leads:
        if len(created) >= max(1, int(limit)):
            break
        key = _contact_key(row)
        if key in existing:
            continue

        office = (row.get("ofis_adi") or "").strip()
        consultant = (row.get("yetkili_danisman") or "").strip()
        region = (row.get("bolge") or "").strip()
        phone = (row.get("telefon_whatsapp") or "").strip()
        email = (row.get("eposta") or "").strip()
        profile_url = (row.get("profil_url") or "").strip()
        if not office or not consultant:
            continue

        slug = _slugify(f"{office}-{consultant}")
        demo_url = build_utm_demo_url(
            profile.site_domain,
            slug=slug,
            demo_path=demo_path,
            utm_campaign=utm_campaign,
        )
        xray_summary = _run_optional_xray(profile_url) if scan_xray else ""
        msg_kwargs: dict[str, Any] = {
            "consultant_name": consultant,
            "office_name": office,
            "region": region,
            "demo_url": demo_url,
            "xray_summary": xray_summary,
        }
        if brand_name is not None:
            msg_kwargs["brand_name"] = brand_name
        if value_prop is not None:
            msg_kwargs["value_prop"] = value_prop
        if pricing_line is not None:
            msg_kwargs["pricing_line"] = pricing_line
        if portfolio_context is not None:
            msg_kwargs["portfolio_context"] = portfolio_context
        message_text = compose_b2b_message(**msg_kwargs)
        subject_tpl = email_subject_template or "{office} — Daire Fotoğraflarında Sanal Mobilya Örneği"
        subject = subject_tpl.format(office=office, consultant=consultant, region=region)
        wa_link = build_wa_link(phone, message_text)
        mailto_link = build_mailto_link(email, subject, message_text)
        sira = int(row["sira"]) if str(row.get("sira", "")).strip().isdigit() else 0
        puan = int(row["oncelik_puani"]) if str(row.get("oncelik_puani", "")).strip().isdigit() else 0
        now_iso = utc_now_iso()

        with sqlite3.connect(str(profile.db_path)) as conn:
            cur = conn.execute(
                """
                INSERT INTO b2b_outreach_queue (
                    contact_key, sira, oncelik_puani, bolge, ofis_adi, yetkili_danisman,
                    telefon_whatsapp, eposta, profil_url, xray_summary, demo_url,
                    message_text, wa_link, mailto_link, status, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_CHEF_APPROVAL', ?)
                """,
                (
                    key,
                    sira,
                    puan,
                    region,
                    office,
                    consultant,
                    phone,
                    email,
                    profile_url,
                    xray_summary,
                    demo_url,
                    message_text,
                    wa_link,
                    mailto_link,
                    now_iso,
                ),
            )
            row_id = int(cur.lastrowid)
            conn.commit()

        item: dict[str, Any] = {
            "id": row_id,
            "contact_key": key,
            "sira": sira,
            "oncelik_puani": puan,
            "bolge": region,
            "ofis_adi": office,
            "yetkili_danisman": consultant,
            "telefon_whatsapp": phone,
            "eposta": email,
            "profil_url": profile_url,
            "xray_summary": xray_summary,
            "demo_url": demo_url,
            "message_text": message_text,
            "wa_link": wa_link,
            "mailto_link": mailto_link,
            "status": "PENDING_CHEF_APPROVAL",
            "telegram_message_id": None,
        }
        existing.add(key)

        if send_telegram:
            try:
                msg_id = notify_chef_result(
                    _format_telegram_b2b_card(item),
                    env_file=profile.env_file,
                    bot_token=bot_token,
                    chat_id=chat_id,
                    opener=opener,
                )
                with sqlite3.connect(str(profile.db_path)) as conn:
                    conn.execute(
                        "UPDATE b2b_outreach_queue SET status='SENT_TO_TELEGRAM', telegram_message_id=? WHERE id=?",
                        (msg_id, row_id),
                    )
                    conn.commit()
                item["status"] = "SENT_TO_TELEGRAM"
                item["telegram_message_id"] = msg_id
                telegram_sent += 1
            except Exception as exc:
                telegram_errors.append(f"#{row_id} ({office}): {type(exc).__name__}: {exc}")

        created.append(item)

    report_dir = Path(profile.workspace_dir).resolve() / "data" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y-%m-%d")
    report_path = report_dir / f"b2b_batch_{stamp}.md"
    md_lines = [
        f"# {profile.brand_name} — B2B Erişim Paketi ({stamp})",
        "",
        f"Üretilen paket: {len(created)} | Telegram'a iletilen: {telegram_sent} | Hata: {len(telegram_errors)}",
        "",
        "| # | Puan | Bölge | Ofis | Danışman | WhatsApp | E-posta | Durum |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for it in created:
        wa_md = f"[Aç]({it['wa_link']})" if it["wa_link"] else "Yok"
        mail_md = f"[Aç]({it['mailto_link']})" if it["mailto_link"] else "Yok"
        md_lines.append(
            f"| {it['id']} | {it['oncelik_puani']} | {it['bolge']} | {it['ofis_adi']} | "
            f"{it['yetkili_danisman']} | {wa_md} | {mail_md} | {it['status']} |"
        )
    if telegram_errors:
        md_lines.extend(["", "## Telegram Gönderim Hataları", ""])
        for err in telegram_errors:
            md_lines.append(f"- {err}")
    report_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "ok": len(telegram_errors) == 0,
        "venture_id": profile.venture_id,
        "csv_path": str(target_csv),
        "created_count": len(created),
        "telegram_sent": telegram_sent,
        "telegram_errors": telegram_errors,
        "report_path": str(report_path),
        "items": created,
    }
