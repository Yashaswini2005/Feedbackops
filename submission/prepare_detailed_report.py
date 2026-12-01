"""Prepare the current report narrative without replacing the historical report."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'submission/report_source.md').read_text(encoding='utf-8')

def section(start, end, replacement):
    global source
    left, right = source.index(start), source.index(end)
    source = source[:left] + replacement.strip() + '\n\n' + source[right:]

source = source.replace('The welcome page offers Sign in and Create account.', 'The welcome page first asks whether the user is a Customer or Support staff member. Its explanation and sign-in heading change with that choice. Customer mode offers Sign in and Create account; support mode offers only staff sign-in. Authentication checks the saved account role and gives corrective guidance if the chosen role is wrong. Selecting Support staff does not grant support permissions.')
source = source.replace('Support pages cover Support home, Manage complaints, AI and service health, Test and improve AI, Help and answers, and My account.', 'Support pages cover Support home, Manage complaints, AI and service health, Test and improve AI, MLOps Control Center, Help and answers, and My account.')
source = source.replace('Automated interaction checks passed; final pixel-level title positioning and narrow-screen appearance still require manual browser confirmation.', 'On 1 November 2026, actual browser inspection confirmed the full title and role choices at the normal desktop viewport and a 615 by 556 narrow viewport. Promotional content is hidden below the 700-pixel breakpoint so the sign-in form is easier to reach. Saved screenshots are included in Appendix D.')
source = source.replace('An operational rollback procedure would require deliberate artifact restoration and reevaluation.', 'The November extension implements an explicit validated rollback command and a history view, described below.')
source = source.replace('Archived artifacts preserve earlier model files, but the interface does not provide a one-click rollback button.', 'Archived artifacts preserve earlier model files. The interface displays validated archive choices and the corresponding terminal command rather than activating a model directly from a browser button.')
source = source.replace('The workflow in .github/workflows/ci.yml checks out source, selects Python 3.13, installs lightweight dependencies, trains the classifier, runs tests and evaluates the holdout.', 'The workflow in .github/workflows/ci.yml checks out source, selects Python 3.13, installs lightweight dependencies, gates training on data quality, trains the classifier, runs tests with JUnit output and evaluates the holdout. Its always-run artifact step uploads the data-quality JSON, evaluation JSON and JUnit XML for 14 days.')
source = source.replace('- Add an explicit rollback procedure and broader model lifecycle evidence.', '- Extend the implemented local registry with managed deployment stages, independent validation and tested operational alerting.')
source = source.replace('- Conduct manual browser checks and user testing before making usability claims.', '- Expand the completed desktop and narrow-screen checks into cross-browser accessibility testing and a representative user study.')
source = source.replace('The final automated suite passed 69 tests.', 'The latest complete automated suite passed 86 tests in 169.92 seconds.')
source = source.replace('complete browser usability checks and add production security and operations', 'extend browser checks into a formal user study and add production security and operations')
source = source.replace('Accessed 15 October 2026.', 'Accessed 1 November 2026.')
source = source.replace('https://pydantic.dev/docs/validation/latest/concepts/models/', 'https://docs.pydantic.dev/latest/concepts/models/')
source = source.replace('Local implementation and executed verification records, October 2026.', 'Local implementation and executed verification records, October 2026; November extension and UX verification records are listed below.')
source = source.replace('Its four phases connect customer input', 'Its four phases and subsequent MLOps and usability extensions connect customer input')
source = source.replace('The configured default remains v2, and the experiment does not automatically switch it.', 'The configured default remains v2, and the experiment does not automatically switch it. This is a retained configuration, not a declaration that v2 passed every quality criterion.')
source = source.replace('| FR12 | Provide readable navigation, help and exports | Shared UI and customer/support pages |', '| FR12 | Provide readable navigation, help and exports | Shared UI and customer/support pages |\n| FR13 | Inspect data and block invalid training inputs | Shared data quality gate |\n| FR14 | Compare complaint batches and explain drift signals | Support drift dashboard |\n| FR15 | Inspect model history and restore a validated archive | Local registry and rollback CLI |')
source = source.replace('The app should be stopped before promotion', 'The app should be stopped before promotion')

section('## 13.4 Uncompleted evaluation', '# 14 Results and discussion', '''## 13.4 Browser verification and evaluation limits

Browser inspection was unavailable during the original October work. It became available for the November usability follow-up. The running app was restarted and inspected at the desktop viewport and at 615 by 556 pixels. The full brand title and account choices were visible, and selecting Support staff changed the sign-in heading and removed customer signup. The temporary viewport override was reset after verification. Appendix D contains the actual screenshots.

No load test, penetration test, production deployment test or representative customer usability study was conducted. Screenshots establish observed layout at those sizes, while AppTest establishes the exercised widget behavior; neither proves universal device compatibility or accessibility compliance.''')

insert = '''## 10.5 Easier everyday tasks

The latest customer home explains two main actions: send a complaint and check updates or reply. Complaint fields include order-reference guidance and an example description. Submission feedback asks the user to wait for the receipt instead of submitting repeatedly while generation runs.

My Tickets uses readable headings such as Ticket number, Order reference and Support team. The receipt selector shows the order, issue category, status and ticket identifier. Track Complaint also offers a list of the signed-in customer's complaints, so a user can open an owned record without copying a long ticket number. Manual ticket lookup remains available with the same ownership checks.

Search and filter controls show the result count and provide a clear reset action. Empty states explain how to submit a first complaint or recover from overly restrictive filters. Status guidance tells the customer what happens next, including when support is reviewing or needs more information. Saved feedback is displayed with its rating and comment rather than offering a duplicate submission form for that resolution cycle.

Support home provides shortcuts to complaint management, AI and service health and the MLOps Control Center. The queue displays readable record labels, a result count and a filter reset. Workflow instructions explain that reading a complaint, recording checks, saving changes and publishing a reply are distinct actions. The sidebar identifies the signed-in role and the current workspace.

'''
source = source.replace('# 11 MLOps lifecycle', insert + '# 11 MLOps lifecycle')

extension = '''## 11.6 Data quality dashboard and training gate

The support-only MLOps Control Center has a Data quality tab. Users can inspect the current training dataset, a practice CSV containing errors, or an uploaded CSV. Upload inspection does not replace the training data or approve examples for training. The upload view accepts CSV files below 5 MB. The quality report can be downloaded as JSON.

The shared implementation in backend/data_health.py checks required columns, actual text type, missing text, complaint length from 10 to 4000 characters, the seven exact supported labels, duplicates after normalizing case and whitespace, and representation of every class. Reported issue rows use CSV row numbers including the header. Structural validity does not establish correct labels, representative sampling or absence of private information.

The same checks run through training.data_quality, initial training and candidate preparation. Invalid data blocks training. The saved report for the supplied CSV passed all checks: 750 rows, no invalid text or labels, no normalized duplicate complaints and all seven categories present. Its SHA-256 is da19dda311b4aa2ddc8e74835ff502661ff304bea2f04cd13be1f18316963c39.

## 11.7 Data drift monitoring

The Data drift tab compares the 750-row synthetic reference with recent live tickets or a clearly labeled practice batch. Recent live windows are 30, 50, 100 or 200 tickets. Both batches are classified by the same active pipeline, which prevents a model change from being confused with a change in data when comparing the two distributions. The category chart describes predictions, not verified true labels.

| Signal | Review trigger | Meaning |
| --- | --- | --- |
| Predicted category distribution | Jensen Shannon divergence at least 0.10 | The mix of predicted categories differs |
| Mean complaint length | Absolute relative change at least 40 percent | Typical message length has changed |
| Unfamiliar unigram share | Increase at least 15 percentage points | More analyzed words fall outside the fitted vocabulary |
| Sample sufficiency | At least 30 valid texts in each batch | Smaller batches retain Not enough data status |

Jensen Shannon divergence averages the two distributions' divergence from their midpoint. This implementation uses base-two logarithms, producing a value between zero and one. A zero value means equal predicted category distributions; it does not mean equal text or equal model accuracy. The unfamiliar-word calculation uses the vectorizer analyzer and excludes bigram tokens from its word share.

Review suggested appears when any configured trigger is crossed with enough valid rows. No threshold crossed does not prove accuracy. The thresholds are transparent teaching heuristics, not calibrated statistical tests. A changed data distribution is a reason to inspect fresh labels; it is not proof of concept drift, which concerns a changed relationship between inputs and labels. No automatic retraining or model activation follows a drift signal.

## 11.8 Model history rollback and recovery

Model versions and rollback shows Active, Candidate and Archived versions, recorded accuracy and macro F1, integrity status, and activation events. Operators can choose the live workspace or the isolated demonstration workspace. A live project with no promotions legitimately has no archived releases or rollback events; the interface explains this instead of inventing history.

An explicit terminal rollback restores an archived classifier and its matching evaluation report. The registry validates version names, checks archive file hashes before loading, checks artifact/report identity, dataset checksum and fixed holdout, and records the operator's reason. It archives the outgoing model rather than silently discarding it. Joblib files must still come from trusted local sources; a checksum establishes integrity against a manifest, not trust in whoever supplied the artifact.

The activation lock prevents overlapping switches. A pending activation journal and a pre-activation archive support interrupted-run recovery. Replacing the artifact and evaluation report uses two file replacements; these are not one cross-file atomic transaction. Stop Streamlit before a switch, inspect any pending activation state and follow the documented recovery process before restarting. Do not delete a lock without first checking that no activation process is running.

## 11.9 Isolated lifecycle demonstration

scripts.mlops_demo trains real small classifiers and performs promotion and rollback under reports/mlops_demo. It keeps demonstration artifacts separate from the live classifier and operational ticket database. The recorded demonstration trained baseline tfidf-lr-20261101T071740377042Z-da19dda3 and candidate reviewed-lr-20261101T071742259238Z. The candidate achieved 1.000 synthetic holdout accuracy, was promoted and was then rolled back. The active demonstration version after rollback matched its baseline, and both events were retained.

The live model remained tfidf-lr-20261013T141252414970Z-da19dda3. No live model switch or artificial live ticket insertion was needed to show these features. This separation makes the demonstration reproducible without presenting a practice scenario as observed production activity.

'''
source = source.replace('# 12 Development phases and implementation', extension + '# 12 Development phases and implementation')
source = source.replace('## 12.5 Important source modules', '''## 12.5 November MLOps and usability extensions

The MLOps extension added the shared data gate, visible drift signals, model history, validated rollback, interruption recovery, an isolated lifecycle demonstration, a source export and CI artifacts. Its complete local suite reached 81 tests. The following usability update added account-type selection, clearer everyday workflows and feedback confirmation; the latest full suite reached 86 passing tests. These counts are successive suite sizes and must not be added together.

## 12.6 Important source modules''')
section('## 12.1 Phase 1 foundation', '## 12.6 Important source modules', '''## 12.1 Phase 1 foundation

Phase 1 retained the supplied dataset, trained the classifier and added validation, routing, priority rules, authentication, atomic ticket storage and private receipts. Verification recorded 22 passing tests and 1.000 accuracy and macro F1 on the synthetic holdout.

## 12.2 Phase 2 support lifecycle

Phase 2 added the support queue, controlled statuses, corrections, public and internal history, action evidence, feedback and reopening. Its 35 passing tests included customer and support widget workflows.

## 12.3 Phase 3 local generation

Phase 3 integrated actual local generation, versioned prompts, output validation, failure persistence and reviewed publication. Its suite reached 56 tests. Real smoke checks also exposed semantic errors in accepted outputs.

## 12.4 Phase 4 integration and MLOps

Phase 4 added registration, password changes, replies, monitoring, reviewed labels, prompt comparison, candidate training, promotion and CI configuration. It recorded 69 passing tests and documented the improved interface and MLOps process.

## 12.5 November extensions

Data quality, drift, model history, rollback, recovery, isolated demonstration and source export brought the local suite to 81 tests. The role-choice and daily-workflow update brought it to 86. These are successive suite sizes, not additive counts.''')
source = source.replace('| training/prompt_regression.py and retrain.py | Prompt experiments and candidate lifecycle |', '| training/prompt_regression.py and retrain.py | Prompt experiments and candidate lifecycle |\n| backend/data_health.py and training/data_quality.py | Shared data validation and descriptive drift signals |\n| training/registry.py and scripts/mlops_demo.py | Version history, activation, rollback, recovery and isolated demo |\n| ui/mlops.py and scripts/export_github.py | MLOps dashboard and source-only export |')
source = source.replace('\n| ui/mlops.py and scripts/export_github.py | MLOps dashboard and source-only export |', '')
source = source.replace('| Later focused UI recheck | 3 | 17.72 seconds |', '| Later focused UI recheck | 3 | 17.72 seconds |\n| MLOps extension full local suite | 81 | 148.69 seconds |\n| Final exported-checkout suite | 81 | 108.37 seconds |\n| Latest UX full local suite | 86 | 169.92 seconds |')
source = source.replace('## 13.3 Recorded execution results', '''## 13.3 Recorded execution results''')
source = source.replace('The three focused checks are a subset, not three additional tests.', 'The latest suite includes role mismatches in both directions, successful login after choosing the correct role, blank fields, customer-only signup, filter clearing, owned-ticket selection and saved-feedback behavior across resolution cycles. Extension tests also cover corrupt archives, invalid version paths, mismatched holdouts, failed paired replacement and interrupted-run recovery. The three focused checks are a subset, not three additional tests.')
source = source.replace('## 14.4 Overall interpretation', '''## 14.4 Data quality and drift demonstration results

The supplied dataset passed the shared quality gate. A similar 42-row practice drift batch crossed no threshold: category divergence was approximately 0.0000290, mean text length changed by +1.95 percent and unfamiliar word share increased by +0.086 percentage points. The deliberately changed 40-row batch produced Review suggested, with divergence 0.687680 and an unfamiliar word increase of +88.47 percentage points.

These comparisons show that the implemented signals distinguish the prepared scenarios. They do not establish detection sensitivity on live data, a false-alarm rate or classifier accuracy on the changed batch. Practice batches are never inserted into the operational ticket table.

## 14.5 Overall interpretation''')
source = source.replace('# 8 Generative AI integration', '''## 7.5 Evaluation measures

Accuracy is the number of correct category predictions divided by all evaluated examples. For one category, precision is true positives divided by true positives plus false positives; recall is true positives divided by true positives plus false negatives. F1 is twice precision times recall divided by their sum. Macro F1 averages category F1 scores equally, while weighted F1 weights them by category support. The confusion matrix exposes which categories are confused. These measures require known labels; a confidence score or drift chart cannot replace them.

# 8 Generative AI integration''')
source = source.replace('## 15.4 Records and backups', '''## 15.4 MLOps operating commands

For a read-only data check and history inspection, run:

```powershell
.\\.venv\\Scripts\\python.exe -m training.data_quality
.\\.venv\\Scripts\\python.exe -m training.registry
```

For the separate professor demonstration, run:

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.mlops_demo
```

The live registry rollback command requires a version actually listed as a validated archive and an explanatory reason. The following is command syntax, not a request to change the live model:

```powershell
.\\.venv\\Scripts\\python.exe -m training.registry --rollback "ARCHIVED_VERSION" --reason "Restore a previously reviewed model"
```

Stop the app first and restart it afterward. A model activation with a pending journal requires inspection and the documented recovery procedure in MLOPS_TEACHER_GUIDE.md. Initial training refuses to overwrite an existing active model. Ordinary startup does not require training again.

## 15.5 Records and backups''')
source = source.replace('Open http://127.0.0.1:8501.', 'Open http://127.0.0.1:8501. Choose Customer or Support staff to match the account before entering its email and password.')
source = source.replace('# 16 Limitations future work and conclusion', '''## 15.6 GitHub source publication and workflow

The source export script prepares an explicitly selected file set in a new folder outside the running project. It refuses to overwrite an existing destination. The earlier FeedbackOps_GitHub folder is a separate copy and does not automatically receive subsequent UX or report changes. For a current snapshot, choose a new destination and review its contents. The report itself is not in the export allowlist and must be added deliberately if required for submission.

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.export_github --destination "..\\FeedbackOps_GitHub_Current"
```

The export includes code, tests, lightweight requirements, prompts, synthetic data, selected evaluation evidence and the root .github/workflows directory. It excludes the environment, live database, language-model binaries, credentials, runtime logs and isolated demo workspace. Review file contents before publishing; an allowlist does not scan secrets inside files.

Create an empty repository on GitHub and run these commands from the exported folder, after replacing the username with your own. Check the staged files before committing. Use your own repository identity if Git requests it.

```powershell
cd "..\\FeedbackOps_GitHub_Current"
git init
git branch -M main
git status --short
git add .
git diff --cached --stat
git commit -m "Add FeedbackOps application and MLOps checks"
git remote add origin https://github.com/YOUR-USERNAME/FeedbackOps.git
git push -u origin main
```

The repository root must contain app.py and .github/workflows/ci.yml. Check GitHub's Actions tab for the run associated with the pushed commit. Inspect the data gate, tests and evaluation jobs and download the uploaded evidence. A configured workflow and a local test pass are not a successful hosted Actions run. No push or remote run was performed during this report preparation. Complete GitHub authentication through the credential manager rather than putting credentials into source or remote URLs. An existing remote or unexpected history requires inspection, not a force push.

# 16 Limitations future work and conclusion''')
source = source.replace('# Appendix A Demonstration script', '''[10] FeedbackOps November evidence. reports/mlops_extension_verification.md, reports/data_quality.json and reports/user_experience_verification.md. Recorded data checks, isolated lifecycle results, automated tests and browser verification, 1 November 2026.

[11] FeedbackOps operating guides. MLOPS_TEACHER_GUIDE.md and docs/user_guide.md. Role selection, daily workflows, professor demonstration and source publication instructions.

# Appendix A Demonstration script''')
source = source.replace('| 0 to 1 minute | Show welcome page and sign in | One app, different role permissions |', '| 0 to 1 minute | Show account-type choices and choose Customer | One app, different saved role permissions |')
source = source.replace('## A3 Evidence to capture', '''## A3 Additional MLOps demonstration

Allow another five minutes for the November additions. Show the valid training dataset and the blocked practice CSV. Explain the issue rows and download the quality JSON. Compare the similar and changed practice drift batches, pointing out that they do not create live tickets. If recent live tickets are below 30, explain the Not enough data result rather than presenting an accuracy estimate.

Run the isolated lifecycle script before class, then select Isolated demonstration under Model versions and rollback. Point to the candidate, archive and promotion/rollback events. Explain that rollback restores the model and its matching evaluation report, while existing tickets keep their original prediction versions. Show the latest test evidence. If a real GitHub Actions run has subsequently completed, show its commit and artifacts; otherwise explain the prepared workflow accurately.

## A4 Evidence to capture''')
source = source.replace('Capture the full welcome title, complaint form, receipt, customer tracking, support action history, reviewed published response, resolved or reopened status, AI and service health, and prompt comparison. Also capture the final test output. Screenshots are to be taken from the final running app; this report does not substitute mock screenshots for executed steps.', 'Capture the complaint receipt, reviewed response, resolution or reopening, quality and drift results, model events and test output. Use actual screens and label simulated outcomes clearly.')
source = source.replace('It includes reproducible data splitting, saved versions and checksums, prediction records, verified labels, monitoring, prompt comparison, approved-example retraining and explicit candidate promotion.', 'It includes a shared data quality gate, reproducible data splitting, saved versions and checksums, prediction records, verified labels, monitoring, descriptive drift signals, prompt comparison, approved-example retraining, explicit promotion, validated rollback and an isolated lifecycle demonstration.')
source += '''

# Appendix D Verified interface screenshots

## D1 Customer welcome page

{{customer_screenshot}}

Figure 2 shows the actual customer welcome page after the November update. The account choice appears before the form, and the complete app title is visible. The capture shows the top viewport; fields below it remain reachable by scrolling.

## D2 Support welcome page

{{support_screenshot}}

Figure 3 shows Support staff selected. The instructions and sign-in heading refer to the support workspace and public customer registration is absent.

## D3 Narrow screen welcome page

{{mobile_screenshot}}

Figure 4 records the 615 by 556 viewport check. The full brand and the two role choices remain visible. Promotional content is hidden on this layout; sign-in fields are further down the page. This single viewport check does not establish support for all devices.
'''

# Plain heading text remains readable in Word and avoids punctuation-heavy titles.
source = re.sub(r'^(#{1,2}) (\d+)\.(\d+) ', r'\1 \2 \3 ', source, flags=re.M)
source = re.sub(r'^(#{1,2} [^\n]+)$', lambda m: m[0].replace('-', ' '), source, flags=re.M)
front = '''# FeedbackOps Detailed Project Report

E Commerce Customer Feedback Management Using Generative AI and MLOps

Report date: 1 November 2026

This report explains the current local FeedbackOps application for academic assessment. It covers the complaint lifecycle, design, data, classifier, local generation, access controls, user experience, MLOps operations, executed evaluation and demonstration. The application integrates these functions in one Streamlit service. Results establish the implemented workflows and synthetic baseline; they do not establish production readiness or real-world accuracy.

The report includes the original four phases and the November data quality, drift, model rollback and usability extensions. The latest recorded full suite passed 86 tests. The original October report remains available as a historical document under submission.

'''
source = source.replace('{{architecture}}', '![Application architecture](reports/project_architecture.png)')
for marker, filename in [('customer_screenshot','signin_preview.png'), ('support_screenshot','support_signin_preview.png'), ('mobile_screenshot','signin_mobile_preview.png')]:
    source = source.replace('{{'+marker+'}}', f'![{marker.replace("_", " ")}](reports/{filename})')
(ROOT / 'FeedbackOps_Detailed_Project_Report.md').write_text(front + source, encoding='utf-8')
print('Prepared current report narrative', len((front+source).split()), 'words')
