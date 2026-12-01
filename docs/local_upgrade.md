# FeedbackOps local upgrade

## Run the upgraded app on Windows

Open the FeedbackOps folder in VS Code. Use the integrated PowerShell terminal.

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://127.0.0.1:8501/ and use your existing customer or support account. Stop an earlier Streamlit instance with Ctrl+C in its terminal before restarting after an upgrade. Existing database rows and passwords remain in data/feedbackops.db. Automatic schema updates only add missing tables or columns.

## First-time dependencies

Use Python 3.13. If the project virtual environment does not exist, create it. The requirements include Streamlit, pandas, scikit-learn, joblib, Pydantic, Plotly and pytest.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m ensurepip --upgrade
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If an existing environment has no pip, the system installer can target it directly.

```powershell
python -m pip --python .venv\Scripts\python.exe install -r requirements.txt
```

For a fresh source checkout, create the baseline classifier once. This conditional skips training when an active model already exists.

```powershell
if (-not (Test-Path ".\models\classifier.joblib")) {
    .\.venv\Scripts\python.exe -m training.train
}
```

Existing accounts continue working. For a fresh installation, customers can use Create account on the welcome screen. Create a support account through the terminal using a unique ID and email.

```powershell
.\.venv\Scripts\python.exe -m scripts.create_support
```

## Qwen local setup

Install the free Windows version of Ollama from https://ollama.com/download/windows. Restart the VS Code terminal after installation so the PATH refreshes. Download the model once while online.

```powershell
ollama pull qwen3:1.7b
ollama list
```

Ollama normally runs in the background. If it is stopped, run this in a separate terminal and keep the terminal open.

```powershell
ollama serve
```

