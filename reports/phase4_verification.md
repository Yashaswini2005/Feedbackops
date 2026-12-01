# Executed Phase 4 checks

Final checks completed on 15 October 2026. Development started on 14 October.

## Frontend accessibility and clarity follow-up — 15 October 2026

- After a user screenshot still showed the old login slogan and clipped brand,
  restarted the verified FeedbackOps server to reload imported UI modules. The
  title-spacing rule now targets the main content specifically with 6rem of top
  padding and an explicit priority override. Browser appearance still needs
  confirmation; health checks alone do not verify rendered positioning.
  Included a general container fallback with a separate sidebar override. Focused
  UI regression checks passed: 3 tests in 17.72 seconds.
- Increased main content top padding from 1.4rem to 5.5rem to leave room for
  Streamlit's fixed toolbar. Kept toolbar and sidebar controls available.
- Added a wrapping FeedbackOps banner and a plain description of the application.
- Added blue, teal and purple surfaces, clearer cards and keyboard focus outlines.
- Simplified visible menu names and page headings, preserving internal route keys.
- Added customer complaint/status shortcuts and a support complaint-list shortcut.
- Explained what a ticket means and what the monitoring pages measure.
- Added `docs/phase4_mlops_process.md`, linked it from the README and Phase 4 guide,
  and exposed its download under Test & improve AI in the support workspace.
- Expanded existing AppTest checks to exercise customer and support shortcuts.
- Focused UI checks: **3 passed in 18.71 seconds** before the shortcut assertions
  were added. Final complete suite including those assertions: **69 passed in
  90.95 seconds**, exit code 0.
- Python source compilation completed successfully. The running application's
  `/_stcore/health` endpoint returned `ok`.
- Browser visual inspection was retried but failed to initialize with `failed to
  write kernel assets: The system cannot find the path specified. (os error 3)`.
  Actual title positioning and narrow-screen appearance still require browser
  visual confirmation. No screenshot or pixel-level verification is claimed.

These changes did not retrain or promote a live model. The experiment results below
are the previously completed Phase 4 measurements, not repeated for CSS changes.

## Automated tests and classifier evaluation

- Original Phase 4 command: `.venv\Scripts\python.exe -m pytest -q`.
- Original result: **69 passed in 166.02 seconds**, exit code 0; the frontend
  follow-up above records the most recent complete run.
- Earlier checks: 56 existing tests, then 66 and 68 tests passed as features were
  added. One earlier run spanned a machine sleep and is not a runtime benchmark.
- `python -m training.evaluate`: held-out synthetic accuracy **1.000**, exit code 0.
- Source compilation and whitespace checks completed successfully.
- The actual database migration preserved account, ticket, prediction, history and
  generation-record counts. Test data was kept in temporary databases.

Tests cover the original customer/support/GenAI workflows and the new registration,
customer-only role assignment, password changes, replies, ownership restrictions,
empty monitoring, verified-label metrics, approval reset after category correction,
resolution targets, prompt scoring, exact-version resume and machine-sleep resume.
Candidate retraining/promotion tests required approval, preserved the fixed holdout,
excluded matching holdout complaints, archived the old test model and explicitly
promoted only an eligible candidate. Your live classifier was not replaced.

Streamlit AppTest exercised the redesigned screens, customer registration, help
search, password settings, support label approval and live-accuracy updates, along
with the previously tested submission, tracking, resolution and response-publication
flows. Browser visual inspection was attempted but the browser/Node helpers could
not initialize (`failed to write kernel assets: ... path specified`). No pixel-level
browser inspection or screenshot verification is claimed.

## Genuine prompt comparison

Both prompt versions ran against the same **30 labeled synthetic complaints**:
60 unique case/version calls, using the local SmolLM2 model and float32 CPU runtime.
All 60 calls had actual model output. Completed evidence is in
`reports/prompt_regression.json`; the Model Lab displays these measurements.

| Measure | Prompt v1 | Prompt v2 |
|---|---:|---:|
| Extraction JSON/schema validity | 86.67% | 83.33% |
| Labeled field matching | 47.78% | 70.00% |
| Response-completeness heuristic | 6.67% | 33.33% |
| Detected unsupported claims | 6.67% | 6.67% |
| Examples with model output | 30 | 30 |

The median ticket-level generation time across these calls was **20.06 seconds**.
The result is **Review required — candidate regressed on at least one measure**,
because v2's schema validity decreased despite improvements elsewhere. No prompt
was switched automatically. Neither the small sample nor these lexical/schema
heuristics establish general factual accuracy or safe autonomous resolution.
Detected claims are raw rejected model outputs, not published customer responses.

Initial attempts encountered low disk/paging space and duplicated model memory.
Only a known failed 304 MB download partial file was removed; the verified model
weights and personal files were preserved. Runtime-unavailable evidence is stored
in `prompt_regression_unavailable.json`, explicitly marked invalid for quality
evaluation. Long-sleep-interrupted evidence is in `prompt_regression_interrupted.json`;
affected calls were repeated rather than counted as fair prompt-quality results.
The final 60-call report contains no call longer than the 300-second interruption
threshold. Keep the computer awake and run only one local-model process when
repeating this experiment.

## Delivered functionality and boundaries

- Shared frontend styling across welcome/login, registration, customer pages,
  support tabs, monitoring, model lab, help and account settings.
- Search, filters, private ticket-list downloads, customer replies and clearer
  workflow guidance. Self-registration never grants support permissions.
- Real SQLite monitoring; unavailable scores show Not enough data. Verified live
  accuracy explicitly describes the reviewed subset rather than all incoming data.
- Manual approval, candidate evaluation, regression refusal and explicit model
  promotion. No automatic retraining per complaint.
- `.github/workflows/ci.yml` prepares lightweight Python training/testing/evaluation
  without downloading a language model. FeedbackOps must be the repository root
  for that nested workflow layout. No remote repository, push or remote Actions
  pass was performed or claimed.

The app remains a local academic prototype. The small model has measured output
limitations and staff review is required. Free disk/paging space was low on this
computer; avoid duplicate model instances. Public hosting, production identity
verification/operations and real payment/courier/account actions are outside this
implementation.
