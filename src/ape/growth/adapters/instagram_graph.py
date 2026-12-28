"""Instagram Graph API v21.0 Adaptörü (fail-closed, SPEC-0012 uyumlu).

Anahtarlar (`INSTAGRAM_USER_ID`, `INSTAGRAM_ACCESS_TOKEN`) girilene kadar
yayın denemelerinde `INSTAGRAM_NOT_CONFIGURED` hatası yükseltilir.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from ape.growth.adapters.base import PublishResult, SocialAdapterError, http_request
from ape.growth.adapters.r2_storage import upload_file_to_r2
from ape.growth.db import utc_now_iso, validate_media_path
from ape.growth.env_loader import load_env_from_file

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"
DEFAULT_POLL_TIMEOUT_SEC = 90.0


class InstagramGraphAdapter:
    """Instagram Reels ve Görsel paylaşım adaptörü."""

    platform_name = "instagram_reels"

    def __init__(
        self,
        workspace_dir: Path,
        *,
        env_file: Path | None = None,
        user_id: str | None = None,
        access_token: str | None = None,
        opener: Callable[..., Any] | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
        poll_timeout_sec: float = DEFAULT_POLL_TIMEOUT_SEC,
        poll_interval_sec: float = 3.0,
        r2_uploader: Callable[..., str] | None = None,
    ) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.env_file = Path(env_file).resolve() if env_file is not None else (self.workspace_dir / ".env")
        self.user_id = (
            user_id
            if user_id is not None
            else load_env_from_file(self.env_file, "INSTAGRAM_USER_ID", fallback_os_env=True)
        ).strip()
        self.access_token = (
            access_token
            if access_token is not None
            else load_env_from_file(self.env_file, "INSTAGRAM_ACCESS_TOKEN", fallback_os_env=True)
        ).strip()
        self._opener = opener
        self._sleep = sleep_fn
        self._clock = clock_fn
        self.poll_timeout_sec = poll_timeout_sec
        self.poll_interval_sec = poll_interval_sec
        self._r2_uploader = r2_uploader or upload_file_to_r2

    def _require_credentials(self, platform: str) -> None:
        if not (self.user_id and self.access_token):
            raise SocialAdapterError(
                "Instagram anahtarları eksik (INSTAGRAM_USER_ID, INSTAGRAM_ACCESS_TOKEN).",
                code="INSTAGRAM_NOT_CONFIGURED",
                platform=platform,
                retryable=False,
            )

    def _wait_for_container(self, container_id: str, *, platform: str) -> None:
        deadline = self._clock() + self.poll_timeout_sec
        interval = max(0.0, self.poll_interval_sec)
        url = f"{GRAPH_API_BASE}/{container_id}?{urlencode({'fields': 'status_code,status'})}"
        while True:
            resp = http_request(
                url,
                method="GET",
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=20.0,
                platform=platform,
                opener=self._opener,
            )
            data = resp.json(platform=platform)
            status_code = str(data.get("status_code") or "").strip().upper()
            if status_code == "FINISHED":
                return
            if status_code in ("ERROR", "EXPIRED"):
                raise SocialAdapterError(
                    f"Instagram media container işleme hatası: {status_code}",
                    code=f"IG_CONTAINER_{status_code}",
                    platform=platform,
                    retryable=False,
                    detail=json.dumps(data),
                )
            if self._clock() >= deadline:
                raise SocialAdapterError(
                    f"Instagram media container zaman aşımı ({self.poll_timeout_sec}s, son durum: {status_code or 'UNKNOWN'}).",
                    code="IG_CONTAINER_TIMEOUT",
                    platform=platform,
                    retryable=True,
                    detail=json.dumps(data),
                )
            self._sleep(interval)
            interval = min(interval * 1.5, 10.0) if interval > 0 else 0.0

    def _publish_container(self, container_id: str, *, platform: str) -> dict[str, Any]:
        payload = urlencode(
            {
                "creation_id": container_id,
                "access_token": self.access_token,
            }
        ).encode("utf-8")
        resp = http_request(
            f"{GRAPH_API_BASE}/{self.user_id}/media_publish",
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=payload,
            timeout=30.0,
            platform=platform,
            opener=self._opener,
        )
        data = resp.json(platform=platform)
        if not str(data.get("id") or "").strip():
            raise SocialAdapterError(
                "Instagram media_publish yanıtında id bulunamadı.",
                code="IG_MISSING_MEDIA_ID",
                platform=platform,
                retryable=False,
                detail=json.dumps(data),
            )
        return data

    def publish(
        self,
        post: dict[str, Any],
        *,
        on_container_created: Callable[[str], None] | None = None,
    ) -> PublishResult:
        platform = str(post.get("platform") or self.platform_name)
        self._require_credentials(platform)

        existing_container = str(post.get("external_container_id") or "").strip()
        if existing_container:
            self._wait_for_container(existing_container, platform=platform)
            pub = self._publish_container(existing_container, platform=platform)
            return PublishResult(
                platform=platform,
                external_post_id=str(pub["id"]),
                external_container_id=existing_container,
                published_at_utc=utc_now_iso(),
                raw_response=pub,
            )

        caption = str(post["caption_with_utm"]).strip()[:2200]
        if platform == "instagram_reels":
            container_id = self._create_and_upload_reel(
                post,
                caption=caption,
                platform=platform,
                on_container_created=on_container_created,
            )
        elif platform == "instagram_post":
            container_id = self._create_image_container(
                post,
                caption=caption,
                platform=platform,
                on_container_created=on_container_created,
            )
        else:
            raise SocialAdapterError(
                f"Instagram adaptörü bu platformu desteklemiyor: {platform}",
                code="UNSUPPORTED_PLATFORM",
                platform=platform,
                retryable=False,
            )

        self._wait_for_container(container_id, platform=platform)
        pub = self._publish_container(container_id, platform=platform)
        return PublishResult(
            platform=platform,
            external_post_id=str(pub["id"]),
            external_container_id=container_id,
            published_at_utc=utc_now_iso(),
            raw_response=pub,
        )

    def _create_and_upload_reel(
        self,
        post: dict[str, Any],
        *,
        caption: str,
        platform: str,
        on_container_created: Callable[[str], None] | None,
    ) -> str:
        rel_path = validate_media_path(self.workspace_dir, str(post["media_path"]))
        video_path = (self.workspace_dir / rel_path).resolve()
        if not video_path.is_file():
            raise SocialAdapterError(
                f"Reels video dosyası bulunamadı: {rel_path}",
                code="FILE_NOT_FOUND",
                platform=platform,
                retryable=False,
            )

        init_payload = urlencode(
            {
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption,
                "access_token": self.access_token,
            }
        ).encode("utf-8")
        init_resp = http_request(
            f"{GRAPH_API_BASE}/{self.user_id}/media",
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=init_payload,
            timeout=30.0,
            platform=platform,
            opener=self._opener,
        )
        init_data = init_resp.json(platform=platform)
        container_id = str(init_data.get("id") or "").strip()
        upload_uri = str(init_data.get("uri") or "").strip()
        if not container_id or not upload_uri.startswith("https://"):
            raise SocialAdapterError(
                "Instagram Reels container yanıtı eksik (id veya rupload uri yok).",
                code="IG_INVALID_CONTAINER_RESPONSE",
                platform=platform,
                retryable=False,
                detail=json.dumps(init_data),
            )
        if on_container_created is not None:
            on_container_created(container_id)

        video_bytes = video_path.read_bytes()
        http_request(
            upload_uri,
            method="POST",
            headers={
                "Authorization": f"OAuth {self.access_token}",
                "offset": "0",
                "file_size": str(len(video_bytes)),
                "Content-Type": "application/octet-stream",
            },
            data=video_bytes,
            timeout=180.0,
            platform=platform,
            opener=self._opener,
            allowed_statuses=(200, 201),
        )
        return container_id

    def _create_image_container(
        self,
        post: dict[str, Any],
        *,
        caption: str,
        platform: str,
        on_container_created: Callable[[str], None] | None,
    ) -> str:
        image_url = str(post.get("r2_public_url") or "").strip()
        if not image_url:
            rel_path = validate_media_path(self.workspace_dir, str(post["media_path"]))
            img_path = (self.workspace_dir / rel_path).resolve()
            object_key = f"social/{post.get('slug', 'post')}/{img_path.name}"
            image_url = self._r2_uploader(
                img_path,
                object_key=object_key,
                env_file=self.env_file,
                opener=self._opener,
            )
        if not image_url.startswith("https://"):
            raise SocialAdapterError(
                "Instagram görsel paylaşımı için geçerli https:// r2_public_url zorunludur.",
                code="IG_INVALID_IMAGE_URL",
                platform=platform,
                retryable=False,
            )

        payload = urlencode(
            {
                "image_url": image_url,
                "caption": caption,
                "access_token": self.access_token,
            }
        ).encode("utf-8")
        resp = http_request(
            f"{GRAPH_API_BASE}/{self.user_id}/media",
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=payload,
            timeout=30.0,
            platform=platform,
            opener=self._opener,
        )
        data = resp.json(platform=platform)
        container_id = str(data.get("id") or "").strip()
        if not container_id:
            raise SocialAdapterError(
                "Instagram görsel container yanıtında id bulunamadı.",
                code="IG_INVALID_CONTAINER_RESPONSE",
                platform=platform,
                retryable=False,
                detail=json.dumps(data),
            )
        if on_container_created is not None:
            on_container_created(container_id)
        return container_id
