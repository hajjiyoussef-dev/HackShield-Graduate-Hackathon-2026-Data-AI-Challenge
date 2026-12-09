"""Compare the claim form with facts extracted from a repair estimate."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Optional

from .claim_validation import ClaimInput
from .estimate_parser import Estimate


# Prototype heuristic: a difference must exceed both tolerances.
AMOUNT_TOLERANCE_EUR = Decimal("100")
AMOUNT_TOLERANCE_FRACTION = Decimal("0.10")


@dataclass(frozen=True)
class Conflict:
    code: str
    description: str
    claim_source: str
    estimate_source: Optional[str]


@dataclass(frozen=True)
class ConsistencyCheck:
    status: Literal["consistent", "ambiguous", "inconsistent"]
    issues: tuple[str, ...] = ()
    conflicts: tuple[Conflict, ...] = ()


def check_consistency(claim: ClaimInput, estimate: Optional[Estimate]) -> ConsistencyCheck:
    """Report missing evidence and material differences between the two sources."""
    if estimate is None:
        return ConsistencyCheck("ambiguous", ("missing_repair_estimate",))

    conflicts = []
    if estimate.amount_eur is not None:
        difference = abs(claim.estimated_amount_eur - estimate.amount_eur)
        tolerance = max(AMOUNT_TOLERANCE_EUR, estimate.amount_eur * AMOUNT_TOLERANCE_FRACTION)
        if difference > tolerance:
            conflicts.append(Conflict(
                code="material_amount_difference",
                description=(
                    f"The claim declares {claim.estimated_amount_eur} EUR, "
                    f"and the repair estimate gives {estimate.amount_eur} EUR."
                ),
                claim_source="claim#/estimated_amount_eur",
                estimate_source=estimate.amount_source,
            ))

    if estimate.estimate_date is not None and estimate.estimate_date < claim.incident_date:
        conflicts.append(Conflict(
            code="estimate_predates_incident",
            description=(
                f"The estimate was issued on {estimate.estimate_date}, "
                f"before the declared incident on {claim.incident_date}."
            ),
            claim_source="claim#/incident/date",
            estimate_source=estimate.date_source,
        ))

    if conflicts:
        issues = estimate.issues + tuple(conflict.code for conflict in conflicts)
        return ConsistencyCheck("inconsistent", issues, tuple(conflicts))
    if estimate.issues:
        return ConsistencyCheck("ambiguous", estimate.issues)
    return ConsistencyCheck("consistent")
