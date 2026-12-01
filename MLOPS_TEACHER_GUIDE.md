# FeedbackOps MLOps demonstration and GitHub guide

Updated **1 November 2026**. Read this guide from the FeedbackOps project folder.
This is the companion to the original project report, which describes the earlier
four phases. The three features described here extend that implementation.

## 1 What to tell your professor

> FeedbackOps combines a customer support application with an ML model lifecycle.
> It checks data before training, monitors changes in incoming complaints, stores
> model versions, evaluates candidates and can restore a previous model. It also
> uses local Generative AI for drafts that support staff review. My GitHub workflow
> checks the data, trains a small model, runs tests and saves evaluation evidence.

Say **configured workflow** until you have an actual successful GitHub Actions run
to show. Local tests and remote CI are different evidence. There is no paid model
API, cloud deployment or automatic payment/refund execution in this project.

| Feature | Where to show it | MLOps concept |
| --- | --- | --- |
| Data quality dashboard | Support → MLOps Control Center → Data quality | Validate inputs before model training |
| Data drift monitoring | MLOps Control Center → Data drift | Watch changes in the data the model receives |
| Model version history and rollback | MLOps Control Center → Model versions & rollback | Track releases and restore a previous artifact |
| Existing performance monitoring | AI & service health | Measure predictions, generation and service activity |
| Existing reviewed retraining | Test & improve AI | Improve from approved labels and evaluate candidates |
| GitHub Actions | Your repository → Actions | Repeat checks automatically after a push |

These features are support-only. Customers continue using the normal complaint
portal. The project uses Python, SQLite, Pandas, scikit-learn and Streamlit.

## 2 Start the application

Open VS Code and open the FeedbackOps folder. In PowerShell:

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open **http://127.0.0.1:8501/**. Choose **Support staff** on the welcome page, then sign in with your support email and password.
Select **MLOps Control Center** in the sidebar.

If an old app is running, stop it with **Ctrl+C** in its terminal before starting
again. A browser refresh may not reload every imported Python module. Restarting
also clears the cached classifier after a model change. Existing installations
do not need to retrain the original baseline at every launch.

