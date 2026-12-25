"""Pydantic models for extracted Indian life-insurance policies and analysis outputs.

All financial inputs stay explicit and editable. Zero LLM arithmetic occurs here.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PolicyType(str, Enum):
    ENDOWMENT = "endowment"
    MONEY_BACK = "money_back"
    ULIP = "ulip"
    UNSUPPORTED = "unsupported"


class PremiumFrequency(str, Enum):
    ANNUAL = "annual"
    HALF_YEARLY = "half_yearly"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"
    SINGLE = "single"

    @property
    def payments_per_year(self) -> int:
        return {
            PremiumFrequency.ANNUAL: 1,
            PremiumFrequency.HALF_YEARLY: 2,
            PremiumFrequency.QUARTERLY: 4,
            PremiumFrequency.MONTHLY: 12,
            PremiumFrequency.SINGLE: 1,
        }[self]


class MoneyBackPayout(BaseModel):
    """Scheduled survival benefit payout for money-back policies."""

    model_config = ConfigDict(extra="forbid")

    policy_year: int = Field(..., ge=1, description="Year from policy commencement when payout occurs.")
    amount: float = Field(..., gt=0, description="Rupee amount paid out in that policy year.")


class PolicySchema(BaseModel):
    """Typed, editable representation of an extracted life-insurance policy."""

    model_config = ConfigDict(extra="forbid")

    insurer: str = Field(default="LIC of India")
    plan_name: str = Field(..., min_length=1)
    plan_number: Optional[str] = None
    policy_type: PolicyType = PolicyType.ENDOWMENT
    participating: bool = True

    policy_number: Optional[str] = None
    commencement_date: Optional[date] = None
    maturity_date: Optional[date] = None

    basic_sum_assured: float = Field(..., gt=0, description="Basic Sum Assured in INR.")
    policy_term_years: int = Field(..., ge=1, le=100)
    premium_paying_term_years: int = Field(..., ge=1, le=100)
    premium_amount: float = Field(..., gt=0, description="Installment premium (excl. or incl. GST as printed) in INR.")
    premium_frequency: PremiumFrequency = PremiumFrequency.ANNUAL
    elapsed_years: float = Field(
        default=0.0,
        ge=0.0,
        description="Completed policy years as of today (0 = brand new policy).",
    )

    guaranteed_additions: float = Field(
        default=0.0,
        ge=0.0,
        description="Total guaranteed additions payable at maturity in INR (0 if none).",
    )
    accrued_bonus: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Already-vested simple reversionary bonus from policy statement, if printed/known.",
    )
    final_additional_bonus: float = Field(
        default=0.0,
        ge=0.0,
        description="Expected Final Additional Bonus (FAB) in INR, applied at maturity only.",
    )
    surrender_value: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Current surrender value from insurer app/statement (explicit user-editable input).",
    )

    # Money-back survival payouts (optional)
    survival_payouts: List[MoneyBackPayout] = Field(default_factory=list)

    # ULIP-specific fields (optional, used when policy_type == ULIP)
    ulip_fund_value: Optional[float] = Field(default=None, ge=0.0)
    ulip_lock_in_years: int = Field(default=5, ge=0, le=15)
    ulip_annual_charge_pct: Optional[float] = Field(default=None, ge=0.0, le=20.0)

    # Auditability & review metadata
    source_snippets: Dict[str, str] = Field(
        default_factory=dict,
        description="Maps field names to verbatim source lines from Document AI output.",
    )
    needs_review: List[str] = Field(
        default_factory=list,
        description="Field names flagged for human verification on the Verify screen.",
    )
    notes: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_terms(self) -> "PolicySchema":
        if self.premium_paying_term_years > self.policy_term_years:
            raise ValueError("premium_paying_term_years cannot exceed policy_term_years")
        if self.elapsed_years > self.policy_term_years:
            raise ValueError("elapsed_years cannot exceed policy_term_years")
        return self

    @property
    def annual_premium(self) -> float:
        if self.premium_frequency == PremiumFrequency.SINGLE:
            return self.premium_amount
        return self.premium_amount * self.premium_frequency.payments_per_year


class Assumptions(BaseModel):
    """Explicit, editable calculation assumptions (never hidden inside code)."""

    model_config = ConfigDict(extra="forbid")

    base_bonus_per_1000: float = Field(
        default=45.0,
        ge=0.0,
        le=150.0,
        description="Base estimated simple reversionary bonus per ₹1,000 SA per year.",
    )
    upside_bonus_per_1000: float = Field(
        default=60.0,
        ge=0.0,
        le=200.0,
        description="Upside sensitivity bonus per ₹1,000 SA per year.",
    )
    bonus_source_note: str = Field(
        default=(
            "Default ₹45 per ₹1,000 SA/yr (editable 40–60). Illustrative midpoint of typical LIC "
            "participating endowment bonus declarations (~₹40–48/₹1,000 SA/yr); verify against "
            "LIC's published bonus history for your exact plan number and term."
        )
    )
    fd_rate: float = Field(default=0.07, ge=0.0, le=0.25, description="Benchmark FD annual rate (e.g. 0.07 = 7%).")
    nifty_sip_rate: float = Field(
        default=0.12,
        ge=0.0,
        le=0.30,
        description="Benchmark Nifty 50 SIP annual rate (e.g. 0.12 = 12%).",
    )
    reinvest_rate: float = Field(
        default=0.07,
        ge=0.0,
        le=0.30,
        description="Annual rate used for Surrender & Reinvest and saved future premiums (defaults to FD 7%).",
    )
    vested_bonus_is_guaranteed: bool = Field(
        default=True,
        description="Declared reversionary bonuses already vested on a statement are treated as part of the floor.",
    )
    bonuses_continue_on_paid_up: bool = Field(
        default=False,
        description="Whether future simple reversionary bonuses keep accruing on the reduced paid-up Sum Assured.",
    )
    fab_eligible_on_paid_up: bool = Field(
        default=False,
        description="Whether Final Additional Bonus (FAB) applies if the policy is made paid-up.",
    )
    fab_override_per_1000: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=500.0,
        description="Optional FAB override per ₹1,000 SA (used at maturity only).",
    )
    ulip_assumed_gross_return: float = Field(
        default=0.10,
        ge=0.0,
        le=0.25,
        description="Illustrative gross annual fund return for ULIP projection before charges.",
    )
    ulip_default_annual_charge_pct: float = Field(
        default=1.5,
        ge=0.0,
        le=10.0,
        description="Editable illustrative annual ULIP charge drag (%) when not printed on statement.",
    )


class Cashflow(BaseModel):
    """Single cashflow event in years from valuation date (negative = outflow, positive = inflow)."""

    t_years: float
    amount: float
    label: str


class ScenarioResult(BaseModel):
    """Maturity projection for one bonus scenario (floor / base / upside)."""

    name: str
    bonus_per_1000: float
    basic_sum_assured: float
    guaranteed_additions: float
    accrued_bonus: float
    future_bonus: float
    fab: float
    survival_payouts_remaining: float
    maturity_value: float
    overall_xirr: Optional[float] = None
    incremental_xirr: Optional[float] = None


class PathOutcome(BaseModel):
    """Terminal value at original maturity date for one of the 3 decision paths."""

    path: str
    policy_terminal_value: float
    saved_premiums_fv: float
    total_wealth_at_maturity: float
    future_cash_outflow: float
    delta_vs_continue: float
    summary: str


class BenchmarkComparison(BaseModel):
    """Opportunity cost vs reinvesting cashflows in a benchmark asset."""

    name: str
    annual_rate: float
    full_term_benchmark_fv: float
    full_term_opportunity_cost: float
    full_term_opportunity_cost_lakhs: float
    forward_benchmark_fv: float
    forward_opportunity_cost: float
    forward_opportunity_cost_lakhs: float


class VerdictResult(BaseModel):
    """Complete deterministic, auditable output returned by finance/engine.py."""

    supported: bool = True
    policy_type: PolicyType
    remaining_years: float
    paid_premiums_count: int
    total_premiums_count: int
    remaining_premiums_count: int
    paid_premiums_total: float
    remaining_premiums_total: float
    reduced_sum_assured: float

    surrender_value_used: float
    surrender_value_estimated: bool
    accrued_bonus_used: float
    accrued_bonus_estimated: bool

    # Three bonus scenarios (never a single number)
    scenarios: Dict[str, ScenarioResult]

    # 3-way decision evaluated at original maturity date in INR (base scenario)
    paths: Dict[str, PathOutcome]

    # Headline rates (decimals, e.g. 0.054 = 5.4%)
    overall_xirr_base: Optional[float] = None
    incremental_xirr_base: Optional[float] = None
    breakeven_reinvest_rate: Optional[float] = None

    # Benchmarks (FD & Nifty SIP)
    benchmarks: Dict[str, BenchmarkComparison]

    # Auditability & disclosures
    is_new_policy_illustration: bool = False
    surrender_value_prompt_required: bool = False
    formulas: Dict[str, str]
    notes: List[str]
    fab_note: Optional[str] = None
    plain_summary: str
    disclaimer: str
