# Post-Deploy Verification Checklist

Run these checks immediately after Render Blueprint (`render.yaml`) or Hugging Face Spaces Docker (`Dockerfile`) publishes the live URL.

Live URL: `<PASTE_LIVE_URL>`

---

## 1. Secret & Build Hygiene
- [ ] `SARVAM_API_KEY` set **only** in the host dashboard environment variables / Space Secrets (never committed, no `.env` in container).
- [ ] Confirm public repo has no `cache/`, `smoke_out/`, `local_docs/`, or real policy PDFs.

## 2. Health & Cold-Start Timing
Record actual wake-up timing from an idle container:
- [ ] Run:
  ```bash
  time curl -fsS "<LIVE_URL>/api/health"
  ```
- [ ] Expected JSON: `{"status":"ok","service":"policy-xray","sarvam_key_configured":true,"languages":11}`
- [ ] Record cold-start latency: `____ s`
- [ ] Record warm `/api/health` latency: `____ s`

## 3. Pre-Cached Samples (0 API Calls)
- [ ] Open `<LIVE_URL>/` at `390×844` mobile viewport — hero payoff (`₹18.50L · 5.55% XIRR`) visible above the fold, no horizontal scroll.
- [ ] Click **`Try a sample →`** — loads `LIC 914` verdict instantaneously.
- [ ] Open `/?sample=lic_money_back_920&view=verdict` — loads Money Back 920 with survival payouts.
- [ ] Open `/?sample=ulip_wealth_plan&view=verdict` — loads ULIP with 5-year lock-in note.
- [ ] Switch language picker across `hi`, `ta`, `bn` — pure native script (only acronyms `XIRR`, `FD`, `SIP`, `LIC`, `ULIP`, `SA`, `FAB`, `Nifty` Latin).

## 4. Live Sarvam Endpoints
- [ ] Tap **`▶ Listen to verdict`** in Hindi (`hi`) — plays valid Bulbul v4-flash audio; second click returns cache hit (`X-Cache-Hit: true`).
- [ ] Tap **`▶ Listen to verdict`** in Tamil (`ta`) — plays valid Bulbul v4-flash audio.
- [ ] Test **Ask aloud** (typed question or mic) — returns grounded answer quoting exact policy numbers + spoken WAV reply.
- [ ] Upload 1 digital policy PDF — completes `parsing → classifying → extracting → ready`, shows amber review highlights & verbatim source quotes.
- [ ] Verify PWA installability: `/manifest.json` returns `200`, icons load cleanly (`icon-192.png`, `icon-512.png`).

## 5. Final Repo & Form Updates
- [ ] Paste live URL into `README.md` (`Live demo:` line) — commit & push (counts toward daily streak!).
- [ ] Paste demo video link into `README.md` (`Demo video:` line).
- [ ] Update `docs/SUBMISSION.md` placeholders.
- [ ] Submit Update form + Feedback form (`https://tally.so/r/EqK2bo`) + Final Discord form before **18:00 IST Dec 29, 2026**.
- [ ] Rotate `SARVAM_API_KEY` after judging concludes.
