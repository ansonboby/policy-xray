"""Sarvam API pipeline modules for Policy X-ray.

Keep package init lightweight so `python -m sarvam.pipeline` runs without
runpy double-import warnings.
"""

__all__ = [
    "FileCache",
    "ExtractionError",
    "ParseError",
    "ParseResult",
    "PipelineError",
    "PipelineResult",
    "PrismClassification",
    "classify_policy",
    "extract_policy",
    "file_sha256",
    "parse_document",
    "run_pipeline",
]


def __getattr__(name: str):
    if name in ("FileCache", "file_sha256"):
        from sarvam import cache

        return getattr(cache, name)
    if name in ("ExtractionError", "PrismClassification", "classify_policy", "extract_policy"):
        from sarvam import extract

        return getattr(extract, name)
    if name in ("ParseError", "ParseResult", "parse_document"):
        from sarvam import parse

        return getattr(parse, name)
    if name in ("PipelineError", "PipelineResult", "run_pipeline"):
        from sarvam import pipeline

        return getattr(pipeline, name)
    raise AttributeError(f"module 'sarvam' has no attribute {name!r}")
