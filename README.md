# FeedbackOps — Complete Local Academic Application

E-Commerce Customer Feedback Management System Using Generative AI and MLOps.
This is a free, local B.Sc. final-year project developed in understandable phases.

## Current local upgrade

The current application uses **Qwen3-1.7B through local Ollama**, ticket conversation
context and local Markdown policy retrieval. It includes light/dark themes, a
chat-style response review, interactive Plotly dashboards and a Logistic Regression
versus calibrated Linear SVM comparison. Staff still approve every published reply
and explicitly approve examples for training.

Follow **[the current Windows installation and run guide](docs/local_upgrade.md)**
for setup, policies, model checks, retraining and rollback. Earlier phase guides
and submitted reports document their original model and test runs.

```powershell
ollama pull qwen3:1.7b
.\.venv\Scripts\python.exe -m scripts.doctor
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Detailed project report

The current [editable Word report](FeedbackOps_Detailed_Project_Report.docx) covers
all four phases, the November MLOps extensions and the latest usability changes.
A [Markdown version](FeedbackOps_Detailed_Project_Report.md) is also available.
The earlier report under submission is retained as a historical version.

## New MLOps features

Support users can open **MLOps Control Center** for data-quality checks, live or
clearly labeled practice drift comparisons, and model version history with audited
terminal rollback. An isolated demo runs actual training, promotion and rollback
without changing live tickets or the active model.

Read [the professor demonstration and GitHub guide](MLOPS_TEACHER_GUIDE.md) for
step-by-step instructions, screenshots to capture, viva answers and source export.
An editable [Word version for your professor](MLOPS_Professor_Demo_Guide.docx) is
also saved directly in this project folder.
Executed checks are recorded in [the extension verification report](reports/mlops_extension_verification.md).

```powershell
.\.venv\Scripts\python.exe -m training.data_quality
.\.venv\Scripts\python.exe -m scripts.mlops_demo
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The original four-phase report is historical; this guide documents the November
extension. The initial training CLI now refuses to overwrite an existing active
model. Use `training.evaluate` or reviewed `training.retrain` instead.

## Problem and objectives

Customer complaints need a ticket number, an appropriate department and a record
that support staff can review. Phase 1 implements that foundation using real
text classification and persistent storage. Nothing is looked up by exact sentence.

## Architecture

Customer login → Streamlit form → Pydantic validation → TF-IDF + Logistic Regression
→ Python routing and priority rules → SQLite → private complaint receipt
→ local GenAI extraction/draft → staff review and published response → recorded
support action → resolution → customer feedback or reopening.

Phase 2 adds a separate support workspace, tracking timelines and resolution
feedback. Phase 3 adds genuine local Hugging Face generation, validated extracted
details, staff-edited drafts and explicit publication. Phase 4 adds MLOps monitoring,
30 labeled prompt-regression cases, reviewed retraining, GitHub Actions configuration
and a frontend redesign across login, the customer portal and the support workspace.

Already completed Phase 1? Follow [the Phase 2 Windows guide](docs/phase2_guide.md).
Your customer account and tickets are preserved; you do not need to train again.
For local GenAI setup and its demonstration, follow [the Phase 3 guide](docs/phase3_guide.md).
All features use the same `app.py` and SQLite database.
Follow [the Phase 4 guide](docs/phase4_guide.md) for the finished application,
new navigation, monitoring definitions and the full demonstration.
The [Phase 4 MLOps process](docs/phase4_mlops_process.md) explains each lifecycle
step, recorded experiment results and how to keep your testing evidence.

## Install and run in VS Code on Windows

