"""FastAPI + uvicorn server for Policy X-ray (mobile-first single-page PWA).

Endpoints:
  GET  /                       single-page HTML/JS app (no Node build)
  GET  /manifest.json          PWA manifest
  GET  /api/health             health check
  GET  /api/languages          English + 10 Indian languages
  GET  /api/samples            3 pre-cached anonymized samples (0 API calls)
  GET  /api/samples/{id}       sample PolicySchema + deterministic VerdictResult
  POST /api/upload             async upload (PDF/photo) -> {job_id}
  GET  /api/jobs/{job_id}      poll async progress & extracted result
  POST /api/verdict            deterministic pure-Python recalculation
  POST /api/labels             localized verdict labels + translated summary
  POST /api/voice              Bulbul v4-flash WAV verdict (cached)
  POST /api/ask                "Ask aloud": Saaras v4 -> 105B -> Bulbul WAV
"""

from __future__ import annotations

import base64
import json
import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from finance.engine import analyze_policy
from finance.schema import Assumptions, PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR
from sarvam.client import get_client
from sarvam.i18n import format_verdict_summary, get_language, get_verdict_labels, list_languages
from sarvam.pipeline import PipelineError, run_pipeline
from sarvam.qa import answer_grounded_question, transcribe_question
from sarvam.voice import generate_verdict_audio

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "app" / "static"
SAMPLES_PATH = ROOT / "samples" / "samples.json"
CACHE_DIR = Path(os.environ.get("POLICY_XRAY_CACHE_DIR", str(DEFAULT_CACHE_DIR)))
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_EXTS = {".pdf", ".png", ".jpg", ".jpeg"}

app = FastAPI(title="Policy X-ray", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory job store (stateless demo — completed jobs hold parsed schema, never raw files)
_JOBS: Dict[str, Dict[str, Any]] = {}
_JOBS_LOCK = threading.Lock()


def _load_samples() -> List[Dict[str, Any]]:
    return json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))


def _get_sarvam_client():
    try:
        return get_client()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


CRITICAL_VERDICT_FIELDS = (
    "basic_sum_assured",
    "premium_amount",
    "policy_term_years",
    "premium_paying_term_years",
    "elapsed_years",
    "premium_frequency",
    "participating",
)
REQUIRED_VERDICT_FIELDS = (
    "basic_sum_assured",
    "premium_amount",
    "policy_term_years",
    "elapsed_years",
)


def _critical_review_fields(policy: PolicySchema) -> List[str]:
    flagged = set(policy.needs_review or [])
    return [f for f in CRITICAL_VERDICT_FIELDS if f in flagged]


def _validate_required_policy_fields(raw_policy: Dict[str, Any]) -> None:
    if not isinstance(raw_policy, dict):
        raise HTTPException(status_code=422, detail="Cannot compute verdict: policy payload must be an object.")
    missing: List[str] = []
    for field in REQUIRED_VERDICT_FIELDS:
        val = raw_policy.get(field)
        if val is None or val == "" or isinstance(val, bool):
            missing.append(field)
            continue
        try:
            num = float(val)
        except (TypeError, ValueError):
            missing.append(field)
            continue
        if field == "elapsed_years":
            if num < 0:
                missing.append(field)
        elif field == "policy_term_years":
            if num < 1:
                missing.append(field)
        else:
            if num <= 0:
                missing.append(field)
    if missing:
        joined = ", ".join(missing)
        raise HTTPException(
            status_code=422,
            detail=f"Cannot compute verdict — missing or invalid required field(s): {joined}.",
        )


class VerdictRequest(BaseModel):
    policy: Dict[str, Any]
    assumptions: Assumptions = Field(default_factory=Assumptions)


class LabelsRequest(BaseModel):
    lang: str = "en"
    policy: Optional[PolicySchema] = None
    assumptions: Optional[Assumptions] = None
    summary_en: Optional[str] = None


class VoiceRequest(BaseModel):
    policy: PolicySchema
    assumptions: Assumptions = Field(default_factory=Assumptions)
    lang: str = "hi"


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html; charset=utf-8")


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "policy-xray",
        "sarvam_key_configured": bool(os.environ.get("SARVAM_API_KEY", "").strip() or (ROOT / ".env").exists()),
        "languages": len(list_languages()),
    }


