"""Girişim bazlı izole `.env` okuyucu (UTF-8 BOM güvenli, sıfır dış bağımlılık)."""

from __future__ import annotations

import os
from pathlib import Path


def load_env_from_file(env_file: Path | None, key: str, *, fallback_os_env: bool = True) -> str:
    """Belirtilen `.env` dosyasından anahtar değerini okur.

    Çoklu girişim izolasyonu için önce girişimin kendi `.env` dosyasına bakar;
    bulunamazsa yalnızca `fallback_os_env=True` iken ortam değişkenine düşer.
    """
    clean_key = key.strip()
    if not clean_key:
        return ""

    if env_file is not None:
        path = Path(env_file)
        if path.is_file():
            for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == clean_key:
                    val = v.strip()
                    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                        val = val[1:-1]
                    return val

    if fallback_os_env:
        return os.environ.get(clean_key, "").strip()
    return ""


def audit_env_keys(env_file: Path | None, keys: list[str]) -> dict[str, bool]:
    """Gizli değerleri asla döndürmeden yalnızca anahtarların dolu/boş durumunu raporlar."""
    return {k: bool(load_env_from_file(env_file, k, fallback_os_env=False)) for k in keys}
