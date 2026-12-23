"""Editoryal Marka Dili ve Sıfır AI İzi Kapısı (`EditorialBrandVoiceGate`).

Tüm APE Holding girişimlerinin dışa dönük marka metinlerinde:
  1. Emoji kullanımını fail-closed reddeder.
  2. Yasaklı AI klişelerini reddeder.
  3. Sosyal medya açıklamalarında zorunlu `utm_source` ve `utm_medium` parametrelerini doğrular.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "\U00002300-\U000023FF"
    "]"
)
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

BANNED_AI_CLICHES: tuple[str, ...] = (
    "hayallerinizdeki ev",
    "geleceği inşa ediyoruz",
    "devrim niteliğinde",
    "sihirli dokunuş",
    "oyunu değiştiren",
    "sınırları zorlayın",
    "%99.9 memnuniyet",
    "%99.9 müşteri memnuniyeti",
    "10.000+ mutlu müşteri",
    "empowering your workflow",
    "lorem ipsum",
)


@dataclass(frozen=True)
class BrandVoiceResult:
    passed: bool
    violations: list[str] = field(default_factory=list)


class EditorialBrandVoiceGate:
    """Fail-closed marka dili ve UTM doğrulama kapısı."""

    def __init__(self, extra_banned_phrases: tuple[str, ...] = ()) -> None:
        self._banned = tuple(p.lower() for p in (*BANNED_AI_CLICHES, *extra_banned_phrases))

    def check_text(self, text: str, *, field_name: str = "text") -> BrandVoiceResult:
        violations: list[str] = []
        clean = (text or "").strip()
        if not clean:
            violations.append(f"EMPTY_{field_name.upper()}")
            return BrandVoiceResult(passed=False, violations=violations)

        if _EMOJI_RE.search(clean):
            violations.append(f"EMOJI_FORBIDDEN_IN_{field_name.upper()}")

        lowered = clean.lower()
        for phrase in self._banned:
            if phrase in lowered:
                violations.append(f"AI_CLICHE_FORBIDDEN:{phrase}")

        return BrandVoiceResult(passed=len(violations) == 0, violations=violations)

    def check_social_post(
        self,
        *,
        title: str,
        caption_with_utm: str,
        require_utm: bool = True,
    ) -> BrandVoiceResult:
        t_res = self.check_text(title, field_name="title")
        c_res = self.check_text(caption_with_utm, field_name="caption")
        violations = [*t_res.violations, *c_res.violations]

        if require_utm and caption_with_utm.strip():
            urls = _URL_RE.findall(caption_with_utm)
            has_valid_utm = False
            for url in urls:
                qs = parse_qs(urlparse(url.rstrip(".,;:)!?")).query)
                if qs.get("utm_source") and qs.get("utm_medium"):
                    has_valid_utm = True
                    break
            if not has_valid_utm:
                violations.append("MISSING_UTM_PARAMETERS")

        return BrandVoiceResult(passed=len(violations) == 0, violations=violations)

    def enforce_social_post(
        self,
        *,
        title: str,
        caption_with_utm: str,
        require_utm: bool = True,
    ) -> None:
        res = self.check_social_post(
            title=title,
            caption_with_utm=caption_with_utm,
            require_utm=require_utm,
        )
        if not res.passed:
            raise ValueError(f"Editoryal Marka Dili ihlali ({', '.join(res.violations)}).")
