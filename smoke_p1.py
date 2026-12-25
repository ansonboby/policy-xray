"""Phase 1 Sarvam API reachability & extraction smoke test for Policy X-ray.

Tests:
  1. Document AI (doc_ai.parse -> poll get_status -> get_results / get_download_url)
  2. Sarvam Prism (decisions.create: choice + noul + score)
  3. Sarvam 105B (chat.completions JSON extraction check)
  4. Mayura (text.translate)
  5. Bulbul v4-flash (text_to_speech.convert) across all 10 Indian languages:
     hi-IN, bn-IN, gu-IN, kn-IN, ml-IN, mr-IN, od-IN, pa-IN, ta-IN, te-IN
  6. Saaras v4 (speech_to_text.transcribe, codemix) using the Hindi TTS WAV

Usage:
  .venv/bin/python smoke_p1.py [--pdf path/to/real_policy.pdf]
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any, Callable

import httpx
from sarvamai import SarvamAI

OUT_DIR = Path("smoke_out")

# 10 Indian languages required by Discord leaderboard (+20 pts)
LANG_SPEAKERS: dict[str, str | None] = {
    "hi-IN": "shubh_hi_customer",
    "bn-IN": "arnab_bn_conversation",
    "gu-IN": "pooja_gu_customer",
    "kn-IN": "chaitra_kn_conversation",
    "ml-IN": None,  # Check v4 default behavior (no ml persona listed in SDK 0.1.52 literal)
    "mr-IN": "ritu_mr_insurance",
    "od-IN": None,  # Check v4 default behavior (no od persona listed in SDK 0.1.52 literal)
    "pa-IN": "jaspal_pa_banking",
    "ta-IN": "gokul_ta_narration",
    "te-IN": "kavitha_te_conversation",
}

SAMPLE_VERDICT_EN = (
    "Your policy earns roughly 5.6 percent a year. "
    "An FD at 7 percent pays more than continuing."
)


def load_env(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def run_step(report: dict[str, Any], name: str, fn: Callable[[], Any]) -> Any:
    t0 = time.perf_counter()
    try:
        out = fn()
        dt = round(time.perf_counter() - t0, 2)
        report["steps"][name] = {"status": "PASS", "seconds": dt}
        print(f"PASS  {name:<30} {dt:6.2f}s")
        return out
    except Exception as exc:
        dt = round(time.perf_counter() - t0, 2)
        msg = f"{type(exc).__name__}: {str(exc)[:300]}"
        report["steps"][name] = {"status": "FAIL", "seconds": dt, "error": msg}
        print(f"FAIL  {name:<30} {dt:6.2f}s  {msg}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=str, default=None, help="Path to a real policy PDF/PNG/JPG.")
    args = parser.parse_args()

    load_env()
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not key:
        print("BLOCKED: SARVAM_API_KEY missing. Set it in .env or environment and re-run.")
        return 2

    OUT_DIR.mkdir(exist_ok=True)
    if args.pdf:
        pdf_path = Path(args.pdf)
        if not pdf_path.exists():
            print(f"ERROR: file not found: {pdf_path}")
            return 2
    else:
        from scripts.make_sample_pdf import main as make_pdf

        pdf_path = make_pdf()

    client = SarvamAI(api_subscription_key=key)
    report: dict[str, Any] = {"pdf": str(pdf_path), "steps": {}, "bulbul_10_langs": {}}
    parsed_text = ""

    # 1. Document AI parse -> poll -> download markdown
    def do_doc_ai() -> str:
        nonlocal parsed_text
        with open(pdf_path, "rb") as f:
            job = client.doc_ai.parse(
                file=[f],
                output_format="md",
                content_type="printed",
            )
        job_id = job.job_id
        print(f"      job_id={job_id} initial_status={job.status}")
        deadline = time.time() + 120
        status = job.status
        while status not in ("completed", "partially_completed", "failed", "rejected"):
            if time.time() > deadline:
                raise TimeoutError(f"Doc AI job {job_id} timed out at status={status}")
            time.sleep(2.5)
            st = client.doc_ai.get_status(job_id)
            status = st.status
            print(f"      poll status={status}")
        if status in ("failed", "rejected"):
            raise RuntimeError(f"Doc AI job {job_id} ended with status={status}")

        dl = client.doc_ai.get_download_url(job_id)
        resp = httpx.request(dl.method, dl.url, headers=dl.headers or {}, timeout=60)
        resp.raise_for_status()
        with zipfile.ZipFile(BytesIO(resp.content)) as zf:
            names = zf.namelist()
            print(f"      zip entries={names}")
            md_files = [n for n in names if n.endswith(".md")]
            target = md_files[0] if md_files else names[0]
            text = zf.read(target).decode("utf-8", errors="replace")
        (OUT_DIR / "doc_ai_output.md").write_text(text)
        parsed_text = text
        snippet = text.replace("\n", " ")[:240]
        print(f"      extracted_chars={len(text)} preview={snippet}")
        report["doc_ai_chars"] = len(text)
        return text

    run_step(report, "doc_ai.parse", do_doc_ai)

    # Fallback text only if doc_ai failed, so Prism/105B reachability can still be checked
    probe_text = parsed_text or (
        "LIC's New Endowment Plan 914 (Participating). Basic Sum Assured: Rs. 10,00,000. "
        "Policy Term: 20 Years. Premium Paying Term: 20 Years. Annual Premium: Rs. 50,000. "
        "Vested Bonus: Rs. 4,00,000. Guaranteed Additions: Rs. 0. FAB eligible at maturity."
    )

    # 2. Sarvam Prism (decisions.create)
    def do_prism() -> Any:
        r = client.decisions.create(
            model="sarvam-prism",
            state=probe_text[:4000],
            questions={
                "policy_type": {
                    "type": "choice",
                    "instructions": "Classify this Indian life insurance policy document.",
                    "criteria": {
                        "endowment": "Traditional participating/non-participating endowment savings policy",
                        "money_back": "Policy with periodic survival benefit payouts during the term",
                        "ulip": "Unit Linked Insurance Plan with fund value and market risk",
                        "unsupported": "Term, annuity, health, or non-policy document",
                    },
                },
                "is_participating": {
                    "type": "noul",
                    "instructions": "Does this policy earn simple reversionary bonuses (with-profits / participating)?",
                    "criteria": {"true": "Participating / with-profits policy", "false": "Non-participating"},
                },
                "has_guaranteed_additions": {
                    "type": "noul",
                    "instructions": "Does the schedule show positive Guaranteed Additions (> 0)?",
                    "criteria": {"true": "Guaranteed additions > 0", "false": "Zero or not applicable"},
                },
                "confidence": {
                    "type": "score",
                    "instructions": "How complete and readable are the extracted policy fields?",
                    "criteria": ["unreadable", "partial", "mostly complete", "complete"],
                },
            },
        )
        print(f"      prism model={r.model} answers={ {k: v.model_dump() for k, v in r.answers.items()} }")
        report["prism_answers"] = {k: v.model_dump() for k, v in r.answers.items()}
        return r

    run_step(report, "prism.decisions.create", do_prism)

    # 3. Sarvam 105B structured extraction probe
    def do_105b() -> Any:
        r = client.chat.completions(
            model="sarvam-105b",
            temperature=0.0,
            max_tokens=2500,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract Indian life insurance schedule fields as strict JSON with keys: "
                        "plan_name, basic_sum_assured, policy_term_years, premium_paying_term_years, "
                        "premium_amount, premium_frequency, accrued_bonus, guaranteed_additions. "
                        "Return JSON only."
                    ),
                },
                {"role": "user", "content": probe_text[:4000]},
            ],
        )
        content = r.choices[0].message.content or ""
        print(f"      105b={content.replace(chr(10), ' ')[:260]}")
        report["chat_105b_preview"] = content[:500]
        return content

    run_step(report, "sarvam-105b chat", do_105b)

    # 4. Mayura translate probe
    translations: dict[str, str] = {}

    def do_mayura() -> str:
        r = client.text.translate(
            input=SAMPLE_VERDICT_EN,
            source_language_code="en-IN",
            target_language_code="hi-IN",
            model="mayura:v1",
            mode="modern-colloquial",
        )
        txt = r.translated_text
        print(f"      mayura hi-IN={txt}")
        translations["hi-IN"] = txt
        return txt

    run_step(report, "mayura.translate (hi-IN)", do_mayura)

    # 5. Bulbul v4-flash across all 10 Indian languages
    hi_wav = OUT_DIR / "bulbul_hi-IN.wav"
    for lang, speaker in LANG_SPEAKERS.items():
        # Use Mayura translation when available so each language gets native script text.
        text_for_lang = translations.get(lang)
        if not text_for_lang:
            try:
                tr = client.text.translate(
                    input=SAMPLE_VERDICT_EN,
                    source_language_code="en-IN",
                    target_language_code=lang,
                    model="mayura:v1",
                    mode="modern-colloquial",
                )
                text_for_lang = tr.translated_text
                translations[lang] = text_for_lang
            except Exception as exc:
                text_for_lang = SAMPLE_VERDICT_EN
                report["bulbul_10_langs"][lang] = {"mayura_error": f"{type(exc).__name__}: {str(exc)[:180]}"}

        def _make_tts_fn(lc: str, spk: str | None, txt: str):
            def _call() -> int:
                kwargs: dict[str, Any] = {
                    "text": txt,
                    "language_code": lc,
                    "model": "bulbul:v4-flash",
                }
                if spk:
                    kwargs["speaker"] = spk
                res = client.text_to_speech.convert(**kwargs)
                audio_b64 = res.audios[0]
                raw = base64.b64decode(audio_b64)
                out_wav = OUT_DIR / f"bulbul_{lc}.wav"
                out_wav.write_bytes(raw)
                report["bulbul_10_langs"].setdefault(lc, {}).update(
                    {"status": "PASS", "speaker": spk or "<default>", "bytes": len(raw)}
                )
                return len(raw)

            return _call

        res = run_step(report, f"bulbul:v4-flash {lang}", _make_tts_fn(lang, speaker, text_for_lang))
        if res is None:
            report["bulbul_10_langs"].setdefault(lang, {}).update(
                {"status": "FAIL", "speaker": speaker or "<default>"}
            )

    # 6. Saaras v4 transcribe probe using the Hindi WAV from Bulbul
    def do_saaras() -> str:
        if not hi_wav.exists():
            raise FileNotFoundError("Hindi WAV missing (Bulbul hi-IN failed)")
        with open(hi_wav, "rb") as f:
            r = client.speech_to_text.transcribe(
                file=f,
                model="saaras:v4",
                mode="codemix",
                language_code="hi-IN",
            )
        print(f"      saaras transcript={r.transcript}")
        report["saaras_transcript"] = r.transcript
        return r.transcript

    run_step(report, "saaras:v4 transcribe", do_saaras)

    # Save report
    report_path = OUT_DIR / "p1_smoke_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nSaved report -> {report_path}")

    core_ok = all(
        report["steps"].get(k, {}).get("status") == "PASS"
        for k in ["doc_ai.parse", "prism.decisions.create", "sarvam-105b chat"]
    )
    print(f"VERDICT: {'GO' if core_ok else 'NEEDS_REVIEW / CHECK_FAILURES'}")
    return 0 if core_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
