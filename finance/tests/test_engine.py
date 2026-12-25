"""Hand-checked unit tests for Policy X-ray's deterministic finance engine."""

from datetime import date
import math
import pytest

from finance import (
    Assumptions,
    MoneyBackPayout,
    PolicySchema,
    PolicyType,
    PremiumFrequency,
    analyze_policy,
    xirr_dates,
    xirr_years,
)


def _worked_endowment() -> PolicySchema:
    """Hand-checked LIC New Endowment Plan (914) worked example.

    SA = ₹10,00,000, Term = 20 yrs, PPT = 20 yrs, Annual Premium = ₹50,000.
    Elapsed = 10 yrs (10 premiums paid = ₹5,00,000; 10 remaining at t=0..9).
    Accrued vested bonus = ₹4,00,000; Guaranteed additions = ₹0; FAB = ₹0.
    User-entered surrender value = ₹3,50,000.
    """
    return PolicySchema(
        insurer="LIC of India",
        plan_name="LIC's New Endowment Plan (914)",
        plan_number="914",
        policy_type=PolicyType.ENDOWMENT,
        participating=True,
        basic_sum_assured=1_000_000,
        policy_term_years=20,
        premium_paying_term_years=20,
        premium_amount=50_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        elapsed_years=10,
        guaranteed_additions=0,
        accrued_bonus=400_000,
        final_additional_bonus=0,
        surrender_value=350_000,
    )


def test_xirr_known_simple_case():
    # Invest 100 at t=0, receive 121 at t=2 => exact 10.0% annual return.
    rate = xirr_years([(0.0, -100.0), (2.0, 121.0)])
    assert rate is not None
    assert math.isclose(rate, 0.10, abs_tol=1e-7)


def test_xirr_dates_matches_annual():
    rate = xirr_dates([(date(2025, 1, 1), -1000.0), (date(2026, 1, 1), 1070.0)])
    assert rate is not None
    assert math.isclose(rate, 0.07, abs_tol=1e-6)


def test_xirr_returns_none_without_sign_change():
    assert xirr_years([(0.0, -100.0), (1.0, -100.0)]) is None
    assert xirr_years([(0.0, 100.0)]) is None


