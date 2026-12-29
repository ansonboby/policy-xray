# Policy X-ray — Final Hackathon Submission Pack

Copy-paste ready fields for the **Sarvam Year-End Hackathon 2026 final submission form** (Tally).

- **Final form (live):** https://tally.so/r/GeLR4p
- **Status:** Submitted Dec 29, 2026 (confirmation: "Your project is in.")
- **Deadline:** Dec 29, 2026, 11:59 PM IST (Dec 30, 12:00 AM IST)
- **Form rules:** One submission per team (only team leader submits); add every member's name and email; repo must be public with README and no keys; demo video ~2 minutes showing problem, solution, and it working; add live link if deployed. Open every link in a private window before submitting.

---

- **Project Name:** `Policy X-ray`
- **Track:** `Save More Money`
- **Registered Email:** `ansonboby@gmail.com`
- **GitHub Repo URL:** `https://github.com/ansonboby/policy-xray`
- **Live Demo URL:** `https://policy-xray.vercel.app`
- **Demo Video URL:** `https://github.com/ansonboby/policy-xray/blob/main/docs/demo.mp4` _(2-min judge demo, 1080p; local file: `docs/demo.mp4`; 44s trailer kept at `docs/trailer-44s.mp4`)_
- **Hindi Dub (Content Studio):** `https://github.com/ansonboby/policy-xray/blob/main/docs/demo-hi.mp4`

## Team & Contact

- **Team:** Policy X-ray (solo)
- **Builder:** Anson Boby
- **Registered email:** ansonboby@gmail.com
- **Discord:** baseplayer23

## Problem Statement (copy-paste)

> Crores of Indian families keep paying LIC endowment and money-back policies for 15–20 years without knowing the real return, or whether making the policy paid-up or surrendering it and investing in an FD would leave more money at maturity. Agents rarely show the XIRR comparison, and general-purpose chatbots cannot be trusted with the arithmetic.

## Track fit (Save More Money — "spend smarter and save more")

> On a 2-year-old LIC 914 policy, Policy X-ray shows that making the policy paid-up stops ₹9,00,000 of future premiums and still leaves ₹1,08,948 more at maturity than continuing. Same policy, same cover, more money saved — with the XIRR and break-even shown.

## Why Policy X-ray wins (judge rubric)

- **Does it work?** Live at `https://policy-xray.vercel.app`; one-click pre-cached samples plus real PDF/photo upload running in Mumbai (`bom1`).
- **Sarvam depth:** 9 real integrations, each doing a distinct job — Document AI parses, Prism classifies, 105B extracts with citations and answers questions, Dictate/Saaras hear follow-ups, Token Factory is the LLM fallback, Mayura translates freeform Q&A, Bulbul speaks the verdict, Content Studio dubs the Hindi demo.
- **Usefulness:** Answers a real money decision for an existing policy: Continue vs Make Paid-up vs Surrender + FD at maturity, with XIRR, break-even rate, and the rupee difference.
- **Originality:** Not another budgeting/UPI/card-spend tracker — the only entry focused on the surrender-vs-paid-up math of an existing LIC policy, with zero LLM arithmetic.
- **Polish:** Clear README and 60-second judge walkthrough, 2-min judge demo + 44s trailer + Hindi dub, source citations, editable assumptions, honest limits and disclaimer, 10 Indian languages + English with native-script finance terms.

## Deadline reminder

- Leaderboard update and social-post forms close at **Dec 30, 2026, 12:00 AM IST** (the midnight between Dec 29 and Dec 30).
- The final submission form is shared on **Discord** before Dec 30. Submit it as soon as it appears; do not wait for the last hour.

## One-Liner

> Should you keep paying this LIC policy? Upload the PDF or photo to compare Continue, Paid-up, and Surrender + FD at maturity with XIRR, break-even, and a voice verdict in 10 Indian languages. For a 2-year-old LIC 914 policy, making it paid-up leaves ₹1,08,948 more at maturity than continuing — unless you can beat 6.9%/yr elsewhere.

## Description

Policy X-ray is not a fine-print reader: it is a return calculator for the life-insurance policy your family already pays for. Upload an LIC endowment, money-back, or ULIP PDF or photo; Document AI reads the tables, Sarvam Prism classifies the policy, and Sarvam 105B returns Pydantic-validated fields with source citations. You verify the numbers, then deterministic Python — zero LLM arithmetic — computes real XIRR, three bonus scenarios, and maturity wealth of Continue vs Make Paid-up vs Surrender and reinvest, plus break-even and incremental XIRR. Bulbul v4-flash speaks the verdict in 10 Indian languages; Dictate hears spoken follow-ups (Saaras v4 fallback), and Token Factory's glm5.3-flash backs up 105B answers. On a 2-year-old LIC 914 policy, making it paid-up leaves ₹1,08,948 more at maturity than continuing.

