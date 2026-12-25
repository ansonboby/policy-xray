# Policy X-ray — the winning build

**Hackathon:** Sarvam Year-End Hackathon 2026 · Dec 25 00:00 – Dec 30 00:00 IST
**Track:** Save More Money ("spend smarter and save more")
**One line:** Upload any Indian life-insurance policy and see, in 20 seconds and your own language, what you are actually earning and whether to continue it, make it paid-up, or surrender and reinvest.

---

## 1. TL;DR

Every Indian adult with a parent's LIC endowment / money-back policy or a ULIP has the same vague suspicion: *"this is only giving me 4–5%."* Nobody has the actual number. Policy X-ray takes the policy PDF or photo, extracts the schedule, verifies the extracted numbers in an editable view, computes the real returns deterministically in Python (no LLM arithmetic), and delivers a plain-language verdict in the user's language — text, voice note, and a shareable report card.

- **Track is thin:** 2 public day-1 entries (both voice expense loggers). No serious entrant.
- **Archetype that wins Sarvam hackathons:** a real, messy Indian artifact that was never machine-readable, made speakable in Indian languages, ending in a *result* — not a chat reply. Previous winner: government tender discovery for MSMEs built on Document AI.
- **Stack is the product:** Document AI (parse) + Sarvam 105B (structure / narrate) + Sarvam Prism (policy-type and clause classification) + Bulbul v4 (voice verdict) = 4 products → 30/30 leaderboard product points, and a demo that visibly exercises Sarvam's newest APIs.
- **Lowest solo execution risk:** software only. No telephony provisioning, no beta access, no child-speech accuracy traps.
- **The wow moment:** upload a real policy → "You pay ₹6.0L over 15 years; guaranteed floor is 2.1% a year, realistic estimate 5.4%. An FD at 7% would pay you ₹X more. Surrendering now costs ₹2.1L." — in Malayalam/Hindi voice.

---

## 2. Why this wins (evidence, not vibes)

### 2.1 Scoring math (from the hackathon page's own config + live board)

Leaderboard = **10% of final score**, capped at 100 points. The other **90% is judges' full review**, and the judges also pick the 9 track winners. So: max the leaderboard cheaply, spend the saved time on the project and the demo.

| Component | Points | Notes |
|---|---|---|
| Shipped stage | 25 | started 5 → building 15 → shipped 25 |
| Sarvam products in repo | 10 each, **max 3 (30)** | keyword-scanned in the public repo; a 4th adds 0 |
| Commit days | 3 each, **max 5 (15)** | Dec 25, 26, 27, 28, 29 |
| Approved social posts | 4 each, **max 5 (20)** | submitted via wall form; tag @SarvamAI + @SarvamForDevs, #SarvamYearEndHackathon |
| Product feedback form | 10 | tally form `https://tally.so/r/EqK2bo`, once |
| **Total** | **100** | |

Stage definitions (exact):
- **started** — public repo exists and code calls at least one Sarvam API.
- **building** — core feature works: the live link does its main job, or a demo clip shows it.
- **shipped** — final submission in: README with setup steps, plus a working link or demo video.

### 2.2 The live field on day 1 (11:00 IST snapshot)

- 6,427 registered, **145 active**, top score 60/100, **0 shipped**.
- Product usage among the first ~90 active builders: 105B 76, Saaras 72, Bulbul 71, Mayura 36, **Prism 34**, Document AI 27, Token Factory 12, Content Studio 7, **Dictate 5**, **Voice Agents 2, Cowork 0**.
- Crowded day-1 clusters (avoid): family/language bridge apps (~8), procrastination voice agents (~6), tutoring apps (~6+), Beta Testers TTS evals/stress tests (~5+).
- Thin clusters: **Save More Money (2 entries)**, Hit the Gym (~1), Read More Books (~4, all page → summary/audio/quiz), Post More Online (0).

### 2.3 What judges rewarded before

| Event | Winners |
|---|---|
| Sarvam BuildIn' Hours (Aug 2026) | 1st: **Government tender discovery & application for MSMEs** (Sarvam Vision / Document AI) · 2nd: kids' storytelling in Indic languages · 3rd: Setu (communication for non-verbal people) |
| Sarvam Epoch Buildathon (Jul 2026, 220 teams) | 1st Night Watch · 2nd 404 Not Found · 3rd EDITH; **Drishti** (regional-language CCTV investigation copilot) picked up for Sarvam's "Build with Sarvam" showcase |

