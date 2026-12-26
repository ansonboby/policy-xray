"""Sarvam Prism classification + Sarvam 105B structured PolicySchema extraction."""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, ValidationError

from finance.schema import MoneyBackPayout, PolicySchema, PolicyType, PremiumFrequency

ProgressCallback = Callable[[str, str], None]

PRISM_MODEL = "sarvam-prism"
CHAT_MODEL = "sarvam-105b"
MAX_LLM_CHARS = 14000


class ExtractionError(RuntimeError):
    """Raised when policy text cannot be extracted into a valid PolicySchema."""


class PrismClassification(BaseModel):
    """Calibrated decisions from Sarvam Prism (decisions.create)."""

    model: str = PRISM_MODEL
    policy_type: PolicyType
    policy_type_confidence: float = Field(..., ge=0.0, le=1.0)
    policy_type_probabilities: Dict[str, float] = Field(default_factory=dict)
    is_participating_prob: float = Field(..., ge=0.0, le=1.0)
    has_guaranteed_additions_prob: float = Field(..., ge=0.0, le=1.0)
    fab_eligible_prob: float = Field(..., ge=0.0, le=1.0)
    readability_score: float = Field(..., ge=0.0, le=3.0)
    readability_confidence: float = Field(..., ge=0.0, le=1.0)


def _emit(cb: Optional[ProgressCallback], stage: str, message: str) -> None:
    if cb is not None:
        cb(stage, message)


def _truncate_for_model(markdown: str, limit: int = MAX_LLM_CHARS) -> str:
    """Keep the policy header/schedule AND the tail notes when documents are multi-page."""
    text = markdown.strip()
    if len(text) <= limit:
        return text
    head = int(limit * 0.72)
    tail = limit - head - 40
    return f"{text[:head]}\n\n[... middle rows truncated ...]\n\n{text[-tail:]}"


def classify_policy(
    markdown: str,
    *,
    client: Any,
    on_progress: Optional[ProgressCallback] = None,
) -> PrismClassification:
    """Classify policy type, clause flags, and document readability using Sarvam Prism."""
    _emit(on_progress, "classifying", "Classifying policy type and clauses with Prism...")
    state = _truncate_for_model(markdown, limit=6000)
    try:
        res = client.decisions.create(
            model=PRISM_MODEL,
            state=state,
            questions={
                "policy_type": {
                    "type": "choice",
                    "instructions": (
                        "Classify this Indian life insurance policy schedule or benefit illustration. "
                        "Use 'unsupported' for pure term insurance, annuity/pension, health, or non-policy documents."
                    ),
                    "criteria": {
                        "endowment": "Traditional participating or non-participating endowment / limited-pay savings plan (e.g. LIC New Endowment, Jeevan Labh, Jeevan Lakshya, Jeevan Anand)",
                        "money_back": "Traditional plan with periodic survival benefit payouts before maturity (e.g. Money Back 20/25 yrs, Jeevan Tarun, Jeevan Umang)",
                        "ulip": "Unit Linked Insurance Plan (ULIP) tied to market-linked fund value and NAV",
                        "unsupported": "Pure term protection, annuity/pension, health insurance, or non-insurance document",
                    },
                },
                "is_participating": {
                    "type": "noul",
                    "instructions": "Is this policy participating / with-profits (eligible for simple reversionary bonuses)?",
                    "criteria": {
                        "true": "Participating / with-profits / mentions simple reversionary bonus",
                        "false": "Non-participating / without-profits / pure ULIP / term",
                    },
                },
                "has_guaranteed_additions": {
                    "type": "noul",
                    "instructions": "Does the policy mention Guaranteed Additions (positive rupee additions, not zero/N/A)?",
                    "criteria": {
                        "true": "Positive guaranteed additions apply",
                        "false": "Zero, none, N/A, or not mentioned",
                    },
                },
                "fab_eligible": {
                    "type": "noul",
                    "instructions": "Does the policy mention Final Additional Bonus (FAB) or terminal bonus eligibility at maturity?",
                    "criteria": {
                        "true": "Mentions Final Additional Bonus (FAB) or terminal bonus",
                        "false": "No FAB / non-participating / ULIP",
                    },
                },
                "readability": {
                    "type": "score",
                    "instructions": "How readable and complete are the key policy schedule numbers (sum assured, term, premium, PPT)?",
                    "criteria": ["unreadable", "partial", "mostly complete", "complete"],
                },
            },
        )
    except Exception as exc:
        raise ExtractionError(
            f"Sarvam Prism classification failed: {type(exc).__name__}: {exc}"
        ) from exc

    answers = res.answers
    pt = answers["policy_type"]
    raw_choice = getattr(pt, "choice", "unsupported")
    try:
        policy_type = PolicyType(raw_choice)
    except ValueError:
        policy_type = PolicyType.UNSUPPORTED

    return PrismClassification(
        model=getattr(res, "model", PRISM_MODEL),
        policy_type=policy_type,
        policy_type_confidence=float(getattr(pt, "confidence", 0.0)),
        policy_type_probabilities={k: float(v) for k, v in (getattr(pt, "probabilities", {}) or {}).items()},
        is_participating_prob=float(getattr(answers["is_participating"], "noul", 0.5)),
        has_guaranteed_additions_prob=float(getattr(answers["has_guaranteed_additions"], "noul", 0.0)),
        fab_eligible_prob=float(getattr(answers["fab_eligible"], "noul", 0.0)),
        readability_score=float(getattr(answers["readability"], "score", 0.0)),
        readability_confidence=float(getattr(answers["readability"], "confidence", 0.0)),
    )


