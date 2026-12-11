# VeriClaim online demo

Run from the repository root with Docker running.

```sh
make up VERICLAIM_PORT=8081
```

Open [VeriClaim](http://127.0.0.1:8081). These checks use the rules-based backend and require no model download or API key.

## Covered collision

1. Select `CLM-SYN-001`, click **Load sample claim**, and click **Analyze claim**.
2. Verify the result is **Covered** with an eligible payment of **€1,550**.
3. Open **Review details**. Check that the original estimate is **€1,850**, the policy deductible is **€300**, and the decision cites `C-01` and `C-05`.

## Conflicting repair estimate

1. Keep the same claim loaded and replace the original estimate with [windshield-estimate.txt](windshield-estimate.txt).
2. Click **Analyze claim**. Verify the result is **Needs review**.
3. Open **Review details**. Look for `repair_area_mismatch`, clause `C-01`, and the line describing windshield replacement. The amount and date match the original estimate. The reported side impact and quoted repair area are the conflicting evidence.

## Fraud-review example

Load `CLM-SYN-003` and click **Analyze claim**. Open **Review details** to find the amount discrepancy and the estimate dated before the incident. These indicators explain the review route.

See the [evaluation summary](../results/README.md) and [submission report](../output/pdf/VeriClaim-Report.pdf) for measured results and limitations.
