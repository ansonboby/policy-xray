# Policy X-ray — 44-Second Launch Film Script & Beat Sheet

**Actual rendered duration (`docs/demo.mp4`):** `44.00s` (`1920×1080`, `30 fps`, H.264 High@L4.0 `yuv420p` + AAC `48 kHz` stereo `160 kb/s`, `+faststart`, `3.36 MB` / `3,520,862` bytes)
**Source:** Web-friendly 1080p30 transcode of the HyperFrames Launch Film (`4K60` master kept outside git).
**Legacy builder:** `scripts/build_demo_video.py` is the legacy 45s slide builder and is **not** used to build `docs/demo.mp4`.

---

## HyperFrames Launch Film Beats (`44.0s`)

1. **0s Hook:** `₹1,08,948` more by making a 2-year-old LIC 914 policy paid-up.
2. **One policy / three futures:** Framing the apples-to-apples maturity decision (Continue vs Make Paid-up vs Surrender & Reinvest).
3. **Upload → Extract → Verify:** Document AI → Sarvam Prism → Sarvam 105B → editable Verify screen with source quotes.
4. **Year 2 sample (switch wins):** Continue `₹19.00L` vs Make Paid-up `₹20.09L` (`+₹1,08,948`, break-even `6.90%`).
5. **Year 10 sample (Continue leads):** Continue `₹18.50L` vs Make Paid-up `₹16.39L` vs Surrender + FD `₹14.28L` (break-even `10.5%`, rounded from `10.49%`).
6. **Multilingual + Voice:** Hindi and Tamil verdict screens paired with a real English Bulbul v4 verdict excerpt.
7. **Landing page:** Live money-first landing experience (`policy-xray.vercel.app`).
8. **End card & disclaimer:** Educational analysis only — not personalized financial or insurance advice.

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
