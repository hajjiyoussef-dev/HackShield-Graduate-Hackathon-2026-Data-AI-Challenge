"""Evaluate the local FastAPI app using published fixtures and synthetic perturbations."""

import json
import math
from copy import deepcopy
from pathlib import Path
from statistics import mean

from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from backend.app.main import app


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "synthetic-dataset"
ENDPOINT = "/api/v1/claims/analyze"
DECISIONS = {"covered": "COVERED", "not_covered": "NOT_COVERED", "undetermined": "HUMAN_REVIEW"}
REPETITIONS = 25


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def send(client, claim, estimates):
    parts = [("claim", (None, json.dumps(claim)))]
    parts.extend(("files", (name, content, "application/octet-stream")) for name, content in estimates)
    return client.post(ENDPOINT, files=parts)


def risk_band(score):
    if score is None:
        return "unknown"
    # Evaluation convention for this prototype: any material signal scores at least 0.5.
    return "high" if score >= 0.5 else "low"


def perturbations(claim, estimate):
    expired = deepcopy(claim)
    expired["incident"]["date"] = "2027-01-01"
    invalid = deepcopy(claim)
    invalid["incident"]["date"] = "2026-02-30"
    attachment = ("estimate.txt", estimate)
    return [
        ("missing_estimate", claim, [], 200, "HUMAN_REVIEW", "missing_repair_estimate"),
        ("unknown_policy", {**claim, "policy_id": "POL-UNKNOWN"}, [attachment], 200, "HUMAN_REVIEW", "policy_not_found"),
        ("expired_policy", expired, [("estimate.txt", estimate.replace(b"2026-11-18", b"2027-01-02"))],
         200, "NOT_COVERED", None),
        ("blank_estimate", claim, [("blank.txt", b"")], 200, "HUMAN_REVIEW", "unreadable_estimate"),
        ("ambiguous_total", claim, [("estimate.txt", estimate + b"\nGrand total: EUR 2000")],
         200, "HUMAN_REVIEW", "ambiguous_estimate_amount"),
        ("wrong_repair_area", claim, [("estimate.txt", estimate.replace(
            b"aile avant gauche et portiere avant gauche", b"remplacement du pare-brise"))],
         200, "HUMAN_REVIEW", "repair_area_mismatch"),
        ("claim_denies_collision", {**claim, "incident": {
            **claim["incident"], "description": "Engine failed while parked. No collision occurred.",
        }}, [attachment], 200, "HUMAN_REVIEW", "claim_denies_collision"),
        ("estimate_indicates_non_collision_repairs", claim, [("estimate.txt",
            b"Inspection: No collision damage. Estimate for routine maintenance.\n" + estimate)],
         200, "HUMAN_REVIEW", "estimate_indicates_non_collision_repairs"),
        ("duplicate_upload", claim, [attachment, attachment], 422, None, None),
        ("invalid_date", invalid, [attachment], 422, None, None),
        ("unsupported_upload", claim, [("photo.svg", b"<svg/>")], 415, None, None),
    ]


def evaluate():
    claims = load(DATA / "claims.json")
    labels = {row["claim_id"]: row for row in load(DATA / "expected-results.json")}
    schema = Draft202012Validator(load(ROOT / "contracts" / "evidence-store.schema.json"))
    estimate = (ROOT / "data" / "sample-claim" / "repair-estimate.txt").read_bytes()
    fixtures = []
    checks = []
    timings = []
    example_decision = None

    with TestClient(app) as client:
        for claim in claims:
            label = labels[claim["claim_id"]]
            paths = [DATA / name for name in claim["attachments"] if name.endswith(".txt")]
            files = [(path.name, path.read_bytes()) for path in paths]
            response = send(client, claim, files)
            response.raise_for_status()
            result = response.json()
            if claim["claim_id"] == "CLM-SYN-001":
                example_decision = result
            store = result["evidence_store"]
            ids = {item["evidence_id"] for item in store["evidences"]}
            citations = result["citations"]
            references = citations + [item["evidence_id"] for item in result["matched_clauses"]]
            references += [evidence_id for signal in result["fraud_signals"] for evidence_id in signal["evidence_ids"]]
            clauses = {item["clause_id"] for item in result["matched_clauses"]}
            schema_errors = list(schema.iter_errors(store))
            fixtures.append({
                "claim_id": claim["claim_id"],
                "decision": result["decision"],
                "decision_matches": result["decision"] == DECISIONS[label["coverage_decision"]],
                "route": result["route"],
                "route_matches": result["route"] == label["route"],
                "required_clauses_present": set(label["required_citations"]) <= clauses,
                "citation_count": len(citations),
                "valid_citations": sum(citation in ids for citation in citations),
                "all_evidence_references_valid": bool(citations) and set(references) <= ids,
                "schema_error_count": len(schema_errors),
                "fraud_risk_score": result["fraud_risk_score"],
                "fraud_risk_band": risk_band(result["fraud_risk_score"]),
                "expected_fraud_risk_band": label["fraud_risk"],
                "eligible_amount_eur": result["eligible_amount_eur"],
                "issues": result["issues"],
            })
            for _ in range(REPETITIONS):
                repeat = send(client, claim, files)
                repeat.raise_for_status()
                timings.append(repeat.json()["processing_time_ms"])

        for name, claim, files, expected_status, decision, issue in perturbations(claims[0], estimate):
            response = send(client, claim, files)
            result = response.json()
            checks.append({
                "case": name,
                "status": response.status_code,
                "decision": result.get("decision"),
                "passed": response.status_code == expected_status and result.get("decision") == decision
                and (issue is None or issue in result.get("issues", [])),
            })

    ordered = sorted(timings)
    metrics = {
        "official_cases": len(fixtures),
        "correct_decisions": sum(row["decision_matches"] for row in fixtures),
        "correct_routes": sum(row["route_matches"] for row in fixtures),
        "human_review_rate": sum(row["decision"] == "HUMAN_REVIEW" for row in fixtures) / len(fixtures),
        "correct_fraud_risk_bands": sum(row["fraud_risk_band"] == row["expected_fraud_risk_band"] for row in fixtures),
        "cases_with_expected_clauses": sum(row["required_clauses_present"] for row in fixtures),
        "valid_citations": sum(row["valid_citations"] for row in fixtures),
        "total_citations": sum(row["citation_count"] for row in fixtures),
        "cases_with_valid_evidence_references": sum(row["all_evidence_references_valid"] for row in fixtures),
        "schema_errors": sum(row["schema_error_count"] for row in fixtures),
        "perturbations_passed": sum(row["passed"] for row in checks),
        "perturbations_total": len(checks),
        "latency_samples": len(ordered),
        "mean_processing_ms": round(mean(ordered), 2),
        "p95_processing_ms": ordered[math.ceil(len(ordered) * 0.95) - 1],
        "external_service_cost_per_claim": 0,
    }
    return {"metrics": metrics, "official_cases": fixtures, "perturbations": checks}, example_decision


if __name__ == "__main__":
    results, example = evaluate()
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    (output / "evaluation.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    (output / "example-decision.json").write_text(json.dumps(example, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results["metrics"], indent=2))
