# Phase 4 — One complete local FeedbackOps application

## What has changed

The existing `app.py` now brings together the customer portal, support workspace,
local GenAI and MLOps. No separate frontend server or additional application is
required. The design uses blue, teal and purple accents, readable cards, plain-language
headings, responsive native Streamlit controls and a shared navigation structure.
The main content leaves room for Streamlit's fixed toolbar so that the FeedbackOps
banner is not placed underneath it. Quick-access buttons open common tasks.

For the full step-by-step MLOps lifecycle, commands, recorded results and testing
evidence checklist, see [Phase 4 MLOps process](phase4_mlops_process.md). Support
users can also download it from **Test & improve AI → How does the MLOps process work?**

Visible navigation now uses simple names. Existing internal routes remain compatible:

| Earlier name | Name shown in the app |
| --- | --- |
| Raise Complaint | Send a complaint |
| Track Complaint | Check complaint status |
| My Tickets | My complaints |
| Support Dashboard | Support home |
| Ticket Management | Manage complaints |
| MLOps Monitoring | AI & service health |
| Model Lab | Test & improve AI |
| Help Center | Help & answers |

Customer improvements:

- Sign-in and self-service customer registration from one welcome page.
- A personal home page with actual ticket counts and recent complaints.
- A guided complaint form with sections, examples and clear validation.
- Ticket search, category/status filters and a downloadable ticket list.
- A visual status timeline, public support updates and replies to support.
- Resolution feedback and reopening within the same ticket.
- A searchable Help Center and account/password settings.

Support improvements:

- Searchable ticket queue, filters, low-confidence review queue and CSV export.
- Ticket tabs: Overview, Manage & resolve, Response assistant, Activity & feedback.
- A one-click Start reviewing action and clearer explanations of resolution steps.
- Forms reset after a successful edit to avoid accidentally repeating an action.
- A separate verified-category action, with optional approval for future training.
- MLOps Monitoring and Model Lab pages alongside the existing support workflow.

## Start it in VS Code

Stop old copies of the app with Ctrl+C first. Multiple app/model processes can put
pressure on memory and Windows paging space. In your existing FeedbackOps terminal:

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. Existing account passwords and tickets are preserved.
New customers can use Create account. Support staff still use accounts created
by the administrator with `python -m scripts.create_support`; registration never
grants the support role. There is no email verification or password-reset email
integration in this local academic prototype.

If moving the project to a new environment, install `requirements.txt`, train the
classifier and follow the Phase 3 guide to install/download local GenAI. The runtime
needs free RAM and disk/pagefile space; a copied model file alone cannot replace
those requirements. Model errors leave the saved ticket available for manual support.

## Customer demonstration

1. Use Create account, or sign in with your existing customer account.
2. Show the home page and create a new complaint. Copy its ticket number.
3. Open My Tickets and search by ticket or order reference. Download your list.
4. Track the ticket, read the timeline and open Reply to support.
5. Sign in as support in the same app and post an update or request more details.
6. As the customer, send a reply. Awaiting Customer moves back to Under Review.
7. After a recorded resolution, submit a rating and confirm success or reopen.
8. Show Help Center search and the My Account password form.

Never include real passwords, verification codes or payment-card details in a
complaint, reply, internal note or action outcome. Use demo data in presentations.

## MLOps Monitoring

Only support accounts can access monitoring. All live numbers come from SQLite;
offline metrics come from the saved report matching the active classifier version.

**Complaint sorting:** held-out accuracy/F1, confidence distribution, correction rate,
low-confidence percentage and average classification processing time. Live accuracy
appears only after staff verify labels. Correcting a category records a reviewed
label too. Correct predictions can be verified without inventing a correction.
The reviewed subset may be biased; it is not the accuracy of all incoming complaints.

**AI responses:** requests, validated successes, failures/rejections, pending
attempts, schema-valid extraction percentage, invalid JSON/schema count, average
time and genuinely changed staff-edited responses. A request means one ticket-level
attempt containing the two tasks. Manual-only drafts are excluded. Offline prompt
experiments have their own report and do not inflate live ticket request counts.

**Support activity:** total/unresolved tickets, mean resolution minutes, mean customer
rating and internal resolution targets. The target rules are 60/240/480/1,440 minutes
for Critical/High/Medium/Low, measured from ticket creation. These are academic
internal targets, not promises of refunds or delivery. Reopened complaints retain
their creation time; unresolved reopened complaints have no current resolution time.

An empty database displays real zero counts and “Not enough data” for unavailable
ratios/timings/ratings. Successful JSON validation does not prove factual accuracy.

## Prompt regression: both versions, same 30 labeled cases

Run manually in a second terminal while no other local model process is loaded:

```powershell
.\.venv\Scripts\python.exe -m training.prompt_regression
```

