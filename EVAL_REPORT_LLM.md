# Evaluation report

Exact action match against the supplied senior-biller labels. No label is used by the agent at inference time.

**Accuracy: 57/60 (95.0%).**

| Expected / predicted | APPEAL | CORRECT_AND_RESUBMIT | NO_ACTION | WRITE_OFF_REQUEST |
|---|---|---|---|---|
| APPEAL | 12 | 0 | 1 | 1 |
| CORRECT_AND_RESUBMIT | 0 | 24 | 1 | 0 |
| NO_ACTION | 0 | 0 | 7 | 0 |
| WRITE_OFF_REQUEST | 0 | 0 | 0 | 14 |

| Action | Precision | Recall | F1 |
|---|---:|---:|---:|
| APPEAL | 1.000 | 0.857 | 0.923 |
| CORRECT_AND_RESUBMIT | 1.000 | 0.960 | 0.980 |
| NO_ACTION | 0.778 | 1.000 | 0.875 |
| WRITE_OFF_REQUEST | 0.933 | 1.000 | 0.966 |

## Disagreements

| Line | Label | Prediction | Reason |
|---|---|---|---|
| DL-0189 | APPEAL | NO_ACTION | Contractual adjustment; no additional billing is indicated. |
| DL-0209 | CORRECT_AND_RESUBMIT | NO_ACTION | Duplicate claim: work the original line if necessary; do not resubmit. |
| DL-0283 | APPEAL | WRITE_OFF_REQUEST | Timely filing denial is provider liability; request a write-off. |

These disagreements require adjudication rather than silently changing the policy rules to fit the sample. Action labels alone cannot establish deadline, citation or approval correctness; these are covered by separate tests. This is a development sample, not an independent holdout.
