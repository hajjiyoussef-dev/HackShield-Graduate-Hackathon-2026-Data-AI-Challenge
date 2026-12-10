# Claims API

## Request

`POST /api/v1/claims/analyze` accepts multipart form data. Put the JSON object
below in the text field `claim`. Send at most one optional `.txt` or `.pdf` repair
estimate as a part named `files`. Omit `files` when there is no estimate.
The browser sets the multipart boundary.

```json
{
  "claim_id": "CLM-SYN-001",
  "policy_id": "POL-SYN-AUTO-001",
  "incident": {
    "date": "2026-11-17",
    "type": "collision",
    "description": "Lateral impact while parking."
  },
  "estimated_amount_eur": 1850
}
```

## Response

HTTP 200 returns a decision, including review outcomes.

| Field | Type |
| --- | --- |
| `claim_id` | String |
| `decision` | `COVERED`, `NOT_COVERED`, or `HUMAN_REVIEW` |
| `route` | `automatic`, `human_review`, or `fraud_review` |
| `confidence` | Number from 0 to 1 or null |
| `fraud_risk_score` | Heuristic score from 0 to 1 or null for unknown |
| `fraud_signals` | Array of objects with `code`, `description`, and string array `evidence_ids` |
| `matched_clauses` | Array of objects with `clause_id` and `evidence_id` |
| `citations` | Array of evidence IDs |
| `eligible_amount_eur` | Number or null |
| `issues` | Array of strings |
| `explanation` | String |
| `evidence_store` | Object matching [the starter schema](evidence-store.schema.json) |
| `processing_time_ms` | Number |

Evidence IDs in citations, matched clauses, and fraud signals reference entries
in the EvidenceStore. The frontend displays the top-level fraud risk so a null
value is shown as **Unknown** while the starter EvidenceStore requires a numeric
score. The frontend displays **Needs review** for both review routes.

Return HTTP 422 for invalid claim fields or multiple uploads and HTTP 415 for unsupported uploads.
Network and server failures have a retry action in the frontend. Coordinate any
field renames or enum changes before integration.
