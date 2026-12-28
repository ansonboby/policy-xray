"""Tests for Dictate STT + Token Factory fallback in 'Ask aloud' (zero live API calls)."""

from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from finance.schema import PolicySchema, VerdictResult
from sarvam.qa import answer_grounded_question, transcribe_question


def _sample() -> tuple[PolicySchema, VerdictResult]:
    data = TestClient(app).get("/api/samples/lic_endowment_914_year2").json()
    return PolicySchema.model_validate(data["policy"]), VerdictResult.model_validate(data["verdict"])


def test_transcribe_uses_dictate_with_insurance_vocabulary():
    seen = {}

    def dictate_transcribe(**kwargs):
        seen.update(kwargs)
        return SimpleNamespace(text="What is the surrender value?", transcript="raw")

    def saaras_must_not_run(**kwargs):
        raise AssertionError("Saaras should not run when Dictate succeeds")

    client = SimpleNamespace(
        dictate=SimpleNamespace(transcribe=dictate_transcribe),
        speech_to_text=SimpleNamespace(transcribe=saaras_must_not_run),
    )
    out = transcribe_question(b"fake-audio", "mic.webm", "hi", client=client)
    assert out == "What is the surrender value?"
    assert seen["language_code"] == "hi-IN"
    assert seen["mode"] == "codemix"
    assert {"word": "surrender value"} in seen["vocabulary"]


def test_transcribe_falls_back_to_saaras_when_dictate_errors():
    def dictate_boom(**kwargs):
        raise RuntimeError("dictate unavailable")

    client = SimpleNamespace(
        dictate=SimpleNamespace(transcribe=dictate_boom),
        speech_to_text=SimpleNamespace(
            transcribe=lambda **kw: SimpleNamespace(transcript="  saaras fallback  ")
        ),
    )
    out = transcribe_question(b"fake-audio", "mic.webm", "en", client=client)
    assert out == "saaras fallback"


class _Resp:
    def __init__(self, content: str) -> None:
        self._content = content

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"choices": [{"message": {"content": self._content}}]}


def test_grounded_answer_falls_back_to_token_factory(monkeypatch):
    policy, verdict = _sample()
    calls = {}

    class _BoomChat:
        def completions(self, **kwargs):
            raise RuntimeError("105B unavailable")

    client = SimpleNamespace(chat=_BoomChat())

    def fake_post(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return _Resp("Token Factory answer.")

    monkeypatch.setattr("sarvam.qa.httpx.post", fake_post)
    monkeypatch.setattr("sarvam.qa.synthesize_audio", lambda *a, **k: (b"wav", "text", True))
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")

    answer, _wav = answer_grounded_question("What is the surrender value?", policy, verdict, "en", client=client)
    assert answer == "Token Factory answer."
    assert calls["url"].endswith("/v2/chat/completions")
    assert calls["json"]["model"] == "glm5.3-flash"
    assert calls["headers"]["api-subscription-key"] == "test-key"


def test_grounded_answer_prefers_105b(monkeypatch):
    policy, verdict = _sample()

    class _Chat:
        def completions(self, **kwargs):
            assert kwargs["model"] == "sarvam-105b-conversations"
            msg = SimpleNamespace(content="105B answer.")
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    def no_http(*a, **k):
        raise AssertionError("Token Factory should not be called when 105B works")

    monkeypatch.setattr("sarvam.qa.httpx.post", no_http)
    monkeypatch.setattr("sarvam.qa.synthesize_audio", lambda *a, **k: (b"wav", "text", True))

    answer, _wav = answer_grounded_question("q", policy, verdict, "en", client=SimpleNamespace(chat=_Chat()))
    assert answer == "105B answer."
