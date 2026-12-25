---
gsd_state_version: '1.0'
status: ready_to_plan
progress:
  total_phases: 4
  completed_phases: 2
  total_plans: 0
  completed_plans: 0
  percent: 48
---

# Project State

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-12-25)

**Core value:** Turn a messy, unreadable Indian life-insurance policy PDF/photo into verified fields and an auditable, deterministic 3-way maturity verdict (in ₹ and XIRR) — zero LLM arithmetic, no fabricated advice, and working on real live uploads as well as instant pre-cached samples.
**Current focus:** Phase 2 Complete — Ready for Phase 3 (Web UI, 10 Languages, Bulbul v4-flash, "Ask aloud", Public Deploy)

## Current Position

Phase: 2 of 4 complete → Ready for Phase 3
Plan: 0 of 0 in Phase 3 (not yet planned)
Status: Phase 2 verified on 2 real 4-page official LIC Benefit Illustrations (0.001s warm cache hit)
Last activity: 2026-12-25 — Built `sarvam/` (`parse.py`, `extract.py`, `cache.py`, `pipeline.py`, `client.py`, `tests/test_pipeline.py`), pushed `social/` (`d97794f`), validated on real Jeevan Lakshya (733) & Jeevan Labh (736) PDFs; 15/15 tests passing

Progress: [█████░░░░░] 48%

## Performance Metrics

**Velocity:**
- Total phases completed: 2 / 4 (12/25 v1 requirements complete)
- Unit tests passing: 15 / 15 in 0.13s

**By Phase:**

| Phase | Plans | Status | Notes |
|-------|-------|--------|-------|
| 1. Smoke Test & Finance Engine | Complete (7/7 reqs) | ✓ GO | 10/10 pytest; 6/6 Sarvam APIs + 10/10 Bulbul langs |
| 2. Extraction & Caching Pipeline | Complete (5/5 reqs) | ✓ PASS | 15/15 pytest; 2 real 4-page LIC BIs extracted cleanly; 22.1s cold → 0.001s cached |
| 3. Web UI, Voice & Public Deploy | — | Ready | Target Dec 27 |
| 4. Samples, Metrics, Docs, Demo & Submission | — | Pending | Target Dec 28–29 |

## Accumulated Context

### Decisions

- `cache/` and `local_docs/` added to `.gitignore` — real policy PDFs and cached extractions stay strictly local.
- Validated on 2 real public 4-page LIC Benefit Illustrations (`liafi.co.in`, gitignored under `smoke_out/real_test/`): Jeevan Lakshya 733 (`22.12s` cold, `0.0010s` warm) and Jeevan Labh 736 (`17.82s` cold).
- Fixed real-world HTML table snippet verification: Document AI emits `<table><tr><td>...</td></tr></table>` inside markdown; stripping HTML tags/pipes during substring verification preserves verbatim numeric snippets while still blocking hallucinated snippets.
- Made `sarvam/__init__.py` lazy via `__getattr__` so `python -m sarvam.pipeline` runs with zero `runpy` warnings.
- Real-world caveats logged honestly: `policy_number` snippet pointed to UIN on an illustration without a policy number (`policy_number` field stayed `null`), and base plan premiums excl. GST/riders are extracted (note surfaced for Verify screen).

### Pending Todos

- Phase 3: build `sarvam/voice.py` (Bulbul v4-flash across 10 languages + Mayura translation), `sarvam/qa.py` ("Ask aloud": Saaras v4 codemix → 105B → Bulbul), FastAPI + single HTML/JS page, and public deploy (Render free or HF Spaces Docker).
- Stretch: Token Factory cross-check fallback if time permits in Phase 3.
- Rotate `SARVAM_API_KEY` after hackathon.

### Blockers/Concerns

- Check Discord daily for final-submission form URL (registered email: `ansonboby@gmail.com`).
- Test a **scanned photo / handwritten** policy in addition to digital PDFs during Phase 4 accuracy eval (`EVAL-01`).

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-25 14:27 IST
Stopped at: Phase 2 complete and verified on real 4-page LIC Benefit Illustrations. Ready to begin Phase 3.
Resume file: None
