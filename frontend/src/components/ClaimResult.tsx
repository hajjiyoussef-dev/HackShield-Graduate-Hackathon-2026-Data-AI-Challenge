import type { ClaimResult as Result } from '../api/types';
import ReviewDetails from './ReviewDetails';

const money = new Intl.NumberFormat('en-IE', { style: 'currency', currency: 'EUR' });

export default function ClaimResult({ result }: { result: Result }) {
  const review = result.route !== 'automatic' || result.decision === 'HUMAN_REVIEW';
  const covered = !review && result.decision === 'COVERED';
  const label = review ? 'Needs review' : covered ? 'Covered' : 'Not covered';
  return (
    <>
      <div className={'decision ' + (review ? 'warning' : covered ? 'success' : 'declined')}>
        <div className="claim-ref">{result.claim_id}</div>
        <h3>{label}</h3>
        <p>{result.explanation}</p>
      </div>
      <dl className="metrics">
        <div><dt>Eligible amount</dt><dd>{result.eligible_amount_eur === null ? '—' : money.format(result.eligible_amount_eur)}</dd></div>
        <div><dt>Fraud risk</dt><dd title="Heuristic risk score">{result.fraud_risk_score === null ? 'Unknown' : result.fraud_risk_score + ' / 1'}</dd></div>
        <div><dt>Confidence</dt><dd>{result.confidence === null ? 'Unknown' : Math.round(result.confidence * 100) + '%'}</dd></div>
      </dl>
      <div className="next-step">
        <h3>Next step</h3>
        <p>{result.route === 'fraud_review' ? 'A specialist should check the inconsistencies.'
          : review ? 'A claims handler should review the supporting evidence.'
          : covered ? 'The claim can proceed to settlement processing.'
          : 'Review the policy exclusion for the reason coverage was declined.'}</p>
      </div>
      <ReviewDetails result={result} />
    </>
  );
}
