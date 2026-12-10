"""Compare the claim form with facts extracted from a repair estimate."""

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Optional

from .claim_validation import ClaimInput
from .estimate_parser import Estimate


# Prototype heuristic: a difference must exceed both tolerances.
AMOUNT_TOLERANCE_EUR = Decimal("100")
AMOUNT_TOLERANCE_FRACTION = Decimal("0.10")
COLLISION_DENIAL = re.compile(
    r"\b(?:no (?:collision|crash|accident)(?: (?:occurred|happened))?(?=[.!?;\n]|$)|"
    r"aucun(?:e)? (?:collision|accident)(?: (?:n['’]a eu lieu|ne s['’]est produit[e]?))?(?=[.!?;\n]|$))",
    re.IGNORECASE,
)
DAMAGE_AREAS = {
    "left": r"\b(?:left|gauche)\b",
    "right": r"\b(?:right|droite?)\b",
    "front": r"\b(?:front|avant)\b",
    "rear": r"\b(?:rear|arrière|arriere)\b",
    "windshield": r"\b(?:windshield|windscreen|pare[\s-]brise)\b",
}


def _damage_areas(description: str) -> set[str]:
    areas = {area for area, pattern in DAMAGE_AREAS.items() if re.search(pattern, description, re.I)}
    if not areas & {"left", "right"} and re.search(r"\b(?:side|lateral|latéral|latérale)\b", description, re.I):
        areas.update(("left", "right"))
    return areas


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
    issues = ()
    if claim.incident_type == "collision":
        if COLLISION_DENIAL.search(claim.incident_description):
            issues += ("claim_denies_collision",)
        if estimate and estimate.non_collision_source:
            issues += ("estimate_indicates_non_collision_repairs",)
    if estimate is None:
        return ConsistencyCheck("ambiguous", issues + ("missing_repair_estimate",))
    issues += estimate.issues
    if "llm_estimate_needs_verification" in issues:
        return ConsistencyCheck("ambiguous", issues)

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

    declared_areas = _damage_areas(claim.incident_description)
    repair_areas = _damage_areas(estimate.repair_area or "")
    if declared_areas and repair_areas and declared_areas.isdisjoint(repair_areas):
        issues += ("repair_area_mismatch",)
    if conflicts:
        issues += tuple(conflict.code for conflict in conflicts)
        return ConsistencyCheck("inconsistent", issues, tuple(conflicts))
    if issues:
        return ConsistencyCheck("ambiguous", issues)
    return ConsistencyCheck("consistent")