The command runs v1 and v2 on every case in `data/prompt_regression_cases.json`:
60 genuine model calls, with two tasks per call. It saves incremental progress in
`reports/prompt_regression.json`. The Test & improve AI page reads that progress and shows
the final comparison when complete. Re-running resumes only matching case, prompt
checksum, model revision and runtime precision. Do not edit prompts during a run.
Keep the computer awake while benchmarking. Calls interrupted by a long sleep are
preserved in an interrupted report and repeated on the next matching resume.

The comparison checks:

- Pydantic extraction schema validity.
- Three field matches: issue keywords, numeric amount and stated order status.
- A simple response-completeness heuristic requiring a valid review/support reply.
- Unsupported claims detected by the response guard.

These are deliberately simple regression checks, not comprehensive semantic or
safety evaluation. Inspect the examples as well as the numbers. Any regression
marks the candidate for review. Minimum quality checks also prevent a zero-quality
run from looking acceptable. A model-unavailable run is not a valid quality study.
Comparison never changes the configured prompt automatically.

## Manually improve the classifier

1. In Manage complaints → Manage & resolve, correct the category if necessary and
   save the change.
2. Open Verify the category for monitoring and training. Check Approve this verified
   example for future training, then Confirm saved category is correct.
3. Train a candidate from the terminal:

```powershell
.\.venv\Scripts\python.exe -m training.retrain
```

The original 150-row benchmark stays fixed. Only explicitly approved labels are
added to the original training partition. Exact normalized holdout matches are
excluded, duplicate reviewed texts are deduplicated, and reviewed text can replace
the same text in the training partition. Similar paraphrases can still leak template
patterns; synthetic holdout performance is not real-world proof.

4. Inspect the candidate's accuracy, F1 and eligibility in Test & improve AI or its JSON
   report under `models/candidates/VERSION/`. The active classifier stays unchanged.
5. If you accept the reviewed candidate, stop the app and explicitly promote it:

```powershell
.\.venv\Scripts\python.exe -m training.retrain --promote "REPLACE_WITH_ACTUAL_CANDIDATE_VERSION"
```

Promotion checks the dataset/model versions and the fixed benchmark again, recomputes
accuracy/F1, refuses a regression and archives the previous model/report under
`models/archive/`. Restart the app afterward. There is no automatic retraining after
each complaint and no automatic promotion. Test candidates were exercised in
temporary databases; the development tests do not promote a model over your live one.

## GitHub Actions CI

`.github/workflows/ci.yml` installs Python 3.13 and lightweight requirements, trains
the small classifier, runs Pytest and checks held-out accuracy. It does not install
PyTorch, download a language model or run the long prompt comparison. The tests use
explicit local-model test doubles, separately from the real experiment report.

For GitHub to discover this workflow, publish **FeedbackOps itself as the repository
root**: `app.py`, `requirements.txt` and `.github` must be at its top level. The current
local parent workspace has a separate Git repository; putting a nested `.github`
inside that repository will not trigger Actions. If publishing the parent repository
instead, move the workflow to its root and set its working directory to FeedbackOps.

Do not publish local databases, environments, credentials or model weights. Review
`git status` before commits. No remote repository, push or GitHub Actions run is
claimed by local testing; inspect the Actions tab after your first real push.

## Verification and presentation evidence

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m training.evaluate
```

See `reports/phase4_verification.md` for executed results and limitations. Capture
the welcome page, customer dashboard, ticket tabs, monitoring with real/empty values,
prompt comparison and candidate review. Also save your own test output as explained
in your testing log. Do not label unexecuted remote CI as passed.

## Major new files

| File | Purpose |
|---|---|
| `ui/style.py` | Shared visual styling and reusable headings, badges and empty states |
| `ui/auth.py` | Sign-in and customer registration screens |
| `ui/help.py` | Searchable help and password settings |
| `ui/monitoring.py` | Real ML, GenAI, operational and version metrics |
| `ui/model_lab.py` | Prompt results and manually reviewed classifier candidates |
| `backend/monitoring.py` | Calculates metrics without inventing values |
| `training/prompt_regression.py` | Runs/scorers both prompts on the labeled cases, saves/resumes evidence |
| `training/retrain.py` | Fits/evaluates candidate models and explicitly promotes eligible versions |
| `.github/workflows/ci.yml` | Lightweight automated GitHub checks |
| `tests/test_phase4.py` | Backend, monitoring, prompt-scoring and retraining checks |
| `tests/test_phase4_app.py` | Account/help/monitoring/label-review UI checks |

Primary references: [Streamlit tabs](https://docs.streamlit.io/develop/api-reference/layout/st.tabs)
and [GitHub's Python CI guide](https://docs.github.com/en/actions/tutorials/build-and-test-code/python).

This completes the planned local academic application. Public hosting, production
identity verification, payment/courier integrations and production-grade operations
are separate future work, not features claimed by this prototype.
