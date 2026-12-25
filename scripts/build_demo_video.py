"""Auto-render docs/demo.mp4 (~58s, 1280x720 H.264, <10 MB) from the real local app.

Captures live 390x844 views via headless Chromium CDP + pre-warmed Bulbul v4-flash
English & Hindi WAV audio, adds readable side captions from docs/DEMO-SCRIPT.md,
and muxes everything cleanly with ffmpeg.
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
FINAL_MP4 = Path("docs/demo.mp4")
PORT = 8779
CDP_PORT = 9229
BASE_URL = f"http://127.0.0.1:{PORT}"

W, H = 1280, 720
FONT_BOLD = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/noto/NotoSans-Regular.ttf"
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

        # 1. Landing preview (390x844)
        await snap("landing", url=f"{BASE_URL}/", wait_s=0.8)

        # 2. Click Try a sample -> Verdict EN band (huge ₹18.50L · 5.55% XIRR)
        await snap(
            "verdict_en",
            js="document.getElementById('trySampleCta').click(); new Promise(r => setTimeout(r, 900));",
            wait_s=0.6,
        )

        # 3. Verify screen (click Edit fields -> show amber editable fields + source quotes)
        await snap(
            "verify",
            js="document.getElementById('editFieldsBtn').click(); window.scrollTo(0, 120); new Promise(r => setTimeout(r, 500));",
            wait_s=0.4,
        )

        # 4. Verdict HI band (pure Devanagari)
        await snap(
            "verdict_hi",
            url=f"{BASE_URL}/?sample=lic_endowment_914&view=verdict&lang=hi",
            wait_s=1.0,
        )

        # 5. Verdict HI scrolled to 3 Futures + voice area
        await snap(
            "futures_hi",
            js="document.getElementById('pathsContainer').scrollIntoView({block:'center'}); new Promise(r => setTimeout(r, 500));",
            wait_s=0.4,
        )

        # 6. Verdict TA band (pure Tamil)
        await snap(
            "verdict_ta",
            url=f"{BASE_URL}/?sample=lic_endowment_914&view=verdict&lang=ta",
            wait_s=1.0,
        )

        # 7. Desktop 1440x900 end card
        await _cdp_call(
            ws,
            mid,
            "Emulation.setDeviceMetricsOverride",
            {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False},
        ); mid += 1
        await snap("desktop_end", url=f"{BASE_URL}/", wait_s=0.9)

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
    bg = Image.new("RGB", (W, H), (14, 36, 30))  # #0E241E deep X-ray ink
    d = ImageDraw.Draw(bg)

    # Subtle radiograph horizontal scanlines
    for y in range(0, H, 5):
        d.line([(0, y), (W, y)], fill=(18, 44, 37), width=1)

    # Top brand mark & slide pill
    d.text((64, 46), "POLICY X-RAY", font=_font(FONT_BOLD, 20), fill=(110, 231, 183))
    d.text((64, 74), "Sarvam Year-End Hackathon 2026  ·  Save More Money", font=_font(FONT_REG, 15), fill=(170, 195, 185))
    d.text((64, H - 58), f"{idx:02d} / {total:02d}   ·   Educational analysis only — zero LLM math", font=_font(FONT_REG, 15), fill=(150, 178, 167))

    # Left column editorial caption
    d.text((64, 195), kicker.upper(), font=_font(FONT_BOLD, 17), fill=(110, 231, 183))
    t_font = _font(FONT_DEVA if is_deva else FONT_BOLD, 44)
    # Word wrap title
    y_cur = 232
    words = title.split()
    line = ""
    for w in words:
        cand = (line + " " + w).strip()
        if d.textlength(cand, font=t_font) > 610:
            d.text((64, y_cur), line, font=t_font, fill=(250, 248, 243))
            y_cur += 56
            line = w
        else:
            line = cand
    if line:
        d.text((64, y_cur), line, font=t_font, fill=(250, 248, 243))
        y_cur += 68

    # Word wrap body
    b_font = _font(FONT_REG, 22)
    line = ""
    for w in body.split():
        cand = (line + " " + w).strip()
        if d.textlength(cand, font=b_font) > 590:
            d.text((64, y_cur), line, font=b_font, fill=(212, 224, 219))
            y_cur += 32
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
        radius=30,
        fill=(8, 20, 16),
        outline=(110, 231, 183),
        width=2,
    )
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, target_w, target_h], radius=20, fill=255)
    bg.paste(phone, (px, py), mask)

    bg.save(out_png, "PNG")
    return out_png


def _compose_desktop_end(desktop_png: Path, out_png: Path) -> Path:
    bg = Image.new("RGB", (W, H), (14, 36, 30))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 5):
        d.line([(0, y), (W, y)], fill=(18, 44, 37), width=1)

    shot = Image.open(desktop_png).convert("RGB")
    sw = 860
    sh = int(shot.height * (sw / shot.width))
    shot = shot.resize((sw, sh), Image.Resampling.LANCZOS)
    sx = (W - sw) // 2
    sy = 46
    d.rounded_rectangle([sx - 4, sy - 4, sx + sw + 4, sy + sh + 4], radius=14, outline=(110, 231, 183), width=2)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], radius=12, fill=255)
    bg.paste(shot, (sx, sy), mask)

    d.text((W // 2, 622), "Policy X-ray  ·  6 Sarvam APIs  ·  10 Indian Languages", font=_font(FONT_BOLD, 30), fill=(250, 248, 243), anchor="mm")
    d.text((W // 2, 668), "github.com/ansonboby/policy-xray   ·   Track: Save More Money", font=_font(FONT_REG, 19), fill=(110, 231, 183), anchor="mm")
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

    # Ensure real Bulbul v4-flash English + Hindi verdict WAVs
    en_wav = _ensure_en_verdict_wav()
    hi_wav = _find_hi_wav()
    en_dur = _wav_duration(en_wav)
    hi_dur = _wav_duration(hi_wav)
    print(f"AUDIO: EN={en_dur:.2f}s, HI={hi_dur:.2f}s")

    # Build 7 studio 1280x720 slides synced tightly to the audio (total ~56-59s)
    slides_spec = [
        ("slide_01.png", 4.0, "phone", (
            "The Problem", "Every LIC policy hides its real return.",
            "Upload a PDF or snap a photo. Above the fold, Policy X-ray shows a live sample verdict in zero API calls.",
            raw["landing"],
        )),
        ("slide_02.png", 6.5, "phone", (
            "Step 1 · Verify", "Editable fields linked to verbatim source lines.",
            "Document AI parses dense tables, Prism classifies clauses, and 105B extracts structured fields — you verify before computing.",
            raw["verify"],
        )),
        ("slide_03.png", max(6.0, en_dur - 6.5), "phone", (
            "Step 2 · Deterministic Verdict", "₹18.50L base maturity · 5.55% XIRR.",
            "Three scenarios — Guaranteed floor 3.1%, Base 5.55%, Upside 6.2%. Zero LLM math: pure Python runs every calculation.",
            raw["verdict_en"],
        )),
        ("slide_04.png", 9.0, "phone", (
            "Step 3 · Pure Hindi Verdict", "10 Indian languages. Zero mistranslation.",
            "Curated native-script finance term tables + static Python-formatted templates. Now playing Bulbul v4-flash Hindi voice.",
            raw["verdict_hi"],
        )),
        ("slide_05.png", max(7.0, hi_dur - 13.0), "phone", (
            "Step 4 · 3 Futures at Maturity", "Continue vs Paid-up vs Surrender.",
            "Apples-to-apples terminal wealth including saved future premiums. Break-even today is 10.49% — don't surrender blindly for a 7% FD.",
            raw["futures_hi"],
        )),
        ("slide_06.png", 4.0, "phone", (
            "10 Indian Languages", "Tamil, Bengali, Malayalam, Telugu & more.",
            "Native-script labels and Bulbul v4-flash voice across hi, bn, gu, kn, ml, mr, od, pa, ta, te — plus Saaras v4 Ask Aloud.",
            raw["verdict_ta"],
        )),
        ("slide_07.png", 5.5, "desktop", (
            "", "", "", raw["desktop_end"],
        )),
    ]

    concat_txt = OUT / "concat.txt"
    lines = []
    total_dur = 0.0
    for idx, (fname, dur, kind, args) in enumerate(slides_spec, start=1):
        out_png = OUT / fname
        if kind == "phone":
            kicker, title, body, p_png = args
            _compose_phone_slide(idx, len(slides_spec), kicker, title, body, p_png, out_png)
        else:
            _compose_desktop_end(args[3], out_png)
        lines.append(f"file '{out_png.resolve()}'")
        lines.append(f"duration {dur:.3f}")
        total_dur += dur
    lines.append(f"file '{(OUT / slides_spec[-1][0]).resolve()}'")
    concat_txt.write_text("\n".join(lines) + "\n")

    # Build exact synchronized audio track:
    # 0.0 -> 4.0s silence | 4.0 -> 4.0+en_dur EN Bulbul | gap 0.4s | HI Bulbul | pad silence to total_dur
    hi_start_ms = int((4.0 + en_dur + 0.4) * 1000)
    en_start_ms = 4000
    filter_complex = (
        f"[1:a]aresample=44100,adelay={en_start_ms}|{en_start_ms}[aen];"
        f"[2:a]aresample=44100,adelay={hi_start_ms}|{hi_start_ms}[ahi];"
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
