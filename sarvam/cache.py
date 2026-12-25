"""SHA-256 content-addressed local cache for Document AI parses and extractions.

The cache/ directory is gitignored so real user policy PDFs/text never enter git.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

DEFAULT_CACHE_DIR = Path("cache")
CACHE_SCHEMA_VERSION = "v1"


def file_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def path_sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class FileCache:
    """Atomic JSON file cache keyed by document SHA-256 hash."""

    def __init__(self, root: str | Path = DEFAULT_CACHE_DIR) -> None:
        self.root = Path(root)

    def _entry_path(self, doc_hash: str, kind: str) -> Path:
        return self.root / doc_hash / f"{kind}.json"

    def _read(self, doc_hash: str, kind: str) -> Optional[Dict[str, Any]]:
        p = self._entry_path(doc_hash, kind)
        if not p.exists():
            return None
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if payload.get("_cache_schema_version") != CACHE_SCHEMA_VERSION:
            return None
        return payload.get("data")

    def _write(self, doc_hash: str, kind: str, data: Dict[str, Any]) -> Path:
        p = self._entry_path(doc_hash, kind)
        p.parent.mkdir(parents=True, exist_ok=True)
        wrapped = {
            "_cache_schema_version": CACHE_SCHEMA_VERSION,
            "_cached_at": datetime.now(timezone.utc).isoformat(),
            "_sha256": doc_hash,
            "data": data,
        }
        fd, tmp_name = tempfile.mkstemp(prefix=f".{kind}_", suffix=".tmp", dir=str(p.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp:
                json.dump(wrapped, tmp, indent=2, ensure_ascii=False)
            os.replace(tmp_name, p)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return p

    def get_parse(self, doc_hash: str) -> Optional[Dict[str, Any]]:
        return self._read(doc_hash, "parse")

    def set_parse(self, doc_hash: str, data: Dict[str, Any]) -> Path:
        return self._write(doc_hash, "parse", data)

    def get_extract(self, doc_hash: str) -> Optional[Dict[str, Any]]:
        return self._read(doc_hash, "extract")

    def set_extract(self, doc_hash: str, data: Dict[str, Any]) -> Path:
        return self._write(doc_hash, "extract", data)
