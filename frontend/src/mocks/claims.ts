import { samples, estimateText } from './samples';
import { ClaimRequestError } from '../api/claims';
import type { Claim, ClaimResult, Evidence } from '../api/types';

function clause(id: string, finding: string): Evidence {
  const anchor = id.toLowerCase();
  return {
    evidence_id: 'ev-contract-' + anchor,
    source_type: 'contract',
    source_ref: 'auto-policy-synthetic.md#' + anchor,
    claim: finding,
    confidence: 1,
  };
}

const collision = clause('C-01', 'The policy covers qualifying collision damage.');
const exclusion = clause('C-02', 'Mechanical failure without an insured collision is excluded.');
const requiredEvidence = clause('C-03', 'Missing supporting evidence requires human review.');
const fraudReview = clause('C-04', 'Material contradictions require fraud review.');
const deductible = clause('C-05', 'The policy deductible applies.');
const estimate: Evidence = {
  evidence_id: 'ev-estimate-total',
  source_type: 'pdf',
  source_ref: 'repair-estimate.txt#Montant total TTC',
  claim: 'The repair estimate totals €1,850.',
  confidence: 1,
};

type Scenario = Pick<ClaimResult, 'decision' | 'route' | 'confidence' | 'fraud_risk_score' |
  'eligible_amount_eur' | 'explanation' | 'issues' | 'fraud_signals'>;

function result(claim: Claim, scenario: Scenario, clauses: Evidence[], evidence: Evidence[]): ClaimResult {
  const evidences = [...evidence, ...clauses];
  return {
    claim_id: claim.claim_id,
    ...scenario,
    matched_clauses: clauses.map((item) => ({
      clause_id: item.evidence_id.replace('ev-contract-', '').toUpperCase(),
      evidence_id: item.evidence_id,
    })),
    citations: evidences.map((item) => item.evidence_id),
    evidence_store: {
      claim_id: claim.claim_id,
      domain: 'auto',
      evidences,
      fraud: {
        score: scenario.fraud_risk_score ?? 0,
        signals: scenario.fraud_signals.map((signal) => signal.description),
      },
      consistency: {
        status: scenario.route === 'fraud_review' ? 'inconsistent'
          : scenario.route === 'human_review' ? 'ambiguous' : 'consistent',
        issues: scenario.issues,
      },
    },
    processing_time_ms: 42,
  };
}

export async function analyzeMockClaim(claim: Claim, files: File[]): Promise<ClaimResult> {
  const fixture = samples.find((sample) => sample.claim.claim_id === claim.claim_id)?.claim;
  if (!fixture || fixture.policy_id !== claim.policy_id ||
    fixture.estimated_amount_eur !== claim.estimated_amount_eur ||
    fixture.incident.type !== claim.incident.type || fixture.incident.date !== claim.incident.date ||
    fixture.incident.description !== claim.incident.description) {
    throw new ClaimRequestError('Mock mode uses the four supplied claims. Load a sample or connect the backend to analyze a custom claim.');
  }

  if (claim.claim_id === 'CLM-SYN-004') {
    return result(claim, {
      decision: 'NOT_COVERED', route: 'automatic', confidence: 1, fraud_risk_score: 0,
      eligible_amount_eur: null, issues: [], fraud_signals: [],
      explanation: 'The policy excludes mechanical failure without an insured collision.',
    }, [exclusion], []);
  }

  if (claim.claim_id === 'CLM-SYN-002' || files.length === 0) {
    return result(claim, {
      decision: 'HUMAN_REVIEW', route: 'human_review', confidence: null, fraud_risk_score: null,
      eligible_amount_eur: null, issues: ['The sample has no usable repair estimate.'], fraud_signals: [],
      explanation: 'A reviewer needs supporting repair evidence before determining coverage.',
    }, [requiredEvidence], []);
  }

  if (files.length !== 1 || await files[0].text() !== estimateText) {
    throw new ClaimRequestError('Mock mode uses the supplied repair estimate. Load the sample again or connect the backend for other uploads.');
  }

  if (claim.claim_id === 'CLM-SYN-003') {
    const declared: Evidence = {
      evidence_id: 'ev-form-declared-total', source_type: 'form',
      source_ref: 'claims.json#estimated_amount_eur', claim: 'The claim declares €9,800.', confidence: 1,
    };
    const dates: Evidence = {
      evidence_id: 'ev-date-mismatch', source_type: 'pdf',
      source_ref: 'repair-estimate.txt#Date du devis',
      claim: 'The estimate is dated November 18, before the reported November 25 incident.', confidence: 1,
    };
    return result(claim, {
      decision: 'HUMAN_REVIEW', route: 'fraud_review', confidence: null, fraud_risk_score: 0.86,
      eligible_amount_eur: null,
      issues: ['The estimate predates the reported incident.', 'The declared amount differs from the estimate.'],
      fraud_signals: [
        { code: 'AMOUNT_MISMATCH', description: 'The declared amount is €9,800 and the estimate is €1,850.', evidence_ids: [declared.evidence_id, estimate.evidence_id] },
        { code: 'ESTIMATE_PREDATES_INCIDENT', description: dates.claim, evidence_ids: [dates.evidence_id] },
      ],
      explanation: 'A specialist needs to check the conflicting dates and amounts.',
    }, [collision, fraudReview], [declared, estimate, dates]);
  }

  return result(claim, {
    decision: 'COVERED', route: 'automatic', confidence: 1, fraud_risk_score: 0,
    eligible_amount_eur: 1550, issues: [], fraud_signals: [],
    explanation: 'Collision damage is covered. The €300 deductible reduces the €1,850 eligible repair amount to €1,550.',
  }, [collision, deductible], [estimate]);
}
