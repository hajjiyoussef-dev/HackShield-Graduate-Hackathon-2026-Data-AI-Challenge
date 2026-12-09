import type { ClaimResult } from '../api/types';

export default function ReviewDetails({ result }: { result: ClaimResult }) {
  const evidence = result.evidence_store.evidences;
  const byId = new Map(evidence.map((item) => [item.evidence_id, item]));
  const issues = [...new Set([...result.issues, ...result.evidence_store.consistency.issues])];
  return (
    <details className="review">
      <summary>Review details</summary>
      <div className="review-content">
        <h3>Supporting evidence</h3>
        {evidence.length ? <ul>{evidence.map((item) => <li key={item.evidence_id}>
          <strong>{item.claim}</strong>
          <code>{item.evidence_id}</code>
          {item.source_ref && <small>{item.source_ref}</small>}
        </li>)}</ul> : <p>No evidence returned.</p>}
        <h3>Decision citations</h3>
        {result.citations.length ? <ul>{result.citations.map((id) => <li key={id}>
          <code>{id}</code><small>{byId.get(id)?.source_ref ?? (byId.has(id) ? 'Source reference unavailable' : 'Evidence unavailable')}</small>
        </li>)}</ul> : <p>No citations returned.</p>}
        <h3>Policy clauses</h3>
        {result.matched_clauses.length ? <ul>{result.matched_clauses.map(({ clause_id, evidence_id }) => <li key={clause_id}>
          <strong>{clause_id}</strong><span>{byId.get(evidence_id)?.claim ?? 'Evidence unavailable'}</span><code>{evidence_id}</code>
        </li>)}</ul> : <p>No clauses matched.</p>}
        <h3>Fraud indicators</h3>
        {result.fraud_signals.length ? <ul>{result.fraud_signals.map((signal) => <li key={signal.code}>
          <strong>{signal.description}</strong><code>{signal.code}</code>
          {signal.evidence_ids.map((id) => <small key={id}>{id}{byId.get(id)?.source_ref && ' · ' + byId.get(id)?.source_ref}</small>)}
        </li>)}</ul> : <p>No indicators reported.</p>}
        <h3>Issues</h3>
        {issues.length ? <ul>{issues.map((issue) => <li key={issue}>{issue}</li>)}</ul> : <p>No issues reported.</p>}
        <small>Consistency: {result.evidence_store.consistency.status} · Processing time: {result.processing_time_ms} ms</small>
      </div>
    </details>
  );
}
