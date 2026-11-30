# Local acceptance audit

Executed on Windows on November 29, 2026. Reviewed the requested acceptance criteria against subprocess output and SQLite state. Replayed the workflow from an extracted source archive in a fresh Python 3.13.7 virtual environment created without pip; package metadata listed zero installed distributions. Reran the fast tests on Windows with Python 3.12.5. These are local results.

| Requirement | Outcome | Evidence |
|---|---|---|
| Saved, corrected and forgotten settings across restart | Pass | demo.py launches a new Python interpreter for every command. Iris's original and replacement IDs differ. After forget, inspect returns absent and layout has a null source. |
| Two profiles remain independent | Pass | Moss keeps both source IDs and the same rendered text after Iris's correction and deletion. Every tagged lookup agreed with its recorded owner in 9/9 checks. |
| Repeated commands, unsupported values, explicit feedback | Pass | Frozen sequence includes repeat save/delete, attempted overwrite, invalid value and correction of a missing key. Unit tests cover omitted arguments, invalid scope and identical correction. |
| Deterministic paired benchmark | Pass | 24/24 lifecycle actions. The archived raw evidence covers 11 response pairs plus 13 mutation/inspection pairs. Each CLI command starts a process. |
| Totals are reproducible | Pass | Recomputed the summary from JSONL using evaluation.score. Separately counted actual rendered strings and joined response source IDs to original mutation results without calling the shipped scorer. Both calculations produced 8/8 versus 1/8 on eligible cases and 11/11 versus 4/11 overall. |
| Isolation and retention after forgetting | Pass within the documented boundary | Empty current-state lookup, null response source, empty table and absence of journal-sidecar files on close. Checks found neither sampled retired revision ID in database bytes. Routine trace schema contains mode and per-key source IDs. |
| Offline operation | Pass for exercised deterministic path | Six fresh CLI processes ran with an active Python socket audit hook, including save, inspect, respond, correct and forget. No socket event occurred. The standard-library package has no model or network imports. This is application-level evidence. |
| Fast tests and clean demo | Pass | 16/16 tests on each Python version. The clean-environment demo ended in PASS. Negative controls for incorrect text, stale, forgotten and foreign IDs made the scorer fail the corresponding cases. |
| Optional local inference | Executed separately | One CPU generation, 34 tokens, 0/1 exact render match. The response added a deployment claim. See evidence/local-model.json for input, output and versions. |
| Mem0 feasibility | Blocked before lifecycle | No available installed SDK or installable distribution from the configured source. The selected SQLite fallback passed. See docs/backend.md. |
| Hosted CI | Unobserved | GitHub Actions workflow included. The source archive contains the local project. |

## Estimate and observation

The four milestone estimates were 2 h, 3 h, 3 h and 2 h respectively, totaling **10 estimated hours**. The instrumented local session ran from approximately 19:21 to 19:31 Eastern, about **10 minutes of elapsed automated work**. The Mem0 prerequisite failure was established in the first two minutes. Some checks overlapped. Human implementation hours were not measured.

## Review limitations

The fixture is small and intentionally synthetic. It tests requirements and regression behavior, not open-ended recall quality. Profile IDs are caller-selected namespaces. The forensic sample concerns one SQLite file after normal close. The optional single-model sample cannot estimate average model performance. Hosted CI and deployment require separate authorization.