Install Python 3.11 or newer, open this FeedbackOps folder in VS Code, then open a
PowerShell terminal. These commands use the environment's Python directly, so you
do not need to change PowerShell execution policy.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m training.train
.\.venv\Scripts\python.exe -m scripts.create_demo
.\.venv\Scripts\python.exe -m scripts.create_support
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Enter your own passwords when prompted (at least 10 characters). Each is hidden
and stored as a salted PBKDF2 hash in SQLite. Choose **Customer** or **Support staff**
on the welcome page, then sign in using that account's email and password.
The app opens at http://localhost:8501. With the environment activated, the ordinary
launch command is `streamlit run app.py`.
Customers can also register directly from the welcome page; terminal customer
setup is optional. Registration creates only customer accounts with unique IDs.
Support accounts remain administrator-created.

Read [the everyday user guide](docs/user_guide.md) for the customer and support
workflows. [UX verification](reports/user_experience_verification.md) records the
latest tests and desktop/narrow-screen previews.

Training prints the 600/150 split, accuracy, macro F1 and output paths. Creating the
account initializes SQLite. Submitting a complaint creates a unique FB-prefixed
ticket, prediction and first history entry together. My Tickets and Track Complaint
show only the signed-in customer's records. The same login screen routes support
accounts to the support dashboard. Closing and reopening the app preserves tickets.

## Dataset and ML methodology

`data/feedbackops_750_synthetic.csv` is a copy of the supplied CSV, not a replacement.
It contains 750 rows, 19 columns and seven categories: Payment, Delivery, Refund,
Account, Product, Return and General. There are no missing text/label values or
exact duplicate complaint texts. Synthetic tickets are never imported as live tickets.

Only `complaint_text` is a feature; `issue_category` is the label. An 80:20 stratified
split with random seed 42 gives 600 training and 150 test rows. TF-IDF learns word
and two-word features **only from training rows**. Logistic Regression learns how
those features relate to categories. The complete fitted pipeline is saved with
Joblib. Load only your own trusted model files: Joblib is not safe for untrusted files.

`reports/evaluation.json` includes accuracy, per-category precision/recall/F1,
macro and weighted averages, confusion matrix, split indices, dataset checksum,
library version and model version. Matrix rows are actual labels; columns are
predicted labels in the recorded label order. Accuracy counts correct predictions;
precision measures how often a predicted category is correct; recall measures how
many examples of a category were found; F1 balances precision and recall.

Maximum predicted probability below 0.60 sets a human-review flag. Probability
is an estimate, not a guarantee of correctness. Synthetic complaint templates
can be very similar across splits even without exact duplicates. High scores do
not establish accuracy on real customer complaints. Model IDs identify training
runs; this phase stores one active artifact, not a full model registry.

## Files and important functions

| File | Purpose |
|---|---|
| `app.py` | Role-aware login, navigation, home, complaint form and ticket list |
| `ui/customer.py` | Private tracking, timeline, public updates, feedback and reopening |
| `ui/support.py` | Actual-record dashboard, filters, ticket editor and support history |
| `backend/config.py` | Paths, allowed categories and confidence threshold |
| `backend/validation.py` | `ComplaintInput` checks required fields, email and amount |
| `backend/classifier.py` | `load_model` reads the artifact; `predict_complaint` returns category, probability and review flag |
| `backend/routing.py` | `assign_team` maps categories; `suggest_priority` applies simple visible rules |
| `backend/database.py` | Creates tables; opens and closes transactional connections; restricts customer reads by owner |
| `backend/auth.py` | Hashes/verifies passwords; creates and authenticates demo accounts |
| `backend/tickets.py` | `submit_complaint` validates ownership, predicts, routes and saves all records atomically |
| `backend/workflow.py` | Readable status transitions and category-specific resolution checklists |
| `backend/support.py` | Checks support role, edits tickets, saves corrections and records verified/simulated actions |
| `backend/customer_workflow.py` | Filters out internal notes and saves resolution feedback with ownership checks |
| `backend/genai.py` | Runs extraction and response generation with a genuine local model and validates outputs |
| `backend/genai_service.py` | Records generation attempts, original drafts, staff edits and explicit publication |
| `ui/genai.py` | Support-only assistant inside the ticket detail screen |
| `ui/style.py` | Shared theme, branding, headings, badges and empty states |
| `ui/auth.py` | Sign-in and customer registration |
| `ui/help.py` | Searchable help and account/password settings |
| `ui/monitoring.py` | Actual ML, GenAI and operational measurements |
| `ui/model_lab.py` | Prompt comparison and reviewed candidate models |
| `backend/monitoring.py` | Calculates metrics and demo resolution targets |
| `training/prompt_regression.py` | Real-model v1/v2 checks on the same 30 labeled examples |
| `training/retrain.py` | Trains candidates from approved labels and explicitly promotes eligible versions |
| `training/train.py` | Checks the dataset, splits, fits, evaluates and saves model/report |
| `training/evaluate.py` | Rechecks the saved model against exactly the held-out rows |
| `scripts/create_demo.py` | Creates a local customer without keeping a source-code password |
| `scripts/create_support.py` | Creates a local support account with a separately chosen password |
| `tests/` | Validation, classification, routing, persistence, ownership and UI workflow tests |

