# Policy X-ray — Final Hackathon Submission Pack

Copy-paste ready fields for the **Sarvam Year-End Hackathon 2026** final Discord submission form.

---

- **Project Name:** `Policy X-ray`
- **Track:** `Save More Money`
- **Registered Email:** `ansonboby@gmail.com`
- **GitHub Repo URL:** `https://github.com/ansonboby/policy-xray`
- **Live Demo URL:** `<PASTE_LIVE_RENDER_OR_HF_URL>`
- **Demo Video URL:** `<PASTE_YOUTUBE_OR_LOOM_OR_X_URL>` _(local file: `docs/demo.mp4`)_

## One-Liner

> Upload any Indian life-insurance policy PDF or photo and see, in ~20 seconds and your own language, what it actually earns and how Continue, Paid-up, and Surrender compare at maturity — zero LLM math.

## 120-Word Description

Every Indian household holding a traditional LIC endowment, money-back policy, or ULIP suspects it earns 4–5%, yet nobody has the real number. Policy X-ray turns any policy schedule PDF or phone photo into an auditable verdict using six Sarvam APIs. Document AI extracts dense multi-page HTML tables; Sarvam Prism classifies policy type, participating clauses, and readability; Sarvam 105B produces Pydantic-validated JSON linked to verbatim source lines. Every rupee, XIRR, bonus range (guaranteed floor, base, upside), and apples-to-apples 3-way comparison (Continue vs Paid-up vs Surrender & Reinvest, including break-even rate) runs strictly in deterministic Python — zero LLM arithmetic. Results appear in 10 Indian languages using curated native-script tables, static templates, Bulbul v4-flash voice verdicts, Saaras v4 "Ask aloud" Q&A, and downloadable PNG/PDF report cards.

*(Word count: 120 words)*

## Sarvam Products Actually Integrated (6 — only real repo calls)

1. **Document AI** (`doc_ai.parse`, async poll → ZIP markdown) — `sarvam/parse.py:94`
2. **Sarvam Prism** (`sarvam-prism` / `decisions.create`) — `sarvam/extract.py:64`
3. **Sarvam 105B** (`sarvam-105b` JSON mode & `sarvam-105b-conversations`) — `sarvam/extract.py:17`, `sarvam/qa.py:16`
4. **Mayura** (`mayura:v1` / `text.translate`) — `sarvam/i18n.py:300`
5. **Bulbul v4** (`bulbul:v4-flash` / `text_to_speech.convert`) — `sarvam/voice.py:17`
6. **Saaras v4** (`saaras:v4` / `mode="codemix"`) — `sarvam/qa.py:15`

*(Token Factory is NOT ticked — intentionally skipped to keep only verified integrations.)*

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

## 3 Instant Pre-Cached Sample Deep Links

Replace `<LIVE_URL>` once deployed:

1. **LIC New Endowment Plan (914) — mid-term participating:** `<LIVE_URL>/?sample=lic_endowment_914&view=verdict`
2. **LIC Money Back 20 Years (920) — survival payouts:** `<LIVE_URL>/?sample=lic_money_back_920&view=verdict`
3. **Sample ULIP Wealth Plan — 5-year lock-in active:** `<LIVE_URL>/?sample=ulip_wealth_plan&view=verdict`

## Disclaimer

Educational analysis only — not personalized financial or insurance advice. Bonus rates, surrender values, and benchmark returns are illustrative, editable assumptions. Verify exact figures with your insurer before acting.
