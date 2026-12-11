import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from backend.app.estimate_parser import parse_estimate
from backend.app.policy_rag import draft_policy_explanation


class OptionalLlmTests(unittest.TestCase):
    @patch("backend.app.estimate_parser.model_enabled", return_value=True)
    @patch("backend.app.estimate_parser.generate_json")
    def test_fallback_verifies_source_and_preserves_review(self, generate, enabled):
        generate.return_value = {
            "amount": {"line": 1, "value": "1850 EUR"},
            "date": {"line": 2, "value": "2026-11-18"},
        }
        result = parse_estimate("quote.txt", b"Customer payable | 1850 EUR\nPrepared | 2026-11-18")
        self.assertEqual(result.amount_eur, Decimal("1850"))
        self.assertEqual(result.estimate_date, date(2026, 11, 18))
        self.assertIn("Customer payable", result.amount_source)
        self.assertEqual(result.issues, ("llm_estimate_needs_verification",))

    @patch("backend.app.estimate_parser.model_enabled", return_value=True)
    @patch("backend.app.estimate_parser.generate_json")
    def test_fallback_rejects_amount_absent_from_document(self, generate, enabled):
        generate.return_value = {"amount": {"line": 1, "value": "1850 EUR"}}
        result = parse_estimate("quote.txt", b"Date du devis: 2026-11-18")
        self.assertIsNone(result.amount_eur)
        self.assertIn("missing_estimate_amount", result.issues)

    @patch("backend.app.estimate_parser.model_enabled", return_value=True)
    @patch("backend.app.estimate_parser.generate_json")
    def test_fallback_keeps_missing_field_when_model_returns_line_zero(self, generate, enabled):
        generate.return_value = {"amount": {"line": 0, "value": ""}}
        result = parse_estimate("quote.txt", b"Date du devis: 2026-11-18")
        self.assertIsNone(result.amount_eur)
        self.assertEqual(result.issues, ("missing_estimate_amount",))

    @patch("backend.app.estimate_parser.model_enabled", return_value=True)
    @patch("backend.app.estimate_parser.generate_json")
    def test_fallback_rejects_subtotals_and_negative_amount_fragments(self, generate, enabled):
        generate.return_value = {"amount": {"line": 1, "value": "1850 EUR"}}
        for line in (b"Parts subtotal: 1850 EUR", b"Total HT: 1850 EUR", b"Credit: -1850 EUR"):
            with self.subTest(line=line):
                result = parse_estimate("quote.txt", line + b"\nDate du devis: 2026-11-18")
                self.assertIsNone(result.amount_eur)
                self.assertIn("missing_estimate_amount", result.issues)

    @patch("backend.app.estimate_parser.model_enabled", return_value=True)
    @patch("backend.app.estimate_parser.generate_json")
    def test_fallback_rejects_due_date_as_issue_date(self, generate, enabled):
        generate.return_value = {"date": {"line": 2, "value": "2026-11-18"}}
        result = parse_estimate("quote.txt", b"Total TTC: 1850 EUR\nPayment due date: 2026-11-18")
        self.assertIsNone(result.estimate_date)
        self.assertIn("missing_estimate_date", result.issues)

    @patch("backend.app.policy_rag.generate_json")
    def test_rag_uses_verified_wording_and_rejects_unverified_quotes(self, generate):
        clause_id = "ev-contract-c-01"
        result = {
            "matched_clauses": [{"clause_id": "C-01", "evidence_id": clause_id}],
            "evidence_store": {"evidences": [
                {"evidence_id": clause_id, "source_type": "contract", "claim": "Qualifying collisions are covered."},
                {"evidence_id": "ev-contract-c-02", "source_type": "contract", "claim": "Mechanical failure is excluded."},
            ]},
            "decision": "COVERED",
            "route": "automatic",
            "eligible_amount_eur": 1550,
            "explanation": "Collision coverage applies. The eligible amount is EUR 1550.",
        }
        generate.return_value = {"excerpts": [
            {"evidence_id": clause_id, "quote": "Qualifying collisions are covered."}
        ]}
        draft = draft_policy_explanation(result)
        self.assertEqual(draft["evidence_ids"], [clause_id])
        self.assertTrue(draft["text"].startswith(result["explanation"]))
        self.assertIn("Qualifying collisions are covered.", draft["text"])
        self.assertEqual(set(generate.call_args.args[1]["policy_passages"]), {clause_id})
        for response in (
            {"text": "The customer gets EUR 9999.", "evidence_ids": [clause_id]},
            {"excerpts": [{"evidence_id": clause_id, "quote": "The customer gets EUR 9999."}]},
            {"excerpts": [{"evidence_id": clause_id, "quote": "collisions are covered."}]},
            {"excerpts": [{"evidence_id": "ev-contract-c-02", "quote": "Mechanical failure is excluded."}]},
        ):
            with self.subTest(response=response):
                generate.return_value = response
                self.assertIsNone(draft_policy_explanation(result))