If PowerShell cannot find ollama, use the installed executable directly.

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull qwen3:1.7b
```

The application sends inference requests only to http://127.0.0.1:11434. Proxy forwarding and HTTP redirects are disabled. Downloaded hosted/cloud model entries are rejected. The model uses a 4096-token context, deterministic sampling and bounded generation. Two generation tasks have separate timeouts. CPU inference can take time. Qwen's quantized download is about 1.4 GB, with additional RAM needed during inference and extra disk space for Ollama.

The adapter includes a few short task examples to explain literal amount extraction and the support-agent writing role. These guide generation. Every displayed AI draft still comes from an actual model request and passes validation. The prompt checksum includes the instruction file, extraction schema and adapter code so changes to those examples are traceable.

Each task can make one additional model call when validation rejects its first output. Validation checks include invented numbers, links, obvious unsupported order references and requests to repeat an already supplied order reference or confirmed address. The first output, correction reason and second output are stored in a support-only validation trace. A second failure leaves the draft rejected and available for staff inspection. Staff can write a manual response.

```powershell
.\.venv\Scripts\python.exe -m scripts.doctor
.\.venv\Scripts\python.exe -m scripts.check_ai
```

The doctor command reports actual setup state. The AI check runs three synthetic complaints through the real local model and writes reports/qwen_live_check.json. Validation success measures formatting and explicit guards. Staff review assesses usefulness and factual correctness. Historical SmolLM2 results retain their old model identity.

## Review a complaint

1. A customer signs in and submits a complaint.
2. The classifier predicts its category and records confidence and model version.
3. The ticket commits before AI work begins, so inference failures preserve the complaint.
4. The GenAI service gathers only this ticket's recent public messages, order reference, saved category and ticket status.
5. The first model call extracts structured information from the original complaint. The second writes a reply using the complaint, validated extraction and retrieved policy excerpts.
6. Staff open Manage complaints, select the ticket and use Response assistant. They inspect sources, edit the draft, save it and explicitly confirm review before publication.
   The page separates Complaint queue and Ticket workspace tabs. Filters expand when needed. Staff can request a revision in the AI chat box. A revision uses the selected prior draft, current ticket context and approved policy excerpts, and creates a separate saved attempt.
7. A new public message after generation blocks publishing that stale draft. Generate a fresh draft against the latest conversation.
8. Staff investigate and record an appropriate final action before resolution. The customer can rate the outcome or reopen the ticket.

The reply interface shows actual model output. Manual drafts are labelled manual. Internal notes and other customers' tickets are excluded from model context. Email addresses, long payment numbers and obvious secret values are masked before inference. Local storage still contains the original ticket, so protect the Windows account and keep database files outside Git.

## Local policy retrieval

Policy files live in data/policies/*.md. The included support_operations.md contains application operating rules. Business-specific refund windows, delivery promises and eligibility terms need the owner's actual policies.

To add a policy, write a short Markdown document, review its factual content and place this exact marker on its first line when approved.

```text
<!-- feedbackops:approved -->
```

Files without the marker are excluded. Paragraphs form retrievable chunks. TF-IDF and cosine similarity select up to three relevant excerpts. This is a lightweight sparse RAG implementation with no embedding download or separate vector database. The index refreshes when file contents change. Each generation saves source names, relevance scores, policy checksums and the context used. Support can inspect them in the generation details expander. Empty retrieval produces no invented policy.

## Classifier evaluation and retraining

```powershell
.\.venv\Scripts\python.exe -m training.data_quality
.\.venv\Scripts\python.exe -m training.compare
.\.venv\Scripts\python.exe -m training.evaluate
```

The comparison fits TF-IDF inside each training-only cross-validation fold. It compares Logistic Regression with a calibrated Linear SVM. Calibration provides predict_proba so the existing confidence and review workflow remains compatible. Five-fold cross-validation uses the original 600 training rows. The 150 saved holdout rows remain excluded from all fitting. Per-class scores, confusion matrices and timing go to reports/model_comparison.json. Synthetic template overlap limits the strength of these scores. Equal results do not demonstrate an improvement.

Verify ticket categories and separately approve examples for training in Manage complaints. Choose an algorithm deliberately.

```powershell
.\.venv\Scripts\python.exe -m training.retrain --algorithm logistic
.\.venv\Scripts\python.exe -m training.retrain --algorithm linear_svm
```

Review the generated candidate report. Stop Streamlit before promotion or rollback, then restart it afterward.

```powershell
.\.venv\Scripts\python.exe -m training.retrain --promote "CANDIDATE_VERSION"
.\.venv\Scripts\python.exe -m training.registry --rollback "ARCHIVED_VERSION" --reason "Restore the reviewed previous version"
```

Promotion rechecks the dataset, model identity, test set and performance. The existing registry preserves paired model/report archives, integrity checks, activation locking, interrupted-switch recovery and event logs. Baseline training refuses to overwrite an existing active model.

## Interface

The redesigned entry page has a separate customer/staff account selector and a focused sign-in panel. The customer home has three live counters, recent complaint cards and public activity from recent tickets. The guided submission form groups contact details, order details and the complaint. Display references are shortened for readability; database IDs and CSV exports retain the full reference. Ambiguous short references require choosing an owned order.

The customer support assistant is a conversation view for saved complaints. Customers can send follow-up messages and read published support replies. It never publishes an unreviewed AI answer. Staff use a separate inbox and a two-column AI draft/review workspace. Generating, saving and publishing remain distinct actions.

Reusable components live in ui/components.py, navigation in ui/shell.py, customer screens in ui/portal.py and the guided form in ui/submission.py. Inter is served locally from static/fonts under its included SIL Open Font License; fonts need no external request. Streamlit 1.65 or later is required for the native controls used by this interface. Static serving exposes only the static asset directory.

The sidebar separates customer and staff workflows. Appearance switches between light and dark themes for the current session. Shared theme tokens style the forms, chat bubbles, metric cards, alerts and page layout. Charts use actual ticket records and saved evaluation reports. Empty states explain the next available action. Ticket filters, status transitions, draft revisions and ownership checks remain connected to their original services.

On smaller screens, the sign-in form uses the available width. Status and priority colours help identify work in the ticket tables. The AI health page separates saved measurements by model and prompt so earlier experiments remain distinguishable from current attempts.

## Project modules

| Area | Files |
| --- | --- |
| Application routing | app.py |
| SQLite and access rules | backend/database.py, auth.py, customer_workflow.py, support.py |
| Ticket submission and prediction | backend/tickets.py, classifier.py |
| Local inference | backend/ollama_client.py, genai.py |
| Context and draft lifecycle | backend/genai_service.py |
| Policy retrieval and masking | backend/rag.py, data/policies/ |
| Training and lifecycle | training/train.py, compare.py, retrain.py, registry.py |
| Shared presentation | ui/theme.py, charts.py, style.py |
| Role-specific screens | ui/auth.py, customer.py, support.py, genai.py, monitoring.py, mlops.py, model_lab.py |

## Tests and GitHub

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary databases and controlled inference doubles. They cover role access, submission, review, publication, resolution, reopening, data checks and model lifecycle. The upgrade adds checks for policy approval, source hashes, context isolation, stale drafts, grounding and calibrated SVM compatibility. The real-model smoke check is separate so CI remains lightweight and offline.

The existing .github/workflows/ci.yml continues running data checks, reproducible baseline training, tests and evaluation. It installs Plotly from requirements.txt. No language model is downloaded in CI. Commit source and approved policy files, and exclude database backups, raw private generations, downloaded runtimes and model weights. Review policy files before sharing them. A successful local test run and a successful remote GitHub run are separate evidence.
