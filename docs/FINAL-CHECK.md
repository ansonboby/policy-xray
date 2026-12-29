# Final Verification Checklist — Policy X-ray

Checked on production on **29 Dec 2026 IST** before the hackathon midnight deadline.

## Live links

| Surface | URL | Expected |
|---|---|---|
| Landing | `https://policy-xray.vercel.app` | Loads, no login |
| Health | `https://policy-xray.vercel.app/api/health` | `{"status":"ok","service":"policy-xray","sarvam_key_configured":true,"languages":11}` |
| Year-2 switch-wins sample | `/?sample=lic_endowment_914_year2&view=verdict` | Make Paid-up ₹20.09L vs Continue ₹19.00L (+₹1,08,948), break-even 6.90% |
| Year-10 continue sample | `/?sample=lic_endowment_914&view=verdict` | Continue ₹18.50L · Paid-up ₹16.39L · Surrender + FD ₹14.28L |
| Money-back 920 sample | `/?sample=lic_money_back_920&view=verdict` | Survival payouts shown, no API calls |
| ULIP sample | `/?sample=ulip_wealth_plan&view=verdict` | 5-year lock-in active, no API calls |

## End-to-end checks

- [x] `pytest` → **29 passed** (unit, API, native-script i18n, STT/LLM fallbacks).
- [x] Production `POST /api/ask` returns 200 with transcript, grounded Hindi answer, and WAV audio (Dictate → 105B → Bulbul path).
- [x] Production `POST /api/voice` returns WAV + `X-Spoken-Text-B64`; cached repeat under 10 ms.
- [x] `POST /api/upload` runs synchronously on Vercel `bom1`; re-verified Dec 29: cold `cache_hit: false` on the synthetic LIC 914 PDF in **5.47s wall** (3.62s server: parse 2.47s, classify 0.11s, extract 1.04s).
- [x] 4 deep links open directly on the verdict screen; all 11 language options render native script.
- [x] Mobile 390×844 and desktop 1440×900 verified visually; no horizontal overflow.
- [x] 2-min judge demo (`docs/demo.mp4`), 44s trailer (`docs/trailer-44s.mp4`), Hindi dub of the trailer (`docs/demo-hi.mp4`) playable from GitHub.

## Repo hygiene

- [x] No `.env`, API keys, or caches committed (`git status` clean; secrets in Vercel env vars only).
- [x] README includes setup steps, tests, architecture, 9-product table with code references, honest limits.
- [x] `docs/SUBMISSION.md` holds copy-paste final submission fields.
- [x] `docs/JUDGES.md` gives a 60-second judge walkthrough.
