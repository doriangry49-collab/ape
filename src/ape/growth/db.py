"""Multi-venture SQLite yayın kuyruğu, katı Şef onay durum makinesi ve metrik deposu.

`emlak-ai-operasyon/araclar/sosyal_kuyruk/db.py` şemasıyla %100 uyumludur; ek olarak
`EditorialBrandVoiceGate` denetimini `enqueue_draft` aşamasında fail-closed uygular.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ape.growth.brand_voice_gate import EditorialBrandVoiceGate

ALLOWED_PLATFORMS: frozenset[str] = frozenset(
    {"youtube_shorts", "instagram_reels", "instagram_post"}
)
ALLOWED_STATUSES: frozenset[str] = frozenset(
    {
        "DRAFT",
        "PENDING_CHEF_APPROVAL",
        "APPROVED",
        "PUBLISHING",
        "PUBLISHED",
        "FAILED",
        "REJECTED",
    }
)
ALLOWED_APPROVAL_ACTORS: frozenset[str] = frozenset({"chef_telegram", "chef_admin"})
ALLOWED_METRIC_AVAILABILITY: frozenset[str] = frozenset(
    {
        "OK",
        "RESTRICTED_BELOW_100_FOLLOWERS",
        "SCOPE_MISSING",
        "NOT_CONFIGURED",
        "ERROR",
    }
)

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,80}$")
_VOICE_GATE = EditorialBrandVoiceGate()

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS social_posts_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL,
    platform TEXT NOT NULL CHECK (platform IN ('youtube_shorts', 'instagram_reels', 'instagram_post')),
    media_path TEXT NOT NULL,
    r2_public_url TEXT,
    title TEXT NOT NULL,
    caption_with_utm TEXT NOT NULL,
    hook_variant TEXT NOT NULL DEFAULT '',
    scheduled_at_utc TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('DRAFT', 'PENDING_CHEF_APPROVAL', 'APPROVED', 'PUBLISHING', 'PUBLISHED', 'FAILED', 'REJECTED')
    ),
    approved_by_chef_at TEXT,
    approved_by_actor TEXT,
    telegram_message_id INTEGER,
    external_container_id TEXT,
    external_post_id TEXT,
    last_error TEXT,
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_social_posts_status_sched
    ON social_posts_queue(status, scheduled_at_utc);

CREATE TABLE IF NOT EXISTS bot_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS social_metrics_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES social_posts_queue(id) ON DELETE CASCADE,
    captured_at_utc TEXT NOT NULL,
    platform TEXT NOT NULL,
    views INTEGER,
    reach INTEGER,
    likes INTEGER,
    comments INTEGER,
    shares INTEGER,
    saves INTEGER,
    avg_view_duration_sec REAL,
    subscribers_gained INTEGER,
    ga4_sessions INTEGER,
    ga4_engaged_sessions INTEGER,
    ga4_key_events INTEGER,
    availability_status TEXT NOT NULL,
    error_detail TEXT,
    raw_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_social_metrics_post_time
    ON social_metrics_snapshots(post_id, captured_at_utc DESC, id DESC);
"""


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_utc_iso(value: str) -> str:
    raw = value.strip()
    if not raw:
        raise ValueError("scheduled_at_utc boş olamaz.")
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"Geçersiz ISO-8601 tarih/saat: {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def init_db(db_path: Path) -> Path:
    db_path = Path(db_path)
    conn = _connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
    finally:
        conn.close()
    return db_path


def validate_slug(slug: str) -> str:
    clean = slug.strip().lower()
    if not _SLUG_RE.match(clean):
        raise ValueError("Geçersiz slug. Küçük harf, rakam, '-' veya '_' kullanın (2-81 karakter).")
    return clean


def validate_platform(platform: str) -> str:
    clean = platform.strip().lower()
    if clean not in ALLOWED_PLATFORMS:
        raise ValueError(f"Desteklenmeyen platform: {platform!r}. İzin verilenler: {sorted(ALLOWED_PLATFORMS)}")
    return clean