def test_worked_endowment_scenarios_and_3way_paths():
    policy = _worked_endowment()
    assumptions = Assumptions(
        base_bonus_per_1000=45.0,
        upside_bonus_per_1000=60.0,
        fd_rate=0.07,
        nifty_sip_rate=0.12,
        reinvest_rate=0.07,
    )
    v = analyze_policy(policy, assumptions)

    assert v.supported is True
    assert v.remaining_years == 10.0
    assert v.paid_premiums_count == 10
    assert v.remaining_premiums_count == 10
    assert v.paid_premiums_total == 500_000.0
    assert v.remaining_premiums_total == 500_000.0
    assert v.reduced_sum_assured == 500_000.0
    assert v.surrender_value_used == 350_000.0
    assert v.surrender_value_estimated is False
    assert v.accrued_bonus_used == 400_000.0
    assert v.accrued_bonus_estimated is False

    # Three bonus scenarios:
    # floor: SA 10L + vested bonus 4L + future 0 = 14L
    # base:  SA 10L + vested 4L + (1000 * 45 * 10 = 4.5L) = 18.5L
    # upside: SA 10L + vested 4L + (1000 * 60 * 10 = 6.0L) = 20.0L
    assert v.scenarios["floor"].maturity_value == pytest.approx(1_400_000.0, abs=0.01)
    assert v.scenarios["base"].maturity_value == pytest.approx(1_850_000.0, abs=0.01)
    assert v.scenarios["upside"].maturity_value == pytest.approx(2_000_000.0, abs=0.01)

    # Hand-checked Continue path: ₹18,50,000
    assert v.paths["continue"].policy_terminal_value == pytest.approx(1_850_000.0, abs=0.01)
    assert v.paths["continue"].total_wealth_at_maturity == pytest.approx(1_850_000.0, abs=0.01)

    # Hand-checked Paid-up path (default toggles off): reduced SA 5L + vested bonus 4L = 9L
    expected_saved_fv = sum(50_000.0 * (1.07 ** (10 - t)) for t in range(10))
    assert v.paths["paid_up"].policy_terminal_value == pytest.approx(900_000.0, abs=0.01)
    assert v.paths["paid_up"].saved_premiums_fv == pytest.approx(expected_saved_fv, abs=0.5)
    assert v.paths["paid_up"].total_wealth_at_maturity == pytest.approx(900_000.0 + expected_saved_fv, abs=0.5)

    # Hand-checked Surrender & Reinvest path: 3.5L * 1.07^10 + FV(saved premiums, 7%)
    expected_sv_fv = 350_000.0 * (1.07 ** 10)
    assert v.paths["surrender"].policy_terminal_value == pytest.approx(expected_sv_fv, abs=0.5)
    assert v.paths["surrender"].total_wealth_at_maturity == pytest.approx(expected_sv_fv + expected_saved_fv, abs=0.5)

    # Check overall XIRR satisfies NPV = 0 against full schedule [-50k at t=0..19, +18.5L at t=20]
    ovr = v.overall_xirr_base
    assert ovr is not None
    npv_full = sum(-50_000.0 / ((1.0 + ovr) ** t) for t in range(20)) + 1_850_000.0 / ((1.0 + ovr) ** 20)
    assert abs(npv_full) < 1e-4
    # Known ballpark: ~5.58%
    assert 0.055 < ovr < 0.057

    # Key invariant: reinvesting at the exact break-even rate makes Surrender == Continue at maturity!
    be = v.breakeven_reinvest_rate
    assert be is not None
    v_at_be = analyze_policy(policy, Assumptions(base_bonus_per_1000=45.0, reinvest_rate=be))
    assert v_at_be.paths["surrender"].total_wealth_at_maturity == pytest.approx(
        v_at_be.paths["continue"].total_wealth_at_maturity, abs=1.0
    )

    # Benchmarks: FD 7% and Nifty 50 SIP 12% full-term opportunity cost in ₹ lakhs
    fd_fv = sum(50_000.0 * (1.07 ** (20 - t)) for t in range(20))
    nifty_fv = sum(50_000.0 * (1.12 ** (20 - t)) for t in range(20))
    assert v.benchmarks["fd"].full_term_benchmark_fv == pytest.approx(fd_fv, abs=1.0)
    assert v.benchmarks["fd"].full_term_opportunity_cost_lakhs == pytest.approx((fd_fv - 1_850_000.0) / 100_000, abs=0.01)
    assert v.benchmarks["nifty_sip"].full_term_benchmark_fv == pytest.approx(nifty_fv, abs=1.0)
    assert v.benchmarks["nifty_sip"].full_term_opportunity_cost > v.benchmarks["fd"].full_term_opportunity_cost

    # FAB mid-term note and educational disclaimer must be present
    assert v.fab_note is not None
    assert "FAB" in v.fab_note
    assert "not personalized" in v.disclaimer.lower()


def test_paid_up_toggles_change_terminal_value():
    policy = _worked_endowment().model_copy(update={"final_additional_bonus": 100_000})
    v_off = analyze_policy(policy, Assumptions(bonuses_continue_on_paid_up=False, fab_eligible_on_paid_up=False))
    v_on = analyze_policy(policy, Assumptions(bonuses_continue_on_paid_up=True, fab_eligible_on_paid_up=True))

    # Bonus continuing on reduced SA (5L) at ₹45/1000 for 10 yrs = 2,25,000
    # Pro-rata FAB = 50% * 1,00,000 = 50,000
    diff = v_on.paths["paid_up"].policy_terminal_value - v_off.paths["paid_up"].policy_terminal_value
    assert diff == pytest.approx(275_000.0, abs=0.01)