## Database design

`customers` stores accounts and hashes. `tickets.customer_id` points to the owner.
`predictions.ticket_id` points to the complaint and records original classification,
confidence, review flag, model version and processing duration. `ticket_updates`
records status history, public updates and internal notes. `corrections` links
original predictions to staff-reviewed categories and preserves model versions.
`support_actions` records the action, outcome, staff identity, evidence mode and
resolution cycle. `feedback` stores the customer's rating and solved/reopen decision.
Foreign keys prevent orphan records and
parameterized SQL separates values from SQL instructions.

An additive database migration creates tables and columns without deleting existing
records or password hashes. `generated_responses` links each attempt to its ticket,
exact model revision, prompt version/checksum, task statuses, raw output, accepted
details, original draft, staff edit and publication timestamp. No generation output
changes a ticket's status or executes a payment/courier/account action.

## Generative AI methodology

Install the optional CPU inference dependencies and download the public
`HuggingFaceTB/SmolLM2-360M-Instruct` model using `docs/phase3_guide.md`. Generation
uses only local files afterward. The language model generates JSON extraction and
an initial response in two separate tasks. Pydantic checks the JSON schema, an amount
check rejects numbers absent from the complaint, and a conservative guard rejects
some unsupported completion claims, deadlines and secret requests. These checks
cannot guarantee factual correctness: staff must review every response.

`prompt_v1.txt` and `prompt_v2.txt` contain the two task instructions. Prompt v2 is
the configured default; staff can explicitly choose either for a generation attempt.
The model is loaded once per process. Inference has token/soft-time limits and uses
a CPU. Long input can be truncated. Small models can misunderstand, hallucinate or
emit invalid JSON; failures are stored and a manual response remains available.
Manual text is clearly labelled and is never claimed as model output.

The ticket commits before generation. Support can review details, save an edited
draft, inspect the saved response, then explicitly publish it to customer tracking.
Nothing is auto-sent. Publishing preserves the ticket status; final resolution still
requires the existing recorded-action workflow. `requirements-genai.txt` is separate
so ordinary Pytest/CI does not need to download PyTorch or the language model.

## Resolution rules

Allowed status transitions are listed in `backend/workflow.py`. Staff can assign,
review, await a customer, escalate, resolve, close or reopen according to that map.
Support actions use a category-specific checklist. The final outcome action must
be recorded before resolution; an investigation alone is insufficient. Staff must
also provide a customer-visible resolution update. Actions and resolution updates
identify whether the evidence is **Simulated** or **Verified** (manually checked by
staff). The application does not execute refunds, deliveries or account recovery.

Customers who confirm success close the ticket. An unresolved feedback decision
reopens it Under Review. A resolution cycle counter increases on reopening and
the previous resolution timestamp clears, so old evidence cannot resolve the new
cycle. Feedback is saved once per resolution cycle. Internal support notes are
hidden from customer tracking. Support edits also check the last history entry to
reject changes from a stale session.

