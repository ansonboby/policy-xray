"""Unit tests for the Phase 2 SHA-256 cached extraction pipeline (no live API calls)."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from finance.schema import PolicyType
from sarvam.pipeline import PipelineError, run_pipeline


def _make_zip_bytes(md_text: str) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("doc/page_001.md", md_text)
    return buf.getvalue()


class _FakeHttpResp:
    def __init__(self, content: bytes) -> None:
        self.content = content

    def raise_for_status(self) -> None:
        return None


class _FakeClient:
    def __init__(
        self,
        *,
        md_text: str,
        prism_type: str = "endowment",
        prism_conf: float = 0.95,
        readability: float = 2.8,
        chat_outputs: list[str] | None = None,
        parse_status: str = "completed",
    ) -> None:
        self.calls = {"parse": 0, "status": 0, "download": 0, "prism": 0, "chat": 0}
        self._md_text = md_text
        self._parse_status = parse_status
        self._prism_type = prism_type
        self._prism_conf = prism_conf
        self._readability = readability
        self._chat_outputs = list(chat_outputs or [])
        self._chat_idx = 0

        self.doc_ai = SimpleNamespace(
            parse=self._parse,
            get_status=self._get_status,
            get_download_url=self._get_download_url,
            get_results=self._get_results,
        )
        self.decisions = SimpleNamespace(create=self._decisions_create)
        self.chat = SimpleNamespace(completions=self._chat_completions)

    def _parse(self, **_kwargs):
        self.calls["parse"] += 1
        return SimpleNamespace(job_id="job-123", status="pending")

    def _get_status(self, _job_id):
        self.calls["status"] += 1
        return SimpleNamespace(
            status=self._parse_status,
            usage=SimpleNamespace(pages_total=2),
        )

    def _get_download_url(self, _job_id):
        self.calls["download"] += 1
        return SimpleNamespace(method="GET", url="https://example.invalid/out.zip", headers={})

    def _get_results(self, _job_id):
        return SimpleNamespace(documents=[])

    def _decisions_create(self, **_kwargs):
        self.calls["prism"] += 1
        return SimpleNamespace(
            model="sarvam-prism",
            answers={
                "policy_type": SimpleNamespace(
                    choice=self._prism_type,
                    confidence=self._prism_conf,
                    probabilities={self._prism_type: self._prism_conf},
                ),
                "is_participating": SimpleNamespace(noul=0.96),
                "has_guaranteed_additions": SimpleNamespace(noul=0.02),
                "fab_eligible": SimpleNamespace(noul=0.80),
                "readability": SimpleNamespace(score=self._readability, confidence=0.9),
            },
        )

    def _chat_completions(self, **_kwargs):
        self.calls["chat"] += 1
        content = self._chat_outputs[min(self._chat_idx, len(self._chat_outputs) - 1)]
        self._chat_idx += 1
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )


def test_pipeline_caches_by_sha256_and_skips_api_on_repeat(tmp_path: Path):
    pdf = tmp_path / "policy.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake policy bytes for caching test")
    md = (
        "LIC's New Endowment Plan 914. Basic Sum Assured: Rs. 10,00,000. "
        "Policy Term: 20 Years. Premium Paying Term: 20 Years. Annual Premium: Rs. 50,000."
    )
    llm_json = json.dumps(
        {
            "insurer": "LIC of India",
            "plan_name": "LIC's New Endowment Plan",
            "plan_number": "914",
            "policy_type": "endowment",
            "participating": True,
            "basic_sum_assured": "Rs. 10,00,000",
            "policy_term_years": 20,
            "premium_paying_term_years": 20,
            "premium_amount": "₹50,000",
            "premium_frequency": "Yearly (Annual)",
            "elapsed_years": 10,
            "guaranteed_additions": 0,
            "accrued_bonus": None,
            "surrender_value": None,
            "source_snippets": {
                "basic_sum_assured": "Basic Sum Assured: Rs. 10,00,000",
                "fake_field": "THIS LINE DOES NOT EXIST IN MARKDOWN",
            },
        }
    )
    fake = _FakeClient(md_text=md, chat_outputs=[llm_json])

    r1 = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert r1.cache_hit is False
    assert fake.calls["parse"] == 1
    assert fake.calls["prism"] == 1
    assert fake.calls["chat"] == 1
    # Indian formatting normalized properly
    assert r1.policy.basic_sum_assured == 1_000_000.0
    assert r1.policy.premium_amount == 50_000.0
    # Hallucinated snippet stripped; verbatim snippet retained
    assert "basic_sum_assured" in r1.policy.source_snippets
    assert "fake_field" not in r1.policy.source_snippets
    # Missing surrender_value & accrued_bonus flagged honestly for review
    assert "surrender_value" in r1.policy.needs_review
    assert "accrued_bonus" in r1.policy.needs_review
    assert r1.verdict.supported is True

    # Repeat upload hits SHA-256 cache with ZERO extra API calls
    r2 = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
    )
    assert r2.cache_hit is True
    assert r2.file_sha256 == r1.file_sha256
    assert fake.calls["parse"] == 1
    assert fake.calls["prism"] == 1
    assert fake.calls["chat"] == 1
    assert r2.policy == r1.policy


def test_pipeline_repairs_invalid_json_on_second_attempt(tmp_path: Path):
    pdf = tmp_path / "repair.pdf"
    pdf.write_bytes(b"%PDF-1.4 repair test")
    md = "LIC Jeevan Labh 936. Basic Sum Assured: Rs. 5,00,000. Term: 21 years. PPT: 15 years. Annual Premium: Rs. 24,000."
    bad_json = "{not valid json"
    good_json = json.dumps(
        {
            "plan_name": "LIC Jeevan Labh",
            "plan_number": "936",
            "policy_type": "endowment",
            "participating": True,
            "basic_sum_assured": 500000,
            "policy_term_years": 21,
            "premium_paying_term_years": 15,
            "premium_amount": 24000,
            "premium_frequency": "annual",
            "elapsed_years": 0,
            "guaranteed_additions": 0,
        }
    )
    fake = _FakeClient(md_text=md, chat_outputs=[bad_json, good_json])
    res = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert fake.calls["chat"] == 2
    assert res.policy.plan_number == "936"
    assert res.policy.premium_paying_term_years == 15


def test_unsupported_policy_returns_graceful_verdict(tmp_path: Path):
    pdf = tmp_path / "term.pdf"
    pdf.write_bytes(b"%PDF-1.4 pure term shield")
    md = "Pure Term Protection Plan. Sum Assured: Rs. 1,00,00,000. Annual Premium: Rs. 12,000. No maturity benefit."
    fake = _FakeClient(
        md_text=md,
        prism_type="unsupported",
        prism_conf=0.94,
        chat_outputs=[json.dumps({"plan_name": "Pure Term Shield", "policy_type": "unsupported"})],
    )
    res = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert res.policy.policy_type == PolicyType.UNSUPPORTED
    assert res.verdict.supported is False
    assert res.verdict.scenarios == {}


def test_html_table_snippets_preserved_while_hallucinations_stripped(tmp_path: Path):
    pdf = tmp_path / "html_table.pdf"
    pdf.write_bytes(b"%PDF-1.4 html table test")
    md = (
        "## LIC's Jeevan Labh\n"
        "<table><tr><td>Basic sum assured Rs.</td><td>5,00,000</td></tr>"
        "<tr><td>Policy term</td><td>25 years</td></tr>"
        "<tr><td>Instalment premium (for base plan)</td><td>6,144.00</td></tr></table>"
    )
    llm_json = json.dumps(
        {
            "plan_name": "LIC's Jeevan Labh",
            "policy_type": "endowment",
            "participating": True,
            "basic_sum_assured": 500000,
            "policy_term_years": 25,
            "premium_paying_term_years": 16,
            "premium_amount": 6144,
            "premium_frequency": "quarterly",
            "elapsed_years": 0,
            "source_snippets": {
                "basic_sum_assured": "Basic sum assured Rs. 5,00,000",
                "policy_term_years": "Policy term | 25 years",
                "premium_amount": "Instalment premium (for base plan) 6,144.00",
                "invented": "Maturity bonus Rs. 99,99,999",
            },
        }
    )
    fake = _FakeClient(md_text=md, chat_outputs=[llm_json])
    res = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert "basic_sum_assured" in res.policy.source_snippets
    assert "policy_term_years" in res.policy.source_snippets
    assert "premium_amount" in res.policy.source_snippets
    assert "invented" not in res.policy.source_snippets


def test_failed_parse_raises_clear_user_error(tmp_path: Path):
    pdf = tmp_path / "blurry.jpg"
    pdf.write_bytes(b"blurry image bytes")
    fake = _FakeClient(md_text="", parse_status="failed")
    with pytest.raises(PipelineError, match="clearer"):
        run_pipeline(
            pdf,
            client=fake,
            cache_dir=tmp_path / "cache",
            poll_interval_seconds=0.0,
        )


def test_rider_and_annuity_text_does_not_flip_endowment_from_prism(tmp_path: Path):
    pdf = tmp_path / "rider_mentions.pdf"
    pdf.write_bytes(b"%PDF-1.4 rider and annuity mentions")
    md = (
        "LIC's New Endowment Plan (Plan No. 914). Basic Sum Assured: Rs. 10,00,000. "
        "Policy Term: 20 years. PPT: 20 years. Annual Premium: Rs. 50,000. "
        "Optional rider available: LIC's Term Assurance Rider. "
        "Maturity proceeds may optionally be taken in Annuity / Settlement instalments."
    )
    # Even if raw 105B JSON mistakenly picks "unsupported" because of rider/annuity text,
    # confident Prism classification keeps PolicyType.ENDOWMENT.
    llm_json = json.dumps(
        {
            "insurer": "LIC of India",
            "plan_name": "LIC's New Endowment Plan",
            "plan_number": "914",
            "policy_type": "unsupported",
            "participating": True,
            "basic_sum_assured": 1000000,
            "policy_term_years": 20,
            "premium_paying_term_years": 20,
            "premium_amount": 50000,
            "premium_frequency": "annual",
            "elapsed_years": 0,
        }
    )
    fake = _FakeClient(
        md_text=md,
        prism_type="endowment",
        prism_conf=0.93,
        chat_outputs=[llm_json],
    )
    res = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert res.policy.policy_type == PolicyType.ENDOWMENT
    assert res.verdict.supported is True


def test_echoed_prism_prompt_header_sanitized_in_plan_name(tmp_path: Path):
    pdf = tmp_path / "echoed_hint.pdf"
    pdf.write_bytes(b"%PDF-1.4 non-policy document")
    md = "Electricity bill for October 2026. Total amount due Rs. 1,450."
    echoed_name = "Prism classification hints: policy_type=unsupported (conf=0.92), is_participating_prob=0.05"
    fake = _FakeClient(
        md_text=md,
        prism_type="unsupported",
        prism_conf=0.92,
        chat_outputs=[json.dumps({"plan_name": echoed_name, "policy_type": "unsupported"})],
    )
    res = run_pipeline(
        pdf,
        client=fake,
        cache_dir=tmp_path / "cache",
        poll_interval_seconds=0.0,
        http_get=lambda *_a, **_kw: _FakeHttpResp(_make_zip_bytes(md)),
    )
    assert res.policy.policy_type == PolicyType.UNSUPPORTED
    assert res.policy.plan_name == "Uploaded document"
    assert "Prism" not in res.verdict.plain_summary
    assert "prism" not in res.verdict.plain_summary.lower()
