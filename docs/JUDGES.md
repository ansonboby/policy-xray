# Policy X-ray — Judge One-Pager

**Track:** Save More Money · **Sarvam Year-End Hackathon 2026** · Solo builder: Anson Boby

## The idea in one line

Policy X-ray is a return calculator for the life-insurance policy your family already pays for: upload an LIC endowment / money-back / ULIP policy PDF or photo and compare **Continue**, **Make Paid-up**, and **Surrender + FD** at maturity with real XIRR, break-even rate, and a spoken verdict in 10 Indian languages.

## What judges can try in 60 seconds (zero login, zero upload)

1. Open **https://policy-xray.vercel.app**.
2. Click **Try a sample → Year 2 (LIC New Endowment 914)**: Make Paid-up **₹20.09L** vs Continue **₹19.00L** → **+₹1,08,948** at maturity; break-even **6.90%/yr**.
3. Open **Year 10 LIC 914**: Continue wins **₹18.50L** vs Paid-up **₹16.39L** vs Surrender + FD **₹14.28L**; break-even **10.5%/yr**.
4. Switch to Hindi / Tamil / any of 10 Indian languages and press **Play verdict** to hear Bulbul v4-flash.
5. Click **Report card** (1080×1350 PNG) or **Questions for agent** (printable sheet of exact figures to confirm with LIC).

Pre-cached sample links:

- https://policy-xray.vercel.app/?sample=lic_endowment_914&view=verdict
- https://policy-xray.vercel.app/?sample=lic_endowment_914_year2&view=verdict
- https://policy-xray.vercel.app/?sample=lic_money_back_920&view=verdict
- https://policy-xray.vercel.app/?sample=ulip_wealth_plan&view=verdict

## Why it is useful (and original)

- Most Indian households hold a traditional LIC policy for years without knowing its actual annualised return or whether stopping future premiums leaves more money at maturity.
- Unlike fine-print readers, Policy X-ray computes **rupee outcomes** and a **decision**: Continue vs Make Paid-up vs Surrender & reinvest, with XIRR, three bonus scenarios, break-even rate, and incremental return.
- Numbers are **deterministic pure Python** (`finance/engine.py`) — zero LLM arithmetic. The user verifies extracted fields, with verbatim source snippets and amber flags, before any verdict appears.
- Voice-first for Bharat: spoken verdict and follow-up Q&A in 10 Indian languages with curated native-script finance terms (not machine-mangled translations).

## Sarvam depth (9 products genuinely called in repo)

| Product | Role in Policy X-ray | Code |
|---|---|---|
| **Document AI** | Parses policy PDF / phone photo schedules into markdown + tables | `sarvam/parse.py` |
| **Sarvam Prism** | Classifies policy type, participating flag, GA/FAB/readability | `sarvam/extract.py` |
| **Sarvam 105B** | Structures markdown into Pydantic `PolicySchema`; grounds "Ask aloud" answers; JSON retry/repair | `sarvam/extract.py`, `sarvam/qa.py` |
| **Dictate** | Primary STT for voice questions, with insurance-term vocabulary (`LIC`, `FAB`, `surrender value`, `XIRR`) | `sarvam/qa.py` |
| **Saaras v4** | Codemix STT fallback for voice questions | `sarvam/qa.py` |
| **Token Factory** | `glm5.3-flash` open-weight fallback for grounded answers if 105B is unavailable | `sarvam/qa.py` |
| **Mayura** | Translates freeform Q&A answers into 10 Indian languages | `sarvam/i18n.py` |
| **Bulbul v4-flash** | Speaks ~20s verdicts and Q&A replies across 10 Indian languages, cached | `sarvam/voice.py` |
| **Content Studio** | Dubs the 44s launch trailer into Hindi (`docs/demo-hi.mp4`) | `scripts/dub_demo.py` |

## Does it work? Evidence

- **29 automated tests pass** (`pytest`, zero live API calls): API endpoints, 4 pre-cached samples, language coverage, native-script checks, guard rails, Dictate/Token Factory fallbacks.
- Real policy benchmarks (honest, including failures) are in the [README](../README.md#measured-numbers--honest-accuracy-evaluation-n--4): 2 real multi-page LIC PDFs extracted core fields exactly; a deliberately degraded phone photo had 3 field drifts and is documented as the reason Verify-before-verdict is mandatory.
- Live upload runs synchronously in Mumbai (`bom1`); cold real 4-page PDF ~18–22s; cached samples ~instant.
- **No login, no database, no analytics.** PDFs go only to Sarvam APIs for parsing/extraction; cache is ephemeral.

## Honest limits

- Year-0 / new-policy illustrations show full-term XIRR only (no mid-term 3-way decision yet).
- Term, annuity, and health policies are rejected with a clear message.
- Tax, GST, riders, and policy loans are excluded; bonus and surrender values are editable estimates to verify with the insurer.
- The report-card PNG is English-only; on-screen verdict, voice, and Ask aloud are localised.

## Links

- Live: https://policy-xray.vercel.app
- Repo: https://github.com/ansonboby/policy-xray
- 2-min judge demo: https://github.com/ansonboby/policy-xray/blob/main/docs/demo.mp4
- 44s launch trailer: https://github.com/ansonboby/policy-xray/blob/main/docs/trailer-44s.mp4
- Hindi dub of the trailer (Content Studio): https://github.com/ansonboby/policy-xray/blob/main/docs/demo-hi.mp4