@app.get("/api/languages")
def api_languages() -> Dict[str, Any]:
    return {"languages": list_languages()}


@app.get("/api/samples")
def api_list_samples() -> Dict[str, Any]:
    samples = _load_samples()
    return {
        "samples": [
            {
                "id": s["id"],
                "badge": s["badge"],
                "title": s["title"],
                "subtitle": s["subtitle"],
                "citation": s["citation"],
                "policy_type": s["policy"]["policy_type"],
            }
            for s in samples
        ]
    }


@app.get("/api/samples/{sample_id}")
def api_get_sample(sample_id: str) -> Dict[str, Any]:
    for s in _load_samples():
        if s["id"] == sample_id:
            policy = PolicySchema.model_validate(s["policy"])
            verdict = analyze_policy(policy, Assumptions())
            critical = _critical_review_fields(policy)
            return {
                "id": s["id"],
                "citation": s["citation"],
                "cache_hit": True,
                "source": "pre_cached_sample",
                "policy": policy.model_dump(mode="json"),
                "verdict": verdict.model_dump(mode="json"),
                "assumptions": Assumptions().model_dump(mode="json"),
                "critical_review_fields": critical,
                "critical_review_count": len(critical),
            }
    raise HTTPException(status_code=404, detail="Sample not found.")


def _run_upload_job(job_id: str, temp_path: Path, original_name: str, content_type: str) -> None:
    def _on_progress(stage: str, message: str) -> None:
        with _JOBS_LOCK:
            if job_id in _JOBS:
                _JOBS[job_id]["stage"] = stage
                _JOBS[job_id]["message"] = message

    try:
        res = run_pipeline(
            temp_path,
            content_type=content_type,  # type: ignore[arg-type]
            cache_dir=CACHE_DIR,
            use_cache=True,
            on_progress=_on_progress,
        )
        with _JOBS_LOCK:
            _JOBS[job_id].update(
                {
                    "status": "completed",
                    "stage": "ready",
                    "message": "Policy ready for review.",
                    "result": {
                        "file_name": original_name,
                        "file_sha256": res.file_sha256,
                        "cache_hit": res.cache_hit,
                        "stage_timings_seconds": res.stage_timings_seconds,
                        "total_seconds": res.total_seconds,
                        "parse_chars": res.parse_chars,
                        "prism": res.prism.model_dump(mode="json"),
                        "policy": res.policy.model_dump(mode="json"),
                        "verdict": res.verdict.model_dump(mode="json"),
                        "assumptions": Assumptions().model_dump(mode="json"),
                    },
                }
            )
    except PipelineError as exc:
        with _JOBS_LOCK:
            _JOBS[job_id].update(
                {
                    "status": "failed",
                    "stage": "error",
                    "message": str(exc),
                    "error": str(exc),
                }
            )
    except Exception as exc:
        with _JOBS_LOCK:
            _JOBS[job_id].update(
                {
                    "status": "failed",
                    "stage": "error",
                    "message": f"Unexpected error while processing file: {type(exc).__name__}: {exc}",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    finally:
        # Never retain raw user uploads on disk.
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass


@app.post("/api/upload")
async def api_upload(
    file: UploadFile = File(...),
    content_type: str = Form("printed"),
) -> Dict[str, Any]:
    filename = file.filename or "policy.pdf"
    suffix = Path(filename).suffix.lower() or ".jpg"
    if suffix not in ALLOWED_EXTS:
        # Camera uploads sometimes omit extension or use .jpeg; reject clear non-images/PDFs.
        ct = (file.content_type or "").lower()
        if "pdf" in ct:
            suffix = ".pdf"
        elif "png" in ct:
            suffix = ".png"
        elif "jpeg" in ct or "jpg" in ct:
            suffix = ".jpg"
        else:
            raise HTTPException(
                status_code=400,
                detail="Please upload a PDF, PNG, or JPG photo of your policy schedule.",
            )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 15 MB limit.")

    mode = content_type if content_type in ("printed", "handwritten", "mixed") else "printed"
    fd, tmp_name = tempfile.mkstemp(prefix="pxr_", suffix=suffix)
    with os.fdopen(fd, "wb") as tmp:
        tmp.write(raw)

    job_id = uuid.uuid4().hex[:12]
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "job_id": job_id,
            "status": "running",
            "stage": "parsing",
            "message": f"Queued {filename}...",
            "file_name": filename,
        }

    thread = threading.Thread(
        target=_run_upload_job,
        args=(job_id, Path(tmp_name), filename, mode),
        daemon=True,
    )
    thread.start()
    return {"job_id": job_id, "status": "running"}


@app.get("/api/jobs/{job_id}")
def api_job_status(job_id: str) -> Dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.post("/api/verdict")
def api_verdict(req: VerdictRequest) -> Dict[str, Any]:
    _validate_required_policy_fields(req.policy)
    try:
        policy = PolicySchema.model_validate(req.policy)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot compute verdict — invalid policy fields: {exc.errors()[0]['msg']}",
        ) from exc
    verdict: VerdictResult = analyze_policy(policy, req.assumptions)
    critical = _critical_review_fields(policy)
    return {
        "verdict": verdict.model_dump(mode="json"),
        "critical_review_fields": critical,
        "critical_review_count": len(critical),
    }


