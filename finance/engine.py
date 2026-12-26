"""Pure Python deterministic finance engine for Policy X-ray.

Zero LLM arithmetic. Every output traces directly to PolicySchema inputs
and explicit, editable Assumptions.
"""

from __future__ import annotations

import math
from datetime import date
from typing import Dict, List, Optional, Sequence, Tuple

from finance.schema import (
    Assumptions,
    BenchmarkComparison,
    Cashflow,
    PathOutcome,
    PolicySchema,
    PolicyType,
    PremiumFrequency,
    ScenarioResult,
    VerdictResult,
)

DISCLAIMER = (
    "Educational analysis only — not personalized financial or insurance advice. "
    "Bonus rates, surrender values, and benchmark returns are illustrative/editable assumptions. "
    "Verify exact figures with your insurer before acting."
)

EPS = 1e-10


def _npv(rate: float, cashflows: Sequence[Tuple[float, float]]) -> float:
    """Net present value for (t_years, amount) pairs at annual effective rate."""
    if rate <= -1.0:
        return math.inf
    total = 0.0
    for t, amt in cashflows:
        total += amt / ((1.0 + rate) ** t)
    return total


def _npv_derivative(rate: float, cashflows: Sequence[Tuple[float, float]]) -> float:
    """d(NPV)/d(rate) for Newton-Raphson solver."""
    total = 0.0
    for t, amt in cashflows:
        if t != 0.0:
            total -= t * amt / ((1.0 + rate) ** (t + 1.0))
    return total


def xirr_years(
    cashflows: Sequence[Tuple[float, float]],
    *,
    low: float = -0.95,
    high: float = 10.0,
    max_iter: int = 200,
    tol: float = 1e-9,
) -> Optional[float]:
    """Solve annualized internal rate of return for (t_years, amount) cashflows.

    Uses Newton-Raphson first, then falls back to bisection across a bracket scan
    so flat or extreme policy streams never silently return nonsense.
    Returns None if cashflows do not change sign or no root is found.
    """
    if len(cashflows) < 2:
        return None
    has_pos = any(a > 0 for _, a in cashflows)
    has_neg = any(a < 0 for _, a in cashflows)
    if not (has_pos and has_neg):
        return None

    t0 = min(t for t, _ in cashflows)
    norm = [(t - t0, a) for t, a in cashflows]

    # Try Newton-Raphson from a realistic starting guess.
    r = 0.06
    for _ in range(50):
        f = _npv(r, norm)
        if abs(f) < tol:
            return r
        df = _npv_derivative(r, norm)
        if abs(df) < 1e-14:
            break
        r_next = r - f / df
        if not (low < r_next < high):
            break
        if abs(r_next - r) < tol:
            if abs(_npv(r_next, norm)) < 1e-5:
                return r_next
            break
        r = r_next

    # Reliable bisection fallback using a coarse grid scan to bracket the root.
    grid = [-0.90, -0.75, -0.50, -0.25, -0.10, -0.02, 0.0, 0.03, 0.06, 0.10, 0.15, 0.25, 0.50, 1.0, 2.0, 5.0, high]
    prev_r = grid[0]
    prev_f = _npv(prev_r, norm)
    if abs(prev_f) < tol:
        return prev_r

    a = b = None
    for curr_r in grid[1:]:
        curr_f = _npv(curr_r, norm)
        if abs(curr_f) < tol:
            return curr_r
        if prev_f * curr_f < 0:
            a, b = prev_r, curr_r
            fa, fb = prev_f, curr_f
            break
        prev_r, prev_f = curr_r, curr_f

    if a is None or b is None:
        return None

    for _ in range(max_iter):
        mid = 0.5 * (a + b)
        fm = _npv(mid, norm)
        if abs(fm) < tol or abs(b - a) < tol:
            return mid
        if fa * fm <= 0:
            b, fb = mid, fm
        else:
            a, fa = mid, fm
    return 0.5 * (a + b)


def xirr_dates(cashflows: Sequence[Tuple[date, float]]) -> Optional[float]:
    """Solve XIRR for calendar (date, amount) cashflows using 365-day year basis."""
    if len(cashflows) < 2:
        return None
    d0 = min(d for d, _ in cashflows)
    return xirr_years([((d - d0).days / 365.0, amt) for d, amt in cashflows])