*(Word count: 125 words)*

## Judge Walkthrough (60 Seconds)

- Open `https://policy-xray.vercel.app` and click **Try a sample** to load the pre-cached **Year-2 switch-wins policy** (`lic_endowment_914_year2`, zero API calls): **Make Paid-up ₹20.09L (+₹1,08,948 vs Continue ₹19.00L), break-even 6.90%**.
- Read the winner callout directly above the summary and open the Year 10 Continue sample (`?sample=lic_endowment_914&view=verdict`) to contrast a later-stage policy (**Continue ₹18.50L · Paid-up ₹16.39L · Surrender + FD ₹14.28L · break-even 10.5%**).
- Switch to Hindi or Tamil and click **Play verdict** (Bulbul v4-flash), or upload your own PDF/photo (runs synchronously in `bom1`; pre-cached samples instant, cold 1-page sample ~5s, real 4-page LIC PDF ~22s; 4 MB browser guard).

## Sarvam Products Actually Integrated (9 — only real repo calls)

1. **Document AI** (`doc_ai.parse`, async poll → ZIP markdown) — `sarvam/parse.py:94`
2. **Sarvam Prism** (`sarvam-prism` / `decisions.create`) — `sarvam/extract.py:64`
3. **Sarvam 105B** (`sarvam-105b` JSON mode & `sarvam-105b-conversations`) — `sarvam/extract.py:17`, `sarvam/qa.py:160`
4. **Mayura** (`mayura:v1` / `text.translate`) — `sarvam/i18n.py:300`
5. **Bulbul v4** (`bulbul:v4-flash` / `text_to_speech.convert`) — `sarvam/voice.py:17`
6. **Saaras v4** (`saaras:v4` / `mode="codemix"`) — `sarvam/qa.py:74`
7. **Dictate** (`client.dictate.transcribe`, clean style + insurance-term vocabulary) — `sarvam/qa.py:59`
8. **Token Factory** (`POST /v2/chat/completions`, `glm5.3-flash` fallback) — `sarvam/qa.py:83`
9. **Content Studio** (`client.dubbing.create` / `upload` / `start`, Hindi video dub) — `scripts/dub_demo.py:22`

*(Voice Agents and Cowork are NOT ticked — intentionally skipped to keep only verified integrations.)*

## Supported Indian Languages (10 + English)

1. Hindi (`hi-IN`, हिन्दी)
2. Bengali (`bn-IN`, বাংলা)
3. Gujarati (`gu-IN`, ગુજરાતી)
4. Kannada (`kn-IN`, ಕನ್ನಡ)
5. Malayalam (`ml-IN`, മലയാളം)
6. Marathi (`mr-IN`, मराठी)
7. Odia (`od-IN`, ଓଡ଼ିଆ)
8. Punjabi (`pa-IN`, ਪੰਜਾਬੀ)
9. Tamil (`ta-IN`, தமிழ்)
10. Telugu (`te-IN`, తెలుగు)
*(Plus English `en-IN`.)*

## 4 Instant Pre-Cached Sample Deep Links

All 4 deep links are verified supported via `URLSearchParams` (`?sample=<id>&view=verdict`, plus optional `&lang=<code>`):

1. **LIC New Endowment Plan (914) — mid-term participating:** `https://policy-xray.vercel.app/?sample=lic_endowment_914&view=verdict`
2. **LIC New Endowment (914) · Year 2 — switch-wins (Make Paid-up highest):** `https://policy-xray.vercel.app/?sample=lic_endowment_914_year2&view=verdict`
3. **LIC Money Back 20 Years (920) — survival payouts:** `https://policy-xray.vercel.app/?sample=lic_money_back_920&view=verdict`
4. **Sample ULIP Wealth Plan — 5-year lock-in active:** `https://policy-xray.vercel.app/?sample=ulip_wealth_plan&view=verdict`

## Disclaimer

Educational analysis only — not personalized financial or insurance advice. Bonus rates, surrender values, and benchmark returns are illustrative, editable assumptions. Verify exact figures with your insurer before acting.