If you need a new support account:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_support
```

Choose a unique Support ID and email. A UNIQUE constraint error means an identifier
or email already exists; it is not a request to delete the database. Account
passwords are not included in this guide or in the source export.

## 3 Prepare an isolated lifecycle demonstration

Run this once before class:

```powershell
.\.venv\Scripts\python.exe -m scripts.mlops_demo
```

This performs **real classifier training**, trains an approved-example candidate,
promotes it and rolls back to its original baseline. All operations take place in
**reports/mlops_demo/** with their own model, reports and demo SQLite database.
It does not replace **models/classifier.joblib** or insert live tickets.
The sample accounts and reviewed label are explicitly seeded demonstration records,
not real customer actions. The demo does not run the language model.

The summary records the baseline ID, candidate ID and ID active after rollback.
The final ID should equal the baseline ID. It also records promotion and rollback
events with timestamps and reasons. Subsequent executions show the saved completed
summary rather than silently adding more training runs.

In the app, select **Model versions & rollback → Isolated demonstration**. You can
now show actual local artifacts and event history without changing the live model.
The page labels this workspace as a demonstration. Do not present it as live activity.

## 4 Demonstrate data quality

### Step A Show valid training data

Select **Data quality → Current training dataset**.

Expected result for the supplied CSV: 750 rows and **Ready for training**. Show the
counts and seven-category chart. The backend checks:

- Required columns: complaint_text and issue_category.
- Complaint values must be strings with 10 to 4000 characters after trimming.
- Labels must exactly match Payment, Delivery, Refund, Account, Product, Return or General.
- Repeated complaint text is detected after lowercasing and normalising whitespace.
- Every supported category must have at least one example.
- An empty dataset is blocked.

Explain: **A model cannot become reliable simply by training on broken data. We
check obvious problems before fitting it.** A pass does not prove every label is
correct or that the data represents real customers.

### Step B Show a failing practice dataset

Select **Practice dataset with errors**. The included file is
**data/demo/quality_errors.csv**. It contains a repeated complaint, a missing
complaint, an overly short complaint, an unknown label and a missing label. It
also lacks several categories. The dashboard should show **Training blocked**
and row-level problems. CSV row numbers include the header as row 1.

This practice file is separate from the real training CSV. The upload option is
also inspection-only; it never replaces the dataset or enters retraining. Use
**Download data quality report** to save JSON evidence.

### Step C Show the real training gate

```powershell
.\.venv\Scripts\python.exe -m training.data_quality
```

The command writes **reports/data_quality.json** and exits successfully only if
the checks pass. To demonstrate failure without changing training data:

```powershell
.\.venv\Scripts\python.exe -m training.data_quality --data data/demo/quality_errors.csv --output reports/demo_quality_failure.json
```

The second command is expected to exit with a nonzero status and print BLOCKED.
That is an intentional demonstration, not a broken project. Initial training and
candidate preparation also enforce the quality gate. The ordinary baseline CLI
refuses to overwrite an existing active model; use the reviewed candidate workflow.

## 5 Demonstrate data drift

Drift means **the incoming data has changed compared with a reference**. It is a
reason to investigate. It does not automatically prove the classifier is wrong.

Open **Data drift** and show these three choices:

1. **Recent live tickets.** Reads the newest 30, 50, 100 or 200 tickets from SQLite.
   It never inserts examples. With fewer than 30 valid complaints it reports
   **Not enough data**, rather than inventing a reassuring score.
2. **Practice batch similar to training.** Uses 42 synthetic texts sampled across
   all seven classes. It should show **No threshold crossed** with the current
   baseline. This is expected similarity, not independent accuracy evidence.
3. **Practice batch with changed language.** Uses 40 deliberately unfamiliar
   synthetic complaints. It should show **Review suggested**. This is a labeled
   teaching scenario rather than a claim about live users.

Both the reference and recent batch are classified using the same active model.
The reference is the full supplied synthetic CSV; the vectorizer remains fitted
only on its original training split. No fitting occurs during this comparison.
The chart compares **predicted category distributions**, not ground-truth labels.

| Signal | Meaning | Demonstration review threshold |
| --- | --- | --- |
| Category mix difference | Jensen–Shannon divergence between predicted distributions | At least 0.10 |
| Mean text length change | Relative change in average character length | Absolute change at least 40 percent |
| Unfamiliar word increase | Increase in tokens absent from the fitted TF-IDF vocabulary | At least 15 percentage points |

Jensen–Shannon divergence here is measured in bits and ranges from 0 to 1. A score
of 0 means identical distributions. A percentage-point change is an absolute
difference between two percentages. For example, 10% to 30% is +20 percentage points.

These thresholds are simple teaching heuristics, not calibrated significance
tests. No statistical certainty is claimed. The unfamiliar-word measure uses the
vectorizer's tokenisation and is limited for some languages and symbols. Invalid
texts are excluded and counted in the downloadable report. No alert is issued
until both batches have at least 30 valid texts, though descriptive values may
still be visible for smaller nonempty batches.

What to say: **If input changes, I review actual complaints and verified accuracy.
I do not automatically retrain or deploy a new model just because one chart changed.**

## 6 Demonstrate model version history and rollback

Open **Model versions & rollback**. The live view reads actual active, archived and
candidate reports. Empty history is shown honestly. An archive does not appear
until a model has actually been replaced. Use the isolated workspace to show the
already prepared demonstration.

The same version can appear as both Active and Archived because an archive is a
preserved copy; a candidate directory also remains after that candidate was used.
The event log explains the order of actual switches. The table's synthetic scores
do not establish real-world model quality.

Rollback means restoring a previously archived **classifier and matching evaluation
report** together. The new lifecycle code:

1. Validates model/report versions, dataset identity and fixed holdout agreement.
2. Checks archived file hashes before loading an archived model.
3. Archives the current artifact and report with a manifest of checksums.
4. Uses a local activation lock to reject concurrent model switches.
5. Stages each file replacement and restores the prior pair if an ordinary write fails.
6. Records action, old version, restored version, UTC timestamp and reason.
7. Leaves a pending marker if a process is interrupted, so a human can inspect recovery.

Checksums detect accidental changes; they are not digital signatures or protection
against a person who can edit both a manifest and its files. Load only trusted
local Joblib artifacts. The two file replacements are not one filesystem-wide
atomic operation. Stopping the application before activation is required.

### Live commands only when you intentionally want to change the active model

First review and approve suitable ticket categories under **Manage complaints**.
Then create a candidate:

```powershell
.\.venv\Scripts\python.exe -m training.retrain
```

Inspect its results in **Test & improve AI**. Promotion requires nonregressing
accuracy and macro F1 on the same fixed synthetic holdout. A baseline of 1.000
leaves little room for improvement on that benchmark; eligibility is not proof
of improvement on real data.

Stop Streamlit with Ctrl+C. Replace the placeholder with the real candidate ID:

```powershell
.\.venv\Scripts\python.exe -m training.retrain --promote "CANDIDATE_VERSION"
.\.venv\Scripts\python.exe -m training.registry
```

To restore a real archived version, use its exact ID from the history table:

```powershell
.\.venv\Scripts\python.exe -m training.registry --rollback "ARCHIVED_VERSION" --reason "Restore previous model after reviewing results"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The reason must contain at least five characters. Restarting clears the cached
classifier. Rollback does not delete tickets, rewrite old predictions, retrain a
model or revert SQLite data. Original prediction versions remain an audit trail.

