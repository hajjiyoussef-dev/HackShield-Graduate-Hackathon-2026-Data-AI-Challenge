import json
import unittest
from dataclasses import replace
from pathlib import Path

from backend.app.claim_decision import analyze_claim
from backend.app.claim_validation import validate_claim
from backend.app.estimate_parser import parse_estimate
from backend.app.policy_repository import PolicyRepository


DATA = Path(__file__).resolve().parents[2] / "data"


class RepairAreaTests(unittest.TestCase):
    def setUp(self):
        claims_file = DATA / "synthetic-dataset" / "claims.json"
        self.claim = validate_claim(json.loads(claims_file.read_text(encoding="utf-8"))[0])
        self.policy = PolicyRepository().find_by_id(self.claim.policy_id)
        self.estimate_text = (DATA / "sample-claim" / "repair-estimate.txt").read_text(encoding="utf-8")

    def test_matching_repair_area_remains_covered(self):
        estimate = parse_estimate("estimate.txt", self.estimate_text.encode("utf-8"))
        result = analyze_claim(self.claim, self.policy, estimate)
        self.assertEqual(result["decision"], "COVERED")
        self.assertEqual(result["eligible_amount_eur"], 1550)
        self.assertIn("ev-estimate-repair-area", result["citations"])

    def test_windshield_quote_for_side_impact_requires_review(self):
        text = self.estimate_text.replace(
            "aile avant gauche et portiere avant gauche", "remplacement du pare-brise"
        )
        estimate = parse_estimate("estimate.txt", text.encode("utf-8"))
        result = analyze_claim(self.claim, self.policy, estimate)
        self.assertEqual((result["decision"], result["route"]), ("HUMAN_REVIEW", "human_review"))
        self.assertIn("repair_area_mismatch", result["issues"])
        self.assertIn("ev-estimate-repair-area", result["citations"])
        self.assertIn("remplacement du pare-brise", estimate.repair_area_source)

    def test_collision_description_denial_requires_review(self):
        description = "Engine failed while parked. No collision occurred."
        claim = replace(self.claim, incident_description=description)
        estimate = parse_estimate("estimate.txt", self.estimate_text.encode("utf-8"))
        result = analyze_claim(claim, self.policy, estimate)
        self.assert_review_evidence(result, "claim_denies_collision", "ev-incident", "claim", description)

    def test_non_collision_estimate_requires_review(self):
        line = "Inspection: No collision damage. Estimate for routine maintenance."
        text = f"{line}\n{self.estimate_text}"
        estimate = parse_estimate("estimate.txt", text.encode("utf-8"))
        result = analyze_claim(self.claim, self.policy, estimate)
        self.assert_review_evidence(result, "estimate_indicates_non_collision_repairs",
                                    "ev-estimate-non-collision", "source_ref", line)

    def assert_review_evidence(self, result, issue, evidence_id, field, text):
        self.assertEqual((result["decision"], result["route"]), ("HUMAN_REVIEW", "human_review"))
        self.assertIsNone(result["eligible_amount_eur"])
        self.assertIn(issue, result["issues"])
        self.assertIn(evidence_id, result["citations"])
        evidence = next(item for item in result["evidence_store"]["evidences"]
                        if item["evidence_id"] == evidence_id)
        self.assertIn(text, evidence[field])
