# VeriClaim live demo

**ft_do3so9 · Hamza Rami and Youssef Hajji · 5–6 minutes**

## Before presenting

From the `vericlaim-team` checkout, run `make up VERICLAIM_PORT=8081` and open [VeriClaim](http://127.0.0.1:8081). Check that the app shows live mode. Keep `windshield-estimate.txt` from this folder available in the file picker. The demo uses the measured rules-based baseline and needs no model download or API key.

## 0:00–0:45 · Youssef · Introduce the problem

“VeriClaim receives a car insurance claim and its repair estimate. It produces a coverage outcome and shows a reviewer where the supporting facts and contract clauses came from.”

## 0:45–2:15 · Youssef · Show a covered claim

Select `CLM-SYN-001` and click **Load sample claim**. The sample loads the driver's account and the original estimate. Click **Analyze claim**.

Show **Covered** and **€1,550**. Open **Review details** and point to `C-01` and `C-05`, the estimate line with €1,850, and the €300 deductible from the policy.

“The date is within the policy period. The damage evidence supports the reported collision. The eligible payment is €1,850 minus €300.”

## 2:15–3:45 · Hamza · Change only the estimate

Keep the same claim. Remove `repair-estimate.txt`, select `windshield-estimate.txt`, and click **Analyze claim** again. Open **Review details**.

Show **Needs review** and `repair_area_mismatch`. Read the reported side impact next to the quote for windshield replacement. The date and amount are identical to the first case.

“The repair description changes the result. The reviewer can see both sources and clause C-01.”

## 3:45–4:40 · Hamza · Explain how it works

“FastAPI extracts structured facts from the form and estimate. The EvidenceStore connects those facts to their source lines. Python reads that evidence and applies the contract rules. The optional LLM can propose missing fields for human verification or select policy quotes. We evaluated that integration with simulated model responses.”

## 4:40–5:30 · Both · Results and limits

“Four of four official cases matched the expected decision, route, clauses and risk band. Nine of nine extra variations passed. All 19 decision citations resolved to evidence. These are synthetic tests. The fraud score is a review indicator, and scanned estimates still need OCR.”

If asked for a fraud example, load and analyze `CLM-SYN-003`. In **Review details**, show the amount discrepancy and the estimate dated before the accident.
