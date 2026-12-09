"""Validate the claim form before reading policies or supporting documents."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Mapping


@dataclass(frozen=True)
class ClaimInput:
    claim_id: str
    policy_id: str
    incident_date: date
    incident_type: str
    incident_description: str
    estimated_amount_eur: Decimal


def _required_text(fields: Mapping[str, object], key: str, path: str) -> str:
    value = fields.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path} must be a non-empty string")
    return value.strip()


def validate_claim(payload: object) -> ClaimInput:
    """Return normalized form fields or raise ValueError for invalid input."""
    if not isinstance(payload, dict):
        raise ValueError("claim must be a JSON object")

    claim_id = _required_text(payload, "claim_id", "claim_id")
    policy_id = _required_text(payload, "policy_id", "policy_id")
    incident = payload.get("incident")
    if not isinstance(incident, dict):
        raise ValueError("incident must be a JSON object")

    raw_date = _required_text(incident, "date", "incident.date")
    try:
        incident_date = date.fromisoformat(raw_date)
    except ValueError as error:
        raise ValueError("incident.date must be a valid YYYY-MM-DD date") from error
    if incident_date.isoformat() != raw_date:
        raise ValueError("incident.date must be a valid YYYY-MM-DD date")

    incident_type = _required_text(incident, "type", "incident.type")
    description = _required_text(incident, "description", "incident.description")
    amount = payload.get("estimated_amount_eur")
    if type(amount) not in (int, float):
        raise ValueError("estimated_amount_eur must be a finite, non-negative number")
    estimated_amount = Decimal(str(amount))
    if not estimated_amount.is_finite() or estimated_amount < 0:
        raise ValueError("estimated_amount_eur must be a finite, non-negative number")

    return ClaimInput(
        claim_id=claim_id,
        policy_id=policy_id,
        incident_date=incident_date,
        incident_type=incident_type,
        incident_description=description,
        estimated_amount_eur=estimated_amount,
    )
