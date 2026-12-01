# Local upgrade verification

Verified on 16 November 2026 using this Windows computer and Python 3.13.14.

## Implemented application changes

The existing application now uses Qwen3-1.7B through the local Ollama runtime. The installed model digest is `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`.

Separate extraction and reply prompts use structured JSON output, task examples, ticket context and retrieved approved policy excerpts. Model replies remain drafts until staff save and approve them. A bounded correction can retry a rejected task once. Support can inspect every initial output, rejection reason and corrected output. Model, prompt, schema, adapter and policy identities are recorded.

The local RAG index uses Markdown policy paragraphs, TF-IDF and cosine similarity. Only explicitly approved files enter retrieval. The included document describes actual application operating rules. Business-specific refund windows and eligibility rules require owner-supplied policies.

The interface has shared light/dark theme tokens, role-specific navigation, actual dashboard metrics, expandable filters, separate complaint queue and ticket workspace tabs, coloured status/priority cells, chat-style response review and revision, and interactive Plotly charts. AI monitoring separates results by model and prompt so historical SmolLM2 records remain distinguishable from Qwen attempts.

Browser inspection covered the actual welcome screen in light and dark modes, a 760-pixel responsive width with no horizontal overflow, and the staff queue and response-assistant screens in an isolated workspace. The responsive sign-in form fills the available width. The temporary preview server and downloaded installer files are removed after verification.

## Software checks

The final complete regression run passed **94 tests in 121.20 seconds**. It covers ticket submission, ownership, staff review, publication, resolution, reopening, feedback, data quality, drift, approved retraining, promotion, rollback, interrupted activation recovery, source export and UI flows.

New regression coverage includes approved policy retrieval, policy checksums, masking, unsupported output references, ticket-scoped context, stale draft publication, bounded correction traces, conversational revision, calibrated SVM prediction compatibility and an actual isolated SVM promotion/rollback cycle.

JUnit evidence is saved privately in `tmp/upgrade/verified-tests.xml`. Test inference doubles are explicitly separate from the genuine model checks below. The existing GitHub Actions workflow remains configured for offline tests and baseline evaluation. No remote GitHub run was performed for this upgrade.

## Real local-model checks

`python -m scripts.check_ai` ran three synthetic complaints against the downloaded Qwen model. All three completed extraction and response validation. Saved paired-task durations were **16.10 seconds**, **26.96 seconds** and **12.58 seconds**. One case required a corrective response call. The full outputs, source contexts, model digest, prompt checksum and correction traces are in `reports/qwen_live_check.json`.

The checks include duplicate charges with a literal amount, a damaged item with delivery status, and a missing parcel where the customer has already confirmed the address. These are small smoke checks and require staff assessment of usefulness. They do not establish general response accuracy.

A separate genuine-model integration check used its own database and synthetic accounts. It submitted a complaint, classified it, retrieved policies, generated and validated a reply, saved a staff-reviewed draft, published it explicitly, recorded a simulated support outcome, resolved the ticket and accepted customer feedback to close it. Cross-account access was rejected. The recorded result is in `reports/local_upgrade_e2e.json`. This run recorded an initial repeated-reference question, its rejection and the corrected response before publication.

## Classifier comparison

The existing 600-row training portion and 150-row fixed holdout remain intact. Five-fold cross-validation within the training portion compared Logistic Regression with a calibrated Linear SVM. Both recorded CV macro F1 of **1.000**, holdout accuracy of **1.000** and holdout macro F1 of **1.000**. Calibration preserves the probability interface used by confidence monitoring and human review.

The character-similarity diagnostic found **19 of 150** holdout texts above a similarity threshold of 0.85 to a training example. This is a template-overlap review signal. It reinforces the need for independently reviewed real complaints before making generalisation claims. The comparison provides per-class scores, confusion matrices and timing in `reports/model_comparison.json`.

Equal benchmark results provide no evidence of improved classifier accuracy. The active Logistic Regression artifact remains in place. Staff can deliberately choose Linear SVM when training an approved-example candidate and review its results before promotion.

## Data preservation

A SQLite backup was made before the upgrade at `tmp/upgrade/before-upgrade.db`. Every original row was compared after migration. Counts remained 2 accounts, 5 tickets, 5 predictions, 16 ticket updates, 3 support actions and 8 generation records. Existing empty correction, feedback and verified-label tables remain empty. Original password hashes and stored values are preserved.

The migration adds a context evidence table and a validation-trace column. Existing generation traces start empty. SQLite integrity checks passed. The active classifier and evaluation report retain their original SHA-256 hashes. Genuine test generations and simulated resolution actions used isolated databases and did not add live customer activity.

## Local execution

### Frontend redesign verification — 20 November 2026

The complete offline regression suite passed: **97 tests**, in 249.63 seconds. Ticket reference searches remain scoped to the signed-in customer, including ambiguous display-reference handling. New tests cover real customer follow-up messages, refund-form routing and opening a selected staff ticket. Existing submission, staff approval, resolution, reopening, monitoring and model lifecycle tests remain in the suite.

Browser checks used a separate local preview database with clearly synthetic customer/staff accounts and three complaints. The customer home displayed the actual 3/2/1 total/in-progress/resolved counts from that database. Customer conversation controls, staff inbox routing and the two-column response workspace were checked. A fresh local Qwen3 attempt completed with extraction and response status `success`. No test AI reply was published to the live database.

The original live rows and active model/report hashes were checked again and remain preserved. Both the application health endpoint and locally served Inter font returned HTTP 200. The interface uses Streamlit 1.65 native controls, local font assets and shared components; no new paid services or external dashboard data are used.

After the final navigation changes, the nine frontend workflow tests passed again in 60.24 seconds. Browser inspection covered light/dark appearance and the narrow responsive breakpoint. The active staff review tab now remains selected across draft actions. Minor CSS adjustments improved section-heading hierarchy, compact topbar controls and dark expander headers.

Ollama is installed from its official Windows distribution, whose Authenticode signature was valid for Ollama Inc. The downloaded Qwen model passed Ollama's digest verification. The application adapter accepts loopback inference, bypasses proxies, refuses redirects and rejects hosted model entries. Plotly is installed in the existing project environment.

Follow `docs/local_upgrade.md` for installation, exact Windows commands, policies, model checks, approved retraining and rollback. The app remains a local support system with explicit human review of AI output and recorded support decisions.