### Interrupted activation recovery

An interrupted process can leave **models/model_activation_pending.json** and a
lock. Stop the app and confirm in Task Manager that the activation process named
in **models/.model_activation.lock** is no longer running. Do not remove a lock
belonging to a running operation. If it is stale, remove that specific lock file,
then run:

```powershell
.\.venv\Scripts\python.exe -m training.registry --recover --reason "Recover after an interrupted model activation"
```

Recovery restores the previous archive recorded in the journal and records a
recovery event. Keep the original files for investigation if any checksum fails.
This is a recovery procedure, not an invitation to bypass failed integrity checks.

## 7 A fifteen minute professor demonstration

| Time | Action | Explain |
| --- | --- | --- |
| 0–2 minutes | Customer submits one synthetic complaint | Input validation, classification, routing and persistence |
| 2–4 minutes | Support starts review and inspects a draft | Human review and separation of generation from resolution |
| 4–6 minutes | Show valid and invalid data quality views | Data validation before training |
| 6–8 minutes | Switch between live, similar and changed drift batches | Minimum sample rule and descriptive change detection |
| 8–11 minutes | Show isolated model history and event log | Real training, promotion, preserved versions and rollback |
| 11–13 minutes | Show verified metrics and prompt comparison | Accuracy needs labels; valid JSON is not factual accuracy |
| 13–15 minutes | Show test result and actual GitHub Actions run if available | Reproducibility and CI evidence |

Prepare the isolated demo and optional language-model files before class. CPU
generation can take time. Do not download model weights or depend on a long prompt
experiment during a short presentation. Do not invent a live accuracy number when
no verified labels exist. Use the practice batches rather than inserting dozens of
artificial tickets into the live database to make the drift dashboard look active.

Take screenshots of the clean data result, blocked practice data, similar and
changed batches, isolated version table, promotion/rollback events, test output
and the real Actions run after you have completed it.

## 8 Run local verification

```powershell
.\.venv\Scripts\python.exe -m training.data_quality
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/junit.xml
.\.venv\Scripts\python.exe -m training.evaluate
```

See **reports/mlops_extension_verification.md** for actual executed results. Tests
use temporary databases and controlled GenAI substitutes. They do not download
weights or prove real-model response quality. The isolated lifecycle script runs
the actual small scikit-learn pipeline. The recorded prompt experiment remains a
separate real-model study; it does not need to be repeated for these additions.

## 9 Prepare a standalone GitHub repository

Your current **New project** parent folder already has a Git repository and another
project. The recommended path below prepares only FeedbackOps in a new folder,
so you do not accidentally publish that other project or the local database.

### A Create a source export

A source-only copy was prepared during this update at **New project/FeedbackOps_GitHub**.
If that folder is present, inspect it and continue with step B. To prepare a fresh
copy when the destination does not yet exist, run from the original FeedbackOps terminal:

```powershell
.\.venv\Scripts\python.exe -m scripts.export_github
```

This creates **New project/FeedbackOps_GitHub** using an explicit file list. It
includes code, tests, guides, the synthetic data, prompts, selected synthetic
evaluation evidence and the workflow. It excludes .venv, databases, local model
binaries, credentials, runtime logs, the isolated demo workspace and document QA
images. The original project is not moved or modified. This is a separate copy,
not a permanently synchronised checkout.

If that export folder already exists, the command refuses to overwrite it. Choose
a new folder name with **--destination**, or continue working in your existing
export after intentionally copying reviewed changes there. Review exported file
contents before publication; an allowlist is not a secret-scanning service.

### B Create an empty repository on GitHub

On GitHub, create a repository named **FeedbackOps**. Choose visibility according
to your college requirements. For these first-push instructions, leave the
repository empty: do not initialise a separate README, license or .gitignore there.
Copy its HTTPS URL. Replace **YOUR-USERNAME** in the command below with your actual
GitHub username.

