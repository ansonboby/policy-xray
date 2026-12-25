# Talktype

Speak Hinglish into any app on your desktop and get clean, code-mixed text where your cursor is — plus a voice-command layer ("make this a leave email") and live Hinglish captions for meetings.

Built for the **Sarvam Year-End Hackathon 2026** — track: **Stop Procrastinating**.

## Status

Day 0 — scaffold + endpoint smoke test. Nothing works yet until `smoke.py` passes.

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # paste your Sarvam API key into .env
.venv/bin/python smoke.py
```

## Planned loop

1. Hold a hotkey, speak Hinglish → `dictate` streaming (Saaras v4 underneath) → text lands in the focused window via `wtype`/clipboard.
2. Second hotkey: voice command → `sarvam-105b` rewrites the selection, `mayura` for translation.
3. Meeting mode: live Hinglish → English captions overlay.