def _estimate_surrender_value(policy: PolicySchema, paid_premiums_total: float) -> float:
    """Fallback heuristic surrender-value estimate when user has not entered actual insurer SV.

    Always flagged with surrender_value_estimated=True so the UI demands review.
    Traditional IRDAI GSV roughly starts after 2 completed years at ~30% and climbs gradually.
    """
    if policy.policy_type == PolicyType.ULIP:
        if policy.ulip_fund_value is not None:
            # Lock-in rules restrict withdrawal before 5 years, so report fund value with note.
            return round(policy.ulip_fund_value, 2)
        return round(paid_premiums_total * 0.90, 2)

    if policy.elapsed_years < 2.0:
        return 0.0
    progress = policy.elapsed_years / policy.policy_term_years
    factor = min(0.75, 0.30 + 0.45 * progress)
    return round(paid_premiums_total * factor, 2)


def _premium_schedule(policy: PolicySchema) -> List[Tuple[float, float]]:
    """All scheduled premium payment times (t in years from inception) and positive amounts."""
    if policy.premium_frequency == PremiumFrequency.SINGLE:
        return [(0.0, policy.premium_amount)]
    freq = policy.premium_frequency.payments_per_year
    total_count = policy.premium_paying_term_years * freq
    return [(i / freq, policy.premium_amount) for i in range(total_count)]


def _future_value(cashflows_from_now: Sequence[Tuple[float, float]], horizon_years: float, rate: float) -> float:
    """Compound positive magnitudes from now to horizon_years at annual effective rate."""
    total = 0.0
    for t, amt in cashflows_from_now:
        dt = max(0.0, horizon_years - t)
        total += amt * ((1.0 + rate) ** dt)
    return total


def _analyze_unsupported(policy: PolicySchema) -> VerdictResult:
    if (policy.plan_name or "").strip().lower() == "uploaded document":
        summary = (
            "This doesn't look like a life insurance policy. Upload a policy schedule or benefit "
            "illustration PDF/photo — term, annuity, and health plans are outside this tool's scope."
        )
    else:
        summary = (
            f"We detected '{policy.plan_name}' as an unsupported policy type ({policy.policy_type.value}). "
            "Term, annuity, and health plans serve different purposes, so we won't show a misleading return verdict."
        )
    return VerdictResult(
        supported=False,
        policy_type=policy.policy_type,
        remaining_years=max(0.0, policy.policy_term_years - policy.elapsed_years),
        paid_premiums_count=0,
        total_premiums_count=0,
        remaining_premiums_count=0,
        paid_premiums_total=0.0,
        remaining_premiums_total=0.0,
        reduced_sum_assured=0.0,
        surrender_value_used=0.0,
        surrender_value_estimated=False,
        accrued_bonus_used=0.0,
        accrued_bonus_estimated=False,
        scenarios={},
        paths={},
        benchmarks={},
        formulas={},
        notes=[
            f"Policy type '{policy.policy_type.value}' (e.g., term, annuity, or health) is not supported yet. "
            "Policy X-ray evaluates participating endowment, money-back, and ULIP policies only."
        ],
        plain_summary=summary,
        disclaimer=DISCLAIMER,
    )


