"""Deterministic financial schema and calculation engine for Policy X-ray."""

from finance.engine import analyze_policy, xirr_dates, xirr_years
from finance.schema import (
    Assumptions,
    BenchmarkComparison,
    Cashflow,
    MoneyBackPayout,
    PathOutcome,
    PolicySchema,
    PolicyType,
    PremiumFrequency,
    ScenarioResult,
    VerdictResult,
)

__all__ = [
    "Assumptions",
    "BenchmarkComparison",
    "Cashflow",
    "MoneyBackPayout",
    "PathOutcome",
    "PolicySchema",
    "PolicyType",
    "PremiumFrequency",
    "ScenarioResult",
    "VerdictResult",
    "analyze_policy",
    "xirr_dates",
    "xirr_years",
]
