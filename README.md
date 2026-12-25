# Policy X-ray

**See what your Indian life-insurance policy actually earns — in ~20 seconds and your own language.**

Built for the **Sarvam Year-End Hackathon 2026** (Track: **Save More Money**).

- **Live demo:** https://policy-xray.vercel.app
- **Demo video:** https://github.com/ansonboby/policy-xray/blob/main/docs/demo.mp4 ([script & shot list](docs/DEMO-SCRIPT.md), local preview: [`docs/demo.mp4`](docs/demo.mp4))

---

## Screenshots

| Desktop Landing (`1440×900`) | Mobile Landing (`390×844`) |
| :---: | :---: |
| ![Policy X-ray Desktop Landing](docs/screenshots/landing-desktop.png) | ![Policy X-ray Mobile Landing](docs/screenshots/landing-mobile.png) |

| Verdict — English (`390×844`) | Verdict — Hindi (`390×844`) | Verdict — Tamil (`390×844`) |
| :---: | :---: | :---: |
| ![English Verdict](docs/screenshots/verdict-en-mobile.png) | ![Hindi Verdict](docs/screenshots/verdict-hi-mobile.png) | ![Tamil Verdict](docs/screenshots/verdict-ta-mobile.png) |

---

## Why Policy X-ray

Every Indian household with a traditional LIC endowment / money-back policy or a ULIP suspects it earns 4–5%, yet nobody has the actual number. **Policy X-ray** takes a policy schedule PDF or phone photo, extracts fields with verbatim source links, lets you review & edit before computing, runs **deterministic pure-Python math (zero LLM arithmetic)**, and presents:

1. **One unmistakable headline figure** on a dark-ink X-ray film band (base maturity + full-term XIRR).
2. **Three bonus scenarios, never one:** Guaranteed floor, Base estimate (default ₹45/₹1,000 SA/yr, editable, cited), and Upside case.
3. **3-way decision at maturity (apples-to-apples):** Continue vs Make Paid-up vs Surrender & Reinvest (including future value of saved premiums) + exact **break-even reinvestment rate**.
4. **Honest year-0 illustrations:** Never says *"on your surrender value"* when `elapsed_years == 0` and `surrender_value` is null; shows full-term XIRR and prompts for LIC app surrender value.
5. **10 Indian languages + voice:** Curated native-script finance term tables + static sentence templates (zero LLM/Mayura mistranslation of finance terms) + Bulbul v4-flash audio + Saaras v4 "Ask aloud" Q&A + downloadable PNG report card.

---

## Supported Languages (10 Indian Languages + English)

Every verdict label and verdict sentence uses **curated native-script terminology** (`samples/i18n/labels_*.json` + static templates in `sarvam/i18n.py`). Only standard finance acronyms (`XIRR`, `FD`, `SIP`, `LIC`, `ULIP`, `SA`, `FAB`, `Nifty`) stay Latin. Enforced by automated pytest checks.

| Code | Language | Native | Native Term Table & Static Template | Bulbul v4-flash Voice |
|---|---|---|---|---|
| `en` | English | English | ✓ | ✓ (`shubh_enhi_ads`) |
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

---

## Sarvam AI Stack (6 Real Repo Integrations)

Only products actually called in this repo are listed below (zero unverified checkboxes).