def _analyze_ulip(policy: PolicySchema, assumptions: Assumptions) -> VerdictResult:
    remaining_years = max(0.0, policy.policy_term_years - policy.elapsed_years)
    schedule = _premium_schedule(policy)
    total_count = len(schedule)
    paid = [(t, amt) for t, amt in schedule if t < policy.elapsed_years - EPS]
    remaining = [(t - policy.elapsed_years, amt) for t, amt in schedule if t >= policy.elapsed_years - EPS]

    paid_total = sum(a for _, a in paid)
    remaining_total = sum(a for _, a in remaining)

    fund_value = policy.ulip_fund_value if policy.ulip_fund_value is not None else (
        policy.surrender_value if policy.surrender_value is not None else paid_total
    )
    sv_estimated = policy.surrender_value is None and policy.ulip_fund_value is None
    sv_used = policy.surrender_value if policy.surrender_value is not None else fund_value

    charge_pct = (
        policy.ulip_annual_charge_pct
        if policy.ulip_annual_charge_pct is not None
        else assumptions.ulip_default_annual_charge_pct
    )
    lock_in_remaining = max(0.0, policy.ulip_lock_in_years - policy.elapsed_years)

    def _project_ulip(gross_rate: float) -> float:
        net_rate = max(-0.5, gross_rate - charge_pct / 100.0)
        fv = fund_value * ((1.0 + net_rate) ** remaining_years)
        fv += _future_value(remaining, remaining_years, net_rate)
        return fv

    scenarios: Dict[str, ScenarioResult] = {}
    for key, gross in [("floor", 0.04), ("base", assumptions.ulip_assumed_gross_return), ("upside", 0.14)]:
        mv = _project_ulip(gross)
        full_cf = [(t, -a) for t, a in schedule] + [(float(policy.policy_term_years), mv)]
        inc_cf = [(0.0, -sv_used)] + [(t, -a) for t, a in remaining] + [(remaining_years, mv)]
        scenarios[key] = ScenarioResult(
            name=key,
            bonus_per_1000=0.0,
            basic_sum_assured=round(policy.basic_sum_assured, 2),
            guaranteed_additions=0.0,
            accrued_bonus=0.0,
            future_bonus=0.0,
            fab=0.0,
            survival_payouts_remaining=0.0,
            maturity_value=round(mv, 2),
            overall_xirr=xirr_years(full_cf),
            incremental_xirr=xirr_years(inc_cf) if remaining_years > 0 else None,
        )

    base_mv = scenarios["base"].maturity_value
    saved_fv = _future_value(remaining, remaining_years, assumptions.reinvest_rate)
    surrender_fv = sv_used * ((1.0 + assumptions.reinvest_rate) ** remaining_years)
    # Paid-up for ULIP stops new premiums; existing fund compounds net of charges.
    net_base_rate = max(-0.5, assumptions.ulip_assumed_gross_return - charge_pct / 100.0)
    paid_up_fv = fund_value * ((1.0 + net_base_rate) ** remaining_years)

    paths = {
        "continue": PathOutcome(
            path="continue",
            policy_terminal_value=round(base_mv, 2),
            saved_premiums_fv=0.0,
            total_wealth_at_maturity=round(base_mv, 2),
            future_cash_outflow=round(remaining_total, 2),
            delta_vs_continue=0.0,
            summary="Pay remaining premiums; fund compounds net of ULIP charges.",
        ),
        "paid_up": PathOutcome(
            path="paid_up",
            policy_terminal_value=round(paid_up_fv, 2),
            saved_premiums_fv=round(saved_fv, 2),
            total_wealth_at_maturity=round(paid_up_fv + saved_fv, 2),
            future_cash_outflow=0.0,
            delta_vs_continue=round((paid_up_fv + saved_fv) - base_mv, 2),
            summary="Stop future premiums (may incur discontinuance charges during lock-in); invest saved premiums separately.",
        ),
        "surrender": PathOutcome(
            path="surrender",
            policy_terminal_value=round(surrender_fv, 2),
            saved_premiums_fv=round(saved_fv, 2),
            total_wealth_at_maturity=round(surrender_fv + saved_fv, 2),
            future_cash_outflow=0.0,
            delta_vs_continue=round((surrender_fv + saved_fv) - base_mv, 2),
            summary=(
                f"Exit {'after lock-in completes' if lock_in_remaining > 0 else 'today'} and reinvest "
                f"at {assumptions.reinvest_rate * 100:.1f}%/yr."
            ),
        ),
    }

    benchmarks = _build_benchmarks(schedule, remaining, sv_used, remaining_years, policy.policy_term_years, base_mv, assumptions)
    notes = [
        f"ULIP projection uses gross returns (4% / {assumptions.ulip_assumed_gross_return * 100:.0f}% / 14%) "
        f"minus {charge_pct:.2f}%/yr illustrative charge drag.",
    ]
    if lock_in_remaining > 0:
        notes.append(
            f"5-year ULIP lock-in active (~{lock_in_remaining:.1f} yrs left): early surrender moves funds to a "
            "discontinuance policy fund earning ~4% until lock-in ends."
        )
    if policy.ulip_annual_charge_pct is None:
        notes.append("Annual ULIP charges were not extracted; editable default of 1.5%/yr applied.")

    inc_xirr = scenarios["base"].incremental_xirr
    ovr_xirr = scenarios["base"].overall_xirr
    plain = (
        f"This ULIP (fund value ₹{fund_value:,.0f}) has an estimated base net return of "
        f"{(ovr_xirr or 0) * 100:.1f}%/yr after {charge_pct:.2f}%/yr charges. "
    )
    if inc_xirr is not None:
        plain += f"From today, continuing earns roughly {inc_xirr * 100:.1f}%/yr on your remaining premiums and fund value."

    return VerdictResult(
        supported=True,
        policy_type=policy.policy_type,
        remaining_years=round(remaining_years, 2),
        paid_premiums_count=len(paid),
        total_premiums_count=total_count,
        remaining_premiums_count=len(remaining),
        paid_premiums_total=round(paid_total, 2),
        remaining_premiums_total=round(remaining_total, 2),
        reduced_sum_assured=round(fund_value, 2),
        surrender_value_used=round(sv_used, 2),
        surrender_value_estimated=sv_estimated,
        accrued_bonus_used=0.0,
        accrued_bonus_estimated=False,
        scenarios=scenarios,
        paths=paths,
        overall_xirr_base=ovr_xirr,
        incremental_xirr_base=inc_xirr,
        breakeven_reinvest_rate=inc_xirr,
        benchmarks=benchmarks,
        formulas={
            "ulip_net_return": "net_rate = gross_rate - annual_charge_pct",
            "ulip_fv": "fund_value * (1 + net_rate)^n + FV(remaining_premiums, net_rate)",
            "surrender_reinvest": "surrender_value * (1 + r)^n + FV(remaining_premiums, r)",
        },
        notes=notes,
        fab_note=None,
        plain_summary=plain,
        disclaimer=DISCLAIMER,
    )


