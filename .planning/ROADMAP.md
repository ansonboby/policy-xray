# Roadmap: Policy X-ray

**Created:** 2026-12-25
**Hackathon:** Sarvam Year-End Hackathon 2026 (Dec 25 00:00 – Dec 30 00:00 IST) · Track: **Save More Money**
**Target submit:** **18:00 IST Dec 29, 2026** (daily commits Dec 25–29)
**Total phases:** 4 | **Total v1 requirements:** 25 | **Coverage:** 25/25 (100%)

| # | Phase | Target Day | Goal | Requirements | Success Criteria |
|---|-------|------------|------|--------------|------------------|
| 1 | Smoke Test & Finance Engine | Dec 25 | Prove Document AI + Prism + 105B + Mayura + Saaras v4 + Bulbul v4-flash (10 languages) and ship unit-tested deterministic finance math | SMOK-01, SMOK-02, SMOK-03, FIN-01, FIN-02, FIN-03, FIN-04 | 5 |
| 2 | Extraction & Caching Pipeline | Dec 26 | Build the async end-to-end parse → classify → extract → validate → hash-cache CLI pipeline | PIPE-01, PIPE-02, PIPE-03, PIPE-04, PIPE-05 | 4 |
| 3 | Web UI, Voice & Public Deploy | Dec 27 | Ship FastAPI + HTML/JS app with 10-language picker, Mayura, Bulbul v4-flash, "Ask aloud" (Saaras v4 → 105B → Bulbul), and live public URL | UI-01, UI-02, UI-03, UI-04, VOICE-01, I18N-01, ASK-01, DEP-01 | 6 |
| 4 | Samples, Metrics, Docs, Demo & Submission | Dec 28–29 | Add 3 pre-cached samples, honest metrics, complete README (10 languages + stack table + links), 60s demo video, and final submission | SAMP-01, EVAL-01, SHIP-01, SHIP-02, SHIP-03 | 5 |

---

### Phase 1: Smoke Test & Finance Engine
**Goal:** De-risk Sarvam Document AI extraction on a real/realistic LIC endowment schedule (plus verify Prism & 105B SDK calls in `sarvamai==0.1.52`) and build the pure Python, unit-tested `finance/` engine for XIRR, 3-way maturity terminal values, break-even rate, and opportunity cost.
**Depends on:** Nothing (first phase)
**Target window:** Dec 25, 2026
**Requirements:** SMOK-01, SMOK-02, SMOK-03, FIN-01, FIN-02, FIN-03, FIN-04
**Success Criteria:**
1. Running the smoke test against a real or realistic endowment schedule PDF/photo completes `doc_ai.parse` → poll → download and confirms key schedule fields are readable (or flags the kill-criteria pivot before sinking further time).
2. Sarvam Prism (`decisions.create`) and `sarvam-105b` calls succeed under `sarvamai==0.1.52` with confirmed method signatures and decision type names (`noul`, `choice`, `score`).
3. Quick reachability calls verify Mayura (`text.translate`), Saaras v4 (`speech_to_text.transcribe`), and Bulbul v4-flash across all 10 Indian languages (`hi, bn, gu, kn, ml, mr, od, pa, ta, te`).
4. `finance/schema.py` and `finance/engine.py` compute 3 bonus scenarios (guaranteed floor / base ₹45 default editable 40–60 / upside), 3-way terminal values at maturity (Continue / Paid-up / Surrender & reinvest with editable surrender value), incremental XIRR on remaining premiums, break-even reinvestment rate, and opportunity cost vs FD 7% and Nifty SIP 12% — with zero LLM math.
5. `pytest finance/tests/test_engine.py` passes with hand-checked reference values and edge-case coverage (mid-term FAB floor note, zero guaranteed additions, paid-up bonus & FAB toggles).