| Product | Model / Endpoint | Exact Code Reference | Role |
|---|---|---|---|
| **Document AI** | `doc_ai.parse` (async poll → ZIP markdown) | [`sarvam/parse.py:94`](sarvam/parse.py#L94) | Parses digital & photographed PDF/JPG/PNG policy schedules into text/HTML tables |
| **Sarvam Prism** | `sarvam-prism` (`decisions.create`) | [`sarvam/extract.py:64`](sarvam/extract.py#L64) | Classifies policy type (`endowment` / `money_back` / `ulip` / `unsupported`), participating flag, GA, FAB, readability |
| **Sarvam 105B** | `sarvam-105b` (JSON mode) & `sarvam-105b-conversations` | [`sarvam/extract.py:17`](sarvam/extract.py#L17), [`sarvam/qa.py:16`](sarvam/qa.py#L16) | Structures markdown into Pydantic `PolicySchema` + grounded "Ask aloud" answers |
| **Mayura** | `mayura:v1` (`text.translate`) | [`sarvam/i18n.py:300`](sarvam/i18n.py#L300) | Translates freeform "Ask aloud" Q&A responses across Indian languages (verdict terms/summaries use curated native templates) |
| **Bulbul v4** | `bulbul:v4-flash` (`text_to_speech.convert`) | [`sarvam/voice.py:17`](sarvam/voice.py#L17) | Synthesizes ~20s spoken verdicts & Q&A replies across all 10 Indian languages (disk-cached) |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`) | [`sarvam/qa.py:15`](sarvam/qa.py#L15) | Transcribes spoken mic questions in code-mixed Indian languages |

---

## Architecture

```text
Mobile-first PWA (390x844 & 1440x900, single index.html, no Node build)
        │  Camera photo / PDF / 3 instant pre-warmed samples
        ▼
  SHA-256 Cache (cache/) ──hit──► ~1 ms (0 API calls)
        │ miss
        ▼
  Document AI (doc_ai.parse async poll → markdown/HTML tables)
        │
        ▼
  Sarvam Prism (decisions.create: type · participating · GA · FAB · readability)
        │
        ▼
  Sarvam 105B (json_object → Pydantic PolicySchema + verbatim snippet check + repair retry)
        │
        ▼
  Verify Screen (editable fields · amber review flags · verbatim source lines · bonus/SV sliders)
        │
        ▼
  finance/engine.py (pure Python: XIRR · 3 scenarios · 3-way maturity · break-even)
        │
        ├──► Curated 10-Language Verdict Tables + Static Templates (0 API calls)
        ├──► Bulbul v4-flash Voice Verdict (10 Indian languages, disk-cached WAV)
        ├──► Ask Aloud (Saaras v4 codemix → 105B grounded → Mayura → Bulbul reply)
        └──► Offline 1080×1350 PNG Report Card · Print/PDF · Agent Questions Sheet
```

---

## Local Setup & Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # paste your SARVAM_API_KEY (never committed)
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000`. The **3 pre-cached samples**, **10-language curated labels**, and **pure-Python calculator** all work immediately **with zero API key**. Live uploads, voice verdicts, and Ask Aloud read `SARVAM_API_KEY` from env/`.env`.

```bash
# Run all 21 unit + API + native-script i18n tests (0 API calls)
.venv/bin/python -m pytest -v

# Run CLI extraction pipeline on any policy PDF/image
.venv/bin/python -m sarvam.pipeline path/to/policy.pdf
```

### Deploy (Env-Var Secrets Only)

- **Render free tier:** Connect `ansonboby/policy-xray` as a Blueprint ([`render.yaml`](render.yaml)) and set `SARVAM_API_KEY` in the dashboard.
- **Hugging Face Spaces (Docker):** Create a Docker Space from this repo ([`Dockerfile`](Dockerfile) auto-reads `$PORT`) and set `SARVAM_API_KEY` as a Space Secret.
- **Security:** `.env`, `cache/`, `smoke_out/`, and `local_docs/` are all gitignored and excluded via [`.dockerignore`](.dockerignore). Local container verification confirmed **`NO .env IN IMAGE`**.
- **Cold-start note:** On Render free tier, idle containers spin down and take ~20–40s on the first wake-up request; pre-warmed samples and 10-language term tables load instantly once awake.

---

## Measured Numbers & Honest Accuracy Evaluation (`n = 4`)

| Document | Type | Cold Total | Parse (Doc AI) | Prism | 105B | Warm Cache | Field Accuracy (Honest Report) |
|---|---|---:|---:|---:|---:|---:|---|
| Synthetic LIC 914 | 1p digital PDF | **5.39s** | 3.89s | 0.17s | 0.44s | — | **12/12 exact** |
| Real LIC Jeevan Lakshya (733) | 4p official BI PDF | **22.12s** | 20.21s | 0.19s | 1.71s | **0.0010s** | Core fields exact (`SA=3L`, `term=21`, `PPT=18`, `₹4,376/qtr` excl. GST/rider); 11/11 table snippets kept |
| Real LIC Jeevan Labh (736) | 4p official BI PDF | **17.82s** | 15.78s | 0.17s | 1.87s | — | Core fields exact (`SA=5L`, `term=25`, `PPT=16`, `₹6,144/qtr` excl. GST/rider) |
| *Simulated* phone photo of Lakshya p1 | Tilted (`+1.8°`), blurred, q65 JPEG | **9.51s** | 7.14s | 0.58s | 1.79s | — | **5/8 core fields exact** — errors disclosed below |

### Voice & STT Latency

| Check | Cold | Warm Cache Hit | Result |
|---|---:|---:|---|
| Bulbul v4-flash (all 10 Indian langs) | **0.99–1.47s** | — | **10/10 valid WAVs** (339–441 KB short clip) |
| `/api/voice` full Hindi verdict | **4.19s** | **0.0090s (9 ms)** | 1.08 MB valid WAV |
| `/api/ask` grounded 105B + Bulbul reply | **2.43s** | — | Exact deterministic figures quoted |
| Saaras v4 `codemix` STT | **0.77s** | — | Exact Hindi round-trip |

### Honest Failure Analysis on the Tilted/Blurred Phone Photo (`photo_scanned_lakshya.jpg`)
On the degraded single-page JPEG (simulated from page 1 of `lic_jeevan_lakshya_bi.pdf`, rotated `+1.8°`, mild blur, JPEG q65, gitignored locally), **3 core fields drifted**:
1. **`basic_sum_assured`** read as `330000` (Death SA) instead of `300000` (Basic SA).
2. **`premium_paying_term_years`** fell back to `21` instead of `18` (blurred PPT cell).
3. **`participating`** flipped to `false` (Prism `0.125` vs `0.940` on the full 4-page PDF), dropping projected XIRR to `-1.0%/yr` until corrected.

*(Also `policy_number` read the UIN with one OCR slip: `512N29/V03` vs `512N297V03`.)*

**Why this matters:** Digital multi-page PDFs extract cleanly out of the box, while messy phone photos can drift on dense LIC tables — which is why Policy X-ray makes the **editable Verify screen with source snippets** mandatory before showing a verdict, never a blind black-box answer.

---

## Assumptions & Disclaimer

### Worked example (LIC 914) assumptions

Under the pre-cached LIC New Endowment (914) sample inputs (`₹10L` basic SA, `20y` term / `20y` PPT, `₹50k/yr` annual premium, `10` years paid, `₹4L*` vested bonus, `₹3.5L*` surrender value, `₹45/₹1,000 SA/yr` future bonus, FAB at maturity, no tax/riders):

```text
IRR([-₹3.5L at t0, -₹50k at t0..9, +₹18.5L at t10]) = 10.49%
```

This **10.49%** figure is the **incremental return on surrender value plus remaining premiums** under those specific inputs — **not a universal LIC 914 rate**. (*Vested bonus and surrender value are editable/estimated inputs.)

- **Bonus rate default:** `₹45 per ₹1,000 SA/yr` (editable `30–65`, suggested range `40–60`). Illustrative midpoint of typical participating endowment bonus declarations — verify against LIC's published bonus history for your exact plan number and term.
- **Benchmarks:** Bank FD `7.0%`, Nifty 50 SIP `12.0%`, reinvestment rate `7.0%` (all editable).
- **Surrender value:** Explicit user-editable input (never silently guessed in the final verdict).
- **Disclaimer:** Educational analysis only — not personalized financial or insurance advice. Final Additional Bonus (FAB) applies only at maturity or death claim; mid-term estimates are floors and not guaranteed. Always verify exact figures with your insurer before acting.
