import { useRef, useState, type FormEvent } from 'react';
import type { Claim } from '../api/types';
import { samples, sampleEstimate } from '../mocks/samples';

interface Props {
  pending: boolean;
  onSubmit: (claim: Claim, files: File[]) => void;
  onEdit: () => void;
}

const empty = { id: '', policy: '', date: '', type: '', amount: '', description: '' };

export default function ClaimForm({ pending, onSubmit, onEdit }: Props) {
  const [fields, setFields] = useState(empty);
  const [sample, setSample] = useState(0);
  const [estimate, setEstimate] = useState<File>();
  const [error, setError] = useState('');
  const input = useRef<HTMLInputElement>(null);

  function update(key: keyof typeof empty, value: string) {
    setFields({ ...fields, [key]: value });
    setError('');
    onEdit();
  }

  function loadSample() {
    const { claim, withEstimate } = samples[sample];
    setFields({
      id: claim.claim_id, policy: claim.policy_id, date: claim.incident.date,
      type: claim.incident.type, description: claim.incident.description,
      amount: String(claim.estimated_amount_eur),
    });
    setEstimate(withEstimate ? sampleEstimate() : undefined);
    setError('');
    onEdit();
    if (input.current) input.current.value = '';
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const claim: Claim = {
      claim_id: fields.id.trim(),
      policy_id: fields.policy.trim(),
      incident: { date: fields.date, type: fields.type.trim(), description: fields.description.trim() },
      estimated_amount_eur: Number(fields.amount),
    };
    if (!claim.claim_id || !claim.policy_id || !claim.incident.type || !claim.incident.description ||
      !/^\d{4}-\d{2}-\d{2}$/.test(fields.date) || !fields.amount.trim() ||
      !Number.isFinite(claim.estimated_amount_eur) || claim.estimated_amount_eur < 0) {
      setError('Complete all claim fields and enter a valid, nonnegative amount.');
      return;
    }
    setError('');
    onSubmit(claim, estimate ? [estimate] : []);
  }

  return (
    <form className="card claim-form" onSubmit={submit}>
      <h2>Claim details</h2>
      <fieldset disabled={pending}>
        <div className="sample-panel">
          <label htmlFor="sample">Sample claim</label>
          <div className="sample-actions">
            <select id="sample" value={sample} onChange={(event) => setSample(Number(event.target.value))}>
              {samples.map((item, index) => <option key={item.claim.claim_id} value={index}>{item.label}</option>)}
            </select>
            <button type="button" className="secondary" onClick={loadSample}>Load sample claim</button>
          </div>
        </div>
        <div className="fields">
          <label>Claim ID<input required value={fields.id} onChange={(event) => update('id', event.target.value)} placeholder="CLM-SYN-001" /></label>
          <label>Policy ID<input required value={fields.policy} onChange={(event) => update('policy', event.target.value)} placeholder="POL-SYN-AUTO-001" /></label>
          <label>Incident date<input type="date" required value={fields.date} onChange={(event) => update('date', event.target.value)} /></label>
          <label>Incident type<input required value={fields.type} onChange={(event) => update('type', event.target.value)} placeholder="collision" /></label>
          <label className="wide">Declared amount (€)<input type="number" min="0" step="any" required value={fields.amount} onChange={(event) => update('amount', event.target.value)} placeholder="0.00" /></label>
          <label className="wide">Incident description<textarea required rows={3} value={fields.description} onChange={(event) => update('description', event.target.value)} /></label>
        </div>
        <div className="upload">
          <div className="upload-title">Repair estimate <span>Optional</span></div>
          <p id="upload-help">One TXT or PDF file</p>
          <div className="upload-control">
            <input className="sr-only" id="estimates" aria-describedby="upload-help" ref={input} type="file" accept=".txt,.pdf" onChange={(event) => {
              const selected = event.target.files?.[0];
              onEdit();
              if (selected && !/\.(txt|pdf)$/i.test(selected.name)) {
                event.target.value = '';
                setEstimate(undefined);
                setError('Choose a .txt or .pdf repair estimate.');
                return;
              }
              setEstimate(selected);
              setError('');
            }} />
            <label className="secondary file-picker" htmlFor="estimates">Choose file</label>
          </div>
          {estimate && <ul className="file-list"><li>
            <span>{estimate.name}</span>
            <button type="button" className="text-button" aria-label={'Remove ' + estimate.name} onClick={() => {
              setEstimate(undefined);
              if (input.current) input.current.value = '';
              onEdit();
            }}>Remove</button>
          </li></ul>}
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" type="submit">{pending ? 'Analyzing claim…' : 'Analyze claim →'}</button>
      </fieldset>
    </form>
  );
}
