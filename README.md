# Policy X-ray

**See what your Indian life-insurance policy actually earns — in ~20 seconds and your own language.**

Built for the **Sarvam Year-End Hackathon 2026** (Track: **Save More Money**).

- **Live Demo:** _Deploy ready (`Dockerfile` + `render.yaml`) — connect `ansonboby/policy-xray` on Render free tier or Hugging Face Spaces Docker and paste the live URL here._
- **Demo Video:** _Pending Phase 4 recording (60s walkthrough)_

---

## Why Policy X-ray

Every Indian household with a traditional LIC endowment / money-back policy or a ULIP wonders whether it's really earning 4–5%. **Policy X-ray** takes a policy PDF or phone photo, extracts the schedule, lets you verify every number against its verbatim source line, runs **deterministic pure-Python math (zero LLM arithmetic)**, and delivers an auditable 3-way verdict (**Continue**, **Make Paid-up**, **Surrender & Reinvest**) with a spoken voice verdict and shareable PNG/PDF report card.

### Key Guardrails
- **Three bonus scenarios, never one:** Guaranteed floor, Base estimate (default ₹45/₹1,000 SA/yr, editable 40–60, cited), and Upside case.
- **No naive "surrender it" advice:** Evaluates Continue vs Paid-up vs Surrender & Reinvest **apples-to-apples at maturity** (reinvesting saved future premiums) and reports the exact **break-even reinvestment rate**.
- **Honest year-0 illustrations:** When `elapsed_years == 0` and `surrender_value` is absent, shows full-term XIRR and prompts the user to enter their completed years and surrender value from the LIC app.
- **Surrender value is an editable input**, never silently invented.
- **Zero LLM math:** Every rupee, percentage, and GST disclaimer comes from `finance/engine.py`.

---

## Supported Languages (10 Indian Languages + English)

| Code | Language | Native | Verdict Labels (Mayura) | Voice Verdict (Bulbul v4-flash) |
|---|---|---|---|---|
| `en` | English | English | ✓ | ✓ |
| `hi` | Hindi | हिन्दी | ✓ | ✓ (`shubh_hi_customer`) |
| `bn` | Bengali | বাংলা | ✓ | ✓ (`arnab_bn_conversation`) |
| `gu` | Gujarati | ગુજરાતી | ✓ | ✓ (`pooja_gu_customer`) |
| `kn` | Kannada | ಕನ್ನಡ | ✓ | ✓ (`chaitra_kn_conversation`) |
| `ml` | Malayalam | മലയാളം | ✓ | ✓ (default v4 speaker) |
| `mr` | Marathi | मराठी | ✓ | ✓ (`ritu_mr_insurance`) |
| `od` | Odia | ଓଡ଼ିଆ | ✓ | ✓ (default v4 speaker) |
| `pa` | Punjabi | ਪੰਜਾਬੀ | ✓ | ✓ (`jaspal_pa_banking`) |
| `ta` | Tamil | தமிழ் | ✓ | ✓ (`gokul_ta_narration`) |
| `te` | Telugu | తెలుగు | ✓ | ✓ (`kavitha_te_conversation`) |

All 10 Indian languages verified **10/10 PASS** on `bulbul:v4-flash` (`0.99–1.47s` per call).

---

## Sarvam AI Stack (6 Real Repo Integrations)