Pattern: practical Indian problem, Documents/Vision or hard data in, a real result out, in Indian languages.

---

## 3. The product

### 3.1 User flow

1. **Upload** — PDF or photo of the policy schedule / benefit illustration. Three one-click pre-cached samples (LIC endowment, money-back, ULIP) sit on the landing page so judges can explore instantly; live upload is the main path and shows the async job's progress (parsing → extracting → verdict).
2. **Verify (first-class screen)** — every extracted field appears editable: plan name, policy year, premium amount & frequency, premium-paying term, policy term, basic sum assured, guaranteed additions, accrued bonuses, surrender value, maturity date. Each number links back to the source line/snippet it came from.
3. **Verdict** — the 3-way decision at the policy's maturity date, in rupees, plus XIRR numbers and opportunity cost vs FD (7%) and Nifty 50 SIP (12%, editable).
4. **Voice + report card** — 20-second Bulbul voice verdict in the user's language; one-page shareable report card and a "questions to ask your agent" export. No advice, educational framing + disclaimer.

### 3.2 Screens (5 only)

1. Landing + 3 sample policies + upload/progress
2. Verify extracted fields (editable, source-linked)
3. Bonus/surrender assumptions panel (sliders + cited defaults)
4. Verdict card (3 paths, XIRR, opportunity cost in ₹ lakhs, voice player)
5. Report card export (PNG/PDF) + "ask your agent" sheet

### 3.3 Supported products (v1 scope)

- **Endowment / money-back (traditional participating)** — the main case.
- **ULIP** — fund value, 5-year lock-in, charges; handle separately with its own note.
- **Anything else (term, annuity, health)** → graceful "not supported yet" card. Never a garbage verdict.

Out of scope, deliberately: tax engine, product recommendations, login/multi-user, mobile app.

---

## 4. The finance engine (this is what makes it a fintech product)

All math lives in pure Python; LLMs only extract, structure and narrate. The engine is unit-tested and auditable.

### 4.1 Bonus handling — three numbers, never one

Participating policies print only the Basic Sum Assured. The maturity payout also includes Simple Reversionary Bonuses and Final Additional Bonus (FAB), which are not fixed in the schedule. Using only Sum Assured produces an absurdly low XIRR that a finance judge will immediately catch.

