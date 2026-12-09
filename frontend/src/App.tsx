import { useState } from 'react';
import ClaimForm from './components/ClaimForm';
import ClaimResult from './components/ClaimResult';
import { analyzeClaim, ClaimRequestError, mockMode } from './api/claims';
import type { Claim, ClaimResult as Result } from './api/types';

type Submission = { claim: Claim; files: File[] };

export default function App() {
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState<ClaimRequestError>();
  const [lastSubmission, setLastSubmission] = useState<Submission>();

  async function submit(claim: Claim, files: File[]) {
    setLastSubmission({ claim, files });
    setPending(true);
    setResult(undefined);
    setError(undefined);
    try {
      setResult(await analyzeClaim(claim, files));
    } catch (failure) {
      setError(failure instanceof ClaimRequestError ? failure
        : new ClaimRequestError('The analysis could not be completed. Try again.', true));
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <header className="topbar"><div className="shell topbar-inner">
        <span className="brand"><span className="brand-mark" aria-hidden="true">✓</span> VeriClaim</span>
        <span className="mode"><span aria-hidden="true" />{mockMode ? 'Demo mode' : 'Claims API'}</span>
      </div></header>
      <main className="shell">
        <div className="page-title">
          <h1>Auto claim analysis</h1>
          <p>Submit a claim to see its coverage decision and the evidence behind it.</p>
        </div>
        <div className="workspace">
          <ClaimForm pending={pending} onSubmit={submit} onEdit={() => {
            setResult(undefined);
            setError(undefined);
            setLastSubmission(undefined);
          }} />
          <section className="card result-card" aria-labelledby="result-heading" aria-busy={pending}>
            <h2 id="result-heading">Claim result</h2>
            {pending && <p className="empty-state" role="status">Analyzing claim…</p>}
            {error && <div className="error" role="alert">
              <p>{error.message}</p>
              {error.retryable && lastSubmission && <button className="secondary" type="button"
                onClick={() => submit(lastSubmission.claim, lastSubmission.files)}>Retry analysis</button>}
            </div>}
            {!pending && !error && !result && <p className="empty-state">The coverage decision and next step will appear here after analysis.</p>}
            {result && <><p className="sr-only" role="status">Analysis complete for {result.claim_id}.</p><ClaimResult result={result} /></>}
          </section>
        </div>
      </main>
    </>
  );
}
