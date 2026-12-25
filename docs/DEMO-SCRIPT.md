# Policy X-ray — 60-Second Demo Video Script & Shot List

**Target duration:** 58–60 seconds (9:16 portrait or 16:9 screen capture with mobile 390×844 viewport framed)
**Recording note:** Capture pre-warmed sample paths cleanly (instant UI), live upload (sped 2× with elapsed timer visible if >10s), and **real Bulbul v4-flash audio** recorded directly from browser output (Hindi & Tamil).

---

## Shot List & Timing

| Time | Visual / Shot | On-Screen Action | Narration / Voiceover |
|---|---|---|---|
| **0:00–0:07** | Physical policy / printed LIC schedule on desk → phone camera snaps a photo | Tap **Take Photo** (`capture="environment"`) on 390×844 PWA | *"Everyone with a parent's LIC policy suspects it earns 4 to 5%. Nobody knows the real number."* |
| **0:07–0:18** | Upload progress card ticking live (`parsing → classifying → extracting → ready`) | Show Document AI → Prism → 105B stage dots advancing | *"Policy X-ray scans the PDF or photo with Sarvam Document AI, classifies clauses with Prism, and extracts fields with Sarvam 105B."* |
| **0:18–0:27** | Verify screen with amber `Review` highlights & verbatim source quotes | Adjust bonus slider `45 → 40 → 60`; enter surrender value `₹3.5L` | *"Every number links to its exact source line. Zero LLM math — pure Python runs every calculation."* |
| **0:27–0:39** | Dark ink **X-ray Film Verdict Band** snaps into view (`₹18.50L · 5.55% XIRR`) | Scroll slightly to show Floor / Base / Upside + `Break-even 10.49%` + 3 Futures bars | *"Guaranteed floor 3.1%, base 5.55%, upside 6.2%. And in this sample, at year 10 with a ₹3.5L surrender value and ₹4L vested bonus, continuing earns 10.49% — so blindly surrendering for a 7% FD actually loses money."* |
| **0:39–0:49** | Tap sticky language picker → switch `EN → हिन्दी (HI)` → tap **`▶ निर्णय सुनें`** | Switch to **`தமிழ் (TA)`** briefly to show pure native script (`உத்தரவாத குறைந்தபட்சம்`) | *[Let real Bulbul v4-flash Hindi verdict audio play ~8s — clean pure Devanagari script!]* |
| **0:49–0:55** | Tap **Mic** in Ask Aloud → ask *"Should I make it paid-up?"* (or tap Report Card PNG) | Show Saaras v4 transcript → grounded 105B answer → Bulbul reply + Report Card PNG preview | *"Ask follow-up questions aloud in your language — answers quote only verified numbers."* |
| **0:55–1:00** | Clean end card: Landing hero on desktop (`1440×900`) + GitHub URL + live URL | Hold 4 seconds | *"Policy X-ray. Six Sarvam APIs. Ten Indian languages. Built for Save More Money."* |

---

## Pre-Recording Checklist

- [ ] Pre-warm Bulbul v4-flash audio cache for `lic_endowment_914` in `hi` and `ta` before hitting record so playback starts immediately.
- [ ] Frame browser at `390×844` (DevTools device mode, `100%` scale) or record desktop `1440×900` opening/closing.
- [ ] Keep **real** user policy numbers blurred/cropped if recording a personal bond — otherwise use the synthetic `LIC 914` sample or public anonymized `liafi.co.in` illustration.
- [ ] Record browser audio cleanly (OBS / PipeWire / `pw-record`) so Bulbul voice comes through crisp.
- [ ] Upload to YouTube (Unlisted) or Loom/X clip, paste link into `README.md` and final submission form before **18:00 IST Dec 29**.

## Automated Pre-Warm Command (Optional)

Run this once locally to pre-warm `hi` & `ta` WAVs for `lic_endowment_914` so demo playback is instantaneous (`~9 ms`):

```bash
.venv/bin/python -c "
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
s = c.get('/api/samples/lic_endowment_914').json()
for lc in ['hi', 'ta']:
    r = c.post('/api/voice', json={'policy': s['policy'], 'assumptions': s['assumptions'], 'lang': lc})
    print(lc, r.status_code, len(r.content), r.headers.get('X-Cache-Hit'))
"
```
