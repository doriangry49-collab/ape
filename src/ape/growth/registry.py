"""APE Holding Girişim Kayıt Defteri (`ventures_growth.yaml`).

Her girişim kendi izole çalışma dizinine, `.env` dosyasına ve `social_queue.db`
veritabanına sahiptir. Gizli anahtarlar `ventures_growth.yaml` içine ASLA yazılmaz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from ape.growth.db import ALLOWED_PLATFORMS, init_db
from ape.growth.env_loader import audit_env_keys

_VENTURE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,40}$")
_FORBIDDEN_YAML_KEYS = frozenset(
    {
        "telegram_bot_token",
        "youtube_client_secret",
        "youtube_refresh_token",
        "instagram_access_token",
        "r2_secret_access_key",
        "api_key",
        "secret",
        "password",
    }
)
SOCIAL_ENV_TEMPLATE = """# APE Büyüme Birimi — Girişim Anahtar Şablonu ($0/ay)
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

YOUTUBE_CLIENT_ID=
YOUTUBE_CLIENT_SECRET=
YOUTUBE_REFRESH_TOKEN=

INSTAGRAM_USER_ID=
INSTAGRAM_ACCESS_TOKEN=

R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
R2_PUBLIC_BASE_URL=

GA4_PROPERTY_ID=
"""


def default_registry_path(base_dir: Path | None = None) -> Path:
    root = Path(base_dir).resolve() if base_dir is not None else Path(__file__).resolve().parents[3]
    return root / "ventures_growth.yaml"


def _resolve_relative(base_file: Path, raw_path: str) -> Path:
    p = Path(raw_path)
    if p.is_absolute():
        return p.resolve()
    return (base_file.parent / p).resolve()


@dataclass(frozen=True)
class VentureGrowthProfile:
    venture_id: str
    brand_name: str
    site_domain: str
    workspace_dir: Path
    env_file: Path
    db_path: Path
    enabled_platforms: tuple[str, ...] = ("youtube_shorts", "instagram_reels")
    ga4_measurement_id: str = ""
    extra_metadata: dict[str, Any] = field(default_factory=dict)

    def env_health(self) -> dict[str, bool]:
        return audit_env_keys(
            self.env_file,
            [
                "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_CHAT_ID",
                "YOUTUBE_CLIENT_ID",
                "YOUTUBE_CLIENT_SECRET",
                "YOUTUBE_REFRESH_TOKEN",
                "INSTAGRAM_USER_ID",
                "INSTAGRAM_ACCESS_TOKEN",
                "GA4_PROPERTY_ID",
            ],
        )


class VentureGrowthRegistry:
    """`ventures_growth.yaml` dosyasını okuyan, doğrulayan ve yöneten kayıt defteri."""

    def __init__(self, registry_path: Path) -> None:
        self.registry_path = Path(registry_path).resolve()

    def _load_raw(self) -> dict[str, Any]:
        if not self.registry_path.is_file():
            return {"ventures": {}}
        loaded = yaml.safe_load(self.registry_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError(f"Geçersiz ventures_growth.yaml yapısı: {self.registry_path}")
        ventures = loaded.get("ventures")
        if ventures is None:
            return {"ventures": {}}
        if not isinstance(ventures, dict):
            raise ValueError("ventures_growth.yaml içinde 'ventures' bir sözlük (mapping) olmalıdır.")
        return {"ventures": ventures}

    def list_ventures(self) -> list[VentureGrowthProfile]:
        raw = self._load_raw()["ventures"]
        return [self._parse_profile(str(vid), cfg) for vid, cfg in sorted(raw.items())]

    def get(self, venture_id: str) -> VentureGrowthProfile:
        clean_id = venture_id.strip().lower()
        raw = self._load_raw()["ventures"]
        if clean_id not in raw:
            raise KeyError(f"Kayıtlı girişim bulunamadı: {venture_id!r}")
        return self._parse_profile(clean_id, raw[clean_id])

    def _parse_profile(self, venture_id: str, cfg: Any) -> VentureGrowthProfile:
        clean_id = venture_id.strip().lower()
        if not _VENTURE_ID_RE.match(clean_id):
            raise ValueError(f"Geçersiz venture_id: {venture_id!r}")
        if not isinstance(cfg, dict):
            raise ValueError(f"Girişim tanımı sözlük olmalıdır: {venture_id!r}")

        lowered_keys = {str(k).lower() for k in cfg}
        leaked = lowered_keys.intersection(_FORBIDDEN_YAML_KEYS)
        if leaked:
            raise ValueError(
                f"Güvenlik ihlali: ventures_growth.yaml içinde gizli anahtar tutulamaz ({sorted(leaked)})."
            )

        brand_name = str(cfg.get("brand_name") or "").strip()
        if not brand_name:
            raise ValueError(f"brand_name boş olamaz: {clean_id}")
        site_domain = str(cfg.get("site_domain") or "").strip().rstrip("/")
        parsed = urlparse(site_domain)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"site_domain geçerli https:// URL olmalıdır: {site_domain!r}")

        raw_ws = str(cfg.get("workspace_dir") or "").strip()
        if not raw_ws:
            raise ValueError(f"workspace_dir boş olamaz: {clean_id}")
        workspace_dir = _resolve_relative(self.registry_path, raw_ws)
        raw_env = str(cfg.get("env_file") or "").strip()
        env_file = _resolve_relative(self.registry_path, raw_env) if raw_env else (workspace_dir / ".env")
        raw_db = str(cfg.get("db_path") or "").strip()
        db_path = (
            _resolve_relative(self.registry_path, raw_db)
            if raw_db
            else (workspace_dir / "data" / "social_queue.db")
        )

        platforms_raw = cfg.get("enabled_platforms") or ["youtube_shorts", "instagram_reels"]
        platforms: list[str] = []
        for p in platforms_raw:
            ps = str(p).strip().lower()
            if ps not in ALLOWED_PLATFORMS:
                raise ValueError(f"Desteklenmeyen platform ({clean_id}): {p!r}")
            platforms.append(ps)

        return VentureGrowthProfile(
            venture_id=clean_id,
            brand_name=brand_name,
            site_domain=site_domain,
            workspace_dir=workspace_dir,
            env_file=env_file,
            db_path=db_path,
            enabled_platforms=tuple(platforms),
            ga4_measurement_id=str(cfg.get("ga4_measurement_id") or "").strip(),
        )

    def register_venture(
        self,
        *,
        venture_id: str,
        brand_name: str,
        site_domain: str,
        workspace_dir: Path,
        enabled_platforms: tuple[str, ...] = ("youtube_shorts", "instagram_reels"),
        ga4_measurement_id: str = "",
        create_scaffold: bool = True,
    ) -> VentureGrowthProfile:
        clean_id = venture_id.strip().lower()
        ws = Path(workspace_dir).resolve()
        entry: dict[str, Any] = {
            "brand_name": brand_name.strip(),
            "site_domain": site_domain.strip().rstrip("/"),
            "workspace_dir": str(ws),
            "env_file": str(ws / ".env"),
            "db_path": str(ws / "data" / "social_queue.db"),
            "enabled_platforms": list(enabled_platforms),
            "ga4_measurement_id": ga4_measurement_id.strip(),
        }
        profile = self._parse_profile(clean_id, entry)

        if create_scaffold:
            ws.mkdir(parents=True, exist_ok=True)
            init_db(profile.db_path)
            env_example = ws / ".env.growth.example"
            if not env_example.exists():
                env_example.write_text(SOCIAL_ENV_TEMPLATE, encoding="utf-8")

        data = self._load_raw()
        data["ventures"][clean_id] = entry
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        return profile
