"""YouTube Shorts Adaptörü — YouTube Data API v3 Resumable Upload (saf urllib).

APE Holding tek merkezli adaptörü (`ape.growth.adapters.youtube_shorts`).
SPEC-0012 uyumludur: eksik anahtar veya süresi dolmuş token (`invalid_grant`)
sessizce yutulmaz; `SocialAdapterError` olarak açıkça yükseltilir.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from ape.growth.adapters.base import PublishResult, SocialAdapterError, http_request
from ape.growth.db import utc_now_iso, validate_media_path
from ape.growth.env_loader import load_env_from_file

YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
YOUTUBE_ANALYTICS_SCOPES: tuple[str, ...] = (
    YOUTUBE_UPLOAD_SCOPE,
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/analytics.readonly",
)
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_RESUMABLE_UPLOAD_URL = (
    "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
)
MAX_SHORTS_DURATION_SEC = 60.5
logger = logging.getLogger("APEYouTubeShortsAdapter")


def refresh_access_token(
    *,
    client_id: str,
    client_secret: str,
    refresh_token: str,
    opener: Callable[..., Any] | None = None,
) -> str:
    """Refresh token ile kısa ömürlü access token üretir (`invalid_grant` ayrıştırılır)."""
    payload = urlencode(
        {
            "client_id": client_id.strip(),
            "client_secret": client_secret.strip(),
            "refresh_token": refresh_token.strip(),
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    try:
        resp = http_request(
            GOOGLE_TOKEN_URL,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=payload,
            platform="youtube_shorts",
            opener=opener,
        )
    except SocialAdapterError as exc:
        if "invalid_grant" in exc.detail.lower():
            raise SocialAdapterError(
                "YouTube OAuth refresh token süresi dolmuş veya iptal edilmiş (Testing Mode: 7 gün).",
                code="YOUTUBE_TOKEN_EXPIRED",
                platform="youtube_shorts",
                retryable=False,
                status_code=exc.status_code,
                detail=exc.detail,
            ) from exc
        raise

    data = resp.json(platform="youtube_shorts")
    if data.get("error") == "invalid_grant":
        raise SocialAdapterError(
            "YouTube OAuth refresh token süresi dolmuş veya iptal edilmiş.",
            code="YOUTUBE_TOKEN_EXPIRED",
            platform="youtube_shorts",
            retryable=False,
            detail=json.dumps(data),
        )
    token = str(data.get("access_token") or "").strip()
    if not token:
        raise SocialAdapterError(
            "YouTube OAuth yanıtında access_token bulunamadı.",
            code="YOUTUBE_MISSING_ACCESS_TOKEN",
            platform="youtube_shorts",
            retryable=False,
            detail=json.dumps(data),
        )
    return token


def _probe_duration_seconds(video_path: Path) -> float | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("ffprobe çalıştırılamadı (%s); Shorts süre ön kontrolü atlanıyor: %s", video_path.name, exc)
        return None
    if proc.returncode != 0:
        logger.warning("ffprobe sıfır dışı döndü (%s, rc=%s)", video_path.name, proc.returncode)
        return None
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return None


def _ensure_shorts_tag(title: str, description: str) -> tuple[str, str]:
    if "#shorts" in title.lower() or "#shorts" in description.lower():
        return title, description
    return title, f"{description}\n\n#Shorts"


class YouTubeShortsAdapter:
    """YouTube Shorts resumable upload adaptörü."""

    platform_name = "youtube_shorts"

    def __init__(
        self,
        workspace_dir: Path,
        *,
        env_file: Path | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        refresh_token: str | None = None,
        privacy_status: str = "public",
        opener: Callable[..., Any] | None = None,
        check_duration: bool = True,
    ) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.env_file = Path(env_file).resolve() if env_file is not None else (self.workspace_dir / ".env")
        self.client_id = (
            client_id
            if client_id is not None
            else load_env_from_file(self.env_file, "YOUTUBE_CLIENT_ID", fallback_os_env=True)
        ).strip()
        self.client_secret = (
            client_secret
            if client_secret is not None
            else load_env_from_file(self.env_file, "YOUTUBE_CLIENT_SECRET", fallback_os_env=True)
        ).strip()
        self.refresh_token = (
            refresh_token
            if refresh_token is not None
            else load_env_from_file(self.env_file, "YOUTUBE_REFRESH_TOKEN", fallback_os_env=True)
        ).strip()
        if privacy_status not in ("public", "unlisted", "private"):
            raise ValueError(f"Geçersiz YouTube privacy_status: {privacy_status!r}")
        self.privacy_status = privacy_status
        self._opener = opener
        self.check_duration = check_duration

    def _require_credentials(self) -> None:
        if not (self.client_id and self.client_secret and self.refresh_token):
            raise SocialAdapterError(
                "YouTube OAuth anahtarları eksik (YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN).",
                code="YOUTUBE_NOT_CONFIGURED",
                platform=self.platform_name,
                retryable=False,
            )

    def publish(
        self,
        post: dict[str, Any],
        *,
        on_container_created: Callable[[str], None] | None = None,
    ) -> PublishResult:
        del on_container_created
        self._require_credentials()

        rel_path = validate_media_path(self.workspace_dir, str(post["media_path"]))
        video_path = (self.workspace_dir / rel_path).resolve()
        if not video_path.is_file():
            raise SocialAdapterError(
                f"Video dosyası bulunamadı: {rel_path}",
                code="FILE_NOT_FOUND",
                platform=self.platform_name,
                retryable=False,
            )
        if self.check_duration:
            duration = _probe_duration_seconds(video_path)
            if duration is not None and duration > MAX_SHORTS_DURATION_SEC:
                raise SocialAdapterError(
                    f"Video süresi Shorts sınırını aşıyor: {duration:.1f}s > 60s.",
                    code="SHORTS_TOO_LONG",
                    platform=self.platform_name,
                    retryable=False,
                )

        video_bytes = video_path.read_bytes()
        access_token = refresh_access_token(
            client_id=self.client_id,
            client_secret=self.client_secret,
            refresh_token=self.refresh_token,
            opener=self._opener,
        )

        title, description = _ensure_shorts_tag(
            str(post["title"]).strip()[:100],
            str(post["caption_with_utm"]).strip()[:5000],
        )
        metadata = {
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "22",
            },
            "status": {
                "privacyStatus": self.privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }
        init_resp = http_request(
            YOUTUBE_RESUMABLE_UPLOAD_URL,
            method="POST",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Type": "video/mp4",
                "X-Upload-Content-Length": str(len(video_bytes)),
            },
            data=json.dumps(metadata).encode("utf-8"),
            timeout=30.0,
            platform=self.platform_name,
            opener=self._opener,
            allowed_statuses=(200, 201),
        )
        upload_url = init_resp.headers.get("location", "").strip()
        if not upload_url.startswith("https://"):
            raise SocialAdapterError(
                "YouTube resumable upload başlatıldı ancak geçerli Location başlığı dönmedi.",
                code="YOUTUBE_MISSING_UPLOAD_LOCATION",
                platform=self.platform_name,
                retryable=True,
            )

        upload_resp = http_request(
            upload_url,
            method="PUT",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "video/mp4",
                "Content-Length": str(len(video_bytes)),
            },
            data=video_bytes,
            timeout=180.0,
            platform=self.platform_name,
            opener=self._opener,
            allowed_statuses=(200, 201),
        )
        parsed = upload_resp.json(platform=self.platform_name)
        video_id = str(parsed.get("id") or "").strip()
        if not video_id:
            raise SocialAdapterError(
                "YouTube yükleme yanıtında video id bulunamadı.",
                code="YOUTUBE_MISSING_VIDEO_ID",
                platform=self.platform_name,
                retryable=False,
                detail=json.dumps(parsed),
            )
        return PublishResult(
            platform=self.platform_name,
            external_post_id=video_id,
            published_at_utc=utc_now_iso(),
            raw_response=parsed,
        )