Show:
- **Guaranteed floor** — Sum Assured + guaranteed additions only (some plans have zero).
- **Base estimate** — a default bonus rate (starting point ~₹40–45 per ₹1,000 SA/year; **verify against LIC's published rates for the sample plans and cite the source in a footnote**).
- **Upside case** — e.g. ₹60 per ₹1,000 SA/year, as a sensitivity slider.

Rules:
- FAB applies only at maturity → mid-term estimates are floors of the estimate; state this next to the number.
- Every assumption is editable and visible; never hidden in code.

### 4.2 The 3-way decision, evaluated at the maturity date in rupees (sunk costs gone)

All three options are compared as terminal value at the policy's original maturity year:

| Option | Future cashflows (from today) | Terminal value at maturity |
|---|---|---|
| **Continue** | remaining premiums out | full maturity proceeds (SA + accrued + future bonuses + FAB) |
| **Make paid-up** | zero future premiums | reduced SA (`SA × paid premiums / total premiums`) + bonuses; explicit toggles for "bonuses continue on paid-up SA" and "FAB eligibility" instead of silent assumptions |
| **Surrender & reinvest** | surrender value received today, compounded at an editable rate (default FD 7%) to maturity | surrender value × (1+r)^n |

Also report:
- **Incremental XIRR on remaining premiums** for the Continue route.
- **Break-even reinvestment rate** — the rate at which surrender beats continuing.
- Defensible phrasing: *"From today, continuing earns about X% a year on your remaining premiums. If you can earn more than that elsewhere, continuing loses money."* No "you should surrender".

### 4.3 Surrender value is an input, not a computed guess

Real surrender value depends on year-specific factors. It is a user-editable field read off the LIC app / policy statement, pre-filled with a clearly labelled **estimate**. Same discipline for every assumption on the page.

### 4.4 Correctness checks

- One hand-checked worked example whose XIRR, break-even and terminal values are asserted in unit tests.
- The verdict card shows its inputs and formulas; every number traces to an extracted field or an explicit assumption.
- Opportunity cost shown in ₹ lakhs vs FD 7% and Nifty 50 SIP 12% (both editable).

---

## 5. Sarvam stack

| Product | Job | Why it's here |
|---|---|---|
| **Document AI** (`doc_ai.parse`, async: parse → poll `get_status` → `get_download_url`; PDF/PNG/JPG/ZIP in; markdown/HTML/JSON out; 23 languages; `content_type: printed\|handwritten\|mixed`) | Extract policy schedule text/tables from PDF or photo | Direct descendant of the MSME-tender winner; handles real law-cases of layout variety |
| **Sarvam 105B** (`sarvam-105b`) | Turn messy Document AI markdown into the typed policy schema; generate explanation copy in the user's language | Strong reasoning over long Indian-language text |
| **Sarvam Prism** (`sarvam-prism` / `client.decisions.create`: yes/no, choice, score — calibrated probabilities) | Classify policy type (endowment vs money-back vs ULIP vs unsupported), detect clause flags (participating? guaranteed additions? FAB eligible?), score extraction confidence | Newest product, only 34 users, clean structured decision instead of free text |
| **Bulbul v4** (`bulbul:v4-flash`) | 20-second spoken verdict in Hindi/Tamil/Malayalam/etc. (v4 added 39 voices Dec 23, 200+ personas) | The emotional wow; Indian-language voice is Sarvam's signature |
| Mayura / Translate (optional UI localization) | Translate UI strings / report card labels | Only 3 products count for leaderboard points; extra products are for users |

Leaderboard counting: at least 3 distinct products must have real calls in the public repo (`sarvam-105b`, `doc_ai`/`sarvam-vision`, `bulbul`, `sarvam-prism` keywords all match the scanner signals).

Cost sanity (credits are universal, ₹100 free on verified signup + hackathon credits): TTS ₹2/1k chars, Document AI ₹0.50/page, Prism and 105B cheap. Avoid long Content Studio dubbing tests (₹40/min/language) — not needed.

---

## 6. Architecture

```
Upload (PDF/JPG) ──► Document AI doc_ai.parse (async job)
                          │ poll status → download markdown/json
                          ▼
                    Prism decisions.create
                    (policy type · participating? · guaranteed additions? · confident?)
                          │
                          ▼
                    Sarvam 105B  ── extraction → typed PolicySchema
                          │                (validated with pydantic, retry on malformed JSON)
                          ▼
                    Verify screen (user confirms / edits fields)
                          │
                          ▼
                 finance/engine.py  (pure Python: IRR/XIRR, 3-way terminal value, break-even)
                          │
              ┌───────────┼───────────────────┐
              ▼           ▼                   ▼
       Bulbul v4 voice  verdict card     report card PNG/PDF
                                        + "questions for your agent"
```

Repo layout (proposed):

```
app/                  web UI (small server + one page, or Streamlit/FastAPI+HTML)
  main.py             upload, job status, verify, verdict endpoints
  ui/                 landing, verify, verdict, report card
finance/
  schema.py           PolicySchema (pydantic), Assumptions
  engine.py           xirr, terminal values, break-even, opportunity cost
  tests/test_engine.py
sarvam/
  parse.py            doc_ai.parse + polling + download
  extract.py          Prism classification + 105B structured extraction
  voice.py            Bulbul verdict audio
samples/              3 pre-cached sample policies + cached extractions
cache/                parse + extraction cache keyed by file hash (demo-safe)
README.md             setup steps, architecture diagram, Sarvam stack table (product → file:line), measured numbers
```

Reliability for live demos and judge testing:
- Pre-cached samples (3) render instantly with zero API calls.
- Live upload runs the real async pipeline with visible progress states; cache by file hash so repeat uploads are instant.
- Extraction failure → show an explicit error and ask for a clearer photo; never silently guess.
- 105B output is parsed into a strict schema; a repair loop plus a "confidence / needs review" flag per field.

---

## 7. Demo assets

### 7.1 The 60-second video

| Time | Shot |
|---|---|
| 0–8s | Landing page, one line: "Every LIC policy hides its real return. Upload yours." |
| 8–22s | Upload a real (or realistic sample) LIC endowment schedule → progress states → extracted fields appear, highlighted next to source lines |
| 22–34s | Verify screen: user confirms/adjusts bonus assumption slider (40 → 45 → 60); Guaranteed floor vs Base estimate vs Upside update live |
| 34–48s | Verdict card: Continue vs Paid-up vs Surrender & reinvest at maturity in ₹; incremental XIRR on remaining premiums; "if you can earn more than 6.4% elsewhere, continuing loses" + FD/Nifty gap |
| 48–60s | Bulbul Hindi/Malayalam voice verdict plays over report card export; closing frame: "Policy X-ray — speak your policy. Sarvam Document AI · 105B · Prism · Bulbul." |

### 7.2 The X/LinkedIn clip (for the 5 wall posts)

30-second screen recording: real policy PDF → 5.4% verdict in a Malayalam voice. One clip, posted on day 3–4; progress screenshots earlier.

---

## 8. Judge-proofing: the three blind spots

| Blind spot | Mitigation built into the product |
|---|---|
| **LIC bonus trap** — schedule shows only Basic Sum Assured, so naive XIRR says 1–2% | Three numbers (guaranteed floor / base estimate / upside), editable bonus rate, FAB-at-maturity note, published-rate footnote |
| **Naive "surrender it" advice** — sunk costs and penalties make that wrong mid-term | 3-way terminal-value comparison at maturity (Continue / Paid-up / Surrender & reinvest), incremental XIRR on remaining premiums, break-even rate, no advice |
| **Live demo vs judge testing** — cached demo fails when judges upload their own file | 3 pre-cached samples for instant exploration **plus** working live PDF/photo upload with real async progress and caching by file hash |

Extra credibility: every number on the verdict card is traceable to an extracted field or an explicit editable assumption; unit test on a hand-checked example; "ask your agent" export instead of recommendations; educational disclaimer.

---

## 9. Leaderboard max plan (100/100, ~30 min total)

| Action | Points | When |
|---|---|---|
| Public repo + Sarvam API call; send update form with Luma email | started 5 (+3 commit) | **Dec 25, before midnight IST** |
| Commit on 5 distinct days (Dec 25–29) | 15 | daily |
| 3 products in repo (Document AI, 105B, Bulbul, Prism — keyword-scanned) | 30 | by Dec 27 |
| 5 approved posts via wall form (tag rules on every post) | 20 | Dec 25, 26, 27, 28, 29 |
| Feedback form `https://tally.so/r/EqK2bo` with real friction found while building | 10 | Dec 28–29 |
| Building stage (working live link or demo clip) | 15 | Dec 26–27 |
| **Shipped** stage: final submission in with README setup steps + working link or demo video | 25 | **submit by 18:00 IST Dec 29** (reviews ~3h, none 12am–8am IST; deadline 00:00 IST Dec 30) |

Rules and gotchas:
- Use the **registered Luma email** on every form; registration is closed (assume the user's email is on the board — verify).
- Final-submission form is not published yet — it will appear on **Discord** (`https://discord.com/invite/5rAsykttcs`) before Dec 30. Check daily.
- The hackathon update form is only for leaderboard points; it is not the final submission.
- Posts count on X, LinkedIn, Instagram, Threads, YouTube, Facebook, Bluesky, Reddit, Medium, DEV, Hashnode. Tag `@SarvamAI`, `@SarvamForDevs`, `#SarvamYearEndHackathon`; submit the link via the wall form.
- Posts should be short screen recordings/screenshots, not text — Sarvam's DevRel reads the wall, and Drishti was showcased off its buildathon work.
- Repo scanner does literal keyword matching on repo text: real SDK calls naturally include `sarvam-105b`, `doc_ai`, `bulbul`, `sarvam-prism`/`decisions.create`.

---

## 10. Day-by-day plan

| Day | Build | Leaderboard |
|---|---|---|
| **Dec 25 (today)** | First 60 min: Document AI smoke test on a real endowment schedule (kill criteria below). Then scaffold repo (keep the existing scaffold or create from scratch), schema, engine with unit test, parse → extract pipeline end to end from CLI on the first sample. | **Commit before midnight IST.** Send update form: started, 3 products listed. Post #1 (extracted fields screenshot). |
| **Dec 26** | Extraction robust on all 3 sample policies; verify screen; deterministic engine wired to extracted schema. | Commit + post #2 (working pipeline clip, 20s). |
| **Dec 27** | Thin web UI: upload → verify → verdict card → voice verdict; deploy public link. | Commit + post #3 (live link + 30s demo). |
| **Dec 28** | Numbers: latency and extraction accuracy on 10–20 cases (honest report), error states, report card export, README with setup steps + architecture + stack table, 60s video. | Commit + post #4 (the metrics post) + feedback form (+10). |
| **Dec 29** | Final hardening on the deployed link; final-submission form on Discord; buffer. | Commit + post #5. **Submit by 18:00 IST.** |

---

## 11. First-hour smoke test and kill criteria

Do this before writing any UI:

1. Create `.env` with `SARVAM_API_KEY` (Indus key management, hackathon gives 1,000 credits).
2. Take one real endowment policy schedule (family's, or a sample PDF from an insurer's site, or a realistic anonymized reconstruction).
3. Run `doc_ai.parse` → poll → download markdown/json. Check: premium, premium frequency, premium-paying term, policy term, sum assured, bonuses/guaranteed additions, maturity year come out cleanly.
4. Run Prism (`decisions.create`) on the parsed text for policy type + participating flags; run 105B to fill the schema.
5. **Go** if the fields extract cleanly or with light 105B structuring. **Pivot before noon** if the real schedule comes out unreadable: try one more sample, and if extraction is fundamentally broken, fall back to **Play B (fitness hotline, Hit the Gym, Voice Agents)** only if telephony provisioning works, else **Play A (reading fluency coach, Read More Books)**. Do not sink the day into forcing it.

Also verify today: (a) the user's Luma email appears on the leaderboard API, (b) whether a Beta Testers email arrived, (c) Discord announcements for the final submission form.

---

## 12. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Document AI misreads a real schedule (tables/columns) | High | Smoke test first; editable verify screen; source links; "needs review" flags; pre-cached samples; honest accuracy numbers |
| Wrong finance math (bonus/surrender/FAB assumptions) | High | Three-number bonus range, editable surrender value input, explicit toggles, hand-checked unit test, auditable inputs |
| Judges upload a policy that breaks the pipeline | Medium | Live upload with progress/error states, caching, honest "not supported" for term/annuity, 3 pre-cached samples |
| Only 2 Save More Money competitors today — more will appear | Medium | Ship early (live link by Dec 27), nail demo + README; be the one with a working live upload and a finance-grade verdict |
| Bonus rates in code differ from LIC's published rates | Medium | Cite source in footnote; user-editable; don't present as guaranteed |
| Leaderboard mechanics missed (no commit Dec 25 / wall form rejections / wrong email) | Medium | Day-1 commit today, post daily before 8 PM IST, use Luma email, check Discord for final form |
| Credits / rate limits on Document AI | Low | Cache parses by hash; 3 pre-cached samples mean the demo never re-parses |

---

## 13. Not yet verified (check before building)

- Document AI's actual extraction quality on a real LIC endowment schedule and a ULIP benefit illustration (smoke test decides).
- LIC published bonus rates and special surrender-value conventions for the sample plans (footnote + editable defaults).
- Sarvam Prism's exact `noul` (yes/no) type name in current SDK 0.1.52 — verify in first call (docs example uses `noul`; the docs example also shows `choice` and `score`).
- Whether the user's Luma email is on the leaderboard and whether a Beta Testers access email arrived.
- Discord `#announcements` / final submission form (login-gated, not yet published).
- Exact final judges and rubric wording (the 90% judges' review comes from the hackathon page; full rubric is not public).

## 14. Sources

- Hackathon page + config, FAQ, leaderboard API, wall API: `https://www.sarvam.ai/year-end-hackathon` (`/faq`, `/wall`, `/api/board`, `/api/wall`).
- Sarvam docs (Context7 / docs.sarvam.ai): Saaras v4, Bulbul v4/v3, Mayura/Translate, Document AI (`doc_ai.parse`), Prism (`decisions.create`), Dictate, Voice Agents, Content Studio, Token Factory, billing/credits, Mulyankan.
- Past winners: BuildIn' Hours (startupgrantsindia + press), Epoch Buildathon (Sarvam/LinkedIn recap), Build with Sarvam showcase (explainx.ai).
- Sarvam cookbook examples (`sarvamai/sarvam-ai-cookbook`): list of what everyone copies.
