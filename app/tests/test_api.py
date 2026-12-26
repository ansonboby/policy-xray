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


def test_four_pre_cached_samples_load_instantly():
    listing = client.get("/api/samples")
    assert listing.status_code == 200
    ids = [s["id"] for s in listing.json()["samples"]]
    assert ids == [
        "lic_endowment_914_year2",
        "lic_endowment_914",
        "lic_money_back_920",
        "ulip_wealth_plan",
    ]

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


def test_all_10_indian_language_tables_and_templates_are_native_script():
    from sarvam.i18n import (
        INDIAN_LANGUAGE_CODES,
        VERDICT_LABELS_EN,
        find_disallowed_latin_words,
    )

    sample = client.get("/api/samples/lic_endowment_914").json()
    for code in INDIAN_LANGUAGE_CODES:
        res = client.post(
            "/api/labels",
            json={"lang": code, "policy": sample["policy"], "assumptions": sample["assumptions"]},
        )
        assert res.status_code == 200
        body = res.json()
        labels = body["labels"]
        assert set(VERDICT_LABELS_EN.keys()).issubset(labels.keys()), f"missing keys for {code}"
        for k, val in labels.items():
            bad = find_disallowed_latin_words(val)
            assert not bad, f"{code} label {k!r} has disallowed English words: {bad} ({val!r})"
        bad_sum = find_disallowed_latin_words(body["summary"])
        assert not bad_sum, f"{code} summary has disallowed English words: {bad_sum} ({body['summary']!r})"
        assert "{" not in body["summary"] and "}" not in body["summary"]
        assert "5.55%" in body["summary"]
        assert "10.49%" in body["summary"]

    # Spot-check exact Hindi finance terminology requested
    hi = client.post("/api/labels", json={"lang": "hi"}).json()["labels"]
    assert hi["floor_label"] == "गारंटीड न्यूनतम"
    assert hi["base_label"] == "अनुमानित आधार"
    assert hi["upside_label"] == "ऊपरी अनुमान"
    assert hi["path_paid_up"] == "पेड-अप"
    assert "सरेंडर" in hi["path_surrender"]
    assert hi["path_continue"] == "जारी रखें"
    assert hi["breakeven_label"] == "ब्रेक-ईवन दर"


def test_verdict_hard_blocks_missing_or_invalid_required_fields():
    sample = client.get("/api/samples/lic_endowment_914").json()
    for field in ("basic_sum_assured", "premium_amount", "policy_term_years", "elapsed_years"):
        bad_policy = dict(sample["policy"])
        bad_policy[field] = None
        r = client.post("/api/verdict", json={"policy": bad_policy, "assumptions": sample["assumptions"]})
        assert r.status_code == 422, f"expected 422 when {field} is None, got {r.status_code}"
        assert field in r.json()["detail"], f"expected {field} named in error detail: {r.json()['detail']}"

        omitted_policy = dict(sample["policy"])
        omitted_policy.pop(field)
        r2 = client.post("/api/verdict", json={"policy": omitted_policy, "assumptions": sample["assumptions"]})
        assert r2.status_code == 422
        assert field in r2.json()["detail"]

    # Zero/negative basic_sum_assured also blocked; elapsed_years=0 remains valid
    zero_sa = dict(sample["policy"])
    zero_sa["basic_sum_assured"] = 0
    assert client.post("/api/verdict", json={"policy": zero_sa, "assumptions": sample["assumptions"]}).status_code == 422


def test_verdict_reports_critical_review_fields_and_ui_trust_gate():
    sample = client.get("/api/samples/lic_endowment_914").json()
    # Default LIC 914 only flags non-critical surrender_value
    r_clean = client.post("/api/verdict", json={"policy": sample["policy"], "assumptions": sample["assumptions"]})
    assert r_clean.status_code == 200
    assert r_clean.json()["critical_review_count"] == 0
    assert r_clean.json()["critical_review_fields"] == []

    flagged_policy = dict(sample["policy"])
    flagged_policy["needs_review"] = [
        "surrender_value",  # non-critical — excluded from critical count
        "basic_sum_assured",
        "premium_paying_term_years",
        "participating",
    ]
    r_flag = client.post("/api/verdict", json={"policy": flagged_policy, "assumptions": sample["assumptions"]})
    assert r_flag.status_code == 200
    body = r_flag.json()
    assert body["critical_review_count"] == 3
    assert body["critical_review_fields"] == [
        "basic_sum_assured",
        "premium_paying_term_years",
        "participating",
    ]

    # Verify UI HTML includes trust gate banner, hard-block error container, and assumptions footer under both bands
    home = client.get("/")
    assert home.status_code == 200
    expected_footer = (
        "Assumes ₹10L SA · 20y term · ₹50k/yr · 10 paid · vested ₹4L* · SV ₹3.5L* · "
        "future bonus ₹45/₹1,000 SA/yr · FAB at maturity · no tax/riders (*editable/estimate)"
    )
    assert home.text.count(expected_footer) >= 2
    assert 'id="criticalReviewBanner"' in home.text
    assert 'id="verifyError"' in home.text
    assert "flagged for review — XIRR may change." in home.text
