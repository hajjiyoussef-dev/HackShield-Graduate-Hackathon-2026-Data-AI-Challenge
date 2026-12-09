import { useEffect, useRef, useState } from 'react';
import ClaimForm from './components/ClaimForm';
import ClaimResult from './components/ClaimResult';
import { analyzeClaim, ClaimRequestError } from './api/claims';
import type { Claim, ClaimResult as Result } from './api/types';

type Submission = { claim: Claim; files: File[] };

export default function App() {
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState<ClaimRequestError>();
  const [lastSubmission, setLastSubmission] = useState<Submission>();

  const resultHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (result || error) resultHeading.current?.focus();
  }, [result, error]);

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
      <header className="topbar">
        <div className="shell topbar-inner">
          <span className="brand"><span className="brand-mark" aria-hidden="true" />VeriClaim</span>
          <span className="product-area">Motor claims</span>
        </div>
      </header>
      <main className="shell">
        <section className="page-title" aria-labelledby="page-heading">
          <div className="intro">
            <h1 id="page-heading">Auto claim analysis</h1>
            <p>Review coverage, repair evidence, and the next step for a motor claim.</p>
          </div>
          <div className="claim-illustration" aria-hidden="true">
            <span className="paper paper-back" />
            <span className="paper paper-front"><i /><i /><i /></span>
            <span className="brand-mark" />
          </div>
        </section>
        <div className="workspace">
          <ClaimForm pending={pending} onSubmit={submit} onEdit={() => {
            setResult(undefined);
            setError(undefined);
            setLastSubmission(undefined);
          }} />
          <section className="card result-card" aria-labelledby="result-heading" aria-busy={pending}>
            <h2 id="result-heading" ref={resultHeading} tabIndex={-1}>Claim result</h2>
            {pending && <p className="empty-state" role="status">Analyzing claim…</p>}
            {error && <div className="error" role="alert">
              <p>{error.message}</p>
              {error.retryable && lastSubmission && <button className="secondary" type="button"
                onClick={() => submit(lastSubmission.claim, lastSubmission.files)}>Retry analysis</button>}
            </div>}
            {!pending && !error && !result && <div className="empty-state">
              <span className="file-mark" aria-hidden="true" />
              <p>Ready for a claim</p>
              <small>Submit the form to review the decision and supporting evidence here.</small>
            </div>}
            {result && <><p className="sr-only" role="status">Analysis complete for {result.claim_id}.</p><ClaimResult result={result} /></>}
          </section>
        </div>
      </main>
    </>
  );
}
