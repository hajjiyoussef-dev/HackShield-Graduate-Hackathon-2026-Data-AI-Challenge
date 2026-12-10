# VeriClaim baseline evaluation

## Reproduce the run

Use Python 3.13 and run these commands from the repository root in a virtual environment.

```sh
python -m pip install -r backend/requirements-eval.txt
python -m backend.evaluate
python -m unittest discover -s backend/tests -v
```

The runner sends multipart requests to the real FastAPI route using its in-process test client. It writes per-case observations and aggregate metrics to [evaluation.json](evaluation.json) and saves the actual covered response in [example-decision.json](example-decision.json).

## Results

| Check | Observed result |
| --- | --- |
| Coverage decision and routing | 4/4 each |
| Required contract clauses present | 4/4 |
| Decision citations that resolve to evidence | 19/19 |
| EvidenceStore schema errors | 0 across four official cases |
| Fraud-risk band matches | 4/4 |
| Human review, including fraud review | 2/4 (50%) |
| Additional synthetic perturbations | 11/11 |

The covered example returns €1,550 after the €300 deductible. In the clearly excluded mechanical-failure case, the estimate stays in the EvidenceStore for traceability. The collision-estimate checks do not contribute fraud signals on that path because the estimate cannot change the exclusion. The low score reflects the checks applicable to that decision.

## How to interpret these numbers

- The four official fixtures have visible development labels. The eleven added cases are targeted synthetic perturbations. These checks establish behavior on the tested inputs. They do not estimate real-world accuracy.
- Citation validation checks whether references resolve and expected clauses appear. Semantic support was inspected for the covered example. There is no aggregate semantic citation metric.
- The official cases reuse one repair estimate. The run cannot establish document extraction accuracy across layouts. The damage check uses a limited French and English vocabulary.
- Fraud-risk bands test the prototype's routing heuristic. The fixtures contain no verified fraud outcomes for precision, recall or F1.
- Timing uses 25 additional runs per official case. The endpoint timer starts after the multipart request has been parsed. Browser, network and multipart parsing time are outside the measurement. The JSON contains the measured mean and nearest-rank p95.
- The backend makes no paid service calls. Local compute and deployment costs were not measured.
