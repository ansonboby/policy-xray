"""FastAPI endpoint tests for Policy X-ray (zero live Sarvam API calls)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_pwa_manifest():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["languages"] == 11  # English + 10 Indian languages

    home = client.get("/")
    assert home.status_code == 200
    assert 'capture="environment"' in home.text
    assert 'rel="manifest"' in home.text
    assert 'theme-color' in home.text

    man = client.get("/manifest.json")
    assert man.status_code == 200
    assert man.json()["name"] == "Policy X-ray"


def test_languages_include_all_10_indian_languages():
    r = client.get("/api/languages")
    assert r.status_code == 200
    codes = {item["code"] for item in r.json()["languages"]}
    assert {"en", "hi", "bn", "gu", "kn", "ml", "mr", "od", "pa", "ta", "te"} == codes


def test_three_pre_cached_samples_load_instantly():
    listing = client.get("/api/samples")
    assert listing.status_code == 200
    ids = [s["id"] for s in listing.json()["samples"]]
    assert ids == ["lic_endowment_914", "lic_money_back_920", "ulip_wealth_plan"]

    for sid in ids:
        detail = client.get(f"/api/samples/{sid}")
        assert detail.status_code == 200
        body = detail.json()
        assert body["cache_hit"] is True
        assert body["verdict"]["supported"] is True
        assert "continue" in body["verdict"]["paths"]


def test_verdict_endpoint_new_policy_illustration_copy():
    payload = {
        "policy": {
            "plan_name": "LIC's Jeevan Lakshya (Plan No. 733)",
            "plan_number": "733",
            "policy_type": "endowment",
            "participating": True,
            "basic_sum_assured": 300000,
            "policy_term_years": 21,
            "premium_paying_term_years": 18,
            "premium_amount": 4376,
            "premium_frequency": "quarterly",
            "elapsed_years": 0,
            "guaranteed_additions": 0,
            "accrued_bonus": None,
            "surrender_value": None,
        },
        "assumptions": {
            "base_bonus_per_1000": 45,
            "fd_rate": 0.07,
            "nifty_sip_rate": 0.12,
            "reinvest_rate": 0.07,
        },
    }
    r = client.post("/api/verdict", json=payload)
    assert r.status_code == 200
    v = r.json()["verdict"]
    assert v["is_new_policy_illustration"] is True
    assert "on your surrender value" not in v["plain_summary"].lower()
    assert "enter your completed years and current surrender value" in v["plain_summary"].lower()
