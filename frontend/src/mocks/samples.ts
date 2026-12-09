import claims from '../../../data/synthetic-dataset/claims.json';
import estimateText from '../../../data/sample-claim/repair-estimate.txt?raw';
import type { Claim } from '../api/types';

export const samples: { claim: Claim; label: string; withEstimate: boolean }[] = [
  { claim: claims[0], label: '001 · Covered collision', withEstimate: true },
  { claim: claims[1], label: '002 · Missing estimate', withEstimate: false },
  { claim: claims[2], label: '003 · Contradictory evidence', withEstimate: true },
  { claim: claims[3], label: '004 · Excluded damage', withEstimate: true },
].map(({ claim, ...sample }) => ({
  ...sample,
  claim: {
    claim_id: claim.claim_id,
    policy_id: claim.policy_id,
    incident: claim.incident,
    estimated_amount_eur: claim.estimated_amount_eur,
  },
}));

export function sampleEstimate() {
  return new File([estimateText], 'repair-estimate.txt', { type: 'text/plain' });
}

export { estimateText };
