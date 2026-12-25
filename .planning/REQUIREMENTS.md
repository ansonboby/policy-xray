# Requirements: Policy X-ray

**Defined:** 2026-12-25
**Core Value:** Turn a messy, unreadable Indian life-insurance policy PDF/photo into verified fields and an auditable, deterministic 3-way maturity verdict (in ₹ and XIRR) — zero LLM arithmetic, no fabricated advice, and working on real live uploads as well as instant pre-cached samples.

## v1 Requirements

Requirements for the Sarvam Year-End Hackathon 2026 release. Each maps to exactly one roadmap phase.

### Phase 1: Smoke Test & Finance Engine

- [x] **SMOK-01**: Document AI (`doc_ai.parse` → poll `get_status` → `get_download_url`) runs on a real or realistic LIC endowment schedule PDF/photo and its raw extracted text/tables are verified for key schedule fields (premium, frequency, PPT, policy term, sum assured, bonuses/guaranteed additions, maturity date).
- [x] **SMOK-02**: Sarvam Prism (`decisions.create`) and `sarvam-105b` are verified against `sarvamai==0.1.52` on the parsed text, confirming exact SDK method signatures and Prism decision type names (`noul`, `choice`, `score`).
- [x] **SMOK-03**: Quick reachability calls succeed (or report exact API behavior) for Mayura (`text.translate`), Saaras v4 (`speech_to_text.transcribe`), and Bulbul v4-flash (`bulbul:v4-flash`) across all 10 Indian languages (`hi-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `od-IN`, `pa-IN`, `ta-IN`, `te-IN`).
- [x] **FIN-01**: Pure Python `finance/schema.py` defines Pydantic models for `PolicySchema` (plan name/type, participating flags, policy year, premium amount & frequency, PPT, policy term, basic sum assured, guaranteed additions, accrued bonuses, surrender value, maturity date, source snippets, `needs_review` flags) and `Assumptions` (bonus default ₹45/₹1,000 SA/yr editable 40–60, FD 7%, Nifty 50 SIP 12%, paid-up bonus & FAB toggles).
- [x] **FIN-02**: Pure Python `finance/engine.py` computes three-scenario maturity projections (guaranteed floor / base estimate / upside) with an explicit FAB-at-maturity floor note when mid-term.
- [x] **FIN-03**: Pure Python `finance/engine.py` computes 3-way terminal values at maturity in ₹ (Continue / Make paid-up / Surrender & reinvest using editable surrender value), incremental XIRR on remaining premiums, break-even reinvestment rate, and opportunity cost in ₹ lakhs vs FD (7%) and Nifty 50 SIP (12%).
- [x] **FIN-04**: `pytest` suite in `finance/tests/test_engine.py` asserts XIRR, 3-way terminal values, break-even rate, and opportunity cost on a hand-checked worked example plus edge cases (mid-term policy, zero guaranteed additions, paid-up bonus/FAB toggles).

### Phase 2: Extraction & Caching Pipeline

- [x] **PIPE-01**: `sarvam/parse.py` wraps Document AI async job flow (`doc_ai.parse` → poll `get_status` → `get_download_url`) for PDF/PNG/JPG uploads with structured progress states and explicit error handling on timeout or parse failure.
- [x] **PIPE-02**: `sarvam/extract.py` calls Sarvam Prism (`sarvam-prism` / `decisions.create`) to classify policy type (`endowment`, `money-back`, `ulip`, `unsupported`), clause flags (participating, guaranteed additions, FAB eligible), and extraction confidence.
- [x] **PIPE-03**: `sarvam/extract.py` calls `sarvam-105b` to convert parsed markdown into validated `PolicySchema` JSON with source-line snippet links, retry/repair on malformed output, and per-field `needs_review` flags.
- [x] **PIPE-04**: Pipeline caches Document AI parses and Prism/105B extractions in `cache/` keyed by file SHA-256 hash so repeated uploads return immediately without redundant API calls.
- [x] **PIPE-05**: Unsupported policies (term, annuity, health) return a graceful `unsupported` result without computing a misleading verdict; unreadable/failed extractions return an explicit error asking for a clearer photo/PDF.

### Phase 3: Web UI, Voice & Public Deploy

- [x] **UI-01**: FastAPI + uvicorn serves a single-page English HTML/JS app (no Node build) with upload dropzone, live async job progress indicator (parsing → classifying → extracting → ready), and graceful error / unsupported-policy cards.
- [x] **UI-02**: Verify screen renders all extracted fields as editable inputs linked to source snippets and `needs_review` flags, alongside an editable assumptions panel (bonus rate default ₹45/₹1,000 SA/yr with 40–60 range and citation footnote, FD 7%, Nifty SIP 12%, editable surrender value labeled as input/estimate, paid-up bonus & FAB toggles).
- [x] **UI-03**: Verdict card presents the 3-way maturity comparison in ₹ (Continue / Paid-up / Surrender & reinvest), guaranteed floor vs base vs upside, incremental XIRR on remaining premiums, break-even reinvestment rate, opportunity cost vs FD & Nifty SIP in ₹ lakhs, auditable inputs/formulas, and an educational non-advice disclaimer.
- [x] **UI-04**: User can export/print a one-page shareable report card (PNG/PDF) and a "questions to ask your agent" sheet populated from the verified policy numbers.
- [x] **VOICE-01**: `sarvam/voice.py` generates a ~20-second spoken verdict via Bulbul v4 (`bulbul:v4-flash`) summarizing the policy's real return, 3-way comparison, and break-even rate, playable directly in the verdict view across all 10 Indian languages (`hi`, `bn`, `gu`, `kn`, `ml`, `mr`, `od`, `pa`, `ta`, `te`).
- [x] **I18N-01**: Language picker supports 10 Indian languages (`hi`, `bn`, `gu`, `kn`, `ml`, `mr`, `od`, `pa`, `ta`, `te`) plus English — localized verdict card labels and Mayura (`text.translate`) explanation translation when language is not Hindi/English.
- [x] **ASK-01**: "Ask aloud" feature records/uploads a spoken question from the mic → Saaras v4 (`saaras:v4`, `codemix`) transcribes → `sarvam-105b` answers grounded strictly in the extracted policy + deterministic numbers → Bulbul replies with audio.
- [ ] **DEP-01**: App is deployed to a public live URL (Render free tier or Hugging Face Spaces Docker) using environment-variable secrets and verified end-to-end (live upload + voice + verdict) on the public link.

### Phase 4: Samples, Metrics, Docs, Demo & Submission

- [x] **SAMP-01**: Three pre-cached sample policies (LIC endowment, LIC money-back, ULIP with 5-year lock-in & charges note) load in one click from the landing page with zero API calls, with cited bonus rate footnotes for the traditional plans.
- [x] **EVAL-01**: Latency and field-level extraction accuracy are measured honestly across real/anonymized test cases (sample size clearly disclosed) and reported in `README.md`.
- [x] **SHIP-01**: `README.md` documents the 10 supported Indian languages, setup steps, architecture diagram, Sarvam stack table (product → `file:line`), bonus/surrender assumptions + disclaimer, measured latency/accuracy numbers, demo video link, and the live public link.
- [ ] **SHIP-02**: 60-second demo video (upload → verify/sliders → 3-way verdict → language switch / Bulbul voice → report card) is recorded and linked/ready for submission.
- [ ] **SHIP-03**: Daily git commits span Dec 25–29, leaderboard items are completed honestly (only real repo-integrated Sarvam products ticked — 5–7 total; email `ansonboby@gmail.com`, feedback form, wall posts), and final hackathon submission is submitted by 18:00 IST Dec 29.

## v2 Requirements

Deferred beyond the hackathon v1 release. Tracked here so they do not creep into v1.

- **PIPE-07** (stretch): Token Factory model as an extraction cross-check fallback (7th Sarvam product, if time permits in Phase 3).
- **UI-05**: Full translation of all verify-screen form labels and help tooltips into all 10 languages (verdict card labels ship in v1).
- **FIN-05**: Additional insurer-specific surrender-value tables and published historical bonus lookup by LIC plan number.
- **PIPE-06**: Multi-page batch policy portfolio comparison across a family's policies.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Tax engine (80C / 10(10D)) | High error surface and regime complexity; distracts from core return verdict |
| Term, annuity, and health policy verdicts | Different math; show a graceful "not supported yet" card instead of wrong numbers |
| Product recommendations / "buy X instead" | Compliance risk; stay strictly educational with disclaimer and agent questions |
| Login / user accounts / database | Unnecessary for hackathon demo; stateless web app + SHA-256 file cache |
| Mobile native app | Web-first responsive single page covers desktop and mobile browsers |
| Node / SPA build toolchain | FastAPI + single HTML/JS page keeps deploy and iteration fast for a solo sprint |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| SMOK-01 | Phase 1 | Complete |
| SMOK-02 | Phase 1 | Complete |
| SMOK-03 | Phase 1 | Complete |
| FIN-01 | Phase 1 | Complete |
| FIN-02 | Phase 1 | Complete |
| FIN-03 | Phase 1 | Complete |
| FIN-04 | Phase 1 | Complete |
| PIPE-01 | Phase 2 | Complete |
| PIPE-02 | Phase 2 | Complete |
| PIPE-03 | Phase 2 | Complete |
| PIPE-04 | Phase 2 | Complete |
| PIPE-05 | Phase 2 | Complete |
| UI-01 | Phase 3 | Complete |
| UI-02 | Phase 3 | Complete |
| UI-03 | Phase 3 | Complete |
| UI-04 | Phase 3 | Complete |
| VOICE-01 | Phase 3 | Complete |
| I18N-01 | Phase 3 | Complete |
| ASK-01 | Phase 3 | Complete |
| DEP-01 | Phase 3 | Ready (Dockerfile + render.yaml verified; awaiting cloud connect) |
| SAMP-01 | Phase 4 | Complete |
| EVAL-01 | Phase 4 | Complete |
| SHIP-01 | Phase 4 | Complete (live URL/video slots marked pending deploy & record) |
| SHIP-02 | Phase 4 | Script ready (`docs/DEMO-SCRIPT.md`); awaiting recording |
| SHIP-03 | Phase 4 | In progress (Dec 25 pushed; daily commits Dec 26–29 + submit by 18:00 IST Dec 29) |

**Coverage:**
- v1 requirements: 25 total
- Mapped to phases: 25
- Unmapped: 0 ✓

---
*Requirements defined: 2026-12-25*
*Last updated: 2026-12-25 after initialization*
