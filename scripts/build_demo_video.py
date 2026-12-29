"""Auto-render docs/trailer-44s.mp4 (~45s, 1280x720 H.264+AAC, <8 MB) from the real local app.

Captures live 390x844 views via headless Chromium CDP + cached Bulbul v4-flash
English & Hindi WAV audio (trimmed at clean sentence boundaries), adds readable
money-first captions, and muxes everything cleanly with ffmpeg.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
import wave
from pathlib import Path
from typing import Optional

import httpx
import websockets
from PIL import Image, ImageDraw, ImageFont

OUT = Path("smoke_out/demo_build")
FINAL_MP4 = Path("docs/trailer-44s.mp4")
PORT = 8779
CDP_PORT = 9229
BASE_URL = f"http://127.0.0.1:{PORT}"

W, H = 1280, 720
FONT_BOLD = "/home/anson/.local/share/fonts/Inter-var.ttf"
FONT_REG = "/home/anson/.local/share/fonts/Inter-var.ttf"
FONT_DISPLAY = "/home/anson/.local/share/fonts/Fraunces-var.ttf"
FONT_DEVA = "/usr/share/fonts/noto/NotoSansDevanagari-Bold.ttf"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Timed out waiting for {url}")


async def _cdp_call(ws, msg_id: int, method: str, params: Optional[dict] = None) -> dict:
    payload = {"id": msg_id, "method": method}
    if params:
        payload["params"] = params
    await ws.send(json.dumps(payload))
    while True:
        raw = json.loads(await ws.recv())
        if raw.get("id") == msg_id:
            if "error" in raw:
                raise RuntimeError(f"CDP {method} error: {raw['error']}")
            return raw.get("result", {})


async def _capture_scenes() -> dict[str, Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    # Query CDP tab websocket
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list").read())
    page = next(t for t in tabs if t.get("type") == "page")
    ws_url = page["webSocketDebuggerUrl"]

    paths: dict[str, Path] = {}
    mid = 1

    async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
        await _cdp_call(ws, mid, "Page.enable"); mid += 1
        await _cdp_call(
            ws,
            mid,
            "Emulation.setDeviceMetricsOverride",
            {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True},
        ); mid += 1

        async def snap(name: str, url: Optional[str] = None, js: Optional[str] = None, wait_s: float = 0.8) -> None:
            nonlocal mid
            if url:
                await _cdp_call(ws, mid, "Page.navigate", {"url": url}); mid += 1
                await asyncio.sleep(wait_s + 0.5)
            if js:
                await _cdp_call(ws, mid, "Runtime.evaluate", {"expression": js, "awaitPromise": True}); mid += 1
                await asyncio.sleep(wait_s)
            res = await _cdp_call(ws, mid, "Page.captureScreenshot", {"format": "png"}); mid += 1
            p = OUT / f"raw_{name}.png"
            p.write_bytes(base64.b64decode(res["data"]))
            paths[name] = p
            print(f"CAPTURED {name} ({p.stat().st_size // 1024} KB)")

        # 1. Landing preview (390x844) with new H1 + tearsheet
        await snap("landing", url=f"{BASE_URL}/", wait_s=0.9)

        # 2. Year-2 switch-wins verdict scrolled so break-even + 3 Futures ledger are both visible
        await snap(
            "year2_futures",
            url=f"{BASE_URL}/?sample=lic_endowment_914_year2&view=verdict",
            js="""
            (() => {
              const be = document.getElementById('metricPrimaryVal');
              const paths = document.getElementById('pathsContainer');
              if (be) {
                const row = be.closest('.metric-grid, .metrics-grid, .metrics, .verdict-metrics') || be.parentElement?.parentElement || be;
                const mTop = row.getBoundingClientRect().top + window.scrollY;
                const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
                window.scrollTo(0, Math.max(0, Math.min(maxScroll, Math.round(mTop - 18))));
              } else if (paths) {
                paths.scrollIntoView({block: 'center'});
              }
              return new Promise(r => setTimeout(r, 500));
            })()
            """,
            wait_s=0.6,
        )

        # 3. Verdict EN (lic_endowment_914) hero band (₹18.50L · 5.55% XIRR)
        await snap(
            "verdict_en",
            url=f"{BASE_URL}/?sample=lic_endowment_914&view=verdict",
            wait_s=1.0,
        )

        # 4. Verify screen from lic_endowment_914 with edit fields open
        await snap(
            "verify",
            js="document.getElementById('editFieldsBtn').click(); window.scrollTo(0, 120); new Promise(r => setTimeout(r, 500));",
            wait_s=0.5,
        )

        # 5. Verdict HI (lic_endowment_914, lang=hi)
        await snap(
            "verdict_hi",
            url=f"{BASE_URL}/?sample=lic_endowment_914&view=verdict&lang=hi",
            wait_s=1.0,
        )

        # 6. Desktop 1440x900 end card (reset lang to English after HI slide)
        await _cdp_call(
            ws,
            mid,
            "Emulation.setDeviceMetricsOverride",
            {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
        ); mid += 1
        await snap(
            "desktop_end",
            url=f"{BASE_URL}/",
            js="const s = document.getElementById('langSelect'); if (s) { s.value = 'en'; s.dispatchEvent(new Event('change')); } new Promise(r => setTimeout(r, 400));",
            wait_s=0.6,
        )

    return paths


def _compose_phone_slide(
    idx: int,
    total: int,
    kicker: str,
    title: str,
    body: str,
    phone_png: Path,
    out_png: Path,
    *,
    is_deva: bool = False,
) -> Path:
    bg = Image.new("RGB", (W, H), (14, 17, 16))  # #0E1110 matte carbon
    d = ImageDraw.Draw(bg)

    # Top brand mark & slide counter (zero scanlines!)
    d.text((64, 46), "Policy X-ray", font=_font(FONT_BOLD, 20), fill=(244, 245, 242))
    d.text((64, 74), "Sarvam Year-End Hackathon 2026  /  Save More Money", font=_font(FONT_REG, 15), fill=(156, 166, 162))
    d.text((64, H - 58), f"{idx:02d} / {total:02d}   Educational analysis only — zero LLM math", font=_font(FONT_REG, 15), fill=(140, 150, 146))

    # Left column editorial caption
    d.text((64, 174), kicker, font=_font(FONT_BOLD, 16), fill=(147, 180, 255))
    t_font = _font(FONT_DEVA if is_deva else FONT_DISPLAY, 40)
    # Word wrap title
    y_cur = 212
    words = title.split()
    line = ""
    for w in words:
        cand = (line + " " + w).strip()
        if d.textlength(cand, font=t_font) > 590:
            d.text((64, y_cur), line, font=t_font, fill=(250, 248, 243))
            y_cur += 50
            line = w
        else:
            line = cand
    if line:
        d.text((64, y_cur), line, font=t_font, fill=(250, 248, 243))
        y_cur += 62

    # Word wrap body
    b_font = _font(FONT_REG, 21)
    line = ""
    for w in body.split():
        cand = (line + " " + w).strip()
        if d.textlength(cand, font=b_font) > 580:
            d.text((64, y_cur), line, font=b_font, fill=(212, 224, 219))
            y_cur += 31
            line = w
        else:
            line = cand
    if line:
        d.text((64, y_cur), line, font=b_font, fill=(212, 224, 219))

    # Right column sleek phone bezel with live 390x844 capture
    phone = Image.open(phone_png).convert("RGB")
    target_h = 626
    target_w = int(phone.width * (target_h / phone.height))
    phone = phone.resize((target_w, target_h), Image.Resampling.LANCZOS)

    px = W - target_w - 92
    py = (H - target_h) // 2
    bezel = 12
    d.rounded_rectangle(
        [px - bezel, py - bezel, px + target_w + bezel, py + target_h + bezel],
        radius=28,
        fill=(22, 26, 25),
        outline=(64, 72, 70),
        width=2,
    )
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, target_w, target_h], radius=20, fill=255)
    bg.paste(phone, (px, py), mask)

    bg.save(out_png, "PNG")
    return out_png


def _compose_desktop_end(desktop_png: Path, out_png: Path) -> Path:
    bg = Image.new("RGB", (W, H), (14, 17, 16))
    d = ImageDraw.Draw(bg)

    shot = Image.open(desktop_png).convert("RGB")
    sw = 780
    sh = int(shot.height * (sw / shot.width))
    shot = shot.resize((sw, sh), Image.Resampling.LANCZOS)
    sx = (W - sw) // 2
    sy = 38
    d.rounded_rectangle([sx - 3, sy - 3, sx + sw + 3, sy + sh + 3], radius=14, outline=(64, 72, 70), width=2)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], radius=12, fill=255)
    bg.paste(shot, (sx, sy), mask)

    d.text((W // 2, 578), "Policy X-ray · Save More Money", font=_font(FONT_DISPLAY, 34), fill=(244, 245, 242), anchor="mm")
    d.text((W // 2, 626), "Deterministic pure-Python math · 6 Sarvam APIs · live upload 4.4s cold", font=_font(FONT_REG, 20), fill=(212, 224, 219), anchor="mm")
    d.text((W // 2, 668), "policy-xray.vercel.app", font=_font(FONT_BOLD, 21), fill=(147, 180, 255), anchor="mm")
    bg.save(out_png, "PNG")
    return out_png


def _ensure_en_verdict_wav() -> Path:
    """Use cached EN WAV if present, or synthesize one crisp English verdict WAV."""
    out_wav = OUT / "en_verdict.wav"
    if out_wav.exists():
        return out_wav
    # Synthesize fresh English verdict directly from our Pass A static template
    from sarvam.client import get_client
    from sarvam.voice import generate_verdict_audio
    from finance.engine import analyze_policy
    from finance.schema import Assumptions, PolicySchema

    samples = json.loads(Path("samples/samples.json").read_text())
    pol = PolicySchema.model_validate(samples[0]["policy"])
    verdict = analyze_policy(pol, Assumptions())
    wav_bytes, _, _ = generate_verdict_audio(pol, verdict, "en", client=get_client(), cache_dir=Path("cache"))
    out_wav.write_bytes(wav_bytes)
    print(f"SYNTH EN VERDICT WAV: {len(wav_bytes) // 1024} KB")
    return out_wav


def _find_hi_wav() -> Path:
    hi_files = sorted(Path("cache/audio").glob("hi_*.wav"))
    if hi_files:
        return hi_files[0]
    from sarvam.client import get_client
    from sarvam.voice import generate_verdict_audio
    from finance.engine import analyze_policy
    from finance.schema import Assumptions, PolicySchema

    samples = json.loads(Path("samples/samples.json").read_text())
    pol = PolicySchema.model_validate(samples[0]["policy"])
    verdict = analyze_policy(pol, Assumptions())
    wav_bytes, _, _ = generate_verdict_audio(pol, verdict, "hi", client=get_client(), cache_dir=Path("cache"))
    out_wav = OUT / "hi_verdict.wav"
    out_wav.write_bytes(wav_bytes)
    return out_wav


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    FINAL_MP4.parent.mkdir(parents=True, exist_ok=True)

    # Start uvicorn + headless chromium
    uv = subprocess.Popen(
        [".venv/bin/uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    ch = subprocess.Popen(
        [
            "chromium",
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--remote-debugging-port={CDP_PORT}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_http(f"{BASE_URL}/api/health")
        _wait_http(f"http://127.0.0.1:{CDP_PORT}/json/version")
        raw = asyncio.run(_capture_scenes())
    finally:
        ch.terminate()
        uv.terminate()
        ch.wait(timeout=5)
        uv.wait(timeout=5)

    # Ensure real Bulbul v4-flash English + Hindi verdict WAVs (no repeat API calls)
    en_wav = _ensure_en_verdict_wav()
    hi_wav = _find_hi_wav()
    en_full_dur = _wav_duration(en_wav)
    hi_full_dur = _wav_duration(hi_wav)
    # Trim at verified sentence-boundary silences so the full video lands cleanly at ~45s
    # EN 0..8.58s: "Over 20 years, your guaranteed floor is 3.1%, base estimate is 5.55%, and upside is 6.22%."
    # HI 0..14.70s: "LIC के न्यू एंडोमेंट प्लान 914 ... 3.1% ... 5.5% ... 3.4 लाख रुपये 7% फिक्स्ड डिपॉजिट से पीछे।"
    en_dur = min(en_full_dur, 8.58)
    hi_dur = min(hi_full_dur, 14.70)
    print(f"AUDIO: EN={en_full_dur:.2f}s (trimmed {en_dur:.2f}s), HI={hi_full_dur:.2f}s (trimmed {hi_dur:.2f}s)")

    # Build 6 money-first 1280x720 slides synced tightly to the trimmed audio (~45.3s total)
    slides_spec = [
        ("slide_01.png", 4.0, "phone", (
            "The Money Question",
            "Should you keep paying this LIC policy?",
            "Upload a policy PDF or phone photo. Above the fold, Policy X-ray shows real returns and 3-way maturity outcomes in zero API calls.",
            raw["landing"],
        )),
        ("slide_02.png", 7.0, "phone", (
            "Switch-Wins · Year 2",
            "A 2-year-old LIC policy: paid-up leaves ₹1.09L more at maturity.",
            "Continue ₹19.00L · Make Paid-up (Highest) ₹20.09L (+₹1,08,948) · Surrender + FD ₹19.20L · Break-even 6.90%.",
            raw["year2_futures"],
        )),
        ("slide_03.png", max(6.0, en_dur + 1.0), "phone", (
            "Deterministic Verdict · EN",
            "₹18.50L base maturity · 5.55% XIRR. Pure-Python math, zero LLM arithmetic.",
            "LIC 914 (Year 10): Guaranteed floor 3.10%, base 5.55%, upside 6.22%. Playing Bulbul v4 English voice verdict.",
            raw["verdict_en"],
        )),
        ("slide_04.png", 4.0, "phone", (
            "Verify Before Computing",
            "Every field traced to its source and editable.",
            "Document AI · Prism · 105B. Review amber highlights, inspect verbatim source quotes, and adjust bonus or surrender assumptions before the verdict.",
            raw["verify"],
        )),
        ("slide_05.png", max(6.0, hi_dur + 1.0), "phone", (
            "10 Indian Languages · HI",
            "10 Indian languages, spoken by Bulbul v4.",
            "Curated native-script finance term tables + static Python templates — zero mistranslation. Playing Bulbul v4 Hindi verdict.",
            raw["verdict_hi"],
        )),
        ("slide_06.png", 5.0, "desktop", (
            "", "", "", raw["desktop_end"],
        )),
    ]

    concat_txt = OUT / "concat.txt"
    lines = []
    slide_starts: list[float] = []
    total_dur = 0.0
    for idx, (fname, dur, kind, args) in enumerate(slides_spec, start=1):
        out_png = OUT / fname
        if kind == "phone":
            kicker, title, body, p_png = args
            _compose_phone_slide(idx, len(slides_spec), kicker, title, body, p_png, out_png)
        else:
            _compose_desktop_end(args[3], out_png)
        slide_starts.append(total_dur)
        lines.append(f"file '{out_png.resolve()}'")
        lines.append(f"duration {dur:.3f}")
        print(f"SLIDE {idx:02d} ({fname}): start={total_dur:.2f}s dur={dur:.2f}s end={total_dur + dur:.2f}s")
        total_dur += dur
    lines.append(f"file '{(OUT / slides_spec[-1][0]).resolve()}'")
    concat_txt.write_text("\n".join(lines) + "\n")

    # Build exact synchronized audio track matching new slide order:
    # Slide 1 (0..4.0s) & Slide 2 (4.0..11.0s): silent
    # Slide 3 (11.0..20.58s): EN Bulbul v4 (trimmed cleanly at sentence end)
    # Slide 4 (20.58..24.58s): silent
    # Slide 5 (24.58..40.28s): HI Bulbul v4 (trimmed cleanly at sentence end)
    # Slide 6 (40.28..45.28s): silent
    en_start_ms = int(round(slide_starts[2] * 1000))
    hi_start_ms = int(round(slide_starts[4] * 1000))
    en_fade_st = max(0.0, en_dur - 0.12)
    hi_fade_st = max(0.0, hi_dur - 0.12)
    filter_complex = (
        f"[1:a]atrim=0:{en_dur:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=out:st={en_fade_st:.3f}:d=0.12,aresample=44100,"
        f"adelay={en_start_ms}|{en_start_ms}[aen];"
        f"[2:a]atrim=0:{hi_dur:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=out:st={hi_fade_st:.3f}:d=0.12,aresample=44100,"
        f"adelay={hi_start_ms}|{hi_start_ms}[ahi];"
        f"[aen][ahi]amix=inputs=2:normalize=0,apad=whole_dur={total_dur:.3f}[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(en_wav),
        "-i", str(hi_wav),
        "-filter_complex", filter_complex,
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "24",
        "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-b:a", "128k",
        "-t", f"{total_dur:.3f}",
        "-movflags", "+faststart",
        str(FINAL_MP4),
    ]
    print("RUNNING FFMPEG...")
    subprocess.run(cmd, check=True)
    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE -> {FINAL_MP4} ({total_dur:.1f}s, {size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
