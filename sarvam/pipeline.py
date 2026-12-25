"""End-to-end SHA-256 cached extraction pipeline + CLI demo runner.

Flow:
  file -> SHA-256 cache lookup -> Document AI parse -> Prism classify
       -> Sarvam 105B extract -> Pydantic PolicySchema -> finance.engine verdict

CLI:
  .venv/bin/python -m sarvam.pipeline path/to/policy.pdf [--content-type printed|handwritten|mixed] [--no-cache]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Literal, Optional

from pydantic import BaseModel, Field

from finance.engine import analyze_policy
from finance.schema import Assumptions, PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR, FileCache, path_sha256
from sarvam.client import get_client
from sarvam.extract import (
    ExtractionError,
    PrismClassification,
    classify_policy,
    extract_policy,
)
from sarvam.parse import ParseError, ParseResult, parse_document

ProgressCallback = Callable[[str, str], None]


class PipelineError(RuntimeError):
    """Unified pipeline error carrying a user-facing message."""


class PipelineResult(BaseModel):
    """Complete result returned by run_pipeline()."""

    file_name: str
    file_sha256: str
    cache_hit: bool
    parse_cache_hit: bool
    extract_cache_hit: bool
    stage_timings_seconds: Dict[str, float] = Field(default_factory=dict)
    total_seconds: float
    parse_chars: int
    prism: PrismClassification
    policy: PolicySchema
    verdict: VerdictResult


def _emit(cb: Optional[ProgressCallback], stage: str, message: str) -> None:
    if cb is not None:
        cb(stage, message)


def run_pipeline(
    file_path: str | Path,
    *,
    client: Optional[Any] = None,
    content_type: Literal["printed", "handwritten", "mixed"] = "printed",
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
    assumptions: Optional[Assumptions] = None,
    on_progress: Optional[ProgressCallback] = None,
    http_get: Optional[Callable[..., Any]] = None,
    poll_interval_seconds: float = 2.0,
) -> PipelineResult:
    """Run parse -> classify -> extract -> validate -> deterministic finance verdict with SHA-256 caching."""
    t_total = time.perf_counter()
    path = Path(file_path)
    if not path.exists():
        raise PipelineError(f"File not found: {path}")

    doc_hash = path_sha256(path)
    cache = FileCache(cache_dir)
    timings: Dict[str, float] = {}
    parse_hit = False
    extract_hit = False

    def _lazy_client() -> Any:
        nonlocal client
        if client is None:
            client = get_client()
        return client

    # Stage 1: Parse (Document AI or cache)
    t0 = time.perf_counter()
    cached_parse = cache.get_parse(doc_hash) if use_cache else None
    if cached_parse is not None:
        parse_res = ParseResult.model_validate(cached_parse)
        parse_hit = True
        _emit(on_progress, "parsing", "Loaded parsed text from SHA-256 cache.")
    else:
        try:
            parse_res = parse_document(
                path,
                client=_lazy_client(),
                content_type=content_type,
                poll_interval_seconds=poll_interval_seconds,
                on_progress=on_progress,
                http_get=http_get,
            )
        except ParseError as exc:
            _emit(on_progress, "error", str(exc))
            raise PipelineError(str(exc)) from exc
        if use_cache:
            cache.set_parse(doc_hash, parse_res.model_dump(mode="json"))
    timings["parse"] = round(time.perf_counter() - t0, 4)

    # Stage 2 & 3: Classify (Prism) + Extract (105B -> PolicySchema) or cache
    cached_extract = cache.get_extract(doc_hash) if use_cache else None
    if cached_extract is not None:
        t1 = time.perf_counter()
        prism = PrismClassification.model_validate(cached_extract["prism"])
        policy = PolicySchema.model_validate(cached_extract["policy"])
        extract_hit = True
        timings["classify"] = 0.0
        timings["extract"] = round(time.perf_counter() - t1, 4)
        _emit(on_progress, "extracting", "Loaded classification and PolicySchema from SHA-256 cache.")
    else:
        try:
            t_cls = time.perf_counter()
            prism = classify_policy(parse_res.markdown, client=_lazy_client(), on_progress=on_progress)
            timings["classify"] = round(time.perf_counter() - t_cls, 4)

            t_ext = time.perf_counter()
            policy = extract_policy(parse_res.markdown, prism, client=_lazy_client(), on_progress=on_progress)
            timings["extract"] = round(time.perf_counter() - t_ext, 4)
        except ExtractionError as exc:
            _emit(on_progress, "error", str(exc))
            raise PipelineError(str(exc)) from exc
        if use_cache:
            cache.set_extract(
                doc_hash,
                {
                    "prism": prism.model_dump(mode="json"),
                    "policy": policy.model_dump(mode="json"),
                },
            )

    # Stage 4: Deterministic pure-Python finance engine (zero LLM math)
    t_fin = time.perf_counter()
    verdict = analyze_policy(policy, assumptions)
    timings["finance"] = round(time.perf_counter() - t_fin, 4)

    total_s = round(time.perf_counter() - t_total, 4)
    _emit(on_progress, "ready", f"Done in {total_s:.2f}s.")

    return PipelineResult(
        file_name=path.name,
        file_sha256=doc_hash,
        cache_hit=parse_hit and extract_hit,
        parse_cache_hit=parse_hit,
        extract_cache_hit=extract_hit,
        stage_timings_seconds=timings,
        total_seconds=total_s,
        parse_chars=len(parse_res.markdown),
        prism=prism,
        policy=policy,
        verdict=verdict,
    )


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Policy X-ray CLI extraction pipeline")
    parser.add_argument("file", help="Path to policy PDF/PNG/JPG")
    parser.add_argument(
        "--content-type",
        choices=["printed", "handwritten", "mixed"],
        default="printed",
    )
    parser.add_argument("--no-cache", action="store_true", help="Bypass local SHA-256 cache")
    parser.add_argument("--show-verdict", action="store_true", help="Include full VerdictResult JSON")
    args = parser.parse_args(argv)

    def _log(stage: str, msg: str) -> None:
        print(f"[{stage:<11}] {msg}", file=sys.stderr)

    try:
        result = run_pipeline(
            args.file,
            content_type=args.content_type,
            use_cache=not args.no_cache,
            on_progress=_log,
        )
    except PipelineError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    output: Dict[str, Any] = {
        "file_name": result.file_name,
        "file_sha256": result.file_sha256,
        "cache_hit": result.cache_hit,
        "stage_timings_seconds": result.stage_timings_seconds,
        "total_seconds": result.total_seconds,
        "parse_chars": result.parse_chars,
        "prism": result.prism.model_dump(mode="json"),
        "policy": result.policy.model_dump(mode="json"),
    }
    if args.show_verdict:
        output["verdict"] = result.verdict.model_dump(mode="json")
    else:
        output["verdict_summary"] = {
            "supported": result.verdict.supported,
            "plain_summary": result.verdict.plain_summary,
        }

    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
