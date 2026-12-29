# Policy X-ray

**Should you keep paying this LIC policy?** Compare **Continue**, **Make Paid-up**, and **Surrender & Reinvest in an FD** at maturity — with real XIRR, break-even rate, and every assumption shown, plus a voice verdict in 10 Indian languages.

**Built for the Sarvam Year-End Hackathon 2026 · Track: Save More Money (Resolution 03).** For a 2-year-old LIC 914 policy, making it paid-up stops **₹9,00,000** in future premiums and still leaves **₹1,08,948 more at maturity** than continuing — unless you can beat 6.90%/yr elsewhere.

[![Live demo](https://img.shields.io/badge/live-policy--xray.vercel.app-1B1C4B?style=flat-square)](https://policy-xray.vercel.app)
[![2-min demo](https://img.shields.io/badge/demo-2--min_judge_demo-C8102E?style=flat-square)](docs/demo.mp4)
[![Tests](https://img.shields.io/badge/tests-29_passing-0B3A2F?style=flat-square)](#local-setup--tests)
[![Sarvam products](https://img.shields.io/badge/Sarvam-9_real_integrations-0B3A2F?style=flat-square)](#sarvam-ai-stack-9-real-repo-integrations)
[![Languages](https://img.shields.io/badge/languages-10_Indian_%2B_English-8196F8?style=flat-square)](#supported-languages-10-indian-languages--english)

- **Live demo:** https://policy-xray.vercel.app
- **Instant 30-second sample:** [Year 2 — make it paid-up, +₹1,08,948](https://policy-xray.vercel.app/?sample=lic_endowment_914_year2&view=verdict)
- **Demo video (2-min judge demo, 1080p, HyperFrames):** https://github.com/ansonboby/policy-xray/blob/main/docs/demo.mp4 ([44s beat sheet](docs/DEMO-SCRIPT.md), local preview: [`docs/demo.mp4`](docs/demo.mp4))
- **44s launch trailer:** [`docs/trailer-44s.mp4`](docs/trailer-44s.mp4) · **Hindi dub (Content Studio):** [`docs/demo-hi.mp4`](docs/demo-hi.mp4)

[![▶ 2-min Demo — Year 2 LIC 914: making it paid-up leaves ₹1,08,948 more at maturity](docs/screenshots/film-poster-year2.png)](docs/demo.mp4)

## Proof at a glance

- **9 Sarvam products**, each wired to a real job (no checkbox integrations)
- **Zero LLM arithmetic** — pure Python computes XIRR, break-even, and the 3-way maturity ledger
- **10 Indian languages + English** — native-script finance labels, Bulbul verdict audio, Dictate/Saaras voice questions, Mayura translations
- **4 instant pre-cached samples** (no login, no API key); own policy upload runs Document AI → Prism → 105B with source citations
- **29 pytest tests** passing, including XIRR and API contract checks
- **Honest limits** — bonus/surrender/FAB are editable estimates; no tax/GST/riders; term and health plans unsupported

## Judge walkthrough (60 seconds)

1. Open [policy-xray.vercel.app](https://policy-xray.vercel.app).
2. Click **Try a sample** to load the **Year-2 switch-wins policy** (`lic_endowment_914_year2`, `0` API calls): making it paid-up stops **₹9,00,000** of future premiums and leaves **₹1,08,948 more at maturity** (Paid-up ₹20.09L vs Continue ₹19.00L, break-even 6.90%).
3. Read the winner callout directly above the summary, XIRR, 3-way maturity ledger, and assumptions footer.
4. Open the **Year 10 Continue sample** (or [`?sample=lic_endowment_914&view=verdict`](https://policy-xray.vercel.app/?sample=lic_endowment_914&view=verdict)) to compare against a later-stage policy where continuing leads (**Continue ₹18.50L · Paid-up ₹16.39L · Surrender + FD ₹14.28L · break-even 10.5%**).
5. Switch the language selector (e.g. Hindi or Tamil) and click **Play verdict** to hear the Bulbul v4-flash summary.
6. Click **Report card** for a 1080×1350 PNG or **Questions for agent** for a printable sheet of exact figures to confirm with your LIC agent (surrender value, accrued bonus, FAB).
7. Upload your own policy PDF or phone photo (runs synchronously in `bom1`: cold 1-page sample ~5s, real 4-page LIC PDF ~22s, pre-cached samples instant; **4 MB** browser upload guard).

---

## Screenshots

| Desktop Landing (`1440×900`) | Mobile Landing (`390×844`) |
| :---: | :---: |
| ![Policy X-ray Desktop Landing](docs/screenshots/landing-desktop.png) | ![Policy X-ray Mobile Landing](docs/screenshots/landing-mobile.png) |

| Verdict — English (`390×844`) | Verdict — Hindi (`390×844`) | Verdict — Tamil (`390×844`) |
| :---: | :---: | :---: |
| ![English Verdict](docs/screenshots/verdict-en-mobile.png) | ![Hindi Verdict](docs/screenshots/verdict-hi-mobile.png) | ![Tamil Verdict](docs/screenshots/verdict-ta-mobile.png) |

| Year 2 — Switch Wins (`390×844`) |
| :---: |
| ![Year 2 Switch-Wins Verdict](docs/screenshots/verdict-year2-mobile.png) |

---

## The problem

Most Indian households pay LIC or traditional endowment premiums for years without knowing their real annualized return (XIRR) or whether stopping future premiums leaves them with more at maturity. For a 2-year-old LIC 914 policy, making it paid-up leaves ₹1,08,948 more at maturity than continuing — unless you can beat 6.9%/yr elsewhere.

## Privacy

Uploaded policy PDFs and photos are sent to Sarvam AI APIs solely for parsing and extraction. Parsed results are cached by SHA-256 hash under ephemeral `/tmp` on Vercel for the life of the serverless instance. There is no login, no database, and no analytics.

## Why Policy X-ray

Policy X-ray is a return calculator, not a clause highlighter: it does not summarise fine print — it computes the rupee outcome of keeping, making paid-up, or surrendering your policy. Every Indian household with a traditional LIC endowment / money-back policy or a ULIP suspects it earns 4–5%, yet nobody has the actual number. **Policy X-ray** takes a policy schedule PDF or phone photo, extracts fields with verbatim source links, lets you review & edit before computing, runs **deterministic pure-Python math (zero LLM arithmetic)**, and presents:

1. **One unmistakable headline figure** on a dark-ink X-ray film band (base maturity + full-term XIRR).
2. **Three bonus scenarios, never one:** Guaranteed floor, Base estimate (default ₹45/₹1,000 SA/yr, editable, cited), and Upside case.
3. **3-way decision at maturity (apples-to-apples):** Continue vs Make Paid-up vs Surrender & Reinvest (including future value of saved premiums) + exact **break-even reinvestment rate**.
4. **Honest year-0 illustrations:** Never says *"on your surrender value"* when `elapsed_years == 0` and `surrender_value` is null; shows full-term XIRR and prompts for LIC app surrender value.
5. **10 Indian languages + voice:** Curated native-script finance term tables + static sentence templates (zero LLM/Mayura mistranslation of finance terms) + Bulbul v4-flash audio + Dictate "Ask aloud" Q&A (Saaras v4 fallback, insurance-term vocabulary) with a Token Factory (`glm5.3-flash`) fallback if Sarvam 105B is unavailable.
6. **Two take-away artifacts:** a 1080×1350 PNG report card and a printable **Questions for agent** sheet (exact figures to confirm with your LIC agent before acting).

## Who this is for

- You already pay into an LIC endowment, money-back, or ULIP policy in its second year or later and want to know what it actually earns.
- You are choosing between continuing, stopping premiums (paid-up), or surrendering and reinvesting yourself.
- You want a plain-language second opinion on the policy document, in your language.

### When not to use it

- New policies or illustrations in year 0: only full-term XIRR is shown; there is no mid-term 3-way decision yet.
- Term, pension/annuity, and health policies: no maturity or cash value to compare, so they are rejected with a clear message.
- No policy document or app figures (completed years, surrender value): there is nothing to extract from.

## What's not included

Tax effects, GST, riders, and policy loans are excluded. Paid-up future-bonus and FAB continuation toggles default **OFF** (conservative in favor of continuing). Surrender value and bonus rate are editable estimates — always verify exact figures with your insurer before acting.

## Honest limits

- Exported report card PNG is English-only; the on-screen verdict, spoken verdict and assumptions footer are localized in all 10 Indian languages.
- Landing and verify screens are English-only; only verdict content localizes.
- A cold upload of a real multi-page policy PDF took ~22s in our benchmark (synthetic 1-page sample ~5s); Document AI latency can vary, and the 4 pre-cached samples are instant.
- Follow-up Q&A answers are LLM-phrased from the computed figures; the verdict, rupee math and spoken verdict never use an LLM.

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

## Sarvam AI Stack (9 Real Repo Integrations)

Only products actually called in this repo are listed below (zero unverified checkboxes).

| Product | Model / Endpoint | Exact Code Reference | Role |
|---|---|---|---|
| **Document AI** | `doc_ai.parse` (async poll → ZIP markdown) | [`sarvam/parse.py:94`](sarvam/parse.py#L94) | Parses digital & photographed PDF/JPG/PNG policy schedules into text/HTML tables |
| **Sarvam Prism** | `sarvam-prism` (`decisions.create`) | [`sarvam/extract.py:64`](sarvam/extract.py#L64) | Classifies policy type (`endowment` / `money_back` / `ulip` / `unsupported`), participating flag, GA, FAB, readability |
| **Sarvam 105B** | `sarvam-105b` (JSON mode) & `sarvam-105b-conversations` | [`sarvam/extract.py:17`](sarvam/extract.py#L17), [`sarvam/qa.py:160`](sarvam/qa.py#L160) | Structures markdown into Pydantic `PolicySchema` + grounded "Ask aloud" answers |
| **Mayura** | `mayura:v1` (`text.translate`) | [`sarvam/i18n.py:300`](sarvam/i18n.py#L300) | Translates freeform "Ask aloud" Q&A responses across Indian languages (verdict terms/summaries use curated native templates) |
| **Bulbul v4** | `bulbul:v4-flash` (`text_to_speech.convert`) | [`sarvam/voice.py:17`](sarvam/voice.py#L17) | Synthesizes ~20s spoken verdicts & Q&A replies across all 10 Indian languages (disk-cached) |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`) | [`sarvam/qa.py:74`](sarvam/qa.py#L74) | Fallback transcription for spoken mic questions in code-mixed Indian languages |
| **Dictate** | `client.dictate.transcribe` (`dictate-v1`, clean style, insurance-term vocabulary) | [`sarvam/qa.py:59`](sarvam/qa.py#L59) | Primary transcription for "Ask aloud": 30s voice questions → punctuated text, correctly spelling LIC terms (`surrender value`, `paid-up`, `FAB`, `XIRR`) |
| **Token Factory** | `POST /v2/chat/completions`, model `glm5.3-flash` | [`sarvam/qa.py:83`](sarvam/qa.py#L83) | Open-weight fallback for grounded "Ask aloud" answers when Sarvam 105B is unavailable (same JSON context, same no-new-math prompt) |
| **Content Studio** | `client.dubbing.create` / `upload` / `start` (`video` export, `hi-IN`) | [`scripts/dub_demo.py:22`](scripts/dub_demo.py#L22) | Dubs the 44s launch trailer into Hindi (`docs/demo-hi.mp4`) using the Content Studio dubbing pipeline |

---

## Architecture

```text
Mobile-first PWA (390x844 & 1440x900, single index.html, no Node build)
        │  Camera photo / PDF / 4 instant pre-warmed samples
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
        ├──► Ask Aloud (Dictate → 105B grounded, Token Factory fallback → Mayura → Bulbul reply)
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

Open `http://127.0.0.1:8000`. The **4 pre-cached samples**, **10-language curated labels**, and **pure-Python calculator** all work immediately **with zero API key**. Live uploads, voice verdicts, and Ask Aloud read `SARVAM_API_KEY` from env/`.env`.

```bash
# Run all 29 unit + API + native-script i18n tests (0 API calls)
.venv/bin/python -m pytest -v

# Run CLI extraction pipeline on any policy PDF/image
.venv/bin/python -m sarvam.pipeline path/to/policy.pdf
```

### Deploy (Vercel Production, Env-Var Secrets Only)

- **Live production (Vercel `bom1`, `maxDuration: 300`):** Deployed from [`vercel.json`](vercel.json) with `SARVAM_API_KEY` and `POLICY_XRAY_CACHE_DIR=/tmp/policy-xray-cache` set in Vercel environment variables:
  ```bash
  mise exec node@26.13.1 -- vercel deploy --prod --yes --scope baseplayer23893s-projects
  ```
- **Live upload behavior:** `POST /api/upload` runs **synchronously** inside the `bom1` function (preventing Vercel from throttling a background thread between poll requests) — **`4.45s` cold** (`4.93s` wall clock) on the sample LIC 914 PDF (`parse 2.50s`, `classify 0.16s`, `extract 1.79s`, `finance 0.0005s`). The browser preprocesses images (resize to ≤1800px JPEG q0.82, including HEIC decode fallback) and enforces a **4 MB** upload guard so requests stay under Vercel's 4.5 MB body cap; server-side `MAX_UPLOAD_BYTES` stays `15 MB` for self-hosted deployments.
- **Alternative self-hosting configs:** [`Dockerfile`](Dockerfile) and [`render.yaml`](render.yaml) are also included if you want to run your own container.
- **Security:** `.env`, `.env.local`, `.vercel/`, `cache/`, `smoke_out/`, and `local_docs/` are all gitignored and excluded via [`.vercelignore`](.vercelignore) / [`.dockerignore`](.dockerignore). Local container verification confirmed **`NO .env IN IMAGE`**.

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
