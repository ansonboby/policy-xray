"""Shared Sarvam SDK client initialization (reads SARVAM_API_KEY from env or .env)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from sarvamai import SarvamAI


def load_env(path: str | Path = ".env") -> None:
    """Minimal .env loader (does not override already-set environment variables)."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def get_client(api_key: Optional[str] = None) -> SarvamAI:
    """Construct a SarvamAI client using the given key or SARVAM_API_KEY."""
    load_env()
    key = (api_key or os.environ.get("SARVAM_API_KEY", "")).strip()
    if not key:
        raise RuntimeError(
            "SARVAM_API_KEY is missing. Copy .env.example to .env and add your key."
        )
    return SarvamAI(api_subscription_key=key)
