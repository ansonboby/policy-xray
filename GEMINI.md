<!-- GSD:project-start source:PROJECT.md -->

## Project

**Policy X-ray**

Policy X-ray is a web app built for the **Sarvam Year-End Hackathon 2026** (track: **Save More Money**, Dec 25–30, 2026). Users upload any Indian life-insurance policy schedule or benefit illustration (PDF or photo) and see, in ~20 seconds and plain language, what it actually earns and how **Continue**, **Make Paid-up**, and **Surrender & Reinvest** compare at maturity — complete with a Hindi voice verdict via Bulbul v4 and a shareable report card.

**Core Value:** Turn a messy, unreadable Indian life-insurance policy PDF/photo into verified fields and an auditable, deterministic 3-way maturity verdict (in ₹ and XIRR) — zero LLM arithmetic, no fabricated advice, and working on real live uploads as well as instant pre-cached samples.

### Constraints

- **Stack**: Python 3.12+, `pydantic`, `sarvamai==0.1.52`, FastAPI + uvicorn serving a single HTML/JS page (no Node build), `pytest`.
- **Timeline**: 5-day hackathon sprint (Dec 25–29, 2026); final submission by **18:00 IST Dec 29**. Daily git commits required Dec 25–29.
- **Budget**: Free/hackathon Sarvam credits (cache Document AI parses by file hash to avoid repeat page charges; 3 pre-cached samples render with zero API calls).
- **Reliability**: Must work for judges uploading real PDFs/photos AND instant zero-API-call exploration via 3 pre-cached samples.
- **Safety / Compliance**: Educational framing only, no personalized investment advice, explicit disclaimers and auditable inputs/formulas.
- **GSD workflow**: GSD subagents are not installed on this runtime; research, planning, and roadmapping run inline.

<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->

## Technology Stack

Technology stack not yet documented. Will populate after codebase mapping or first phase.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.agents/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-fast` for a trivial task inline, with no subagents and no PLAN.md
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
