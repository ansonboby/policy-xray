"""Pre-warm Mayura verdict-label bundles for all 10 Indian languages into samples/i18n/
and optionally pre-warm sample verdicts' Hindi audio into samples/audio/ so the deployed
app feels instant with zero cold-start API charges on common paths.
"""

from __future__ import annotations

import json
from pathlib import Path

from sarvam.client import get_client
from sarvam.i18n import INDIAN_LANGUAGE_CODES, get_verdict_labels


def main() -> None:
    client = get_client()
    out_dir = Path("samples/i18n")
    out_dir.mkdir(parents=True, exist_ok=True)

    for code in INDIAN_LANGUAGE_CODES:
        target = out_dir / f"labels_{code}.json"
        if target.exists():
            print(f"SKIP {code} (already pre-warmed)")
            continue
        bundle = get_verdict_labels(code, client=client, cache_dir=Path("cache"))
        target.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"WARM {code} -> {target} ({len(bundle)} labels)")


if __name__ == "__main__":
    main()
