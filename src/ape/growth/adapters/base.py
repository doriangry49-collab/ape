"""Ortak adaptör kontratı, secret masking ve SPEC-0012 uyumlu HTTPS istemcisi."""

from __future__ import annotations

import json
import re
import ssl
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

DEFAULT_TIMEOUT_SEC = 30.0
MAX_ERROR_BODY_CHARS = 800
_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"bot\d+:[A-Za-z0-9_-]+"), "bot<REDACTED>"),
    (re.compile(r"(access_token=)[^&\s\"']+"), r"\1<REDACTED>"),
    (re.compile(r"(client_secret=)[^&\s\"']+"), r"\1<REDACTED>"),
    (re.compile(r"(refresh_token=)[^&\s\"']+"), r"\1<REDACTED>"),
)


def mask_secrets(text: str) -> str:
    """Hata mesajları ve loglarda token/secret sızıntısını önler."""
    masked = text
    for pattern, replacement in _SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


class SocialAdapterError(RuntimeError):
    """Dış sosyal medya/depolama API hatası (SPEC-0012: ERROR != UNKNOWN)."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "ADAPTER_ERROR",
        platform: str = "unknown",
        retryable: bool = False,
        status_code: int | None = None,
        detail: str = "",
    ) -> None:
        super().__init__(mask_secrets(message))
        self.code = code
        self.platform = platform
        self.retryable = retryable
        self.status_code = status_code
        self.detail = mask_secrets(detail)[:MAX_ERROR_BODY_CHARS]

    def to_record_text(self) -> str:
        parts = [f"[{self.platform}:{self.code}]", mask_secrets(str(self))]
        if self.status_code is not None:
            parts.append(f"(HTTP {self.status_code})")
        if self.detail:
            parts.append(f"detail={self.detail}")
        return mask_secrets(" ".join(parts))[:1200]


@dataclass(frozen=True)
class PublishResult:
    platform: str
    external_post_id: str
    published_at_utc: str
    external_container_id: str | None = None
    raw_response: dict[str, Any] = field(default_factory=dict)


class SocialPublisherAdapter(Protocol):
    platform_name: str

    def publish(
        self,
        post: dict[str, Any],
        *,
        on_container_created: Callable[[str], None] | None = None,
    ) -> PublishResult:
        ...


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self, *, platform: str = "unknown") -> dict[str, Any]:
        if not self.body:
            raise SocialAdapterError(
                "Beklenen JSON yanıtı boş döndü.",
                code="EMPTY_JSON_RESPONSE",
                platform=platform,
                retryable=True,
                status_code=self.status_code,
            )
        try:
            parsed = json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SocialAdapterError(
                f"Geçersiz JSON yanıtı alındı: {exc}",
                code="INVALID_JSON_RESPONSE",
                platform=platform,
                retryable=True,
                status_code=self.status_code,
                detail=self.body.decode("utf-8", errors="replace"),
            ) from exc
        if not isinstance(parsed, dict):
            raise SocialAdapterError(
                "JSON yanıtı nesne (dict) biçiminde değil.",
                code="UNEXPECTED_JSON_SHAPE",
                platform=platform,
                retryable=False,
                status_code=self.status_code,
            )
        return parsed


def _build_ssl_context() -> ssl.SSLContext:
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def http_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = DEFAULT_TIMEOUT_SEC,
    platform: str = "unknown",
    opener: Callable[..., Any] | None = None,
    allowed_statuses: tuple[int, ...] = (200, 201, 202, 204),
) -> HttpResponse:
    if not url.startswith(("https://", "http://")):
        raise SocialAdapterError(
            f"Geçersiz URL şeması: {url[:80]}",
            code="INVALID_URL",
            platform=platform,
            retryable=False,
        )

    req = urllib.request.Request(
        url,
        data=data,
        headers=dict(headers or {}),
        method=method.upper(),
    )

    try:
        if opener is not None:
            resp = opener(req, timeout=timeout)
        else:
            resp = urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context())
        with resp:
            status = int(getattr(resp, "status", None) or resp.getcode() or 0)
            raw_headers = {str(k).lower(): str(v) for k, v in dict(resp.headers.items()).items()}
            body = resp.read()
    except urllib.error.HTTPError as exc:
        err_body = b""
        try:
            err_body = exc.read()
        except OSError:
            err_body = b""
        status = int(exc.code)
        raise SocialAdapterError(
            f"{platform} HTTP hatası: {status} {exc.reason}",
            code=f"HTTP_{status}",
            platform=platform,
            retryable=status in (408, 429) or status >= 500,
            status_code=status,
            detail=mask_secrets(err_body.decode("utf-8", errors="replace")),
        ) from exc
    except urllib.error.URLError as exc:
        raise SocialAdapterError(
            f"{platform} ağ bağlantı hatası: {exc.reason}",
            code="NETWORK_ERROR",
            platform=platform,
            retryable=True,
            detail=str(exc.reason),
        ) from exc
    except TimeoutError as exc:
        raise SocialAdapterError(
            f"{platform} zaman aşımı ({timeout}s).",
            code="TIMEOUT",
            platform=platform,
            retryable=True,
            detail=str(exc),
        ) from exc

    if status not in allowed_statuses:
        raise SocialAdapterError(
            f"{platform} beklenmeyen HTTP durumu: {status}",
            code=f"HTTP_{status}",
            platform=platform,
            retryable=status in (408, 429) or status >= 500,
            status_code=status,
            detail=mask_secrets(body.decode("utf-8", errors="replace")),
        )
    return HttpResponse(status_code=status, headers=raw_headers, body=body)
