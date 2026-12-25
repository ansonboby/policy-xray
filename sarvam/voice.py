"""Bulbul v4-flash spoken verdict synthesis across 10 Indian languages + English with caching."""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path
from typing import Any, Optional, Tuple

from finance.schema import PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR
from sarvam.i18n import get_language, translate_text

TTS_MODEL = "bulbul:v4-flash"


def build_verdict_script_en(policy: PolicySchema, verdict: VerdictResult) -> str:
    """Build a crisp ~20-second English verdict narration strictly from deterministic numbers."""
    if not verdict.supported:
        return (
            f"{policy.plan_name} looks like an unsupported policy type. "
            "Term, annuity, and health plans are different, so Policy X-ray does not show a return verdict."
        )

    ovr = (verdict.overall_xirr_base or 0.0) * 100.0
    floor_x = ((verdict.scenarios.get("floor") and verdict.scenarios["floor"].overall_xirr) or 0.0) * 100.0
    fd = verdict.benchmarks.get("fd")
    fd_gap = abs(fd.full_term_opportunity_cost_lakhs) if fd else 0.0
    fd_rel = "behind" if (fd and fd.full_term_opportunity_cost_lakhs >= 0) else "ahead of"

    if verdict.is_new_policy_illustration:
        return (
            f"For {policy.plan_name}, over the full {policy.policy_term_years} year term, "
            f"the guaranteed floor is {floor_x:.1f} percent and the base estimate is {ovr:.1f} percent per year. "
            f"That is about {fd_gap:.1f} lakh rupees {fd_rel} a 7 percent fixed deposit. "
            "Enter your policy age and surrender value to compare continuing, paid-up, or surrender."
        )

    be = (verdict.breakeven_reinvest_rate or 0.0) * 100.0
    return (
        f"For {policy.plan_name}, your guaranteed floor is {floor_x:.1f} percent and base estimate is {ovr:.1f} percent per year. "
        f"Over the full term that is about {fd_gap:.1f} lakh rupees {fd_rel} a 7 percent fixed deposit. "
        f"From today, continuing earns about {be:.1f} percent per year on your surrender value and remaining premiums. "
        "This is educational information only, not financial advice."
    )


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
    """Build deterministic verdict script, translate via Mayura if needed, and synthesize via Bulbul v4-flash."""
    script_en = build_verdict_script_en(policy, verdict)
    return synthesize_audio(
        script_en,
        lang_code,
        client=client,
        cache_dir=cache_dir,
        translate_from_en=True,
    )