def validate_media_path(workspace_dir: Path, media_path: str | Path) -> str:
    """Path containment: dosya yolu mutlaka girişimin kendi `workspace_dir` dizini içinde olmalıdır."""
    base_resolved = Path(workspace_dir).resolve()
    raw = Path(media_path)
    if not str(media_path).strip():
        raise ValueError("media_path boş olamaz.")
    candidate = raw if raw.is_absolute() else (base_resolved / raw)
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError(f"Güvenlik ihlali: media_path girişim dizini dışına taşıyor ({media_path!r}).") from exc
    return rel.as_posix()


def validate_r2_url(url: str | None) -> str | None:
    if url is None:
        return None
    clean = url.strip()
    if not clean:
        return None
    parsed = urlparse(clean)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"r2_public_url geçerli bir https:// URL olmalıdır: {url!r}")
    return clean


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def enqueue_draft(
    db_path: Path,
    *,
    workspace_dir: Path,
    slug: str,
    platform: str,
    media_path: str | Path,
    title: str,
    caption_with_utm: str,
    scheduled_at_utc: str,
    hook_variant: str = "",
    r2_public_url: str | None = None,
    enforce_brand_voice: bool = True,
) -> dict[str, Any]:
    """Yeni kaydı `DRAFT` olarak ekler (`EditorialBrandVoiceGate` + path containment + UTM zorunlu)."""
    init_db(db_path)
    clean_slug = validate_slug(slug)
    clean_platform = validate_platform(platform)
    rel_media = validate_media_path(workspace_dir, media_path)
    clean_title = title.strip()
    clean_caption = caption_with_utm.strip()
    if enforce_brand_voice:
        _VOICE_GATE.enforce_social_post(title=clean_title, caption_with_utm=clean_caption, require_utm=True)
    clean_sched = normalize_utc_iso(scheduled_at_utc)
    clean_r2 = validate_r2_url(r2_public_url)
    now = utc_now_iso()

    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        cur = conn.execute(
            """
            INSERT INTO social_posts_queue (
                slug, platform, media_path, r2_public_url, title, caption_with_utm,
                hook_variant, scheduled_at_utc, status, approved_by_chef_at, approved_by_actor,
                created_at_utc, updated_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', NULL, NULL, ?, ?)
            """,
            (
                clean_slug,
                clean_platform,
                rel_media,
                clean_r2,
                clean_title,
                clean_caption,
                hook_variant.strip(),
                clean_sched,
                now,
                now,
            ),
        )
        post_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (post_id,)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(row)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def get_post(db_path: Path, post_id: int) -> dict[str, Any] | None:
    init_db(db_path)
    conn = _connect(db_path)
    try:
        return _row_to_dict(
            conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        )
    finally:
        conn.close()


