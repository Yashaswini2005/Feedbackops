# Phase 4: FeedbackOps MLOps process

Updated: 15 October 2026. This guide describes the implemented local application.
MLOps means keeping an AI model tested, monitored and versioned while people use it.
Here, one model sorts complaints into categories, and a local language model drafts
responses that support staff review before publication.

## 1. Run the application

Open the FeedbackOps folder in VS Code. In its PowerShell terminal, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://127.0.0.1:8501. Customers send and track complaints; support users
manage complaints, review AI output and access the MLOps pages in the same app.
Use **AI & service health** for monitoring and **Test & improve AI** for experiments.
The latter page also contains a downloadable copy of this guide.

## 2. Record and validate complaints

The complaint form checks the required information before submission. The database
saves the complaint, category prediction and initial ticket history together.
The ticket number connects future updates, replies, support actions and feedback.
A generation failure is recorded separately; it does not remove a saved complaint.

Use your own test complaint to check this sequence:

1. Sign in as a customer and choose **Send a complaint**.
2. Enter an order reference and describe the issue. Save the returned ticket number.
3. Open **Check complaint status** and find that ticket.
4. Sign in as support and choose **Manage complaints**.
5. Review the category, record checks performed and save a public update.
6. Return as the customer and check the update. Reply if more details are needed.
7. After support saves a resolution, confirm it or reopen the issue through feedback.

Support action records describe checks actually performed or clearly marked
simulations. They do not execute payments, refunds or delivery operations.

## 3. Preserve the baseline model and test data

The initial dataset contains 750 synthetic complaints and seven categories. The
classifier uses complaint text as input. A stratified split reserves 150 examples
for testing and uses 600 for the initial training, with random seed 42.

The saved model and evaluation report establish the baseline. To evaluate the
current classifier without replacing it:

```powershell
.\.venv\Scripts\python.exe -m training.evaluate
```

The recorded baseline accuracy is 1.000 on this synthetic holdout. This result
describes that test set; it does not establish accuracy on real customer complaints.
Do not repeatedly retrain the initial baseline during routine UI testing.

## 4. Monitor measured results

In **AI & service health**, check the model, generation and operations tabs.

| Term | Meaning in simple words |
| --- | --- |
| Offline accuracy | How often the classifier was correct on saved test complaints. |
| Verified live accuracy | How often saved predictions agree with categories reviewed by support. |
| Macro F1 | A score balancing missed and incorrect category assignments, giving each category equal weight. |
| Confidence | How certain the classifier appears; a high score can still be wrong. |
| Correction rate | How often support changed the predicted category. |
| Schema valid | Whether generated fields follow the required structure. It does not prove factual correctness. |
| Generation failure | An AI request that failed; inspect its saved error and use the manual workflow. |
| Resolution time | Time from a complaint being opened to its recorded resolution. |

An empty verified set displays **Not enough data**, rather than invented accuracy.
Review low-confidence complaints and corrected categories. Recorded prompt
experiments and live application activity answer different questions; review both.

## 5. Create reviewed training examples

In **Manage complaints**, open a ticket and review its saved category. Correct it
if needed, then confirm that the saved category is correct. Separately select
**Approve this verified example for future training** if it should be reused.

Verification helps measure live quality. Training approval is an additional choice.
Changing the category clears the prior approval so that stale approval cannot
silently enter a later training run. Customer feedback alone is not a verified label.

## 6. Train and evaluate a candidate

Run this only after there are approved examples:

```powershell
.\.venv\Scripts\python.exe -m training.retrain
```

A candidate is a proposed replacement classifier. The command combines approved
examples with baseline training data, excludes exact normalized matches to the
fixed holdout and saves a candidate version and evaluation report. It does not
activate that candidate. Inspect results in **Test & improve AI → Reviewed retraining**.

Compare candidate accuracy and macro F1 against the active model on the same fixed
holdout. Both scores must avoid regression for promotion eligibility. Also inspect
per-category errors. Synthetic benchmark eligibility does not prove a real-world gain.

