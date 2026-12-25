"""10 Indian languages + English localization via Sarvam Mayura (mayura:v1).

Languages match the Sarvam Year-End Hackathon 2026 Discord leaderboard target:
  en, hi, bn, gu, kn, ml, mr, od, pa, ta, te
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from sarvam.cache import DEFAULT_CACHE_DIR


@dataclass(frozen=True)
class LanguageConfig:
    code: str
    bcp47: str
    name: str
    native_name: str
    speaker: Optional[str]  # verified in Phase 1 smoke test on bulbul:v4-flash


# All 10 Indian languages verified 10/10 on bulbul:v4-flash in Phase 1.
# ml-IN and od-IN use default v4 speaker (None).
LANGUAGES: Dict[str, LanguageConfig] = {
    "en": LanguageConfig("en", "en-IN", "English", "English", "shubh_enhi_ads"),
    "hi": LanguageConfig("hi", "hi-IN", "Hindi", "हिन्दी", "shubh_hi_customer"),
    "bn": LanguageConfig("bn", "bn-IN", "Bengali", "বাংলা", "arnab_bn_conversation"),
    "gu": LanguageConfig("gu", "gu-IN", "Gujarati", "ગુજરાતી", "pooja_gu_customer"),
    "kn": LanguageConfig("kn", "kn-IN", "Kannada", "ಕನ್ನಡ", "chaitra_kn_conversation"),
    "ml": LanguageConfig("ml", "ml-IN", "Malayalam", "മലയാളം", None),
    "mr": LanguageConfig("mr", "mr-IN", "Marathi", "मराठी", "ritu_mr_insurance"),
    "od": LanguageConfig("od", "od-IN", "Odia", "ଓଡ଼ିଆ", None),
    "pa": LanguageConfig("pa", "pa-IN", "Punjabi", "ਪੰਜਾਬੀ", "jaspal_pa_banking"),
    "ta": LanguageConfig("ta", "ta-IN", "Tamil", "தமிழ்", "gokul_ta_narration"),
    "te": LanguageConfig("te", "te-IN", "Telugu", "తెలుగు", "kavitha_te_conversation"),
}

INDIAN_LANGUAGE_CODES: List[str] = [k for k in LANGUAGES if k != "en"]

# Canonical English verdict-card UI strings translated on demand via Mayura and cached.
VERDICT_LABELS_EN: Dict[str, str] = {
    "verdict_heading": "Your Policy Verdict",
    "floor_label": "Guaranteed floor",
    "base_label": "Base estimate",
    "upside_label": "Upside case",
    "path_continue": "Continue",
    "path_paid_up": "Make Paid-up",
    "path_surrender": "Surrender & Reinvest",
    "breakeven_label": "Break-even rate",
    "overall_xirr_label": "Full-term XIRR",
    "fd_gap_label": "Gap vs Bank FD",
    "nifty_gap_label": "Gap vs Nifty 50 SIP",
    "listen_button": "Listen to verdict",
    "report_button": "Report card",
    "agent_button": "Questions for agent",
    "ask_heading": "Ask aloud about your policy",
    "disclaimer_short": "Educational analysis only — not personalized financial advice.",
}


def get_language(code: str) -> LanguageConfig:
    key = (code or "en").strip().lower()
    if key in ("or", "odia"):
        key = "od"
    return LANGUAGES.get(key, LANGUAGES["en"])


def list_languages() -> List[Dict[str, str]]:
    return [
        {
            "code": cfg.code,
            "bcp47": cfg.bcp47,
            "name": cfg.name,
            "native_name": cfg.native_name,
        }
        for cfg in LANGUAGES.values()
    ]


def _i18n_cache_path(cache_dir: Path, lang_code: str, key_hash: str) -> Path:
    return cache_dir / "i18n" / f"{lang_code}_{key_hash}.json"


def translate_text(
    text: str,
    target_lang: str,
    *,
    client: Any,
    source_lang: str = "en",
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> str:
    """Translate text into target Indian language using Sarvam Mayura (mayura:v1) with disk cache."""
    tgt = get_language(target_lang)
    src = get_language(source_lang)
    if tgt.code == src.code or not text.strip():
        return text

    digest = hashlib.sha256(f"{src.bcp47}->{tgt.bcp47}:{text}".encode("utf-8")).hexdigest()[:20]
    cache_path = _i18n_cache_path(Path(cache_dir), tgt.code, digest)
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))["translated"]
        except (OSError, KeyError, json.JSONDecodeError):
            pass

    res = client.text.translate(
        input=text[:1900],
        source_language_code=src.bcp47,
        target_language_code=tgt.bcp47,
        model="mayura:v1",
        mode="modern-colloquial",
    )
    translated = (getattr(res, "translated_text", "") or text).strip()

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"lang": tgt.code, "translated": translated}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return translated


def get_verdict_labels(
    lang_code: str,
    *,
    client: Optional[Any] = None,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> Dict[str, str]:
    """Return localized verdict card labels (cached on disk per language)."""
    cfg = get_language(lang_code)
    if cfg.code == "en":
        return dict(VERDICT_LABELS_EN)

    # Check static samples/i18n cache first (pre-warmed for deployed app), then runtime cache/.
    for root in (Path("samples") / "i18n", Path(cache_dir) / "i18n"):
        bundle_path = root / f"labels_{cfg.code}.json"
        if bundle_path.exists():
            try:
                data = json.loads(bundle_path.read_text(encoding="utf-8"))
                if all(k in data for k in VERDICT_LABELS_EN):
                    return data
            except (OSError, json.JSONDecodeError):
                pass

    if client is None:
        return dict(VERDICT_LABELS_EN)

    # Translate all labels in a single batched Mayura call using newline delimiters.
    keys = list(VERDICT_LABELS_EN.keys())
    joined = "\n".join(VERDICT_LABELS_EN[k] for k in keys)
    translated_block = translate_text(joined, cfg.code, client=client, cache_dir=cache_dir)
    lines = [ln.strip() for ln in translated_block.splitlines() if ln.strip()]
    if len(lines) == len(keys):
        bundle = dict(zip(keys, lines))
    else:
        bundle = {
            k: translate_text(VERDICT_LABELS_EN[k], cfg.code, client=client, cache_dir=cache_dir)
            for k in keys
        }

    out_path = Path(cache_dir) / "i18n" / f"labels_{cfg.code}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return bundle
