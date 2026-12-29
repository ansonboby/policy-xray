"""Dub docs/trailer-44s.mp4 into Hindi with Sarvam Content Studio (dubbing) API -> docs/demo-hi.mp4."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sarvam.client import get_client  # noqa: E402

JOB_ID_FILE = Path("/tmp/opencode/dub_job.txt")


def main() -> None:
    client = get_client()
    created = client.dubbing.create(
        source_language_code="en-IN",
        target_language_codes=["hi-IN"],
        export_options=["video"],
        register="common-indic",
        job_name="policy-xray-demo-hi",
    )
    job_id = created.data.job_id
    JOB_ID_FILE.write_text(job_id, encoding="utf-8")
    client.dubbing.upload(created.data.upload_url, "docs/trailer-44s.mp4", content_type="video/mp4")
    client.dubbing.start(job_id)
    print("dub job", job_id, "started")

    for _ in range(60):
        exports = client.dubbing.get_export_status(job_id).data.exports or []
        done = [e for e in exports if e.status == "completed" and e.download_url]
        if done:
            r = httpx.get(done[0].download_url, timeout=180, follow_redirects=True)
            r.raise_for_status()
            Path("docs/demo-hi.mp4").write_bytes(r.content)
            print("saved docs/demo-hi.mp4", len(r.content), "bytes")
            return
        time.sleep(10)
    raise TimeoutError(f"dubbing export did not finish; job {job_id}")


if __name__ == "__main__":
    main()
