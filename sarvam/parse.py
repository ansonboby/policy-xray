"""Async Document AI parser wrapper (doc_ai.parse -> poll -> download ZIP/markdown)."""

from __future__ import annotations

import time
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, List, Literal, Optional

import httpx
from pydantic import BaseModel, Field

ProgressCallback = Callable[[str, str], None]

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
TERMINAL_STATUSES = {"completed", "partially_completed", "failed", "rejected"}
MIN_EXTRACTED_CHARS = 40


class ParseError(RuntimeError):
    """Raised when Document AI cannot parse the uploaded policy document."""


class ParseResult(BaseModel):
    """Normalized output returned from Document AI."""

    job_id: str
    status: str
    content_type: str
    markdown: str
    pages_total: Optional[int] = None
    zip_entries: List[str] = Field(default_factory=list)
    elapsed_seconds: float


def _emit(cb: Optional[ProgressCallback], stage: str, message: str) -> None:
    if cb is not None:
        cb(stage, message)


def _extract_markdown_from_zip(zip_bytes: bytes) -> tuple[str, List[str]]:
    with zipfile.ZipFile(BytesIO(zip_bytes)) as zf:
        entries = sorted(zf.namelist())
        md_entries = [n for n in entries if n.lower().endswith(".md")]
        if md_entries:
            parts = [zf.read(n).decode("utf-8", errors="replace").strip() for n in md_entries]
            return "\n\n".join(p for p in parts if p), entries
        # Fallback: inspect any .txt/.html entries if no markdown file exists.
        txt_entries = [n for n in entries if n.lower().endswith((".txt", ".html"))]
        if txt_entries:
            parts = [zf.read(n).decode("utf-8", errors="replace").strip() for n in txt_entries]
            return "\n\n".join(p for p in parts if p), entries
    return "", entries


def _extract_text_from_results(results: Any) -> str:
    """Fallback extraction from get_results() block JSON when download ZIP has no markdown."""
    docs = getattr(results, "documents", None) or []
    lines: List[str] = []
    for doc in docs:
        for page in getattr(doc, "pages", None) or []:
            for block in getattr(page, "blocks", None) or []:
                txt = getattr(block, "text", None)
                if txt:
                    lines.append(txt.strip())
    return "\n".join(lines)


def parse_document(
    file_path: str | Path,
    *,
    client: Any,
    content_type: Literal["printed", "handwritten", "mixed"] = "printed",
    poll_interval_seconds: float = 2.0,
    timeout_seconds: float = 120.0,
    on_progress: Optional[ProgressCallback] = None,
    http_get: Optional[Callable[..., Any]] = None,
) -> ParseResult:
    """Submit a policy PDF/image to Sarvam Document AI, poll, and return markdown text."""
    path = Path(file_path)
    if not path.exists():
        raise ParseError(f"File not found: {path}")
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ParseError(
            f"Unsupported file type '{path.suffix}'. Please upload a PDF, PNG, or JPG policy schedule."
        )

    t0 = time.perf_counter()
    _emit(on_progress, "parsing", f"Uploading {path.name} to Document AI...")

    try:
        with open(path, "rb") as f:
            job = client.doc_ai.parse(
                file=[f],
                output_format="md",
                content_type=content_type,
            )
    except Exception as exc:
        raise ParseError(
            f"Document AI failed to start parsing '{path.name}': {type(exc).__name__}: {exc}. "
            "Please retry or upload a clearer PDF/photo."
        ) from exc

    job_id = job.job_id
    status = job.status
    pages_total: Optional[int] = None
    deadline = time.monotonic() + timeout_seconds

    while status not in TERMINAL_STATUSES:
        if time.monotonic() > deadline:
            raise ParseError(
                f"Document AI job {job_id} timed out after {timeout_seconds:.0f}s (last status: {status}). "
                "Please retry with fewer pages or a clearer scan."
            )
        _emit(on_progress, "parsing", f"Reading policy pages ({status})...")
        time.sleep(poll_interval_seconds)
        st = client.doc_ai.get_status(job_id)
        status = st.status
        usage = getattr(st, "usage", None)
        if usage is not None:
            pages_total = getattr(usage, "pages_total", pages_total)

    if status in ("failed", "rejected"):
        raise ParseError(
            f"Document AI could not read '{path.name}' (status: {status}). "
            "Please upload a clearer, well-lit photo or digital PDF."
        )

    _emit(on_progress, "parsing", "Downloading parsed policy text...")
    entries: List[str] = []
    markdown = ""
    try:
        dl = client.doc_ai.get_download_url(job_id)
        requester = http_get or httpx.request
        resp = requester(dl.method, dl.url, headers=dl.headers or {}, timeout=60)
        resp.raise_for_status()
        markdown, entries = _extract_markdown_from_zip(resp.content)
    except Exception as dl_exc:
        # Fallback to structured get_results() JSON blocks if presigned ZIP fails.
        try:
            res = client.doc_ai.get_results(job_id)
            markdown = _extract_text_from_results(res)
        except Exception as res_exc:
            raise ParseError(
                f"Failed to retrieve Document AI output for job {job_id}: {dl_exc} / {res_exc}"
            ) from res_exc

    if len(markdown.strip()) < MIN_EXTRACTED_CHARS:
        raise ParseError(
            "Extracted text is too short to be a readable policy schedule. "
            "Please upload a clearer, higher-resolution PDF or photo."
        )

    return ParseResult(
        job_id=job_id,
        status=status,
        content_type=content_type,
        markdown=markdown,
        pages_total=pages_total,
        zip_entries=entries,
        elapsed_seconds=round(time.perf_counter() - t0, 3),
    )
