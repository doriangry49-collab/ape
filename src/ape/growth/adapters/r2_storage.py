"""Cloudflare R2 Free Tier (10 GB, $0 egress) yükleyici — saf Python AWS SigV4.

Instagram Graph API görsel (`image_url`) paylaşımları herkese açık HTTPS URL ister.
Ek `boto3` bağımlılığı olmadan stdlib `hmac` + `hashlib` ile S3-uyumlu SigV4 PUT yapılır.
"""

from __future__ import annotations

import hashlib
import hmac
import mimetypes
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ape.growth.adapters.base import SocialAdapterError, http_request
from ape.growth.env_loader import load_env_from_file


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _signing_key(secret_key: str, date_stamp: str, region: str = "auto", service: str = "s3") -> bytes:
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    return _hmac_sha256(k_service, "aws4_request")


def build_sigv4_headers(
    *,
    method: str,
    host: str,
    canonical_uri: str,
    access_key_id: str,
    secret_access_key: str,
    payload: bytes,
    content_type: str,
    region: str = "auto",
    service: str = "s3",
    now_utc: datetime | None = None,
) -> dict[str, str]:
    """AWS SigV4 imzalı HTTP başlıklarını üretir (test edilebilir saf fonksiyon)."""
    now = (now_utc or datetime.now(UTC)).astimezone(UTC)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(payload).hexdigest()

    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
    canonical_request = (
        f"{method.upper()}\n"
        f"{canonical_uri}\n"
        "\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{payload_hash}"
    )
    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = (
        "AWS4-HMAC-SHA256\n"
        f"{amz_date}\n"
        f"{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )
    signing_key = _signing_key(secret_access_key, date_stamp, region=region, service=service)
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key_id}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "Host": host,
        "Content-Type": content_type,
        "Content-Length": str(len(payload)),
        "x-amz-content-sha256": payload_hash,
        "x-amz-date": amz_date,
        "Authorization": authorization,
    }


def _env_value(key: str, env_file: Path | None) -> str:
    return load_env_from_file(env_file, key, fallback_os_env=True).strip()


def upload_file_to_r2(
    file_path: Path,
    *,
    object_key: str,
    env_file: Path | None = None,
    account_id: str | None = None,
    access_key_id: str | None = None,
    secret_access_key: str | None = None,
    bucket_name: str | None = None,
    public_base_url: str | None = None,
    opener: Callable[..., Any] | None = None,
    now_utc: datetime | None = None,
) -> str:
    """Dosyayı Cloudflare R2 bucket'ına SigV4 PUT ile yükler ve public HTTPS URL döndürür."""
    acc = (account_id if account_id is not None else _env_value("R2_ACCOUNT_ID", env_file)).strip()
    key_id = (
        access_key_id if access_key_id is not None else _env_value("R2_ACCESS_KEY_ID", env_file)
    ).strip()
    secret = (
        secret_access_key
        if secret_access_key is not None
        else _env_value("R2_SECRET_ACCESS_KEY", env_file)
    ).strip()
    bucket = (
        bucket_name if bucket_name is not None else _env_value("R2_BUCKET_NAME", env_file)
    ).strip()
    pub_base = (
        public_base_url
        if public_base_url is not None
        else _env_value("R2_PUBLIC_BASE_URL", env_file)
    ).strip().rstrip("/")

    if not all([acc, key_id, secret, bucket, pub_base]):
        raise SocialAdapterError(
            "Cloudflare R2 ortam değişkenleri eksik (R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME, R2_PUBLIC_BASE_URL).",
            code="R2_NOT_CONFIGURED",
            platform="cloudflare_r2",
            retryable=False,
        )
    if not pub_base.startswith("https://"):
        raise SocialAdapterError(
            "R2_PUBLIC_BASE_URL https:// ile başlamalıdır.",
            code="R2_INVALID_PUBLIC_URL",
            platform="cloudflare_r2",
            retryable=False,
        )

    target = Path(file_path)
    if not target.is_file():
        raise SocialAdapterError(
            f"Yüklenecek dosya bulunamadı: {target}",
            code="FILE_NOT_FOUND",
            platform="cloudflare_r2",
            retryable=False,
        )

    clean_key = object_key.strip().lstrip("/")
    if not clean_key or ".." in clean_key.split("/"):
        raise SocialAdapterError(
            f"Geçersiz R2 object_key: {object_key!r}",
            code="R2_INVALID_KEY",
            platform="cloudflare_r2",
            retryable=False,
        )

    encoded_key = quote(clean_key, safe="/-_.~")
    host = f"{acc}.r2.cloudflarestorage.com"
    canonical_uri = f"/{quote(bucket, safe='-_.~')}/{encoded_key}"
    url = f"https://{host}{canonical_uri}"
    payload = target.read_bytes()
    content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"

    headers = build_sigv4_headers(
        method="PUT",
        host=host,
        canonical_uri=canonical_uri,
        access_key_id=key_id,
        secret_access_key=secret,
        payload=payload,
        content_type=content_type,
        now_utc=now_utc,
    )
    http_request(
        url,
        method="PUT",
        headers=headers,
        data=payload,
        timeout=60.0,
        platform="cloudflare_r2",
        opener=opener,
        allowed_statuses=(200, 201, 204),
    )
    return f"{pub_base}/{encoded_key}"