@app.post("/api/labels")
def api_labels(req: LabelsRequest) -> Dict[str, Any]:
    cfg = get_language(req.lang)
    labels = get_verdict_labels(cfg.code, cache_dir=CACHE_DIR)
    summary_localized = req.summary_en
    if req.policy is not None:
        verdict = analyze_policy(req.policy, req.assumptions or Assumptions())
        summary_localized = format_verdict_summary(req.policy, verdict, cfg.code)

    return {
        "lang": cfg.code,
        "bcp47": cfg.bcp47,
        "labels": labels,
        "summary": summary_localized,
    }


@app.post("/api/voice")
def api_voice(req: VoiceRequest) -> Response:
    client = _get_sarvam_client()
    verdict = analyze_policy(req.policy, req.assumptions)
    try:
        wav_bytes, spoken_text, cache_hit = generate_verdict_audio(
            req.policy, verdict, req.lang, client=client, cache_dir=CACHE_DIR
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Voice synthesis failed: {type(exc).__name__}: {exc}",
        ) from exc

    text_b64 = base64.b64encode(spoken_text.encode("utf-8")).decode("ascii")
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={
            "X-Spoken-Text-B64": text_b64,
            "X-Cache-Hit": "true" if cache_hit else "false",
            "X-Language": get_language(req.lang).code,
            "Cache-Control": "public, max-age=86400",
        },
    )


@app.post("/api/ask")
async def api_ask(
    policy_json: str = Form(...),
    assumptions_json: str = Form("{}"),
    lang: str = Form("en"),
    question_text: str = Form(""),
    audio: Optional[UploadFile] = File(None),
) -> JSONResponse:
    client = _get_sarvam_client()
    policy = PolicySchema.model_validate_json(policy_json)
    assumptions = Assumptions.model_validate_json(assumptions_json or "{}")
    verdict = analyze_policy(policy, assumptions)

    transcript = question_text.strip()
    if audio is not None:
        audio_bytes = await audio.read()
        if audio_bytes:
            try:
                transcript = transcribe_question(
                    audio_bytes,
                    audio.filename or "question.webm",
                    lang,
                    client=client,
                )
            except Exception as exc:
                raise HTTPException(
                    status_code=502,
                    detail=f"Speech transcription failed: {type(exc).__name__}: {exc}",
                ) from exc

    if not transcript:
        raise HTTPException(status_code=400, detail="Please speak or type a question first.")

    try:
        answer_text, wav_bytes = answer_grounded_question(
            transcript, policy, verdict, lang, client=client, cache_dir=CACHE_DIR
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Answer generation failed: {type(exc).__name__}: {exc}",
        ) from exc

    return JSONResponse(
        {
            "transcript": transcript,
            "answer": answer_text,
            "audio_wav_b64": base64.b64encode(wav_bytes).decode("ascii"),
            "lang": get_language(lang).code,
        }
    )
