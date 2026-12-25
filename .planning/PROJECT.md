# Policy X-ray

## What This Is

Policy X-ray is a web app built for the **Sarvam Year-End Hackathon 2026** (track: **Save More Money**, Dec 25–30, 2026). Users upload any Indian life-insurance policy schedule or benefit illustration (PDF or photo) and see, in ~20 seconds and plain language, what it actually earns and how **Continue**, **Make Paid-up**, and **Surrender & Reinvest** compare at maturity — complete with a Hindi voice verdict via Bulbul v4 and a shareable report card.

## Core Value

Turn a messy, unreadable Indian life-insurance policy PDF/photo into verified fields and an auditable, deterministic 3-way maturity verdict (in ₹ and XIRR) — zero LLM arithmetic, no fabricated advice, and working on real live uploads as well as instant pre-cached samples.

## Business Context

- **Customer**: Indian adults holding traditional LIC endowment / money-back policies or ULIPs (often bought by parents or agents) who want to know their real return.
- **Revenue model**: Hackathon build (free public demo; no monetization in v1).
- **Success metric**: Shipped public live link + README setup steps + 60s demo video submitted by 18:00 IST Dec 29, 2026, scoring well on judges' review (90%) and leaderboard (10%, 100/100 target).
- **Strategy notes**: [WINNING-IDEA.md](../WINNING-IDEA.md)

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Document AI smoke test on a real endowment schedule + pure Python `finance/` engine with hand-checked unit tests (Phase 1)
- [ ] Async extraction pipeline: `doc_ai.parse` → poll/download → Prism classification → Sarvam 105B schema extraction → Pydantic validation → SHA-256 hash cache (Phase 2)
- [ ] Single-page FastAPI + HTML/JS web UI (upload → editable verify screen → verdict card → Bulbul v4 Hindi voice verdict → report card export) deployed to a public URL (Phase 3)
- [ ] 3 pre-cached sample policies (LIC endowment, money-back, ULIP), honest latency/accuracy numbers, README (setup + architecture + Sarvam stack table), 60s demo video, and final submission (Phase 4)

### Out of Scope

- **Tax engine** — deliberately excluded to keep v1 focused and avoid wrong 80C/10(10D) assumptions.
- **Term, annuity, and health policy verdicts** — return a graceful "not supported yet" card rather than garbage math.
- **Product recommendations / financial advice** — strictly educational framing with disclaimer and "questions to ask your agent" export.
- **Login / accounts / multi-user persistence** — stateless demo + local hash cache only.
- **Mobile app & Node frontend build** — single FastAPI + HTML/JS page keeps solo execution fast and reliable.
- **Multi-language UI translation in v1** — English UI + Hindi voice verdict first; additional Indic voice languages deferred to v2.

## Context

- **Hackathon metadata**: Sarvam Year-End Hackathon 2026 · Dec 25 00:00 – Dec 30 00:00 IST · Track: **Save More Money** · Registered email: `ansonboby@gmail.com` · Final submission deadline: Dec 30 00:00 IST (target submit by **18:00 IST Dec 29**).
- **Prior workspace state**: Day-0 Talktype scaffold (`README.md`, `smoke.py`) was moved to `archive-talktype/` (preserved, not deleted). Retained `.venv`, `requirements.txt` (`sarvamai==0.1.52`), `.env.example`, `.gitignore`, and `WINNING-IDEA.md`. No git commits exist yet.
- **Environment**: Python 3.15.3 installed in workspace (stack target: Python 3.12+); `sarvamai==0.1.52` pinned in `requirements.txt`.
- **Sarvam stack**:
  - **Document AI** (`doc_ai.parse`, async poll `get_status` → `get_download_url`) — parse policy PDF/photo to markdown/HTML/JSON
  - **Sarvam Prism** (`sarvam-prism` / `client.decisions.create`) — classify policy type, clause flags (participating, guaranteed additions, FAB), confidence
  - **Sarvam 105B** (`sarvam-105b`) — structure parsed text into typed `PolicySchema` and generate plain-language verdict narration
  - **Bulbul v4** (`bulbul:v4-flash`) — ~20-second Hindi spoken verdict
- **Financial rigor**:
  - Pure Python only for math (no LLM arithmetic).
  - Three bonus scenarios (never one): guaranteed floor, base estimate (default ₹45 per ₹1,000 SA/yr, editable 40–60, cited), upside.
  - 3-way terminal value comparison at maturity in ₹: Continue / Make paid-up / Surrender & reinvest (sunk costs excluded).
  - Surrender value is an explicit, editable user input (never silently guessed).
  - Benchmarks: FD 7% and Nifty 50 SIP 12% (both editable).
  - Educational disclaimer on verdict & report card; no "you should surrender" advice.
- **Leaderboard cadence**: Commit every day Dec 25–29 (5 distinct days = 15 pts), 3+ Sarvam products in public repo (30 pts), shipped submission (25 pts), 5 approved wall posts (20 pts), feedback form `https://tally.so/r/EqK2bo` (10 pts).

## Constraints

- **Stack**: Python 3.12+, `pydantic`, `sarvamai==0.1.52`, FastAPI + uvicorn serving a single HTML/JS page (no Node build), `pytest`.
- **Timeline**: 5-day hackathon sprint (Dec 25–29, 2026); final submission by **18:00 IST Dec 29**. Daily git commits required Dec 25–29.
- **Budget**: Free/hackathon Sarvam credits (cache Document AI parses by file hash to avoid repeat page charges; 3 pre-cached samples render with zero API calls).
- **Reliability**: Must work for judges uploading real PDFs/photos AND instant zero-API-call exploration via 3 pre-cached samples.
- **Safety / Compliance**: Educational framing only, no personalized investment advice, explicit disclaimers and auditable inputs/formulas.
- **GSD workflow**: GSD subagents are not installed on this runtime; research, planning, and roadmapping run inline.

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Archive Talktype (`README.md`, `smoke.py`) to `archive-talktype/` | Preserve prior Day-0 work while pivoting cleanly to Policy X-ray in the same repo | ✓ Good |
| FastAPI + uvicorn + single HTML/JS page (no Node build) | Minimal moving parts for a solo 5-day sprint; easy custom report card styling & single-container deploy | — Pending |
| Render free tier or HF Spaces Docker for public deploy | Zero-cost public URL with simple env-var secret config and Dockerfile/Python support | — Pending |
| Pure Python `finance/` engine + Pydantic schemas | Eliminates LLM arithmetic errors; auditable & unit-testable with hand-checked example | — Pending |
| Bonus default ₹45/₹1,000 SA/yr (editable 40–60, cited) + FD 7% + Nifty SIP 12% | Avoids the LIC Sum-Assured-only XIRR trap while keeping all assumptions transparent | — Pending |
| Surrender value as editable user input | Real surrender values depend on year-specific insurer factors; never silently invent them | — Pending |
| English UI + Hindi Bulbul v4 voice verdict first | Delivers Sarvam's signature Indic voice wow moment quickly without UI i18n overhead in v1 | — Pending |
| Skip GSD agent installation; run inline | Avoids setup overhead during a tight hackathon sprint | ✓ Good |
| 4-phase roadmap (P1–P4) | Tightly maps Dec 25–29 hackathon schedule and de-risks Document AI first | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-25 after initialization*