## 7. Compare response-writing instructions

A prompt is the instruction given to the language model. The project contains 30
labeled synthetic cases used for both prompt versions. To run or resume the local
experiment when intentionally testing prompt changes:

```powershell
.\.venv\Scripts\python.exe -m training.prompt_regression
```

This performs real CPU model calls and can take time. Its report records outputs,
case and prompt checksums, model revision and runtime information. Identical
versions can resume. Routine tests use test doubles, not downloaded model calls.

Recorded completed comparison: 60 actual calls, 30 per prompt version:

| Measure | v1 | v2 |
| --- | ---: | ---: |
| Valid structured output | 86.67% | 83.33% |
| Field match | 47.78% | 70.00% |
| Response completeness | 6.67% | 33.33% |
| Unsupported-claim flags | 6.67% | 6.67% |

The recommendation is **Review required** because structured-output validity
regressed. These field and claim checks are simple regression heuristics, not
human-verified semantic accuracy. Review the actual examples. The comparison does
not automatically switch prompts. The configured default remains v2.

Support must review and explicitly publish a draft. A manual draft is labeled as
manual. Neither draft generation nor publication performs an external support action.

## 8. Promote a classifier deliberately

Review the saved candidate results first. Stop the app with Ctrl+C in its terminal,
then replace the placeholder with an actual eligible candidate version:

```powershell
.\.venv\Scripts\python.exe -m training.retrain --promote "CANDIDATE_VERSION"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Promotion rechecks the fixed benchmark and active baseline, recomputes scores,
rejects regression and archives the previous model. Restarting clears the app's
cached classifier. Record the promoted version and checks in your test log.
No live model was promoted during Phase 4 verification. Archived models preserve
the previous artifact; the application has no one-click rollback UI.

## 9. Run automated checks and keep evidence

From the FeedbackOps terminal:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary databases and cover customer ownership, role permissions,
support transitions, response review, verified labels, candidate promotion and UI
flows. See `reports/phase4_verification.md` for actual executed checks and limitations.
The GitHub workflow in `.github/workflows/ci.yml` installs lightweight dependencies,
trains the baseline, runs tests and evaluates it. It assumes FeedbackOps is the
repository root. The workflow is configured; no remote CI execution is claimed.

For your project report, keep this log and attach your own screenshots:

| Date | Check | Expected result | Actual result | Evidence |
| --- | --- | --- | --- | --- |
| Fill in | Login and navigation | Full FeedbackOps title; working menus and shortcuts | Fill in | Screenshot |
| Fill in | Customer complaint | Receipt, ticket number and visible status | Fill in | Ticket number/screenshot |
| Fill in | Support review | Saved action, note and category | Fill in | Ticket history |
| Fill in | Resolve or reopen | Correct status and saved feedback | Fill in | Ticket history |
| Fill in | Verified label | Monitoring count and measured accuracy update | Fill in | Monitoring screenshot |
| Fill in | Candidate experiment | Versioned results; no automatic activation | Fill in | Evaluation JSON |
| Fill in | Prompt comparison | Complete report and reviewed examples | Fill in | Prompt report JSON |
| Fill in | Automated tests | Command completes successfully | Fill in | Terminal output |

Only mark a manual check passed after performing it. Automated UI tests do not
replace checking title visibility, keyboard access and narrow-screen layout in
your browser. Keep personal customer data out of shared screenshots and reports.

## Phase 4 frontend changes

- Reserved space below the fixed toolbar so the app title has room to display.
- Added a FeedbackOps banner explaining the app's purpose.
- Changed menu titles to everyday words and added task shortcuts.
- Added blue, teal and purple surfaces, labeled metrics and visible keyboard focus.
- Simplified login, customer registration, help, account and support page headings.
- Retained one shared application and existing customer/support access controls.

The browser visual check remains a manual step where the browser helper is
unavailable. Automated verification details are recorded separately in the report.
