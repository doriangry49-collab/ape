"""APE Holding Gerçek Gelir, Kredi ve GA4/GSC Okuyucu (SPEC-0012 / sıfır uydurma metrik).

İlkeler:
  - Salt-okunurdur; kaynak dosyalara veya veritabanlarına asla yazmaz.
  - Kredi kodu, e-posta, şifre özeti veya token gibi kişisel/gizli alanları rapora sızdırmaz.
  - Dosya yoksa `0` ve `NO_LOCAL_RECORDS`; bozuksa `ERROR` ve hata detayı döner (`ERROR != UNKNOWN`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ape.growth.env_loader import load_env_from_file
from ape.growth.registry import VentureGrowthProfile


def _safe_float(value: Any) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _read_json_dict(path: Path) -> tuple[dict[str, Any] | None, str]:
    """(veri, durum) döner. durum: 'OK' | 'MISSING' | 'ERROR'."""
    if not path.is_file():
        return None, "MISSING"
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return None, f"ERROR: {type(exc).__name__}: {exc}"
    if not isinstance(raw, dict):
        return None, "ERROR: beklenmeyen JSON kök tipi (dict değil)"
    return raw, "OK"


def read_venture_revenue_summary(profile: VentureGrowthProfile) -> dict[str, Any]:
    """Girişim çalışma dizinindeki yerel ödeme, kullanıcı ve kredi kayıtlarını özetler."""
    ws = Path(profile.workspace_dir).resolve()
    orders_path = ws / "odeme_siparisleri.json"
    users_path = ws / "kullanicilar.json"
    codes_path = ws / "kredi_kodlari.json"

    orders_data, orders_status = _read_json_dict(orders_path)
    users_data, users_status = _read_json_dict(users_path)
    codes_data, codes_status = _read_json_dict(codes_path)

    errors: list[str] = []
    for label, status in (
        ("odeme_siparisleri.json", orders_status),
        ("kullanicilar.json", users_status),
        ("kredi_kodlari.json", codes_status),
    ):
        if status.startswith("ERROR:"):
            errors.append(f"{label}: {status}")

    paid_orders_count = 0
    total_revenue_tl = 0.0
    if orders_data is not None:
        for order in orders_data.values():
            if not isinstance(order, dict):
                continue
            status_val = str(order.get("status") or "paid").strip().lower()
            if status_val in ("refunded", "cancelled", "failed", "pending"):
                continue
            paid_orders_count += 1
            total_revenue_tl += _safe_float(
                order.get("amount_tl")
                or order.get("amount")
                or order.get("price")
                or order.get("total_price")
            )

    registered_users = len(users_data) if users_data is not None else 0

    active_credit_codes = 0
    total_credits_used = 0
    total_credits_remaining = 0
    if codes_data is not None:
        for entry in codes_data.values():
            if not isinstance(entry, dict):
                continue
            remaining = int(_safe_float(entry.get("remaining_credits")))
            used = int(_safe_float(entry.get("used_credits")))
            total_credits_remaining += max(0, remaining)
            total_credits_used += max(0, used)
            if remaining > 0:
                active_credit_codes += 1

    if errors:
        source_status = "ERROR"
    elif orders_data is None and users_data is None and codes_data is None:
        source_status = "NO_LOCAL_RECORDS"
    elif orders_data is None:
        source_status = "NO_ORDER_RECORDS"
    else:
        source_status = "OK"

    has_database_url = bool(
        load_env_from_file(profile.env_file, "DATABASE_URL", fallback_os_env=False)
    )
    return {
        "source_status": source_status,
        "has_database_url": has_database_url,
        "paid_orders_count": paid_orders_count,
        "total_revenue_tl": round(total_revenue_tl, 2),
        "registered_users": registered_users,
        "active_credit_codes": active_credit_codes,
        "total_credits_used": total_credits_used,
        "total_credits_remaining": total_credits_remaining,
        "errors": errors,
    }


def read_latest_ga4_gsc_snapshot(profile: VentureGrowthProfile) -> dict[str, Any]:
    """Varsa `data/reports/` veya `data/raporlar/` içindeki en yeni GA4/GSC JSON çıktısını okur."""
    ws = Path(profile.workspace_dir).resolve()
    candidates: list[Path] = []
    for rel in ("data/reports", "data/raporlar"):
        folder = ws / rel
        if folder.is_dir():
            candidates.extend(sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True))
    if not candidates:
        return {
            "status": "NO_SNAPSHOT",
            "source_file": "",
            "gsc_clicks": 0,
            "gsc_impressions": 0,
            "ga4_sessions": 0,
            "ga4_key_events": 0,
        }
    latest = candidates[0]
    data, status = _read_json_dict(latest)
    if data is None:
        return {
            "status": status,
            "source_file": latest.name,
            "gsc_clicks": 0,
            "gsc_impressions": 0,
            "ga4_sessions": 0,
            "ga4_key_events": 0,
        }
    gsc = data.get("gsc") if isinstance(data.get("gsc"), dict) else {}
    gsc_totals = gsc.get("totals") if isinstance(gsc.get("totals"), dict) else gsc
    ga4 = data.get("ga4") if isinstance(data.get("ga4"), dict) else {}
    ga4_totals = ga4.get("totals") if isinstance(ga4.get("totals"), dict) else ga4
    return {
        "status": "OK",
        "source_file": latest.name,
        "gsc_clicks": int(_safe_float(gsc_totals.get("clicks"))),
        "gsc_impressions": int(_safe_float(gsc_totals.get("impressions"))),
        "ga4_sessions": int(_safe_float(ga4_totals.get("sessions"))),
        "ga4_key_events": int(_safe_float(ga4_totals.get("key_events") or ga4_totals.get("conversions"))),
    }