def _build_benchmarks(
    schedule: Sequence[Tuple[float, float]],
    remaining: Sequence[Tuple[float, float]],
    surrender_value: float,
    remaining_years: float,
    term_years: int,
    base_maturity_value: float,
    assumptions: Assumptions,
) -> Dict[str, BenchmarkComparison]:
    benchmarks: Dict[str, BenchmarkComparison] = {}
    for key, label, rate in [
        ("fd", "Bank FD", assumptions.fd_rate),
        ("nifty_sip", "Nifty 50 SIP", assumptions.nifty_sip_rate),
    ]:
        full_fv = _future_value(schedule, float(term_years), rate)
        full_gap = full_fv - base_maturity_value
        fwd_fv = surrender_value * ((1.0 + rate) ** remaining_years) + _future_value(remaining, remaining_years, rate)
        fwd_gap = fwd_fv - base_maturity_value
        benchmarks[key] = BenchmarkComparison(
            name=label,
            annual_rate=rate,
            full_term_benchmark_fv=round(full_fv, 2),
            full_term_opportunity_cost=round(full_gap, 2),
            full_term_opportunity_cost_lakhs=round(full_gap / 100_000.0, 2),
            forward_benchmark_fv=round(fwd_fv, 2),
            forward_opportunity_cost=round(fwd_gap, 2),
            forward_opportunity_cost_lakhs=round(fwd_gap / 100_000.0, 2),
        )
    return benchmarks


