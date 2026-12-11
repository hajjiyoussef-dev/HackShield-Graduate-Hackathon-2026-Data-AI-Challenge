# Optional estimate extraction and policy explanations

The backend runs in rules-only mode unless you configure an Ollama model. With a local Ollama service and a structured-output-capable model already installed, start FastAPI from the repository root:

```bash
export VERICLAIM_OLLAMA_MODEL="qwen2.5:1.5b"
export VERICLAIM_OLLAMA_URL="http://127.0.0.1:11434"
python -m uvicorn backend.app.main:app --port 8000
```

Use synthetic claims for the experiment. The configured service receives readable estimate text when the parser needs help and selected policy passages when drafting a policy explanation.

- **Estimate fallback** runs when the Python parser cannot find an amount or date on a readable document. Each proposed value must occur on the cited source line and pass Python validation. The fallback rejects recognized subtotal, tax, deposit, due-date and expiry labels. Recovered values enter the EvidenceStore for human verification. Scanned-only PDFs still require OCR.
- **Policy RAG** retrieves the contract passages identified by the decision's matched evidence IDs. The model selects complete passages. Python checks each citation and exact quote, then appends the verified contract text to the rules-based explanation. The optional `generated_explanation` field contains that combined explanation. The decision and payment wording come from the verified rules-based result.
- **Service failures** leave the rules-only response available. A configured model call has a 20-second timeout. The React frontend continues to display the rules-based explanation until the team integrates the optional draft field.

Run `python -m unittest discover -s backend/tests -v` to verify the integration with mocked model responses. Run the baseline evaluation with `VERICLAIM_OLLAMA_MODEL` unset.

## Live smoke test

Qwen 2.5 1.5B passed five synthetic cases through FastAPI with local Ollama after warm-up. The original quote kept its verified EUR 1,550 payout. Unfamiliar English and French quotes produced source-backed totals and dates for human review. Python rejected an invented amount in a price-free quote and a subtotal in another quote. All five responses included verified policy excerpts. Observed request times ranged from 1.91 to 8.83 seconds. An earlier cold start reached the 20-second model timeout and returned the rules-based result.