def list_posts(
    db_path: Path,
    *,
    status: str | None = None,
    platform: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []
    if status is not None:
        st = status.strip().upper()
        if st not in ALLOWED_STATUSES:
            raise ValueError(f"Geçersiz status filtresi: {status!r}")
        clauses.append("status = ?")
        params.append(st)
    if platform is not None:
        clauses.append("platform = ?")
        params.append(validate_platform(platform))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 500)))
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            f"SELECT * FROM social_posts_queue {where} ORDER BY scheduled_at_utc ASC, id ASC LIMIT ?",
            params,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def submit_for_approval(db_path: Path, post_id: int) -> dict[str, Any]:
    init_db(db_path)
    now = utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        if row is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        if row["status"] != "DRAFT":
            raise ValueError(f"Yalnızca DRAFT kayıt onaya gönderilebilir (durum: {row['status']}).")
        conn.execute(
            "UPDATE social_posts_queue SET status = 'PENDING_CHEF_APPROVAL', updated_at_utc = ? WHERE id = ? AND status = 'DRAFT'",
            (now, int(post_id)),
        )
        updated = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(updated)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def approve_post(db_path: Path, post_id: int, *, actor: str) -> dict[str, Any]:
    if actor not in ALLOWED_APPROVAL_ACTORS:
        raise ValueError(f"Yetkisiz onay aktörü: {actor!r}.")
    init_db(db_path)
    now = utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        if row is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        if row["status"] != "PENDING_CHEF_APPROVAL":
            raise ValueError(f"Yalnızca PENDING_CHEF_APPROVAL kayıt onaylanabilir (durum: {row['status']}).")
        conn.execute(
            """
            UPDATE social_posts_queue
            SET status = 'APPROVED', approved_by_chef_at = ?, approved_by_actor = ?, last_error = NULL, updated_at_utc = ?
            WHERE id = ? AND status = 'PENDING_CHEF_APPROVAL'
            """,
            (now, actor, now, int(post_id)),
        )
        updated = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(updated)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def defer_post(db_path: Path, post_id: int, *, hours: int = 2) -> dict[str, Any]:
    delta = int(hours)
    if delta < 1 or delta > 168:
        raise ValueError("Erteleme süresi 1 ile 168 saat arasında olmalıdır.")
    init_db(db_path)
    now = utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        if row is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        if row["status"] not in ("PENDING_CHEF_APPROVAL", "APPROVED"):
            raise ValueError(f"Bu durumda erteleme yapılamaz (durum: {row['status']}).")
        current_dt = datetime.fromisoformat(normalize_utc_iso(str(row["scheduled_at_utc"])).replace("Z", "+00:00"))
        new_sched = (max(current_dt, datetime.now(UTC)) + timedelta(hours=delta)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        conn.execute(
            "UPDATE social_posts_queue SET scheduled_at_utc = ?, updated_at_utc = ? WHERE id = ?",
            (new_sched, now, int(post_id)),
        )
        updated = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(updated)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def reject_post(db_path: Path, post_id: int, *, reason: str = "") -> dict[str, Any]:
    init_db(db_path)
    now = utc_now_iso()
    clean_reason = reason.strip()[:500] or None
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        if row is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        if row["status"] in ("PUBLISHING", "PUBLISHED"):
            raise ValueError(f"Yayınlanmakta olan veya yayınlanmış kayıt reddedilemez (durum: {row['status']}).")
        conn.execute(
            """
            UPDATE social_posts_queue
            SET status = 'REJECTED', approved_by_chef_at = NULL, approved_by_actor = NULL,
                last_error = COALESCE(?, last_error), updated_at_utc = ?
            WHERE id = ?
            """,
            (clean_reason, now, int(post_id)),
        )
        updated = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(updated)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def claim_due_approved_posts(db_path: Path, *, now_utc: str | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    cutoff = normalize_utc_iso(now_utc) if now_utc else utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        rows = conn.execute(
            """
            SELECT id FROM social_posts_queue
            WHERE status = 'APPROVED'
              AND approved_by_chef_at IS NOT NULL
              AND TRIM(approved_by_chef_at) != ''
              AND scheduled_at_utc <= ?
            ORDER BY scheduled_at_utc ASC, id ASC
            """,
            (cutoff,),
        ).fetchall()
        ids = [int(r["id"]) for r in rows]
        claimed: list[dict[str, Any]] = []
        if ids:
            placeholders = ",".join("?" for _ in ids)
            conn.execute(
                f"UPDATE social_posts_queue SET status = 'PUBLISHING', updated_at_utc = ? "
                f"WHERE id IN ({placeholders}) AND status = 'APPROVED' AND approved_by_chef_at IS NOT NULL",
                [cutoff, *ids],
            )
            fetched = conn.execute(
                f"SELECT * FROM social_posts_queue WHERE id IN ({placeholders}) ORDER BY scheduled_at_utc ASC, id ASC",
                ids,
            ).fetchall()
            claimed = [dict(r) for r in fetched]
        conn.execute("COMMIT;")
        return claimed
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def save_telegram_message_id(db_path: Path, post_id: int, message_id: int) -> None:
    init_db(db_path)
    conn = _connect(db_path)
    try:
        conn.execute(
            "UPDATE social_posts_queue SET telegram_message_id = ?, updated_at_utc = ? WHERE id = ?",
            (int(message_id), utc_now_iso(), int(post_id)),
        )
    finally:
        conn.close()


def save_external_container_id(db_path: Path, post_id: int, container_id: str) -> None:
    clean = container_id.strip()
    if not clean:
        raise ValueError("container_id boş olamaz.")
    init_db(db_path)
    conn = _connect(db_path)
    try:
        conn.execute(
            "UPDATE social_posts_queue SET external_container_id = ?, updated_at_utc = ? WHERE id = ?",
            (clean, utc_now_iso(), int(post_id)),
        )
    finally:
        conn.close()


def mark_published(
    db_path: Path,
    post_id: int,
    *,
    external_post_id: str,
    external_container_id: str | None = None,
) -> dict[str, Any]:
    clean_id = external_post_id.strip()
    if not clean_id:
        raise ValueError("external_post_id boş olamaz.")
    init_db(db_path)
    now = utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            """
            UPDATE social_posts_queue
            SET status = 'PUBLISHED', external_post_id = ?, external_container_id = COALESCE(?, external_container_id),
                last_error = NULL, updated_at_utc = ?
            WHERE id = ? AND status = 'PUBLISHING'
            """,
            (clean_id, external_container_id, now, int(post_id)),
        )
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(row)
        if res is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def mark_failed(db_path: Path, post_id: int, *, error_text: str) -> dict[str, Any]:
    init_db(db_path)
    now = utc_now_iso()
    clean_err = error_text.strip()[:1200] or "Bilinmeyen hata"
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            "UPDATE social_posts_queue SET status = 'FAILED', last_error = ?, updated_at_utc = ? WHERE id = ?",
            (clean_err, now, int(post_id)),
        )
        row = conn.execute("SELECT * FROM social_posts_queue WHERE id = ?", (int(post_id),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(row)
        if res is None:
            raise ValueError(f"Kayıt bulunamadı: id={post_id}")
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def get_bot_state(db_path: Path, key: str) -> str | None:
    init_db(db_path)
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT value FROM bot_state WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row is not None else None
    finally:
        conn.close()


def set_bot_state(db_path: Path, key: str, value: str) -> None:
    init_db(db_path)
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO bot_state (key, value, updated_at_utc) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at_utc = excluded.updated_at_utc",
            (key, str(value), utc_now_iso()),
        )
    finally:
        conn.close()


def save_metric_snapshot(
    db_path: Path,
    *,
    post_id: int,
    platform: str,
    availability_status: str,
    views: int | None = None,
    reach: int | None = None,
    likes: int | None = None,
    comments: int | None = None,
    shares: int | None = None,
    saves: int | None = None,
    avg_view_duration_sec: float | None = None,
    subscribers_gained: int | None = None,
    ga4_sessions: int | None = None,
    ga4_engaged_sessions: int | None = None,
    ga4_key_events: int | None = None,
    error_detail: str | None = None,
    raw_json: str | None = None,
) -> dict[str, Any]:
    clean_status = availability_status.strip().upper()
    if clean_status not in ALLOWED_METRIC_AVAILABILITY:
        raise ValueError(f"Geçersiz availability_status: {availability_status!r}")
    init_db(db_path)
    now = utc_now_iso()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        cur = conn.execute(
            """
            INSERT INTO social_metrics_snapshots (
                post_id, captured_at_utc, platform, views, reach, likes, comments, shares, saves,
                avg_view_duration_sec, subscribers_gained, ga4_sessions, ga4_engaged_sessions,
                ga4_key_events, availability_status, error_detail, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(post_id),
                now,
                platform.strip().lower(),
                views,
                reach,
                likes,
                comments,
                shares,
                saves,
                avg_view_duration_sec,
                subscribers_gained,
                ga4_sessions,
                ga4_engaged_sessions,
                ga4_key_events,
                clean_status,
                error_detail[:1200] if error_detail else None,
                raw_json[:8000] if raw_json else None,
            ),
        )
        row = conn.execute("SELECT * FROM social_metrics_snapshots WHERE id = ?", (int(cur.lastrowid),)).fetchone()
        conn.execute("COMMIT;")
        res = _row_to_dict(row)
        assert res is not None
        return res
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()


def list_latest_metrics_by_post(db_path: Path) -> dict[int, dict[str, Any]]:
    init_db(db_path)
    conn = _connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT m.* FROM social_metrics_snapshots m
            INNER JOIN (SELECT post_id, MAX(id) AS max_id FROM social_metrics_snapshots GROUP BY post_id) latest
            ON m.id = latest.max_id
            ORDER BY m.post_id ASC
            """
        ).fetchall()
        return {int(r["post_id"]): dict(r) for r in rows}
    finally:
        conn.close()
