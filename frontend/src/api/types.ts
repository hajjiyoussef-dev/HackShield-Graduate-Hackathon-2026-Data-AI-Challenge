export interface Claim {
  claim_id: string;
  policy_id: string;
  incident: { date: string; type: string; description: string };
  estimated_amount_eur: number;
}

export interface Evidence {
  evidence_id: string;
  source_type: 'form' | 'image' | 'pdf' | 'audio' | 'contract';
  source_ref?: string;
  claim: string;
  confidence: number;
  attributes?: Record<string, unknown>;
}

export interface ClaimResult {
  claim_id: string;
  decision: 'COVERED' | 'NOT_COVERED' | 'HUMAN_REVIEW';
  route: 'automatic' | 'human_review' | 'fraud_review';
  confidence: number | null;
  fraud_risk_score: number | null;
  fraud_signals: { code: string; description: string; evidence_ids: string[] }[];
  matched_clauses: { clause_id: string; evidence_id: string }[];
  citations: string[];
  eligible_amount_eur: number | null;
  issues: string[];
  explanation: string;
  evidence_store: {
    claim_id: string;
    domain: 'auto';
    evidences: Evidence[];
    fraud: { score: number; signals: string[] };
    consistency: { status: 'consistent' | 'ambiguous' | 'inconsistent'; issues: string[] };
  };
  processing_time_ms: number;
}