### C Initialise the exported folder and push

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps_GitHub"
git init
git branch -M main
git status --short
git add .
git diff --cached --stat
git commit -m "Add FeedbackOps application and MLOps lifecycle checks"
git remote add origin https://github.com/YOUR-USERNAME/FeedbackOps.git
git push -u origin main
```

Run **git rev-parse --show-toplevel** if you are unsure which repository is active.
After git init, it should point to FeedbackOps_GitHub. If Git requests an identity,
configure your own name and email in this repository before committing:

```powershell
git config user.name "Your Name"
git config user.email "your-github-email@example.com"
```

GitHub authentication is separate from the app login. Complete your Git credential
manager/browser sign-in when prompted. Do not put passwords or tokens in source
files or the remote URL. If origin already exists, inspect it with **git remote -v**
before changing it. Do not use a force push to resolve an unexpected remote history.

### D Updating later

Work in the GitHub checkout or deliberately copy reviewed source changes from the
original app folder into it. Then:

```powershell
git status --short
git add app.py backend ui training scripts tests data/demo docs .github README.md MLOPS_TEACHER_GUIDE.md .gitignore
git diff --cached --stat
git commit -m "Improve FeedbackOps MLOps features"
git push
```

Only stage files you intend to publish. The original app's database is local and
is not part of the source export. The original 27-page Word report remains under
submission in your original project; copy a reviewed report separately if your
college wants it in the repository.

## 10 What the GitHub workflow does

The file **.github/workflows/ci.yml** must be at your GitHub repository root. The
export places it there. Leaving it nested under a FeedbackOps folder in the
existing parent repository will not activate it as a root workflow.

The **FeedbackOps checks** workflow runs on pushes, pull requests and manual
workflow dispatch. Its stages are:

1. Check out source and select Python 3.13.
2. Install requirements.txt without loading the language model.
3. Run the data quality gate; a failure stops later success-dependent steps.
4. Train a new small classifier in the temporary GitHub runner workspace.
5. Run all automated tests and save JUnit XML.
6. Evaluate the fixed synthetic holdout.
7. Upload available data-quality, evaluation and test reports as a 14-day artifact.

After pushing, open **repository → Actions → FeedbackOps checks → latest run**.
Expand each step. A green run is evidence that the workflow succeeded for that
commit. Download **feedbackops-check-results** from its artifacts and inspect
data_quality.json, evaluation.json and junit.xml. If a stage failed before producing
a report, only available files are uploaded. You can use **Run workflow** for a
manual rerun after the workflow is present on the default branch.

The workflow validates code and models; it does **not** deploy Streamlit, promote
your local live model or host your SQLite database. An Actions run trains its own
temporary artifact. The classroom demonstration still runs locally unless you
later choose a separate deployment process. Hosted CI availability depends on
your GitHub account, repository settings and current service limits.

## 11 Common problems

| Symptom | What to check |
| --- | --- |
| MLOps menu missing | Sign in as support and restart the original app server |
| No recent drift data | This is expected below 30 valid tickets; use clearly labeled practice mode |
| No archived versions | No live replacement has happened; show the isolated demo |
| Rollback rejected | Check the version ID, reason, hashes, dataset and matching holdout |
| Activation lock exists | Verify whether an activation is still running; do not delete an active lock |
| Active baseline training refused | Evaluate it or create a candidate; do not overwrite it for ordinary startup |
| GitHub Actions tab shows no workflow | Confirm .github/workflows/ci.yml is at repository root and was pushed |
| Push rejected | Check the destination repository and its existing history; avoid force pushing |
| GitHub test fails | Open the first failing step and inspect logs/artifacts; do not claim a pass |
| Local app unchanged after editing export | The export and original folder are separate copies |

## 12 Short viva answers

**Is data drift the same as low accuracy?** No. Drift measures changes in inputs
or their predicted distribution. Accuracy requires verified labels.

**Does a green data check prove the dataset is good?** It proves the listed
structural checks passed. Correct labeling, coverage, bias and real-world usefulness
need separate review.

**Does rollback retrain the old model?** No. It restores a saved artifact and its
matching report, verifies compatibility and records the switch.

**Why keep the original prediction version?** To explain what model produced a
historical decision even after the active model changes.

**Why not retrain automatically when drift is detected?** The signals are heuristic
and labels may be unavailable or wrong. Review and evaluation must come first.

**Is this a complete enterprise model registry?** No. It is a local, filesystem-based
model history with manifests and an event log, suitable for this academic project.

**What is CI here?** A repeatable workflow checks data, builds the small model,
tests application behavior and evaluates results whenever committed changes run.

**What work has not been claimed?** A public deployment, a remote CI success before
you run it, production security certification, real payment/courier integration,
or statistically calibrated drift detection.

## 13 Evidence log to fill in during your demonstration

| Date | Scenario | Observed result | Evidence filename |
| --- | --- | --- | --- |
| Fill in | Current dataset checks | Fill in | Fill in |
| Fill in | Practice data blocked | Fill in | Fill in |
| Fill in | Similar and changed drift batches | Fill in | Fill in |
| Fill in | Isolated promotion and rollback | Fill in | Fill in |
| Fill in | Full local tests | Fill in | Fill in |
| Fill in | GitHub Actions run for a specific commit | Fill in | Fill in |

Mark a check passed only after observing its actual result.

## Official GitHub references

- [Building and testing Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)
- [Adding locally hosted code to GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [Uploading workflow artifacts](https://github.com/actions/upload-artifact)

These references explain GitHub usage. Application behavior and local experiment
results are described by the implementation and verification report in this folder.