## Verify the project

Historical Phase 1 results are recorded in `reports/phase1_verification.md`: 22 tests passed,
including a real Streamlit form interaction through AppTest. The synthetic held-out
accuracy and macro F1 were both 1.000. These are synthetic-data measurements only.
The final Phase 2 suite passed **35 tests**, including support/customer UI workflows;
see `reports/phase2_verification.md` for the executed checks.
Phase 3 passed **56 automated tests** and ran three genuine local-model smoke
examples. All three completed output validation in the final run; this is not a
semantic accuracy guarantee. See `reports/phase3_verification.md` and the actual
outputs in `reports/genai_live_checks.json`, including documented limitations.
Phase 4 passed **69 tests** for the redesigned UI, registration, password changes,
replies, monitoring, verified labels, prompt scoring, holdout protection and reviewed
candidate training/promotion. Its verification report records the real prompt
experiment separately from tests.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m training.evaluate
```

Sign in, select Raise Complaint and enter a new order ID and:
“My payment was deducted twice, but I still have not received an order confirmation.”
Submit. Expect a Payment prediction, Payment Support routing, High suggested
priority and Open status. Review the receipt in My Tickets, then restart the app
and sign in again to check persistence. An empty description must show a validation
message. A second customer cannot see the first customer's tickets. The automated
UI tests exercise actual Streamlit widgets and check SQLite records. For the complete
support/correction/resolution/reopening demonstration, see `docs/phase2_guide.md`.

Model metrics are offline evaluation on labeled synthetic examples. Live accuracy
must use verified category labels. Staff can verify correct predictions as well as
correct wrong ones. MLOps Monitoring labels the reviewed sample size and displays
"Not enough data" when measurements are unavailable. Satisfaction feedback is not
a category label. Model Lab reads actual experiment reports and candidate files.

## Development phases and future scope

1. **Implemented:** supplied dataset, trained/evaluated classifier, validation,
   SQLite, demo customer authentication, complaint submission and private receipts.
2. **Implemented:** support role, ticket filters/details, timelines, human corrections,
   documented manual/simulated resolution actions and customer resolution feedback.
3. **Implemented:** local free Hugging Face model for extraction and response drafts, separate prompt
   versions, Pydantic output checks and recorded failure handling. No templates will
   be labeled as GenAI. Actual outputs/timings and remaining semantic errors are recorded.
4. **Implemented:** SQLite monitoring, 30 labeled prompt-regression examples, manual
   reviewed retraining, a lightweight GitHub Actions workflow and a unified frontend
   upgrade with registration, replies, search/exports, help and account settings.

This phase is an academic prototype. Demo authentication lacks production features
such as password reset, rate limiting and deployment hardening. Use synthetic demo
data locally. GenAI extraction/drafting, manual fallback and staff-reviewed publication
are integrated with monitoring, prompt comparison and reviewed model improvement.
This connects customer input, classification, generation, support review, resolution
feedback and MLOps in one local application. Public hosting, production identity
verification/security/operations and real payment/courier integrations remain
future scope. Local tests do not claim a remote GitHub Actions pass.

## Git and GitHub

The parent workspace already has a Git repository. No new repository, commit or
remote is created automatically. From that parent you can stage `FeedbackOps/`.
For a separate project, copy this folder without `.venv` and local database files,
then use the commands below in that separate folder after creating an empty GitHub
repository in your own account:

```powershell
git init
git add .
git commit -m "Implement complete local FeedbackOps application"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/FeedbackOps.git
git push -u origin main
```

Review `git status` before committing. `.gitignore` excludes local databases,
password/secrets files, environments and model binaries. Commit code, the supplied
synthetic dataset and evaluation report; reproduce the model by training locally.
CI validates pushes when FeedbackOps is the repository root. Its nested workflow
does not run from the current parent repository; see the Phase 4 guide.
Git tracks source versions; the report and artifact
track the ML training version.
