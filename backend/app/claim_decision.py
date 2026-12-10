"""Build structured evidence and apply the synthetic auto policy rules."""

import re
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from typing import Optional

from .claim_consistency import ConsistencyCheck, check_consistency
from .claim_validation import ClaimInput
from .estimate_parser import Estimate
from .policy_repository import DEFAULT_POLICY_FILE, Policy


CONTRACT_PATH = DEFAULT_POLICY_FILE.parent / "contracts" / "auto-policy-synthetic.md"


def _mechanical_failure_excluded(incident_type, coverage):
    return incident_type == "mechanical_failure" and set(coverage) <= {
        "collision_damage", "third_party_liability"
    }


def _evidence(evidence_id, source_type, source_ref, statement, **attributes):
    return {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "source_ref": source_ref,
        "claim": statement,
        "confidence": 1,
        "attributes": attributes,
    }


def build_evidence_store(claim: ClaimInput, policy: Optional[Policy], estimate: Optional[Estimate]) -> dict:
    # Collision-estimate checks apply only when the estimate can affect the decision.
    if policy is not None and _mechanical_failure_excluded(claim.incident_type, policy.coverage):
        check = ConsistencyCheck("consistent")
    else:
        check = check_consistency(claim, estimate)
    evidences = [
        _evidence("ev-incident", "form", "claim#/incident", claim.incident_description,
                  date=claim.incident_date.isoformat(), type=claim.incident_type),
        _evidence("ev-declared-amount", "form", "claim#/estimated_amount_eur",
                  f"Declared estimate: EUR {claim.estimated_amount_eur}.",
                  amount_eur=str(claim.estimated_amount_eur)),
    ]
    if policy is not None:
        evidences.append(_evidence(
            "ev-policy", "contract", f"policies.json#{policy.policy_id}",
            f"Policy terms for {policy.policy_id}.",
            effective_from=policy.effective_from.isoformat(),
            effective_to=policy.effective_to.isoformat(),
            coverage=list(policy.coverage),
            deductible_eur=str(policy.deductible_eur),
        ))
    if estimate is not None:
        if estimate.amount_eur is not None and estimate.amount_source:
            evidences.append(_evidence(
                "ev-estimate-total", "pdf", estimate.amount_source,
                f"The estimate totals EUR {estimate.amount_eur}.", amount_eur=str(estimate.amount_eur),
            ))
        if estimate.estimate_date is not None and estimate.date_source:
            evidences.append(_evidence(
                "ev-estimate-date", "pdf", estimate.date_source,
                f"The estimate was issued on {estimate.estimate_date}.",
            ))
        if estimate.non_collision_source:
            evidences.append(_evidence(
                "ev-estimate-non-collision", "pdf", estimate.non_collision_source,
                "The estimate describes routine maintenance or explicitly reports no collision damage.",
            ))
        if estimate.repair_area and estimate.repair_area_source:
            evidences.append(_evidence(
                "ev-estimate-repair-area", "pdf", estimate.repair_area_source,
                f"The estimate lists these repairs: {estimate.repair_area}.",
                repair_area=estimate.repair_area,
            ))

    clauses = re.findall(
        r"^## Clause (C-\d+) - [^\n]+\n\s*(.*?)(?=^## |\Z)",
        CONTRACT_PATH.read_text(encoding="utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    for clause_id, text in clauses:
        evidences.append(_evidence(
            f"ev-contract-{clause_id.lower()}", "contract",
            f"{CONTRACT_PATH.name}#{clause_id.lower()}", text.strip(),
        ))

    conflict_refs = {
        "material_amount_difference": ["ev-declared-amount", "ev-estimate-total"],
        "estimate_predates_incident": ["ev-incident", "ev-estimate-date"],
    }
    for conflict in check.conflicts:
        evidences.append(_evidence(
            f"ev-{conflict.code.replace('_', '-')}", "form", conflict.claim_source,
            conflict.description, code=conflict.code, evidence_ids=conflict_refs[conflict.code],
        ))

    # Prototype triage score: one material signal reaches 0.5, two reach 1.
    return {
        "claim_id": claim.claim_id,
        "domain": "auto",
        "evidences": evidences,
        "fraud": {"score": min(len(check.conflicts) * 0.5, 1),
                  "signals": [conflict.code for conflict in check.conflicts]},
        "consistency": {"status": check.status, "issues": list(check.issues)},
    }


def decide_claim(store: dict) -> dict:
    """Read only structured evidence and return the decision fields."""
    evidence = {item["evidence_id"]: item for item in store["evidences"]}
    if len(evidence) != len(store["evidences"]):
        raise ValueError("Duplicate EvidenceStore ID")
    incident = evidence["ev-incident"]["attributes"]
    policy = evidence.get("ev-policy", {}).get("attributes")
    issues = list(store["consistency"]["issues"])
    estimate = evidence.get("ev-estimate-total", {}).get("attributes")
    result = {
        "claim_id": store["claim_id"],
        "decision": "HUMAN_REVIEW",
        "route": "human_review",
        "confidence": None,
        "fraud_risk_score": None,
        "fraud_signals": [],
        "eligible_amount_eur": None,
        "issues": issues,
        "evidence_store": store,
    }
    clauses = []
    citations = ["ev-incident"]
    estimate_conflict = "estimate_indicates_non_collision_repairs" in issues
    if estimate_conflict:
        citations.append("ev-estimate-non-collision")

    if policy is None:
        issues.append("policy_not_found")
        result["explanation"] = "The policy could not be verified."
    elif _mechanical_failure_excluded(incident["type"], policy["coverage"]):
        clauses = ["C-02"]
        citations.append("ev-policy")
        result.update(decision="NOT_COVERED", route="automatic", confidence=1, fraud_risk_score=0,
                      explanation="The submitted claim describes mechanical failure without an insured collision.")
    elif incident["type"] != "collision":
        issues.append("unsupported_incident_type")
        result["explanation"] = "This incident type needs manual coverage review."
    elif store["fraud"]["signals"]:
        clauses = ["C-01", "C-04"]
        for code in store["fraud"]["signals"]:
            finding = evidence[f"ev-{code.replace('_', '-')}"]
            refs = finding["attributes"]["evidence_ids"]
            citations.extend(refs)
            result["fraud_signals"].append({
                "code": code, "description": finding["claim"], "evidence_ids": refs,
            })
        result.update(route="fraud_review", fraud_risk_score=store["fraud"]["score"],
                      explanation="Material contradictions between the form and estimate require review.")
    elif "claim_denies_collision" in issues or estimate_conflict:
        clauses = ["C-01"]
        result["explanation"] = "The claim or estimate contradicts the reported collision and needs human review."
    elif "repair_area_mismatch" in issues:
        clauses = ["C-01"]
        citations.append("ev-estimate-repair-area")
        result["explanation"] = "The estimate lists repairs in a different area from the reported impact."
    elif "llm_estimate_needs_verification" in issues:
        clauses = ["C-03"]
        citations.extend(evidence_id for evidence_id in ("ev-estimate-total", "ev-estimate-date")
                         if evidence_id in evidence)
        result["explanation"] = "A reviewer needs to verify fields extracted from the repair estimate."
    elif issues or estimate is None or "ev-estimate-date" not in evidence:
        clauses = ["C-03"]
        result["explanation"] = "The repair estimate is missing or could not be verified."
    else:
        clauses = ["C-01"]
        citations.append("ev-policy")
        if ("collision_damage" not in policy["coverage"]
                or not policy["effective_from"] <= incident["date"] <= policy["effective_to"]):
            result.update(decision="NOT_COVERED", route="automatic", confidence=1,
                          fraud_risk_score=0, explanation="The policy does not cover this collision on the incident date.")
        else:
            total = Decimal(estimate["amount_eur"])
            deductible = Decimal(policy["deductible_eur"])
            eligible = max(total - deductible, Decimal(0))
            clauses.append("C-05")
            citations.extend(["ev-declared-amount", "ev-estimate-total", "ev-estimate-date"])
            if "ev-estimate-repair-area" in evidence:
                citations.append("ev-estimate-repair-area")
            result.update(
                decision="COVERED", route="automatic", confidence=1,
                fraud_risk_score=0, eligible_amount_eur=float(eligible),
                explanation=(
                    f"Collision coverage applies. After the EUR {deductible} deductible, "
                    f"the eligible amount is EUR {eligible}."
                ),
            )

    matched = [{"clause_id": clause, "evidence_id": f"ev-contract-{clause.lower()}"} for clause in clauses]
    citations.extend(match["evidence_id"] for match in matched)
    if any(evidence_id not in evidence for evidence_id in citations):
        raise ValueError("Decision cites a missing EvidenceStore entry")
    result["citations"] = list(dict.fromkeys(citations))
    result["matched_clauses"] = matched
    return result


def analyze_claim(claim: ClaimInput, policy: Optional[Policy], estimate: Optional[Estimate]) -> dict:
    started = perf_counter()
    result = decide_claim(build_evidence_store(claim, policy, estimate))
    result["processing_time_ms"] = round((perf_counter() - started) * 1000, 2)
    return result
