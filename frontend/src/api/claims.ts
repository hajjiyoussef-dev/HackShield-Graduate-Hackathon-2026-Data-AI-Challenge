import type { Claim, ClaimResult } from './types';

export const mockMode = import.meta.env.VITE_USE_MOCKS !== 'false';

export class ClaimRequestError extends Error {
  constructor(message: string, public readonly retryable = false) {
    super(message);
  }
}

export async function analyzeClaim(claim: Claim, files: File[]): Promise<ClaimResult> {
  if (mockMode) {
    const { analyzeMockClaim } = await import('../mocks/claims');
    return analyzeMockClaim(claim, files);
  }

  const body = new FormData();
  body.append('claim', JSON.stringify(claim));
  for (const file of files) body.append('files', file);

  const baseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');
  let response: Response;
  try {
    response = await fetch(baseUrl + '/api/v1/claims/analyze', { method: 'POST', body });
  } catch {
    throw new ClaimRequestError('Could not reach the claims service. Try again.', true);
  }

  if (response.status === 422) {
    const payload = await response.json().catch(() => null);
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item?.msg).filter(Boolean).join(' ')
      : typeof detail === 'string' ? detail : '';
    throw new ClaimRequestError(message || 'Check the claim fields and submit again.');
  }
  if (response.status === 415) {
    throw new ClaimRequestError('The service rejected an attachment. Upload a .txt or .pdf repair estimate.');
  }
  if (!response.ok) {
    throw new ClaimRequestError('The service could not analyze this claim.', response.status >= 500);
  }

  try {
    return await response.json() as ClaimResult;
  } catch {
    throw new ClaimRequestError('The service returned an unreadable result. Try again.', true);
  }
}