| Product | Model / Endpoint | Code Location | Role |
|---|---|---|---|
| **Document AI** | `doc_ai.parse` (async poll → ZIP markdown) | [`sarvam/parse.py:94`](sarvam/parse.py#L94) | Extracts text & HTML tables from multi-page PDF/photo schedules |
| **Sarvam Prism** | `sarvam-prism` (`decisions.create`) | [`sarvam/extract.py:64`](sarvam/extract.py#L64) | Classifies policy type (`endowment`/`money_back`/`ulip`/`unsupported`), participating flag, GA, FAB, readability |
| **Sarvam 105B** | `sarvam-105b` (JSON mode) & `sarvam-105b-conversations` | [`sarvam/extract.py:17`](sarvam/extract.py#L17), [`sarvam/qa.py:16`](sarvam/qa.py#L16) | Structures markdown into Pydantic `PolicySchema` + grounded "Ask aloud" answers |
| **Mayura** | `mayura:v1` (`text.translate`) | [`sarvam/i18n.py:115`](sarvam/i18n.py#L115) | Translates verdict labels & explanations across all 10 Indian languages (disk-cached) |
| **Bulbul v4** | `bulbul:v4-flash` (`text_to_speech.convert`) | [`sarvam/voice.py:14`](sarvam/voice.py#L14) | Generates ~20-second spoken verdicts & Q&A replies across 10 Indian languages (disk-cached) |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`) | [`sarvam/qa.py:15`](sarvam/qa.py#L15) | Transcribes spoken mic follow-up questions in code-mixed Indian languages |

---

## Architecture

```text
Upload PDF / Camera Photo (390x844 mobile-first PWA)
        │
        ▼
  SHA-256 Cache (`cache/`)  ──hit──► ~1 ms (0 API calls)
        │ miss
        ▼
  Document AI (`doc_ai.parse` async poll → markdown/HTML tables)
        │
        ▼
  Sarvam Prism (`decisions.create`: type · participating · GA · FAB · readability)
        │
        ▼
  Sarvam 105B (`json_object` → Pydantic `PolicySchema` + snippet check + repair retry)
        │
        ▼
  Verify Screen (editable fields · source snippets · amber review flags · bonus/SV sliders)
        │
        ▼
  `finance/engine.py` (pure Python: XIRR · 3 bonus scenarios · 3-way maturity · break-even)
        │
        ├──► Mayura + Bulbul v4-flash (10 Indian languages, cached audio)
        ├──► Ask Aloud (Saaras v4 codemix → 105B grounded → Bulbul reply)
        └──► Report Card PNG / Print PDF / "Questions for Your Agent"
```

---

## Local Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # add your SARVAM_API_KEY
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` (works without an API key for the **3 instant pre-cached samples** and pure-Python calculator; live uploads, voice, and Ask Aloud use `SARVAM_API_KEY`).

### Run Tests & CLI Pipeline

```bash
# Unit + API tests (20 tests, zero API calls)
.venv/bin/python -m pytest -v

# CLI extraction demo (first run calls Sarvam, second hits SHA-256 cache)
.venv/bin/python -m sarvam.pipeline path/to/policy.pdf
```

### Deploy (Env-Var Secrets Only)

- **Render Free Tier:** Connect `ansonboby/policy-xray` as a Blueprint (`render.yaml` included) and set `SARVAM_API_KEY` in Render dashboard env vars.
- **Hugging Face Spaces (Docker):** Push/link repo using the included `Dockerfile` (`$PORT` auto-detected) and add `SARVAM_API_KEY` as a Space Secret.

Never commit `.env`, `cache/`, or real user policy PDFs (all gitignored).

---

## Early Measured Numbers (P1 & P2)

| Metric | Value | Notes |
|---|---|---|
| Synthetic LIC 914 (1p PDF) | **3.89s** parse, **0.17s** Prism, **0.44s** 105B | 12/12 exact fields |
| Real LIC Jeevan Lakshya BI (4p, 17.8k chars) | **22.12s** cold (`parse` 20.2s, `classify` 0.19s, `extract` 1.71s) | **0.0010s** warm cache hit |
| Real LIC Jeevan Labh BI (4p, 16.7k chars) | **17.82s** cold (`parse` 15.8s, `classify` 0.17s, `extract` 1.87s) | Exact base premium excl. GST & riders |
| Bulbul v4-flash (10 Indian langs) | **0.99–1.47s** | 10/10 valid WAVs (339–441 KB) |
| Saaras v4 codemix STT | **0.77s** | Exact Hindi round-trip |

---

## Assumptions & Disclaimer

- **Bonus rate default:** `₹45 per ₹1,000 SA/yr` (editable `30–65`, default guidance `40–60`). Illustrative midpoint — verify against LIC's published bonus declarations for your plan number and term.
- **Benchmarks:** Bank FD `7.0%`, Nifty 50 SIP `12.0%`, reinvestment rate `7.0%` (all editable).
- **Disclaimer:** Educational analysis only — not personalized financial or insurance advice. Final Additional Bonus (FAB) applies only at maturity or death claim; mid-term estimates are floors. Always verify exact surrender value and vested bonuses with your insurer before acting.
