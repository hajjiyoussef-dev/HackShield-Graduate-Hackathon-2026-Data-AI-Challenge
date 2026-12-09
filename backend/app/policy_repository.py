"""Load the synthetic policy catalog and find policies by ID."""

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Optional


DEFAULT_POLICY_FILE = (
    Path(__file__).resolve().parents[2] / "data" / "synthetic-dataset" / "policies.json"
)


@dataclass(frozen=True)
class Policy:
    policy_id: str
    product: str
    effective_from: date
    effective_to: date
    coverage: tuple[str, ...]
    deductible_eur: Decimal


class PolicyRepository:
    def __init__(self, path: Path = DEFAULT_POLICY_FILE) -> None:
        records = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
        self._policies: dict[str, Policy] = {}
        for record in records:
            policy = Policy(
                policy_id=record["policy_id"],
                product=record["product"],
                effective_from=date.fromisoformat(record["effective_from"]),
                effective_to=date.fromisoformat(record["effective_to"]),
                coverage=tuple(record["coverage"]),
                deductible_eur=Decimal(record["deductible_eur"]),
            )
            if policy.policy_id in self._policies:
                raise ValueError(f"Duplicate policy ID: {policy.policy_id}")
            self._policies[policy.policy_id] = policy

    def find_by_id(self, policy_id: str) -> Optional[Policy]:
        """Return the matching policy or None if the ID is absent."""
        return self._policies.get(policy_id)
