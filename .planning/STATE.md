---
gsd_state_version: '1.0'
status: in_progress
progress:
  total_phases: 4
  completed_phases: 0
  total_plans: 0
  completed_plans: 0
  percent: 16
---

# Project State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-12-25)

**Core value:** Turn a messy, unreadable Indian life-insurance policy PDF/photo into verified fields and an auditable, deterministic 3-way maturity verdict (in ₹ and XIRR) — zero LLM arithmetic, no fabricated advice, and working on real live uploads as well as instant pre-cached samples.
**Current focus:** Phase 1 — Smoke Test & Finance Engine (`finance/` complete & tested; live Sarvam smoke test awaiting `SARVAM_API_KEY`)

## Current Position

Phase: 1 of 4 (Smoke Test & Finance Engine)
Plan: Finance engine complete; live API smoke test ready to execute
Status: Blocked on `SARVAM_API_KEY` (no `.env` present) — `smoke_p1.py` & sample PDF ready
Last activity: 2026-12-25 — Completed `finance/schema.py`, `finance/engine.py`, `finance/tests/test_engine.py` (10/10 passing), `scripts/make_sample_pdf.py`, `smoke_p1.py`, and updated planning docs with Discord leaderboard rules

Progress: [██░░░░░░░░] 16%

## Performance Metrics

**Velocity:**
- Total plans completed: 0 (P1 finance slice done)
- Average duration: —
- Total execution time: —

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1. Smoke Test & Finance Engine | In progress (4/7 reqs complete) | — | — |
| 2. Extraction & Caching Pipeline | — | — | — |
| 3. Web UI, Voice & Public Deploy | — | — | — |
| 4. Samples, Metrics, Docs, Demo & Submission | — | — | — |

## Accumulated Context

### Decisions

- Amended roadmap & requirements for new Discord leaderboard rules: 10 Indian languages (`hi, bn, gu, kn, ml, mr, od, pa, ta, te`, +20 pts), Mayura translation, "Ask aloud" (Saaras v4 → 105B → Bulbul), stretch Token Factory fallback, judges' review up to 50 pts.
- SDK 0.1.52 verified: `SystemOneQuestion_Noul` uses `type='noul'`; `text_to_speech.convert` uses `language_code` (not `target_language_code`); `bulbul:v4-flash` accepts all 10 Indian languages, though `ml-IN` and `od-IN` have no dedicated persona IDs in the SDK Literal — `smoke_p1.py` tests default speaker behavior for those two.
- Finance engine uses apples-to-apples terminal wealth (policy maturity + FV of saved premiums) alongside raw policy maturity value, so break-even reinvestment rate equals incremental XIRR on `[−SV, −remaining premiums, +maturity]`.

### Pending Todos

- Provide `SARVAM_API_KEY` in `.env` and run `.venv/bin/python smoke_p1.py` (plus optionally `--pdf <real_policy.pdf>`).

### Blockers/Concerns

- **Live smoke test blocked:** `.env` does not exist and `SARVAM_API_KEY` is not set; `request_secret` timed out after 3 min.
- Check `ml-IN` and `od-IN` behavior on `bulbul:v4-flash` once API key is provided (may need default speaker or `bulbul:v3` fallback).
- Check Discord daily for the final-submission form URL (registered email: `ansonboby@gmail.com`).

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-25 13:30 IST
Stopped at: Phase 1 finance engine complete (10/10 pytest passing) and `smoke_p1.py` ready to run once `SARVAM_API_KEY` is added to `.env`.
Resume file: None