def test_zero_guaranteed_additions_and_unknown_vested_bonus_floor():
    policy = PolicySchema(
        plan_name="New Policy Sample",
        policy_type=PolicyType.ENDOWMENT,
        participating=True,
        basic_sum_assured=500_000,
        policy_term_years=15,
        premium_paying_term_years=15,
        premium_amount=35_000,
        elapsed_years=0,
        guaranteed_additions=0,
        accrued_bonus=None,
        surrender_value=None,
    )
    v = analyze_policy(policy)
    assert v.scenarios["floor"].maturity_value == pytest.approx(500_000.0, abs=0.01)
    assert v.surrender_value_estimated is True
    assert v.surrender_value_used == 0.0  # < 2 years completed
    assert any("Surrender value" in n for n in v.notes)


def test_floor_can_exclude_vested_bonus_when_toggled():
    policy = _worked_endowment()
    v = analyze_policy(policy, Assumptions(vested_bonus_is_guaranteed=False))
    assert v.scenarios["floor"].maturity_value == pytest.approx(1_000_000.0, abs=0.01)


def test_money_back_includes_survival_payouts():
    policy = PolicySchema(
        plan_name="LIC Money Back 20 Years (920)",
        plan_number="920",
        policy_type=PolicyType.MONEY_BACK,
        participating=True,
        basic_sum_assured=1_000_000,
        policy_term_years=20,
        premium_paying_term_years=15,
        premium_amount=75_000,
        elapsed_years=6,
        accrued_bonus=240_000,
        surrender_value=260_000,
        survival_payouts=[
            MoneyBackPayout(policy_year=5, amount=200_000),
            MoneyBackPayout(policy_year=10, amount=200_000),
            MoneyBackPayout(policy_year=15, amount=200_000),
        ],
    )
    v = analyze_policy(policy, Assumptions(base_bonus_per_1000=40.0))
    # Remaining survival payouts = year 10 + year 15 = 4,00,000
    assert v.scenarios["base"].survival_payouts_remaining == pytest.approx(400_000.0, abs=0.01)
    assert v.overall_xirr_base is not None
    assert v.breakeven_reinvest_rate is not None


def test_ulip_lock_in_note_and_projection():
    policy = PolicySchema(
        insurer="HDFC Life",
        plan_name="Sample ULIP Wealth Plan",
        policy_type=PolicyType.ULIP,
        participating=False,
        basic_sum_assured=1_000_000,
        policy_term_years=15,
        premium_paying_term_years=10,
        premium_amount=100_000,
        elapsed_years=3,
        ulip_fund_value=290_000,
        ulip_lock_in_years=5,
        ulip_annual_charge_pct=1.8,
    )
    v = analyze_policy(policy)
    assert v.supported is True
    assert any("lock-in" in n.lower() for n in v.notes)
    assert v.scenarios["upside"].maturity_value > v.scenarios["base"].maturity_value > v.scenarios["floor"].maturity_value


def test_new_policy_illustration_copy_omits_surrender_value_framing():
    policy = PolicySchema(
        plan_name="LIC's Jeevan Lakshya (Plan No. 733)",
        plan_number="733",
        policy_type=PolicyType.ENDOWMENT,
        participating=True,
        basic_sum_assured=300_000,
        policy_term_years=21,
        premium_paying_term_years=18,
        premium_amount=4_376,
        premium_frequency=PremiumFrequency.QUARTERLY,
        elapsed_years=0,
        guaranteed_additions=0,
        accrued_bonus=None,
        surrender_value=None,
    )
    v = analyze_policy(policy)
    assert v.is_new_policy_illustration is True
    assert v.surrender_value_prompt_required is True
    assert "on your surrender value" not in v.plain_summary.lower()
    assert "enter your completed years and current surrender value" in v.plain_summary.lower()
    assert "21-year term" in v.plain_summary


def test_unsupported_policy_returns_graceful_result():
    policy = PolicySchema(
        plan_name="Pure Term Shield",
        policy_type=PolicyType.UNSUPPORTED,
        participating=False,
        basic_sum_assured=10_000_000,
        policy_term_years=30,
        premium_paying_term_years=30,
        premium_amount=12_000,
        elapsed_years=2,
    )
    v = analyze_policy(policy)
    assert v.supported is False
    assert v.scenarios == {}
    assert v.paths == {}
    assert "not supported" in v.notes[0].lower()