def _parse_number(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        cleaned = re.sub(r"[₹,\s]", "", val)
        cleaned = re.sub(r"(?i)(rs\.?|inr|/-)", "", cleaned).strip()
        if not cleaned or cleaned.lower() in {"na", "n/a", "nil", "none", "null", "-"}:
            return None
        m = re.search(r"-?\d+(?:\.\d+)?", cleaned)
        if m:
            return float(m.group(0))
    return None


def _parse_date(val: Any) -> Optional[date]:
    if val is None or val == "":
        return None
    if isinstance(val, date):
        return val
    if not isinstance(val, str):
        return None
    s = val.strip()
    if s.lower() in {"na", "n/a", "none", "null", "nil", "-"}:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _parse_frequency(val: Any) -> PremiumFrequency:
    if isinstance(val, PremiumFrequency):
        return val
    if not isinstance(val, str):
        return PremiumFrequency.ANNUAL
    s = val.strip().lower().replace("-", "_").replace(" ", "_")
    if any(k in s for k in ("single", "lump")):
        return PremiumFrequency.SINGLE
    if any(k in s for k in ("half", "hly", "semi", "6_month")):
        return PremiumFrequency.HALF_YEARLY
    if any(k in s for k in ("quart", "qly", "3_month")):
        return PremiumFrequency.QUARTERLY
    if any(k in s for k in ("month", "mly", "ecs", "nach")):
        return PremiumFrequency.MONTHLY
    return PremiumFrequency.ANNUAL


def _normalize_raw_payload(raw: Dict[str, Any], prism: PrismClassification, markdown: str) -> Tuple[Dict[str, Any], List[str]]:
    """Coerce common Indian policy formatting quirks before strict Pydantic validation."""
    review: List[str] = []
    out: Dict[str, Any] = {}

    out["insurer"] = str(raw.get("insurer") or "LIC of India").strip()
    out["plan_number"] = str(raw["plan_number"]).strip() if raw.get("plan_number") not in (None, "", "null") else None
    out["policy_number"] = str(raw["policy_number"]).strip() if raw.get("policy_number") not in (None, "", "null") else None

    # Use Prism policy_type when Prism is confident; otherwise allow LLM override.
    raw_pt = str(raw.get("policy_type") or "").strip().lower().replace("-", "_").replace(" ", "_")
    if prism.policy_type_confidence >= 0.55:
        out["policy_type"] = prism.policy_type
    elif raw_pt in {p.value for p in PolicyType}:
        out["policy_type"] = PolicyType(raw_pt)
    else:
        out["policy_type"] = prism.policy_type
        review.append("policy_type")

    raw_plan_name = str(raw.get("plan_name") or "").strip()
    lower_pn = raw_plan_name.lower()
    echoed_hint = any(
        tok in lower_pn
        for tok in ("prism", "classification hint", "policy_type", "unsupported")
    )
    if not raw_plan_name or echoed_hint:
        out["plan_name"] = (
            "Uploaded document"
            if out["policy_type"] == PolicyType.UNSUPPORTED
            else "Unknown Life Insurance Plan"
        )
    else:
        out["plan_name"] = raw_plan_name

    if isinstance(raw.get("participating"), bool):
        out["participating"] = raw["participating"]
    else:
        out["participating"] = prism.is_participating_prob >= 0.5

    out["commencement_date"] = _parse_date(raw.get("commencement_date"))
    out["maturity_date"] = _parse_date(raw.get("maturity_date"))

    sa = _parse_number(raw.get("basic_sum_assured"))
    if sa is not None:
        out["basic_sum_assured"] = sa

    term = _parse_number(raw.get("policy_term_years"))
    if term is not None:
        out["policy_term_years"] = int(round(term))

    ppt = _parse_number(raw.get("premium_paying_term_years"))
    if ppt is not None:
        out["premium_paying_term_years"] = int(round(ppt))
    elif term is not None:
        out["premium_paying_term_years"] = int(round(term))
        review.append("premium_paying_term_years")

    prem = _parse_number(raw.get("premium_amount"))
    if prem is not None:
        out["premium_amount"] = prem

    out["premium_frequency"] = _parse_frequency(raw.get("premium_frequency"))

    elapsed = _parse_number(raw.get("elapsed_years"))
    if elapsed is None:
        if out["commencement_date"] is not None:
            # Compute completed years honestly against today's date if commencement date exists.
            today = date.today()
            elapsed = max(0.0, (today - out["commencement_date"]).days / 365.25)
            out["elapsed_years"] = round(elapsed, 2)
        else:
            out["elapsed_years"] = 0.0
            review.append("elapsed_years")
    else:
        out["elapsed_years"] = max(0.0, elapsed)

    ga = _parse_number(raw.get("guaranteed_additions"))
    out["guaranteed_additions"] = ga if ga is not None and ga >= 0 else 0.0

    accrued = _parse_number(raw.get("accrued_bonus"))
    out["accrued_bonus"] = accrued if accrued is not None and accrued >= 0 else None

    fab = _parse_number(raw.get("final_additional_bonus"))
    out["final_additional_bonus"] = fab if fab is not None and fab >= 0 else 0.0

    sv = _parse_number(raw.get("surrender_value"))
    out["surrender_value"] = sv if sv is not None and sv >= 0 else None

    # Money-back survival payouts
    payouts = []
    for item in raw.get("survival_payouts") or []:
        if isinstance(item, dict):
            yr = _parse_number(item.get("policy_year"))
            amt = _parse_number(item.get("amount"))
            if yr is not None and amt is not None and yr >= 1 and amt > 0:
                payouts.append(MoneyBackPayout(policy_year=int(round(yr)), amount=amt))
    out["survival_payouts"] = payouts

    # ULIP fields
    out["ulip_fund_value"] = _parse_number(raw.get("ulip_fund_value"))
    lock_in = _parse_number(raw.get("ulip_lock_in_years"))
    out["ulip_lock_in_years"] = int(round(lock_in)) if lock_in is not None and lock_in >= 0 else 5
    out["ulip_annual_charge_pct"] = _parse_number(raw.get("ulip_annual_charge_pct"))

    # Keep only verbatim source snippets that actually occur in parsed text (anti-hallucination check).
    # Strip HTML table tags because Document AI emits <table><tr><td>...</td></tr></table> inside markdown.
    md_plain = re.sub(r"<br\s*/?>", " ", markdown, flags=re.IGNORECASE)
    md_plain = re.sub(r"<[^>]+>", " ", md_plain)
    md_compact = re.sub(r"\s+", " ", markdown).lower()
    md_plain_compact = re.sub(r"\s+", " ", md_plain).lower()
    raw_snippets = raw.get("source_snippets") or {}
    verified_snippets: Dict[str, str] = {}
    if isinstance(raw_snippets, dict):
        for k, v in raw_snippets.items():
            if not isinstance(v, str) or not v.strip():
                continue
            snippet_clean = v.strip()
            snippet_plain = re.sub(r"<br\s*/?>", " ", snippet_clean, flags=re.IGNORECASE)
            snippet_plain = re.sub(r"<[^>]+>", " ", snippet_plain)
            snippet_plain = re.sub(r"[\|:]+", " ", snippet_plain)
            snippet_compact = re.sub(r"\s+", " ", snippet_clean).lower()
            snippet_plain_compact = re.sub(r"\s+", " ", snippet_plain).lower().strip()
            if snippet_compact in md_compact or (
                len(snippet_plain_compact) >= 3 and snippet_plain_compact in md_plain_compact
            ):
                verified_snippets[k] = snippet_clean
    # Drop snippet links for fields that stayed null (e.g. don't link policy_number to a UIN).
    for k in list(verified_snippets.keys()):
        if k in out and out[k] is None:
            del verified_snippets[k]
    out["source_snippets"] = verified_snippets

    # Merge LLM notes safely — NEVER show LLM-written GST/rupee arithmetic.
    notes: List[str] = []
    saw_gst_note = False
    for raw_note in raw.get("notes") or []:
        n = str(raw_note).strip()
        if not n:
            continue
        if re.search(r"(?i)\bgst\b", n) and re.search(r"=\s*[\d,]+(?:\.\d+)?", n):
            saw_gst_note = True
            continue
        notes.append(n)
    if saw_gst_note:
        notes.insert(
            0,
            "Base plan installment premium extracted (excl. GST and riders). All calculations run in Python.",
        )
    out["notes"] = notes

    raw_review = raw.get("needs_review") or []
    if isinstance(raw_review, list):
        review.extend(str(f).strip() for f in raw_review if str(f).strip())

    # Mandatory audit flags so users never mistake estimated/absent values for exact insurer figures.
    if out["surrender_value"] is None and out["policy_type"] != PolicyType.UNSUPPORTED:
        review.append("surrender_value")
    if out["participating"] and out["elapsed_years"] > 0 and out["accrued_bonus"] is None:
        review.append("accrued_bonus")
    if prism.policy_type_confidence < 0.70:
        review.append("policy_type")
    if prism.readability_score < 2.0:
        review.append("basic_sum_assured")
        review.append("premium_amount")

    # Deduplicate preserving order
    seen = set()
    out["needs_review"] = [x for x in review if not (x in seen or seen.add(x))]
    return out, out["needs_review"]


SYSTEM_PROMPT = """You extract structured data from an Indian life-insurance policy schedule or benefit illustration markdown.
Return STRICT JSON ONLY (no prose, no markdown code fences).

Use these exact keys (use null if genuinely absent from the document — NEVER invent numbers):
- insurer (string, e.g. "LIC of India")
- plan_name (string)
- plan_number (string or null, e.g. "914", "933", "936")
- policy_type ("endowment" | "money_back" | "ulip" | "unsupported")
- participating (boolean: true if with-profits / reversionary bonuses apply)
- policy_number (string or null)
- commencement_date (string "YYYY-MM-DD" or null)
- maturity_date (string "YYYY-MM-DD" or null)
- basic_sum_assured (number in INR, no commas)
- policy_term_years (integer)
- premium_paying_term_years (integer; must be <= policy_term_years)
- premium_amount (number in INR per installment; prefer base annualized/installment premium excl. GST if both printed, and mention GST choice in notes)
- premium_frequency ("annual" | "half_yearly" | "quarterly" | "monthly" | "single")
- elapsed_years (number of completed policy years if explicitly stated, else null — for a brand-new Benefit Illustration use 0)
- guaranteed_additions (number in INR, 0 if none/not applicable)
- accrued_bonus (number in INR if already vested bonus is explicitly printed, else null)
- final_additional_bonus (number in INR if explicitly stated as a figure, else 0)
- surrender_value (number in INR if current surrender value is printed as a current statement figure — do NOT copy a future year's row from a benefit illustration table unless it is year 0/current, else null)
- survival_payouts (array of {"policy_year": int, "amount": number} for money-back plans, else [])
- ulip_fund_value (number or null)
- ulip_lock_in_years (integer, default 5)
- ulip_annual_charge_pct (number or null)
- source_snippets (object mapping extracted field names to exact verbatim short substrings copied from the input markdown)
- needs_review (array of field names that were ambiguous, partially read, or inferred)
- notes (array of short strings documenting quirks like GST excluded, limited-pay PPT, or benefit illustration assumptions)

IMPORTANT:
- Do NOT compute IRR, XIRR, future bonuses, or financial verdicts.
- Copy numeric figures accurately; watch Indian numbering (e.g. 10,00,000 = 1000000; 5,00,000 = 500000).
- If this is a Benefit Illustration showing 4% and 8% future projections, do NOT put the projected 4%/8% maturity bonus into accrued_bonus; leave accrued_bonus as null and note that projections exist in the illustration."""


def _call_105b_json(client: Any, messages: List[Dict[str, str]]) -> str:
    """Call sarvam-105b with JSON mode (verified 0.44s, reasoning_len=0 in Phase 1)."""
    res = client.chat.completions(
        model=CHAT_MODEL,
        temperature=0.0,
        max_tokens=2500,
        response_format={"type": "json_object"},
        messages=messages,
    )
    msg = res.choices[0].message
    content = (msg.content or "").strip()
    if not content:
        raise ExtractionError("sarvam-105b returned empty content in JSON mode.")
    return content


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def extract_policy(
    markdown: str,
    prism: PrismClassification,
    *,
    client: Any,
    max_attempts: int = 2,
    on_progress: Optional[ProgressCallback] = None,
) -> PolicySchema:
    """Convert Document AI markdown into a validated PolicySchema using sarvam-105b + repair retry."""
    _emit(on_progress, "extracting", "Extracting structured policy fields with Sarvam 105B...")

    # Guard unreadable documents honestly before calling 105B.
    if prism.readability_score < 0.75 and len(markdown.strip()) < 150:
        raise ExtractionError(
            "Document readability is too low to extract reliable policy numbers. "
            "Please upload a clearer PDF or photo."
        )

    doc_excerpt = _truncate_for_model(markdown)
    user_content = (
        f"Prism classification hints: policy_type={prism.policy_type.value} "
        f"(conf={prism.policy_type_confidence:.2f}), "
        f"is_participating_prob={prism.is_participating_prob:.2f}, "
        f"has_guaranteed_additions_prob={prism.has_guaranteed_additions_prob:.2f}, "
        f"fab_eligible_prob={prism.fab_eligible_prob:.2f}.\n\n"
        f"DOCUMENT MARKDOWN:\n{doc_excerpt}"
    )

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    last_error: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        raw_text = _call_105b_json(client, messages)
        try:
            payload = json.loads(_strip_json_fences(raw_text))
            if not isinstance(payload, dict):
                raise ValueError("Top-level JSON must be an object.")
            normalized, _ = _normalize_raw_payload(payload, prism, markdown)

            # Unsupported policies should never fail validation for missing savings fields.
            if normalized.get("policy_type") == PolicyType.UNSUPPORTED:
                normalized.setdefault("basic_sum_assured", 1.0)
                normalized.setdefault("policy_term_years", 1)
                normalized.setdefault("premium_paying_term_years", 1)
                normalized.setdefault("premium_amount", 1.0)

            policy = PolicySchema.model_validate(normalized)
            return policy
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            last_error = exc
            if attempt < max_attempts:
                _emit(on_progress, "extracting", f"Repairing schema validation (attempt {attempt + 1})...")
                messages.append({"role": "assistant", "content": raw_text})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Your JSON failed validation with this error:\n{exc}\n\n"
                            "Return ONLY corrected strict JSON matching the schema. "
                            "Do NOT guess missing core figures — set ambiguous numeric fields only if printed."
                        ),
                    }
                )

    raise ExtractionError(
        f"Could not extract valid policy fields after {max_attempts} attempts: {last_error}. "
        "Please upload a clearer PDF or photo."
    )
