"""Bulbul v4-flash spoken verdict synthesis across 10 Indian languages + English with caching.

Uses static native-script sentence templates (zero LLM/Mayura translation of verdict numbers).
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path
from typing import Any, Tuple

from finance.schema import PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR
from sarvam.i18n import format_verdict_summary, get_language, get_verdict_labels

TTS_MODEL = "bulbul:v4-flash"


def build_verdict_script(policy: PolicySchema, verdict: VerdictResult, lang_code: str = "en") -> str:
    """Build a crisp ~20-second verdict narration strictly from static templates + Python numbers."""
    cfg = get_language(lang_code)
    if not verdict.supported:
        return (
            f"{policy.plan_name} looks like an unsupported policy type. "
            "Term, annuity, and health plans are different, so Policy X-ray does not show a return verdict."
        )
    summary = format_verdict_summary(policy, verdict, cfg.code)
    disclaimer = get_verdict_labels(cfg.code).get("disclaimer_short", "")
    return f"{summary} {disclaimer}".strip()


def build_verdict_script_en(policy: PolicySchema, verdict: VerdictResult) -> str:
    return build_verdict_script(policy, verdict, "en")


def synthesize_audio(
    text: str,
    lang_code: str,
    *,
    client: Any,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    translate_from_en: bool = False,
) -> Tuple[bytes, str, bool]:
    """Synthesize WAV audio via Bulbul v4-flash with disk caching.

    Returns: (wav_bytes, spoken_text, cache_hit)
    """
    cfg = get_language(lang_code)
    spoken_text = text.strip()
    if translate_from_en and cfg.code != "en":
        from sarvam.i18n import translate_text

        spoken_text = translate_text(spoken_text, cfg.code, client=client, cache_dir=cache_dir)

    digest = hashlib.sha256(f"{TTS_MODEL}|{cfg.bcp47}|{cfg.speaker}|{spoken_text}".encode("utf-8")).hexdigest()[:24]
    audio_path = Path(cache_dir) / "audio" / f"{cfg.code}_{digest}.wav"
    if audio_path.exists():
        return audio_path.read_bytes(), spoken_text, True

    kwargs: dict[str, Any] = {
        "text": spoken_text[:1500],
        "language_code": cfg.bcp47,
        "model": TTS_MODEL,
        "output_audio_codec": "wav",
    }
    if cfg.speaker:
        kwargs["speaker"] = cfg.speaker

    res = client.text_to_speech.convert(**kwargs)
    raw = base64.b64decode(res.audios[0])

    audio_path.parent.mkdir(parents=True, exist_ok=True)
    audio_path.write_bytes(raw)
    return raw, spoken_text, False


def generate_verdict_audio(
    policy: PolicySchema,
    verdict: VerdictResult,
    lang_code: str,
    *,
    client: Any,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> Tuple[bytes, str, bool]:
    """Format static native-script verdict script and synthesize via Bulbul v4-flash."""
    script = build_verdict_script(policy, verdict, lang_code)
    return synthesize_audio(
        script,
        lang_code,
        client=client,
        cache_dir=cache_dir,
        translate_from_en=False,
    )
