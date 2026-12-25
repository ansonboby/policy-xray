"""Smoke-test the Sarvam endpoints Talktype depends on.

Fakes a mic recording round-trip so it runs without a microphone:
  Bulbul TTS (Hinglish sentence) -> WAV -> Saaras codemix -> Dictate -> Mayura -> 105B
"""
import os
import sys
import time
from pathlib import Path

from sarvamai import SarvamAI
from sarvamai.play import save

OUT = Path("smoke_out")
SENTENCE = (
    "Mujhe kal subah ek leave email likhni hai manager ko, "
    "aur ek chhota bug bhi fix karna hai."
)
RULES = (
    "Rewrite the dictation as a ready-to-paste text. Keep Hinglish words in Latin script. "
    "No preamble."
)


def load_env(path=".env"):
    if not Path(path).exists():
        return
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def step(name, fn):
    t = time.perf_counter()
    try:
        out = fn()
        print(f"PASS  {name:<22} {time.perf_counter() - t:6.2f}s")
        return out
    except Exception as e:  # keep going so one dead endpoint doesn't hide the rest
        print(f"FAIL  {name:<22} {time.perf_counter() - t:6.2f}s  {type(e).__name__}: {str(e)[:300]}")
        return None


def main():
    load_env()
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        sys.exit("SARVAM_API_KEY missing. Copy .env.example to .env and paste your key.")
    c = SarvamAI(api_subscription_key=key)
    OUT.mkdir(exist_ok=True)
    wav = OUT / "fake_mic.wav"

    def tts():
        audio = c.text_to_speech.convert(text=SENTENCE, language_code="hi-IN", model="bulbul:v4-flash")
        save(audio, str(wav))
        return wav.stat().st_size

    if step("bulbul v4-flash tts", tts) is None:
        sys.exit("TTS failed; later steps need its WAV. Check the key/credits.")

    def stt():
        with open(wav, "rb") as f:
            r = c.speech_to_text.transcribe(file=f, model="saaras:v4", mode="codemix", language_code="hi-IN")
        print("      transcript:", r.transcript)
        return r.transcript

    def dictate():
        with open(wav, "rb") as f:
            r = c.dictate.transcribe(file=f, language_code="hi-IN", mode="codemix", output_rules=RULES)
        print("      dictate.transcript:", getattr(r, "transcript", None))
        print("      dictate.text:", getattr(r, "text", None))
        print("      dictate.output:", getattr(r, "output", None))
        return r

    def translate():
        r = c.text.translate(
            input=SENTENCE, source_language_code="auto", target_language_code="en-IN",
            mode="modern-colloquial", model="mayura:v1",
        )
        print("      translated:", getattr(r, "translated_text", r))
        return r

    def chat():
        r = c.chat.completions(
            messages=[
                {"role": "system", "content": "Reply in one short sentence."},
                {"role": "user", "content": "Turn this into a polite leave email: " + SENTENCE},
            ],
            model="sarvam-105b", max_tokens=120, temperature=0.2,
        )
        print("      chat:", r.choices[0].message.content.replace("\n", " ")[:300])
        return r

    step("saaras v4 codemix", stt)
    step("dictate (output_rules)", dictate)
    step("mayura translate", translate)
    step("sarvam-105b chat", chat)


if __name__ == "__main__":
    main()