### Phase 2: Extraction & Caching Pipeline
**Goal:** Turn the smoke test into a reliable, hash-cached Python pipeline (`sarvam/parse.py`, `sarvam/extract.py`) that transforms any uploaded policy PDF/photo into a validated `PolicySchema` (with source snippets and `needs_review` flags) or a graceful `unsupported` / error response.
**Depends on:** Phase 1
**Target window:** Dec 26, 2026
**Requirements:** PIPE-01, PIPE-02, PIPE-03, PIPE-04, PIPE-05
**Success Criteria:**
1. Calling the pipeline from CLI on a PDF/PNG/JPG runs async `doc_ai.parse` → `get_status` polling → `get_download_url`, emitting explicit progress states (`parsing` → `classifying` → `extracting` → `ready`).
2. Prism classifies policy type (`endowment`, `money-back`, `ulip`, `unsupported`), clause flags, and confidence; `sarvam-105b` produces `PolicySchema` JSON validated by Pydantic with retry/repair on malformed JSON and per-field source snippets + `needs_review` flags.
3. Re-running the pipeline on the same file hits `cache/` by SHA-256 hash and completes immediately with zero Sarvam API calls.
4. Unsupported policies (term, annuity, health) return a structured `unsupported` result with no fake verdict, and unreadable files surface a clear retry-with-clearer-photo error.

### Phase 3: Web UI, Voice & Public Deploy
**Goal:** Deliver the single-page FastAPI + uvicorn HTML/JS application (no Node build) covering upload, editable verification, transparent assumptions, 3-way verdict card, Hindi Bulbul v4 voice verdict, report card export + "ask your agent" sheet, and deploy it to a live public URL (Render free or HF Spaces Docker).
**Depends on:** Phase 2
**Target window:** Dec 27, 2026
**Requirements:** UI-01, UI-02, UI-03, UI-04, VOICE-01, I18N-01, ASK-01, DEP-01
**UI hint:** yes
**Success Criteria:**
1. User can upload a policy PDF/photo in the browser, watch real async job progress, and see clear error or unsupported-policy cards when applicable.
2. Verify screen lets the user edit every extracted field (with source snippet & `needs_review` highlight) and adjust bonus rate (default ₹45, range 40–60, cited), surrender value (labeled editable input/estimate), FD (7%), Nifty SIP (12%), and paid-up bonus/FAB toggles with live recalculation.
3. Verdict card shows 3-way maturity terminal values in ₹, guaranteed floor vs base vs upside, incremental XIRR on remaining premiums, break-even rate, opportunity cost in ₹ lakhs, auditable inputs/formulas, and an educational non-advice disclaimer.
4. Language picker supports 10 Indian languages (`hi, bn, gu, kn, ml, mr, od, pa, ta, te`) + English for verdict card labels and Bulbul v4-flash voice verdict, using Mayura to translate explanations when not Hindi/English.
5. "Ask aloud" records a mic question → Saaras v4 (`codemix`) → `sarvam-105b` grounded in extracted policy → Bulbul audio reply; report card export (PNG/PDF) and "questions to ask your agent" sheet render cleanly. (Stretch: Token Factory cross-check fallback if time permits.)
6. Public URL on Render free tier or Hugging Face Spaces Docker is live, uses env-var secrets, and passes an end-to-end upload + verdict + voice check.

### Phase 4: Samples, Metrics, Docs, Demo & Submission
**Goal:** Harden the deployed app for judge testing with 3 instant zero-API-call pre-cached samples, document honest latency/accuracy measurements and setup in `README.md`, record the 60s demo video, complete leaderboard items, and submit before 18:00 IST Dec 29.
**Depends on:** Phase 3
**Target window:** Dec 28–29, 2026
**Requirements:** SAMP-01, EVAL-01, SHIP-01, SHIP-02, SHIP-03
**Success Criteria:**
1. Landing page offers 3 one-click pre-cached samples (LIC endowment, LIC money-back, ULIP with 5-year lock-in & charges note) that render instantly with zero API calls and include cited bonus-rate footnotes for traditional plans.
2. Honest latency and field-level extraction accuracy numbers (with sample size stated) are measured and published in `README.md`.
3. `README.md` includes the 10 supported Indian languages list, complete local setup steps, architecture diagram, Sarvam stack table (product → `file:line`), assumptions/disclaimer, metrics, demo video link, and live public link.
4. A 60-second demo video covers upload → verify/sliders → 3-way verdict → language switch / Bulbul voice → report card export.
5. Git history contains daily commits for Dec 25–29, leaderboard items are updated honestly (only real repo-integrated Sarvam products ticked — 5–7 total; email `ansonboby@gmail.com`, feedback form, wall posts), and final submission is filed by **18:00 IST Dec 29, 2026**.

---
*Last updated: 2026-12-25 after initialization*