def analyze_policy(policy: PolicySchema, assumptions: Optional[Assumptions] = None) -> VerdictResult:
    """Compute the deterministic 3-scenario, 3-way maturity verdict for a PolicySchema."""
    a = assumptions or Assumptions()

    if policy.policy_type == PolicyType.UNSUPPORTED:
        return _analyze_unsupported(policy)
    if policy.policy_type == PolicyType.ULIP:
        return _analyze_ulip(policy, a)

    sa = policy.basic_sum_assured
    sa_units = sa / 1000.0
    term = policy.policy_term_years
    elapsed = policy.elapsed_years
    remaining_years = max(0.0, term - elapsed)

    schedule = _premium_schedule(policy)
    total_count = len(schedule)
    paid = [(t, amt) for t, amt in schedule if t < elapsed - EPS]
    remaining = [(t - elapsed, amt) for t, amt in schedule if t >= elapsed - EPS]

    paid_count = len(paid)
    paid_total = sum(amt for _, amt in paid)
    remaining_total = sum(amt for _, amt in remaining)

    # Survival payouts (money-back plans) split into already received vs future.
    past_survival = [(float(p.policy_year), p.amount) for p in policy.survival_payouts if p.policy_year <= elapsed + EPS]
    future_survival = [
        (float(p.policy_year) - elapsed, p.amount) for p in policy.survival_payouts if p.policy_year > elapsed + EPS
    ]
    future_survival_sum = sum(amt for _, amt in future_survival)

    # Accrued bonus: use extracted vested bonus if present, else transparent estimate.
    accrued_estimated = False
    if policy.accrued_bonus is not None:
        accrued_bonus = policy.accrued_bonus
    elif policy.participating and elapsed > 0:
        accrued_bonus = round(sa_units * a.base_bonus_per_1000 * elapsed, 2)
        accrued_estimated = True
    else:
        accrued_bonus = 0.0

    # Surrender value: explicit editable input, or clearly flagged heuristic estimate.
    sv_estimated = policy.surrender_value is None
    sv_used = policy.surrender_value if policy.surrender_value is not None else _estimate_surrender_value(policy, paid_total)

    # Final Additional Bonus (FAB): only applies at maturity/claim.
    fab_amount = (
        sa_units * a.fab_override_per_1000
        if a.fab_override_per_1000 is not None
        else policy.final_additional_bonus
    )

    # Paid-up reduced sum assured = SA * (paid premiums / total scheduled premiums).
    paid_up_ratio = min(1.0, paid_count / total_count) if total_count > 0 else 0.0
    reduced_sa = sa * paid_up_ratio
    reduced_sa_units = reduced_sa / 1000.0

    # For money-back policies, subtract already-paid survival benefits from maturity lump sum when modeling net receipt,
    # while keeping each survival payout on its actual cashflow date for accurate XIRR.
    # PolicySchema stores future survival payouts separately; maturity_value is the final lump sum at maturity
    # plus remaining survival payouts in the terminal summary.
    def _build_scenario(name: str, bonus_rate: float, include_fab: bool) -> ScenarioResult:
        if policy.participating:
            future_bonus = sa_units * bonus_rate * remaining_years
            vested_for_scenario = accrued_bonus if (name != "floor" or a.vested_bonus_is_guaranteed) else 0.0
        else:
            future_bonus = 0.0
            vested_for_scenario = 0.0

        fab_for_scenario = fab_amount if (include_fab and policy.participating) else 0.0
        maturity_lump_sum = sa + policy.guaranteed_additions + vested_for_scenario + future_bonus + fab_for_scenario
        total_remaining_inflows = maturity_lump_sum + future_survival_sum

        full_cf: List[Tuple[float, float]] = [(t, -amt) for t, amt in schedule]
        full_cf.extend(past_survival)
        full_cf.extend((elapsed + t, amt) for t, amt in future_survival)
        full_cf.append((float(term), maturity_lump_sum))

        # Incremental cashflows from today (t=0): give up surrender value today + pay remaining premiums,
        # receive future survival payouts + maturity lump sum.
        inc_cf: List[Tuple[float, float]] = [(0.0, -sv_used)]
        inc_cf.extend((t, -amt) for t, amt in remaining)
        inc_cf.extend(future_survival)
        inc_cf.append((remaining_years, maturity_lump_sum))

        return ScenarioResult(
            name=name,
            bonus_per_1000=bonus_rate,
            basic_sum_assured=round(sa, 2),
            guaranteed_additions=round(policy.guaranteed_additions, 2),
            accrued_bonus=round(vested_for_scenario, 2),
            future_bonus=round(future_bonus, 2),
            fab=round(fab_for_scenario, 2),
            survival_payouts_remaining=round(future_survival_sum, 2),
            maturity_value=round(total_remaining_inflows, 2),
            overall_xirr=xirr_years(full_cf),
            incremental_xirr=xirr_years(inc_cf) if remaining_years > 0 else None,
        )

    scenarios: Dict[str, ScenarioResult] = {
        "floor": _build_scenario("floor", 0.0, include_fab=False),
        "base": _build_scenario("base", a.base_bonus_per_1000 if policy.participating else 0.0, include_fab=True),
        "upside": _build_scenario("upside", a.upside_bonus_per_1000 if policy.participating else 0.0, include_fab=True),
    }

    base_mv = scenarios["base"].maturity_value
    saved_fv = _future_value(remaining, remaining_years, a.reinvest_rate)

    # Make Paid-up terminal value at maturity (explicit toggles — no silent assumptions).
    paid_up_future_bonus = (
        reduced_sa_units * a.base_bonus_per_1000 * remaining_years
        if (policy.participating and a.bonuses_continue_on_paid_up)
        else 0.0
    )
    paid_up_fab = (
        (fab_amount * paid_up_ratio)
        if (policy.participating and a.fab_eligible_on_paid_up)
        else 0.0
    )
    paid_up_ga = policy.guaranteed_additions * paid_up_ratio
    paid_up_vested = accrued_bonus if policy.participating else 0.0
    paid_up_terminal = reduced_sa + paid_up_ga + paid_up_vested + paid_up_future_bonus + paid_up_fab

    # Surrender & Reinvest terminal value at maturity.
    surrender_policy_fv = sv_used * ((1.0 + a.reinvest_rate) ** remaining_years)

    # Apples-to-apples total wealth at maturity (reinvesting saved premiums at reinvest_rate).
    continue_wealth = base_mv
    paid_up_wealth = paid_up_terminal + saved_fv
    surrender_wealth = surrender_policy_fv + saved_fv

    paths = {
        "continue": PathOutcome(
            path="continue",
            policy_terminal_value=round(base_mv, 2),
            saved_premiums_fv=0.0,
            total_wealth_at_maturity=round(continue_wealth, 2),
            future_cash_outflow=round(remaining_total, 2),
            delta_vs_continue=0.0,
            summary=(
                f"Pay remaining ₹{remaining_total:,.0f} ({len(remaining)} installments) "
                f"to receive est. ₹{base_mv:,.0f} at maturity."
            ),
        ),
        "paid_up": PathOutcome(
            path="paid_up",
            policy_terminal_value=round(paid_up_terminal, 2),
            saved_premiums_fv=round(saved_fv, 2),
            total_wealth_at_maturity=round(paid_up_wealth, 2),
            future_cash_outflow=0.0,
            delta_vs_continue=round(paid_up_wealth - continue_wealth, 2),
            summary=(
                f"Stop premiums; reduced SA ₹{reduced_sa:,.0f} + vested bonus yields ₹{paid_up_terminal:,.0f}, "
                f"plus saved premiums grown at {a.reinvest_rate * 100:.1f}% = ₹{saved_fv:,.0f}."
            ),
        ),
        "surrender": PathOutcome(
            path="surrender",
            policy_terminal_value=round(surrender_policy_fv, 2),
            saved_premiums_fv=round(saved_fv, 2),
            total_wealth_at_maturity=round(surrender_wealth, 2),
            future_cash_outflow=0.0,
            delta_vs_continue=round(surrender_wealth - continue_wealth, 2),
            summary=(
                f"Reinvest surrender value ₹{sv_used:,.0f} at {a.reinvest_rate * 100:.1f}% = "
                f"₹{surrender_policy_fv:,.0f}, plus saved premiums grown = ₹{saved_fv:,.0f}."
            ),
        ),
    }

    # For benchmarks, include past survival payouts compounded to maturity alongside base maturity lump sum.
    # Base benchmark compares pure premium stream vs benchmark asset.
    base_total_inflow_fv = base_mv + _future_value(past_survival, float(term), 0.0)
    benchmarks = _build_benchmarks(
        schedule=schedule,
        remaining=remaining,
        surrender_value=sv_used,
        remaining_years=remaining_years,
        term_years=term,
        base_maturity_value=base_total_inflow_fv,
        assumptions=a,
    )

    notes: List[str] = []
    if sv_estimated:
        notes.append(
            "Surrender value was NOT provided — using a rough heuristic estimate. "
            "Replace it with the exact value from your insurer app/statement."
        )
    if accrued_estimated:
        notes.append(
            f"Accrued vested bonus was not printed — estimated using ₹{a.base_bonus_per_1000:.0f} "
            f"per ₹1,000 SA/yr × {elapsed:.1f} completed years."
        )
    if not policy.participating:
        notes.append("Non-participating policy: no future reversionary bonuses or FAB are projected.")
    if policy.policy_type == PolicyType.MONEY_BACK and not policy.survival_payouts:
        notes.append("Money-back policy detected without survival payout schedule; add survival payouts for exact XIRR.")

    fab_note = None
    if policy.participating and remaining_years > 0:
        fab_note = (
            "Final Additional Bonus (FAB) applies only at maturity or death claim — "
            "mid-term estimates are a floor of the estimate and are not guaranteed."
        )

    ovr = scenarios["base"].overall_xirr
    inc = scenarios["base"].incremental_xirr
    floor_x = scenarios["floor"].overall_xirr
    is_new_illustration = policy.elapsed_years <= EPS and policy.surrender_value is None
    sv_prompt_needed = policy.surrender_value is None and policy.elapsed_years > EPS

    if is_new_illustration:
        plain = (
            f"Over the full {policy.policy_term_years}-year term, the guaranteed floor is "
            f"{(floor_x or 0) * 100:.1f}%/yr and the base estimate is {(ovr or 0) * 100:.1f}%/yr "
            f"(at ₹{a.base_bonus_per_1000:.0f}/₹1,000 SA/yr). This looks like a new policy or benefit illustration — "
            f"enter your completed years and current surrender value from the LIC app to unlock the mid-term 3-way view."
        )
    elif inc is not None:
        plain = (
            f"Guaranteed floor is {(floor_x or 0) * 100:.1f}%/yr and base estimate is {(ovr or 0) * 100:.1f}%/yr "
            f"(at ₹{a.base_bonus_per_1000:.0f}/₹1,000 SA/yr). From today, continuing earns about "
            f"{inc * 100:.1f}%/yr on your surrender value and remaining premiums. "
            f"If you can earn more than {inc * 100:.1f}%/yr elsewhere, continuing loses money."
        )
    else:
        plain = (
            f"Guaranteed floor is {(floor_x or 0) * 100:.1f}%/yr and base estimate is {(ovr or 0) * 100:.1f}%/yr "
            f"over the policy term."
        )

    formulas = {
        "future_bonus": "(basic_sum_assured / 1000) * bonus_rate_per_1000 * remaining_years",
        "continue_maturity": "basic_sum_assured + guaranteed_additions + accrued_bonus + future_bonus + fab + remaining_survival_payouts",
        "reduced_sum_assured": "basic_sum_assured * (paid_premiums_count / total_premiums_count)",
        "paid_up_terminal": "reduced_sum_assured + pro_rata_ga + accrued_bonus + (optional future_bonus) + (optional fab)",
        "surrender_terminal": "surrender_value * (1 + r)^remaining_years",
        "apples_to_apples_wealth": "policy_terminal_value + FV(saved_remaining_premiums, r)",
        "breakeven_rate": "XIRR([-surrender_value, -remaining_premiums..., +future_survival..., +maturity_lump_sum])",
        "opportunity_cost": "benchmark_FV - policy_base_maturity_value",
    }

    return VerdictResult(
        supported=True,
        policy_type=policy.policy_type,
        remaining_years=round(remaining_years, 2),
        paid_premiums_count=paid_count,
        total_premiums_count=total_count,
        remaining_premiums_count=len(remaining),
        paid_premiums_total=round(paid_total, 2),
        remaining_premiums_total=round(remaining_total, 2),
        reduced_sum_assured=round(reduced_sa, 2),
        surrender_value_used=round(sv_used, 2),
        surrender_value_estimated=sv_estimated,
        accrued_bonus_used=round(accrued_bonus, 2),
        accrued_bonus_estimated=accrued_estimated,
        scenarios=scenarios,
        paths=paths,
        overall_xirr_base=ovr,
        incremental_xirr_base=inc,
        breakeven_reinvest_rate=inc,
        benchmarks=benchmarks,
        is_new_policy_illustration=is_new_illustration,
        surrender_value_prompt_required=sv_prompt_needed or is_new_illustration,
        formulas=formulas,
        notes=notes,
        fab_note=fab_note,
        plain_summary=plain,
        disclaimer=DISCLAIMER,
    )
