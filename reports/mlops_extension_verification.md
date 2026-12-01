# MLOps extension verification

Executed on **1 November 2026** in the existing FeedbackOps environment.

## Delivered features

- Support-only MLOps Control Center with data quality, drift, model version history,
  rollback instructions and an in-app professor-guide download.
- Shared data quality gate used by the dashboard, CLI, initial training and candidate
  preparation. Required fields, text constraints, exact labels, normalised duplicates
  and missing categories are checked without replacing uploaded or live data.
- Drift comparison against the supplied synthetic dataset, using the same active
  classifier for both batches. Signals cover category JSD, mean length and vocabulary
  changes. Minimum 30 valid texts; explicit insufficient-data state.
- Trusted local version history, archive checksum manifests, promotion/rollback event
  log, activation lock, paired write recovery and explicit interrupted-run recovery.
- Isolated real classifier training/promotion/rollback demonstration.
- Source-only export script and GitHub Actions data gate/JUnit/report artifacts.
- Root-level MLOPS_TEACHER_GUIDE.md with demonstration, viva and GitHub instructions.

## Executed automated checks

- New extension checks initially: **11 passed in 29.34 seconds**.
- Complete suite after adding interrupted-run recovery: **81 passed in 148.69 seconds**.
- After the final in-lock stale-baseline promotion guard, extension plus existing
  Phase 4 checks: **23 passed in 55.00 seconds**. This is a subset of the full suite.
- Tests cover invalid/empty/missing data, normalised duplicates, blocked training,
  matching/changed/insufficient drift batches, support permissions, restoration of
  the exact prior artifact/report hashes, tampered archives, invalid paths, wrong
  holdout, failed second-file replacement, interrupted-run recovery, source export
  exclusions and actual Streamlit navigation/widgets.
- Python compilation succeeded. Workflow YAML parsed with push, pull_request and
  workflow_dispatch triggers.
- Existing classifier evaluation remained **1.000 synthetic holdout accuracy**.
- A standalone source export passed data validation, baseline training and evaluation.
  Its first isolated customer UI smoke check exposed an older test history lookup
  using the default database. The test was fixed to route history, replies and
  feedback to its temporary database and assert the stored history appears.
- The final **complete exported-checkout suite passed 81 tests in 108.37 seconds**,
  using an initially absent default database. This covers the final promotion guard
  and test-isolation fix. The run used the existing local Python environment, not
  a GitHub-hosted machine or fresh dependency installation.
- The FeedbackOps server was reloaded and its health endpoint returned `ok`.
- MLOPS_Professor_Demo_Guide.docx was generated from the root Markdown guide and
  rendered as nine pages. All page images were visually checked; the last table
  adjustment preserved the first six reviewed pages pixel-for-pixel. Word was
  used as the rendering fallback after the packaged renderer could not locate
  LibreOffice. Internal render files are under the ignored document QA directory.
- The prepared FeedbackOps_GitHub copy matches the final feature code, tests,
  workflow, README and both teacher guides. It has no Git repository or remote
  configured by this work. Local validation may create ignored runtime artifacts.

## Actual data and isolated experiment

- training.data_quality returned PASSED for the actual 750-row dataset; JSON saved
  to reports/data_quality.json.
- scripts.mlops_demo trained a baseline and approved-example candidate, promoted it
  and rolled back to the baseline under reports/mlops_demo only.
- Baseline: tfidf-lr-20261101T071740377042Z-da19dda3.
- Candidate: reviewed-lr-20261101T071742259238Z; synthetic accuracy 1.000.
- Active after rollback equalled that demo baseline. Both event records were saved.
- Similar 42-row practice drift batch: no threshold crossed; JSD 0.0000290, mean
  length change +1.95%, unfamiliar word increase +0.086 percentage points.
- Changed 40-row practice batch: review suggested; JSD 0.687680, unfamiliar word
  increase +88.47 percentage points. These are deliberate synthetic scenarios.
- The live classifier and evaluation report retained their 13 October modification
  timestamps. No live model promotion, rollback or seeded ticket insertion occurred.

## Limits

The drift thresholds are descriptive teaching heuristics. No statistically calibrated
drift detection, representative live accuracy estimate or automatic retraining is
claimed. File hashes check integrity, not artifact trust. Two file replacements are
not a single cross-file atomic transaction; stop the app before switching, and use
the journal/recovery procedure if interrupted. The original GenAI quality study was
not rerun for these features. Tests substitute controlled GenAI behavior.

No GitHub repository was created, no commit/push was performed and no remote Actions
success is claimed. The source-only export puts the workflow at a standalone repo
root; the existing parent repository layout is unchanged. Follow the guide for the
first push and show a real run for your commit. Automated UI checks do not establish
pixel-level browser layout or constitute a formal usability study.
