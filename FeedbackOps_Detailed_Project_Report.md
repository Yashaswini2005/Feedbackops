# FeedbackOps Detailed Project Report

E Commerce Customer Feedback Management Using Generative AI and MLOps

Report date: 1 November 2026

This report explains the current local FeedbackOps application for academic assessment. It covers the complaint lifecycle, design, data, classifier, local generation, access controls, user experience, MLOps operations, executed evaluation and demonstration. The application integrates these functions in one Streamlit service. Results establish the implemented workflows and synthetic baseline; they do not establish production readiness or real-world accuracy.

The report includes the original four phases and the November data quality, drift, model rollback and usability extensions. The latest recorded full suite passed 86 tests. The original October report remains available as a historical document under submission.

# 1 Introduction

## 1 1 Project context

FeedbackOps is an e-commerce customer feedback management application that combines complaint tracking, machine learning, local Generative AI and Machine Learning Operations in one Streamlit website. A customer can create an account, submit a complaint, receive a ticket number, read support updates and provide resolution feedback. Support staff can investigate the complaint, correct its category, review response drafts and record an outcome. The application runs locally through a single Python entry point.

The project addresses a practical educational problem: a complaint classifier alone does not provide a complete support service. A working service also needs account access, durable records, routing, status rules, staff review and a way to measure whether its AI components are useful. FeedbackOps connects those functions without requiring separate frontend and backend servers or a paid model API.

The completed system is a local academic prototype. Its classification results are reproducible on the supplied synthetic dataset. Its language model produces genuine local outputs, but those outputs can be incomplete or incorrect. The design therefore keeps staff responsible for customer-facing responses and final resolution decisions.

## 1 2 Problem statement

When complaints are managed as unstructured messages, important details can be difficult to follow across investigation, response and resolution. The project models this problem by requiring each complaint to have a persistent identifier, an assigned category and team, a traceable history and a controlled resolution workflow. AI should help staff organize and draft information while preserving a reviewable record of what happened.

The engineering challenge is to integrate a text classifier and a small language model with a usable support application, then test, version and monitor that integration. A successful academic implementation must demonstrate the full complaint lifecycle, distinguish model predictions from verified facts and document the limits of its measurements.

## 1 3 Objectives

- Build one application with separate customer and support access.
- Classify complaint text into seven categories using TF-IDF and Logistic Regression.
- Suggest a support team and priority through transparent Python rules.
- Store tickets, predictions, updates, actions and feedback in SQLite.
- Extract complaint details and draft responses using a real local language model.
- Require support review before publishing a draft or recording final resolution.
- Evaluate the classifier, compare prompt versions and monitor recorded activity.
- Train candidate classifiers from explicitly approved labels and check them before promotion.
- Keep the implementation understandable and reproducible for a B.Sc. Computer Science demonstration.

## 1 4 Scope and boundaries

Implemented functions include registration, authentication, complaint submission, private tracking, customer replies, staff investigation, corrections, draft review, resolution, reopening, monitoring and reviewed model improvement. The application records manually checked or clearly simulated support actions. It does not connect to a payment gateway, courier, merchant order system or account recovery provider. Public hosting, production identity verification and automated external actions are future work.

# 2 Technical background and design choices

## 2 1 Approaches to complaint handling

The following comparison explains the design choices; it is not a measured comparison with commercial support products.

| Approach | Useful property | Limitation for this project |
| --- | --- | --- |
| Manual categorization | Staff can interpret context | Every complaint requires an initial sorting decision |
| Keyword rules | Simple to inspect and explain | Word variations and mixed issues can be missed |
| Supervised text classifier | Learns category patterns from examples | Depends on representative labeled data |
| Local language model | Can extract fields and compose text | Can invent details or produce invalid structure |
| Integrated support workflow | Connects predictions to review and history | Requires application and database controls |

FeedbackOps combines supervised classification with human review. Rules remain appropriate for team mapping and suggested priority because those decisions should be easy to explain. The language model is used for extraction and drafting, where flexible text generation is useful, rather than for executing support actions.

## 2 2 Text classification

TF-IDF converts text into numerical features that represent word importance across a collection of documents. Logistic Regression learns weights relating those features to category labels. Scikit-learn provides both components and a Pipeline abstraction that keeps preprocessing and prediction together [1, 2]. In this implementation, individual words and pairs of adjacent words are included. The vocabulary is learned from training rows only.

The selected algorithm is small enough to run on a CPU and can be saved as a single fitted pipeline. No claim is made that it outperforms other algorithms: the project did not conduct a comparative algorithm study. Its suitability is based on the implementation requirements and the recorded evaluation.

## 2 3 Local Generative AI

The chosen model is HuggingFaceTB/SmolLM2-360M-Instruct [4]. The project loads it from local model files through Transformers and CPU-only PyTorch. It receives instructions and complaint text, then generates structured extraction and a response draft in separate tasks. Prompt files are versioned independently of the model weights.

A small model reduces deployment complexity but does not guarantee acceptable reasoning or factual accuracy. Output validation can reject malformed JSON or some unsupported claims; it cannot prove that every accepted sentence is correct. Human review is part of the implemented workflow.

## 2 4 MLOps in the project

MLOps connects model development with the operation of the application. Here it includes data checks, a reproducible split, saved model versions, prediction records, verified labels, monitoring, prompt experiments, candidate evaluation and explicit promotion. GitHub Actions configuration prepares repeatable lightweight checks. It is configured locally; a successful remote workflow run has not been demonstrated.

# 3 Requirements and feasibility

## 3 1 Stakeholders and access

| Role | Main responsibilities | Access boundary |
| --- | --- | --- |
| Customer | Submit, track, reply and provide feedback | Own complaints and public updates |
| Support staff | Review, correct, respond and resolve | Support pages and complaint management |
| Project administrator | Create support accounts and operate model commands | Local terminal and project files |

The administrator is an operational responsibility rather than a third application role. Stored account roles are customer and support. Self-registration always creates a customer, so the registration page cannot grant support privileges.

## 3 2 Functional requirements

| ID | Requirement | Implemented component |
| --- | --- | --- |
| FR01 | Register and authenticate customers | Auth services and welcome page |
| FR02 | Validate and save a complaint with a ticket number | ComplaintInput and submission service |
| FR03 | Predict category and flag low confidence | Saved classifier pipeline |
| FR04 | Assign team and suggest priority | Routing rules |
| FR05 | Restrict customer tracking to the owner | Database and workflow queries |
| FR06 | Maintain public and internal history | Ticket update records |
| FR07 | Record support actions and controlled status changes | Support services |
| FR08 | Generate, edit, review and publish response drafts | Local GenAI and response services |
| FR09 | Save feedback and reopen unresolved complaints | Customer workflow |
| FR10 | Monitor quality and service activity | Monitoring pages and calculations |
| FR11 | Compare prompts and evaluate candidate models | Training and experiment modules |
| FR12 | Provide readable navigation, help and exports | Shared UI and customer/support pages |
| FR13 | Inspect data and block invalid training inputs | Shared data quality gate |
| FR14 | Compare complaint batches and explain drift signals | Support drift dashboard |
| FR15 | Inspect model history and restore a validated archive | Local registry and rollback CLI |

## 3 3 Nonfunctional requirements

The design prioritizes understandable code, persistent data, traceable model outputs and clear failure messages. Account ownership must be checked in backend queries, not only hidden by the menu. Submissions must remain saved if generation fails. Model and prompt versions must be recorded with outputs so later analysis can identify the configuration used. The interface must use plain labels and remain usable when the browser window is narrow.

The project uses no paid inference API or subscription service. This does not mean computing, storage, internet access or electricity have no cost. The implementation requires a local Python environment and enough memory and free disk space for the model and Windows paging. A universal minimum hardware specification was not benchmarked. The classifier and routine tests can run without loading the language model.

## 3 4 Technology stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| User interface | Streamlit | Forms, navigation, charts and tables |
| Backend | Python functions | Validation and business rules |
| Persistence | SQLite | Accounts, tickets and audit records |
| Data handling | Pandas | CSV preparation and monitoring |
| Classification | Scikit-learn | TF-IDF and Logistic Regression |
| Model persistence | Joblib | Store and reload the fitted pipeline |
| Generation | Transformers and PyTorch | Local language-model inference |
| Validation | Pydantic | Check complaint and generated structures |
| Testing | Pytest and Streamlit AppTest | Backend and interactive UI checks |
| Version control and CI | Git and GitHub Actions | Source history and configured checks |

# 4 System architecture

## 4 1 Application structure

FeedbackOps uses one Streamlit entry point, app.py. Its pages call Python service functions in the backend package. Database access uses SQLite connections, and model-related tasks are separated into classifier, generation and training modules. There is no separate React frontend, REST backend or microservice layer.

![Application architecture](reports/project_architecture.png)

Figure 1 shows the logical architecture. Role-aware pages call backend services, which connect classification and generation to persistent records. Monitoring reads saved evidence, while training commands produce separate versioned artifacts and reports.

## 4 2 Complaint processing sequence

1. A signed-in customer submits the form.
2. Pydantic checks the fields and the backend verifies the account and email.
3. The classifier predicts a category; rules suggest the team and priority.
4. One transaction stores the ticket, prediction and initial public history entry.
5. After that transaction commits, the local generation service attempts extraction and drafting.
6. Support reads the saved complaint, reviews the category and records investigation updates.
7. A staff member saves and explicitly publishes an approved response.
8. Resolution requires the appropriate recorded final action and a customer-visible update.
9. The customer confirms success or reopens the issue through feedback.

The ordering in steps 4 and 5 is significant. A slow or unavailable model must not erase a complaint that was successfully registered. Generation status is stored separately, so the app can display the saved ticket even when AI assistance fails.

## 4 3 Data flow and trust boundaries

The customer provides complaint text and order information; these are user-supplied statements. The classifier adds a prediction; this is an estimate rather than a verified label. The generator adds draft text and proposed extracted fields; these require review. Support adds checked actions and category verification, while customers add their assessment of resolution. Monitoring uses these different record types for different measures and does not treat every source as ground truth.

Customers cannot read internal support notes through customer history queries. Publication exposes only the approved public response. Raw model outputs remain available for support inspection and experiment analysis rather than appearing automatically on customer pages.

# 5 Database design

## 5 1 Persistence model

SQLite stores operational records separately from the synthetic training CSV. Connections enable foreign keys and use parameterized SQL. A successful transaction commits before the connection closes. Additive migrations create missing structures while preserving existing records.

| Table | Primary identifier | Main stored information |
| --- | --- | --- |
| customers | customer_id | Name, unique email, password hash and role |
| tickets | ticket_id | Owner, order, complaint, current category, priority, team and status |
| predictions | prediction_id | Original category, confidence, review flag, version and duration |
| ticket_updates | update_id | Status, note, visibility, actor and timestamp |
| corrections | correction_id | Original and corrected category, model version and staff identity |
| support_actions | action_id | Action, outcome, evidence mode and resolution cycle |
| feedback | feedback_id | Solved decision, rating, comment and cycle |
| generated_responses | generation_id | Model and prompt identity, outputs, statuses, edits and publication |
| verified_labels | ticket_id | Reviewed category, reviewer and training approval |

## 5 2 Relationships and constraints

One account can own many tickets. Each ticket has one original prediction and can have many updates, actions, corrections and generation attempts. Feedback is unique per ticket and cycle. Verified labels store the current review, and staff identifiers link actions to accounts.

Unique email and prediction-ticket constraints prevent duplicate identifiers. Enabled foreign keys prevent references to nonexistent parents [5]. Backend checks add ownership, role and transition rules beyond these database relationships.

## 5 3 Audit and provenance

Corrections retain original predictions for later analysis. Generation records preserve prompt version and checksum, model identity and revision, raw outputs, accepted extraction, drafts, edits and publication details. This allows an exact attempt to be inspected rather than inferred from the latest configuration.

Updates distinguish public and internal visibility. Actions identify Verified or Simulated evidence. Verified means a reported manual check, not independent confirmation from a bank or courier integration.

## 5 4 Resolution cycles

Reopening increments the resolution cycle and clears the current resolution timestamp. Final evidence from an earlier cycle cannot be reused to resolve the newly reopened cycle. The feedback constraint allows one saved decision per cycle, preventing repeated feedback from being counted as separate completed resolutions.

# 6 Dataset and preparation

## 6 1 Supplied dataset

The project uses feedbackops_750_synthetic.csv, the supplied dataset containing 750 rows and 19 columns. The original file is retained as project training data. Its seven classes are reasonably balanced, with 105 or 108 examples per category. The saved evaluation report records the dataset SHA-256 digest so a training result can be associated with its exact source file.

| Category | Total examples | Held-out examples |
| --- | ---: | ---: |
| Payment | 108 | 22 |
| Delivery | 108 | 21 |
| Refund | 108 | 21 |
| Account | 108 | 22 |
| Product | 108 | 22 |
| Return | 105 | 21 |
| General | 105 | 21 |
| Total | 750 | 150 |

## 6 2 Feature and label selection

Only complaint_text is used as the classifier input. The target is issue_category. Other columns describe identifiers, priorities, teams, timing, resolution and ratings. Those fields are excluded from the feature matrix because several would reveal information assigned after classification or closely derived from the target. A customer-selected category is stored separately and does not replace the model input.

The training routine checks that required columns exist, that text and label values are present, that complaint text is not empty and that all seven expected categories occur. The recorded baseline has no exact duplicate complaint texts and no exact text overlap between train and test sets. This is a useful integrity check but does not establish independence between similar synthetic templates.

## 6 3 Split and leakage prevention

An 80 to 20 stratified split with random_state 42 creates 600 training rows and 150 test rows. Stratification preserves class representation. The split indices are saved in evaluation.json, and later evaluation uses the same held-out rows. TF-IDF is fitted inside the training pipeline, after the split, so the test vocabulary does not influence feature fitting.

The fixed holdout supports consistent candidate comparison. It is not a substitute for an external validation set. Near-duplicate templates or repeated linguistic patterns can cross a random split even when exact duplicates are absent. The strong synthetic score should therefore be interpreted as a controlled baseline result rather than an estimate of production quality.

# 7 Machine learning methodology

## 7 1 Fitted pipeline

The pipeline contains TfidfVectorizer with ngram_range set to (1, 2) and sublinear_tf enabled, followed by LogisticRegression with max_iter 1000 and random_state 42. The vectorizer converts complaint text into sparse numerical features, and the classifier learns the relationship between those features and the category labels. New complaints pass through the same fitted vectorizer before classification.

With sublinear term frequency, a repeated term uses 1 + log(count). Smoothed inverse document frequency increases the weight of a term that appears in fewer training documents. In simple terms, repeated words contribute with diminishing effect, and words that distinguish complaints receive more weight. Feature vectors use the vectorizer's default normalization. These settings come from the implemented training code rather than a reported hyperparameter search.

## 7 2 Prediction and review flag

The classifier produces probabilities for the known categories. The highest-probability category becomes the prediction, and that probability is stored as confidence. A maximum probability below 0.60 sets the human-review flag. Confidence is not a calibrated guarantee; an incorrect prediction can still receive a high score.

All support decisions remain reviewable regardless of this flag. Staff can correct a category, and the correction record preserves the original prediction and model version. Correctly predicted categories can also be explicitly verified, which avoids measuring live quality only on cases that were corrected.

## 7 3 Routing and priority

Team routing maps each category to its matching support department, such as Payment Support or Delivery Support. Priority is a separate rule-based suggestion. Terms such as fraud, unauthorized, hacked or stolen produce Critical priority. Terms such as urgent, twice, double, deducted or missing produce High priority. An entered amount of at least INR 10000 also produces High priority. Otherwise General receives Low and other categories receive Medium.

These rules do not train a priority model. They are deliberately visible, approximate rules that staff can review and change through the support workflow. A match can overstate urgency, while a serious complaint without those words can be missed. Their purpose is to organize the initial queue, not make irreversible business decisions.

## 7 4 Persistence and reproducibility

Joblib stores the fitted pipeline, model version and dataset digest in models/classifier.joblib. The model identifier includes the training timestamp and a digest prefix. The report records library version, class counts, split indices, metrics and confusion matrix. The saved baseline used scikit-learn 1.9.1. Only trusted project artifacts should be loaded because Joblib files can execute code when deserialized.

## 7 5 Evaluation measures

Accuracy is the number of correct category predictions divided by all evaluated examples. For one category, precision is true positives divided by true positives plus false positives; recall is true positives divided by true positives plus false negatives. F1 is twice precision times recall divided by their sum. Macro F1 averages category F1 scores equally, while weighted F1 weights them by category support. The confusion matrix exposes which categories are confused. These measures require known labels; a confidence score or drift chart cannot replace them.

# 8 Generative AI integration

## 8 1 Two generation tasks

The local model runs two tasks independently. Extraction requests an issue description, an optional amount and an optional order status. Response generation requests an initial customer-support draft. A valid extraction can survive a response failure because the attempt records separate task statuses. This makes the stored result more useful than a single success or failure flag.

Inference uses local_files_only, trust_remote_code=False and safetensors weights. The implemented runtime uses CPU float32 inference, deterministic decoding with sampling disabled and a per-process cached model. Input is limited to 1600 tokens; generated extraction and response are limited to 140 and 120 new tokens respectively. The generation call sets a soft max_time of 40 seconds, which is not a hard end-to-end service deadline.

## 8 2 Input and output validation

Pydantic models enforce required fields, lengths, types and numeric limits [6]. Extraction rejects extra JSON fields and negative, nonfinite or oversized amounts. An extracted amount must match a numeric value present in the complaint. This prevents some invented numbers, but a matching number could still refer to the wrong detail, such as an order identifier. Staff must verify meaning.

The response guard rejects some claims of completed payments, refunds, account recovery or shipment actions; some unsupported deadlines; requests for secrets; and unresolved placeholders. It is a conservative pattern-based check rather than a complete factual verifier. Accepted outputs may still confuse the complaint type or omit important information.

## 8 3 Review and publication

Support can inspect an attempt, edit and save a draft, explicitly confirm review and publish the saved response. The system records editing and publication details and protects against stale or duplicate publication. Publishing does not resolve the ticket or execute an external action. Customer tracking displays the public response only after publication.

If the model is unavailable or output fails validation, the failure is recorded and staff can compose a manual draft. Manual text is labeled as manual and is excluded from model request counts. It is never presented as generated output. This preserves a usable support workflow while making the evidence honest.

## 8 4 Prompt versions and observed errors

The prompts directory contains v1 and v2 instruction files, each separating extraction and response tasks. Each attempt records its prompt checksum. The configured default is v2, but comparison does not automatically change it. The recorded model revision is a10cc1512eabd3dde888204e902eca88bddb4951.

Real smoke tests found errors even in outputs that passed validation. One extraction omitted an explicit failed order status. A response to a cracked phone screen called it a delivery complaint. These observations justify retaining staff review and evaluating actual response content rather than treating JSON validity as semantic accuracy.

# 9 Ticket workflow and access controls

## 9 1 Status transitions

| Current status | Allowed next statuses |
| --- | --- |
| Open | Assigned, Under Review, Escalated |
| Assigned | Under Review, Awaiting Customer, Escalated |
| Under Review | Assigned, Awaiting Customer, Escalated, Resolved |
| Awaiting Customer | Under Review, Escalated, Resolved |
| Escalated | Assigned, Under Review, Awaiting Customer, Resolved |
| Resolved | Closed, Under Review |
| Closed | Under Review |

These transitions are defined in backend/workflow.py and checked by services. For example, an Open complaint cannot skip directly to Resolved. Support first starts review or moves it through an allowed path. A request to save from a stale support session is checked against the latest history entry, reducing accidental overwrites by concurrent views.

## 9 2 Investigation and final evidence

Category-specific checklists explain what should be investigated and what final action must be recorded. A Payment complaint distinguishes transaction investigation from payment outcome confirmation. Delivery distinguishes shipment investigation from delivery outcome confirmation. Product distinguishes investigation from a replacement or support decision. General complaints use an Information provided action.

Saving an investigation note alone is insufficient for resolution. The current cycle needs the required final action and a customer-visible resolution update. Evidence mode identifies the action as Simulated or Verified. The application records what support reports; it does not prove a bank transfer or courier event through an integration.

## 9 3 Replies and customer feedback

A customer can reply to an active ticket. When support is Awaiting Customer, a saved reply moves the complaint back to Under Review. Customers can submit solved or unresolved feedback on a resolved or closed complaint with a rating from 1 to 5. A solved decision closes the complaint; an unresolved decision reopens it and starts a new resolution cycle.

This feedback expresses whether the customer considers the issue solved. It does not automatically become a category label for classifier training. Label verification and training approval are separate support actions.

## 9 4 Security measures and remaining work

Passwords are salted and hashed using PBKDF2 HMAC SHA-256 with 300000 iterations. Comparisons use hmac.compare_digest. The UI does not store a source-code password. Customer queries check ownership, support services check role, SQL values are parameterized and inserted user text is escaped in custom HTML.

These controls are suitable to demonstrate application principles but do not constitute production security certification. Password reset, rate limiting, stronger session controls, transport protection for public hosting, backup policy and a deployment security review would be needed before handling real customer accounts. Raw complaint and model text can contain personal information, so shared reports and screenshots should use synthetic data.

# 10 Frontend design and usability

## 10 1 Unified pages

The welcome page first asks whether the user is a Customer or Support staff member. Its explanation and sign-in heading change with that choice. Customer mode offers Sign in and Create account; support mode offers only staff sign-in. Authentication checks the saved account role and gives corrective guidance if the chosen role is wrong. Selecting Support staff does not grant support permissions. Customer pages cover Home, Send a complaint, Check complaint status, My complaints, Help and answers, and My account. Support pages cover Support home, Manage complaints, AI and service health, Test and improve AI, MLOps Control Center, Help and answers, and My account. Both roles use the same app.py and database.

The complaint form groups account details and the issue description. Receipts show the ticket number, category, suggested priority, support department and initial status. Tracking combines a visual timeline, public updates, replies and eligible feedback controls. Search, filters and private CSV exports help users find records without reading the entire list.

## 10 2 Support workspace

Support filters the complaint queue by relevant fields and can focus on low-confidence cases. Ticket detail tabs separate the original complaint, management actions, response assistant and activity history. A Start reviewing shortcut supports the first workflow transition. Successful management saves reset the form state so an old action is less likely to be repeated unintentionally.

Monitoring labels distinguish complaint sorting, AI responses and support activity. Model experiments are available under Test and improve AI, along with a downloadable Phase 4 MLOps guide. Customers do not need to understand training commands to use their portal.

## 10 3 Visual improvements and title fix

The shared stylesheet uses a visible FeedbackOps banner, blue, teal and purple surfaces, readable cards, larger action targets and keyboard focus outlines. Plain-language menu names replace technical labels while internal route keys remain compatible. Quick-access buttons open common customer and support tasks. Help explains that a ticket is the saved record of a complaint.

A reported clipping issue showed the top banner underneath Streamlit's fixed toolbar. Main content now reserves 6rem of top space with specific selectors and a general container fallback, while the sidebar has its own spacing. The server was restarted to reload imported UI modules after a screenshot showed the older login design. On 1 November 2026, actual browser inspection confirmed the full title and role choices at the normal desktop viewport and a 615 by 556 narrow viewport. Promotional content is hidden below the 700-pixel breakpoint so the sign-in form is easier to reach. Saved screenshots are included in Appendix D.

## 10 4 Usability evaluation boundary

Streamlit AppTest exercises real widget interactions, but it does not establish how every element appears in a browser. No formal user study, accessibility certification or cross-device usability benchmark was conducted. The interface changes address observed problems and workflow clarity; claims about faster users or higher satisfaction would require a separate study.

## 10 5 Easier everyday tasks

The latest customer home explains two main actions: send a complaint and check updates or reply. Complaint fields include order-reference guidance and an example description. Submission feedback asks the user to wait for the receipt instead of submitting repeatedly while generation runs.

My Tickets uses readable headings such as Ticket number, Order reference and Support team. The receipt selector shows the order, issue category, status and ticket identifier. Track Complaint also offers a list of the signed-in customer's complaints, so a user can open an owned record without copying a long ticket number. Manual ticket lookup remains available with the same ownership checks.

Search and filter controls show the result count and provide a clear reset action. Empty states explain how to submit a first complaint or recover from overly restrictive filters. Status guidance tells the customer what happens next, including when support is reviewing or needs more information. Saved feedback is displayed with its rating and comment rather than offering a duplicate submission form for that resolution cycle.

Support home provides shortcuts to complaint management, AI and service health and the MLOps Control Center. The queue displays readable record labels, a result count and a filter reset. Workflow instructions explain that reading a complaint, recording checks, saving changes and publishing a reply are distinct actions. The sidebar identifies the signed-in role and the current workspace.

# 11 MLOps lifecycle

## 11 1 Version and evidence tracking

The baseline model report records a dataset checksum, split indices and metrics. Prediction rows record the active classifier version. Generation rows record model revision and prompt checksum. Candidate retraining saves a new artifact and evaluation report rather than immediately replacing the active model. These records connect outputs to the configuration that produced them.

Git is used for source versioning. Large model files, environments and local databases are excluded from source control. This implementation is a lightweight local process, not an external enterprise model registry. No cloud model management platform is required.

## 11 2 Monitoring definitions

| Measure | Evidence source | Interpretation |
| --- | --- | --- |
| Offline accuracy and macro F1 | Saved evaluation matching the active artifact | Quality on the fixed synthetic holdout |
| Verified live accuracy | Predictions and current reviewed labels | Agreement on the staff-reviewed subset |
| Correction rate | Prediction and correction records | How often saved categories were changed |
| Low-confidence share | Prediction confidence | Fraction flagged for closer review |
| Generation success and failure | Generation task statuses | Validation and runtime reliability |
| Mean generation duration | Saved attempt timing | Observed local processing cost |
| Resolution duration and ratings | Ticket and feedback records | Recorded service outcomes |

Unavailable measures display Not enough data. A zero count and an unknown accuracy are different states. Live verified accuracy may be biased because support chooses which complaints to review. Customer satisfaction is not classifier accuracy. Offline prompt experiments do not inflate live ticket generation counts.

Internal resolution targets are 60, 240, 480 and 1440 minutes for Critical, High, Medium and Low priorities. These are demonstration targets, measured from ticket creation. They are not promises to customers or contractual delivery/refund deadlines. Reopened tickets retain their creation time, which affects target interpretation.

## 11 3 Reviewed labels and candidate training

Support verifies the saved category and separately approves an example for future training. A category correction invalidates earlier approval so a stale reviewed state cannot silently persist. Training uses only explicitly approved examples. Exact normalized matches to the holdout are excluded, and duplicate reviewed text is managed during candidate preparation.

The candidate is evaluated against the same fixed holdout as the active baseline. Eligibility requires that both accuracy and macro F1 avoid regression. This protects a defined benchmark but does not prove improvement on real-world complaints. Template similarity and evolving support language remain limitations.

## 11 4 Promotion and continuity

Promotion is an explicit terminal command. It checks the candidate's relationship to the active model, verifies the benchmark and recomputes performance rather than trusting a stored eligibility flag. An eligible artifact replaces the active model only after the operator requests it, and the previous artifact is archived. The app should be stopped before promotion and restarted to clear its cached classifier.

No live classifier was promoted during Phase 4 verification. Candidate promotion behavior was tested using test artifacts. Archived artifacts preserve earlier model files. The interface displays validated archive choices and the corresponding terminal command rather than activating a model directly from a browser button. The November extension implements an explicit validated rollback command and a history view, described below.

## 11 5 Continuous integration

The workflow in .github/workflows/ci.yml checks out source, selects Python 3.13, installs lightweight dependencies, gates training on data quality, trains the classifier, runs tests with JUnit output and evaluates the holdout. Its always-run artifact step uploads the data-quality JSON, evaluation JSON and JUnit XML for 14 days. GenAI tests use test doubles, so routine checks do not download a language model. Real prompt quality is evaluated separately.

The current project sits inside a parent repository. The workflow assumes FeedbackOps itself is the repository root; its nested location is not active as a root workflow in that parent repository. No remote push, successful remote Actions run or deployment is claimed. Reproducible local checks and configured CI are distinct pieces of evidence.

## 11 6 Data quality dashboard and training gate

The support-only MLOps Control Center has a Data quality tab. Users can inspect the current training dataset, a practice CSV containing errors, or an uploaded CSV. Upload inspection does not replace the training data or approve examples for training. The upload view accepts CSV files below 5 MB. The quality report can be downloaded as JSON.

The shared implementation in backend/data_health.py checks required columns, actual text type, missing text, complaint length from 10 to 4000 characters, the seven exact supported labels, duplicates after normalizing case and whitespace, and representation of every class. Reported issue rows use CSV row numbers including the header. Structural validity does not establish correct labels, representative sampling or absence of private information.

The same checks run through training.data_quality, initial training and candidate preparation. Invalid data blocks training. The saved report for the supplied CSV passed all checks: 750 rows, no invalid text or labels, no normalized duplicate complaints and all seven categories present. Its SHA-256 is da19dda311b4aa2ddc8e74835ff502661ff304bea2f04cd13be1f18316963c39.

## 11 7 Data drift monitoring

The Data drift tab compares the 750-row synthetic reference with recent live tickets or a clearly labeled practice batch. Recent live windows are 30, 50, 100 or 200 tickets. Both batches are classified by the same active pipeline, which prevents a model change from being confused with a change in data when comparing the two distributions. The category chart describes predictions, not verified true labels.

| Signal | Review trigger | Meaning |
| --- | --- | --- |
| Predicted category distribution | Jensen Shannon divergence at least 0.10 | The mix of predicted categories differs |
| Mean complaint length | Absolute relative change at least 40 percent | Typical message length has changed |
| Unfamiliar unigram share | Increase at least 15 percentage points | More analyzed words fall outside the fitted vocabulary |
| Sample sufficiency | At least 30 valid texts in each batch | Smaller batches retain Not enough data status |

Jensen Shannon divergence averages the two distributions' divergence from their midpoint. This implementation uses base-two logarithms, producing a value between zero and one. A zero value means equal predicted category distributions; it does not mean equal text or equal model accuracy. The unfamiliar-word calculation uses the vectorizer analyzer and excludes bigram tokens from its word share.

Review suggested appears when any configured trigger is crossed with enough valid rows. No threshold crossed does not prove accuracy. The thresholds are transparent teaching heuristics, not calibrated statistical tests. A changed data distribution is a reason to inspect fresh labels; it is not proof of concept drift, which concerns a changed relationship between inputs and labels. No automatic retraining or model activation follows a drift signal.

## 11 8 Model history rollback and recovery

Model versions and rollback shows Active, Candidate and Archived versions, recorded accuracy and macro F1, integrity status, and activation events. Operators can choose the live workspace or the isolated demonstration workspace. A live project with no promotions legitimately has no archived releases or rollback events; the interface explains this instead of inventing history.

An explicit terminal rollback restores an archived classifier and its matching evaluation report. The registry validates version names, checks archive file hashes before loading, checks artifact/report identity, dataset checksum and fixed holdout, and records the operator's reason. It archives the outgoing model rather than silently discarding it. Joblib files must still come from trusted local sources; a checksum establishes integrity against a manifest, not trust in whoever supplied the artifact.

The activation lock prevents overlapping switches. A pending activation journal and a pre-activation archive support interrupted-run recovery. Replacing the artifact and evaluation report uses two file replacements; these are not one cross-file atomic transaction. Stop Streamlit before a switch, inspect any pending activation state and follow the documented recovery process before restarting. Do not delete a lock without first checking that no activation process is running.

## 11 9 Isolated lifecycle demonstration

scripts.mlops_demo trains real small classifiers and performs promotion and rollback under reports/mlops_demo. It keeps demonstration artifacts separate from the live classifier and operational ticket database. The recorded demonstration trained baseline tfidf-lr-20261101T071740377042Z-da19dda3 and candidate reviewed-lr-20261101T071742259238Z. The candidate achieved 1.000 synthetic holdout accuracy, was promoted and was then rolled back. The active demonstration version after rollback matched its baseline, and both events were retained.

The live model remained tfidf-lr-20261013T141252414970Z-da19dda3. No live model switch or artificial live ticket insertion was needed to show these features. This separation makes the demonstration reproducible without presenting a practice scenario as observed production activity.

# 12 Development phases and implementation

## 12 1 Phase 1 foundation

Phase 1 retained the supplied dataset, trained the classifier and added validation, routing, priority rules, authentication, atomic ticket storage and private receipts. Verification recorded 22 passing tests and 1.000 accuracy and macro F1 on the synthetic holdout.

## 12 2 Phase 2 support lifecycle

Phase 2 added the support queue, controlled statuses, corrections, public and internal history, action evidence, feedback and reopening. Its 35 passing tests included customer and support widget workflows.

## 12 3 Phase 3 local generation

Phase 3 integrated actual local generation, versioned prompts, output validation, failure persistence and reviewed publication. Its suite reached 56 tests. Real smoke checks also exposed semantic errors in accepted outputs.

## 12 4 Phase 4 integration and MLOps

Phase 4 added registration, password changes, replies, monitoring, reviewed labels, prompt comparison, candidate training, promotion and CI configuration. It recorded 69 passing tests and documented the improved interface and MLOps process.

## 12 5 November extensions

Data quality, drift, model history, rollback, recovery, isolated demonstration and source export brought the local suite to 81 tests. The role-choice and daily-workflow update brought it to 86. These are successive suite sizes, not additive counts.

## 12 6 Important source modules

| Module | Responsibility |
| --- | --- |
| app.py and ui package | Role-aware pages, forms, tracking, support and monitoring |
| backend/auth.py | Account creation, password hashing and authentication |
| backend/database.py | Schema, migrations, connections and private reads |
| backend/tickets.py | Validate, classify, route and atomically save complaints |
| backend/support.py and workflow.py | Staff authorization, actions, corrections and transitions |
| backend/customer_workflow.py | Public history, replies, feedback and reopening |
| backend/genai.py and genai_service.py | Inference, validation, attempt records and publication |
| backend/monitoring.py | Classifier, generation and service measurements |
| training/train.py and evaluate.py | Baseline fitting and repeatable evaluation |
| training/prompt_regression.py and retrain.py | Prompt experiments and candidate lifecycle |
| backend/data_health.py and training/data_quality.py | Shared data validation and descriptive drift signals |
| training/registry.py and scripts/mlops_demo.py | Version history, activation, rollback, recovery and isolated demo |

# 13 Testing strategy and executed checks

## 13 1 Test layers

Unit tests check field constraints, priority rules, output validation and scoring helpers. Integration tests check transactions, foreign-key relationships, ownership, role restrictions, draft persistence, resolution cycles and promotion rules. Streamlit AppTest drives widget flows and checks stored results. Real local-model smoke checks and the prompt experiment provide separate evidence about actual inference.

Routine tests intentionally replace the generator with controlled test doubles. This keeps tests reproducible and allows failures to be exercised without loading large weights. A passing test double establishes application behavior under that input; it does not establish language-model quality. This separation is essential when interpreting the results.

## 13 2 Verified behavior groups

| Check group | Expected behavior covered | Evidence |
| --- | --- | --- |
| Complaint validation | Reject incomplete descriptions and invalid fields | Pytest validation and UI checks |
| Submission and storage | Save receipt, prediction and history together | Database and AppTest checks |
| Ownership and roles | Hide another customer's records and deny staff-only operations | Backend permission checks |
| Support workflow | Reject invalid transitions and insufficient final evidence | Phase 2 tests |
| Resolution feedback | Close or reopen once per cycle; require fresh evidence | Workflow tests |
| Generation | Persist failures and reject invalid or unsupported outputs | Phase 3 tests |
| Publication | Require saved review; reject stale or repeated publication | Response workflow tests |
| Monitoring | Show unavailable scores honestly and calculate reviewed accuracy | Phase 4 tests |
| Candidate lifecycle | Require approval, protect holdout and refuse regression | Retraining tests |
| Navigation | Preserve customer and support flows through new labels and shortcuts | Streamlit AppTest |

## 13 3 Recorded execution results

| Verification stage | Passing tests | Recorded duration |
| --- | ---: | --- |
| Phase 1 | 22 | See phase1_verification.md |
| Phase 2 | 35 | See phase2_verification.md |
| Phase 3 | 56 | 75.32 seconds |
| Original Phase 4 full suite | 69 | 166.02 seconds |
| Phase 4 frontend follow-up full suite | 69 | 90.95 seconds |
| Later focused UI recheck | 3 | 17.72 seconds |
| MLOps extension full local suite | 81 | 148.69 seconds |
| Final exported-checkout suite | 81 | 108.37 seconds |
| Latest UX full local suite | 86 | 169.92 seconds |

The latest suite includes role mismatches in both directions, successful login after choosing the correct role, blank fields, customer-only signup, filter clearing, owned-ticket selection and saved-feedback behavior across resolution cycles. Extension tests also cover corrupt archives, invalid version paths, mismatched holdouts, failed paired replacement and interrupted-run recovery. The three focused checks are a subset, not three additional tests. Durations reflect different executions and machine conditions; they are not a controlled performance comparison. Python compilation succeeded and the running Streamlit health endpoint returned ok after the title fix and server restart.

## 13 4 Browser verification and evaluation limits

Browser inspection was unavailable during the original October work. It became available for the November usability follow-up. The running app was restarted and inspected at the desktop viewport and at 615 by 556 pixels. The full brand title and account choices were visible, and selecting Support staff changed the sign-in heading and removed customer signup. The temporary viewport override was reset after verification. Appendix D contains the actual screenshots.

No load test, penetration test, production deployment test or representative customer usability study was conducted. Screenshots establish observed layout at those sizes, while AppTest establishes the exercised widget behavior; neither proves universal device compatibility or accessibility compliance.

# 14 Results and discussion

## 14 1 Classifier evaluation

The baseline correctly classified all 150 held-out synthetic examples. Accuracy, macro F1 and weighted F1 were 1.000. Every category had precision, recall and F1 of 1.000. The evaluation file records the matrix order as Payment, Delivery, Refund, Account, Product, Return and General.

| Category | Precision | Recall | F1 | Test examples |
| --- | ---: | ---: | ---: | ---: |
| Payment | 1.000 | 1.000 | 1.000 | 22 |
| Delivery | 1.000 | 1.000 | 1.000 | 21 |
| Refund | 1.000 | 1.000 | 1.000 | 21 |
| Account | 1.000 | 1.000 | 1.000 | 22 |
| Product | 1.000 | 1.000 | 1.000 | 22 |
| Return | 1.000 | 1.000 | 1.000 | 21 |
| General | 1.000 | 1.000 | 1.000 | 21 |

The confusion matrix has diagonal values 22, 21, 21, 22, 22, 21 and 21, with all off-diagonal entries zero. This result supports the claim that the pipeline works on the saved synthetic split. It does not show that the model understands arbitrary customer language. Similar templates, balanced categories and a small test sample make the task easier than a varied live queue.

## 14 2 Real generation smoke checks

| Complaint example | Extraction check | Draft check | Total attempt time |
| --- | --- | --- | ---: |
| INR 3500 deducted and order failed | Passed | Passed | 36.99 seconds |
| Parcel arrived with cracked phone screen | Passed | Passed | 13.79 seconds |
| Payment deducted twice without confirmation | Passed | Passed | 13.16 seconds |

The first attempt included model loading. These are three smoke checks, not a response-time guarantee or a semantic accuracy study. Accepted output still missed an explicit order status and confused product and delivery context. The earlier attempt report also retains rejected examples, so unsuccessful behavior is not hidden by the later checks.

## 14 3 Prompt comparison

Both prompt versions were run against the same 30 labeled synthetic cases, giving 60 actual model calls. Completed results are stored in reports/prompt_regression.json. Field matching, response completeness and unsupported-claim flags use project-specific heuristics, not expert human scoring.

| Measure | Prompt v1 | Prompt v2 |
| --- | ---: | ---: |
| Valid extraction schema | 86.67 percent | 83.33 percent |
| Field match | 47.78 percent | 70.00 percent |
| Response completeness | 6.67 percent | 33.33 percent |
| Unsupported-claim flags | 6.67 percent | 6.67 percent |
| Evaluated examples | 30 | 30 |

Prompt v2 improved field matching and completeness but reduced schema validity. The experiment recommendation is Review required because at least one measure regressed. Neither version shows sufficient measured quality for unsupervised customer responses. The configured default remains v2, and the experiment does not automatically switch it. This is a retained configuration, not a declaration that v2 passed every quality criterion.

The completed report recorded a median total call time of approximately 20.06 seconds under that local run. Model availability failures and machine-sleep interruptions are retained in separate reports rather than counted as fair prompt quality measurements. Low disk and paging space affected earlier attempts. These resource effects reinforce the need to report the actual runtime and distinguish quality failures from unavailable infrastructure.

## 14 4 Data quality and drift demonstration results

The supplied dataset passed the shared quality gate. A similar 42-row practice drift batch crossed no threshold: category divergence was approximately 0.0000290, mean text length changed by +1.95 percent and unfamiliar word share increased by +0.086 percentage points. The deliberately changed 40-row batch produced Review suggested, with divergence 0.687680 and an unfamiliar word increase of +88.47 percentage points.

These comparisons show that the implemented signals distinguish the prepared scenarios. They do not establish detection sensitivity on live data, a false-alarm rate or classifier accuracy on the changed batch. Practice batches are never inserted into the operational ticket table.

## 14 5 Overall interpretation

The strongest demonstrated outcome is integration: complaints persist, permissions are enforced, support decisions are traceable, generation is genuine and reviewable, and model measurements are connected to saved evidence. The classifier baseline is strong on the supplied synthetic dataset. Generation quality is limited and needs staff review. No measured reduction in staffing effort, customer waiting time or business cost is claimed.

# 15 Installation operation and maintenance

## 15 1 Local setup

Open the FeedbackOps folder in VS Code and use a PowerShell terminal. For a new environment, run the following commands from that folder. Existing installations do not need to recreate accounts or retrain the baseline for ordinary startup.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m training.train
.\.venv\Scripts\python.exe -m scripts.create_demo
.\.venv\Scripts\python.exe -m scripts.create_support
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use your own passwords when prompted. Customer creation can instead be completed on the welcome page. Support accounts are created through the terminal with a unique account ID and email. A UNIQUE constraint error means an identifier or unique email is already present; choose a new identifier rather than deleting existing customer data.

Open http://127.0.0.1:8501. Choose Customer or Support staff to match the account before entering its email and password. When already inside the FeedbackOps directory, the Python path begins with .\.venv rather than FeedbackOps\.venv. The explicit interpreter path avoids requiring PowerShell environment activation.

## 15 2 Optional local model setup

The baseline application and tests use requirements.txt. Genuine generation additionally requires the CPU inference dependencies and model download described in docs/phase3_guide.md. Follow that guide for the PyTorch CPU wheel, requirements-genai.txt and scripts.download_genai. Downloading is separate from local inference. After model files are present, the implemented loader uses local files rather than hosted inference.

Run one application or model experiment at a time on a resource-limited computer. Allow enough free storage for the verified weights, temporary files and paging. Do not remove model files merely to silence a failure. A missing model should be recorded as unavailable while the ticket remains saved.

## 15 3 Maintenance commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m training.evaluate
.\.venv\Scripts\python.exe -m training.prompt_regression
.\.venv\Scripts\python.exe -m training.retrain
```

Run the prompt experiment only when intentionally evaluating generation; it is slower than routine tests. Retraining requires reviewed examples approved for training. Inspect a candidate before using the explicit --promote command. Stop and restart the app around promotion so its cached model is refreshed.

## 15 4 MLOps operating commands

For a read-only data check and history inspection, run:

```powershell
.\.venv\Scripts\python.exe -m training.data_quality
.\.venv\Scripts\python.exe -m training.registry
```

For the separate professor demonstration, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.mlops_demo
```

The live registry rollback command requires a version actually listed as a validated archive and an explanatory reason. The following is command syntax, not a request to change the live model:

```powershell
.\.venv\Scripts\python.exe -m training.registry --rollback "ARCHIVED_VERSION" --reason "Restore a previously reviewed model"
```

Stop the app first and restart it afterward. A model activation with a pending journal requires inspection and the documented recovery procedure in MLOPS_TEACHER_GUIDE.md. Initial training refuses to overwrite an existing active model. Ordinary startup does not require training again.

## 15 5 Records and backups

The local SQLite database contains accounts and operational records. Back up the database with the app stopped or through a consistent SQLite backup procedure before administrative changes. Keep the dataset, source, prompt files and evaluation reports with the project. Exclude passwords, local databases and large model binaries from public source control. No production backup automation or retention policy is implemented.

## 15 6 GitHub source publication and workflow

The source export script prepares an explicitly selected file set in a new folder outside the running project. It refuses to overwrite an existing destination. The earlier FeedbackOps_GitHub folder is a separate copy and does not automatically receive subsequent UX or report changes. For a current snapshot, choose a new destination and review its contents. The report itself is not in the export allowlist and must be added deliberately if required for submission.

```powershell
.\.venv\Scripts\python.exe -m scripts.export_github --destination "..\FeedbackOps_GitHub_Current"
```

The export includes code, tests, lightweight requirements, prompts, synthetic data, selected evaluation evidence and the root .github/workflows directory. It excludes the environment, live database, language-model binaries, credentials, runtime logs and isolated demo workspace. Review file contents before publishing; an allowlist does not scan secrets inside files.

Create an empty repository on GitHub and run these commands from the exported folder, after replacing the username with your own. Check the staged files before committing. Use your own repository identity if Git requests it.

```powershell
cd "..\FeedbackOps_GitHub_Current"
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

# 16 Limitations future work and conclusion

## 16 1 Current limitations

The training dataset is synthetic, small and largely template-driven. Its categories do not establish performance on mixed, multilingual or unfamiliar complaints. TF-IDF features capture lexical patterns rather than a complete understanding of customer intent. Confidence values are not a substitute for review.

The local language model can emit malformed JSON, miss fields or confuse context. Guard patterns cover only some unsupported claims. CPU inference can be slow, and soft time limits do not create a strict service deadline. Staff must review drafts and independently check business facts before recording a Verified action.

The application is local and has no real payment, courier or recovery integrations. Authentication lacks several production capabilities, and SQLite operation has not been load-tested for a large support team. Monitoring reflects recorded activity and reviewed subsets, not guaranteed overall accuracy. Candidate comparison reuses a fixed synthetic holdout and excludes exact normalized matches, but does not eliminate semantic overlap.

## 16 2 Future work

- Collect consented, de-identified real complaints and create an independently reviewed test set.
- Add grouped or temporal validation to reduce template overlap and measure changing language.
- Review class imbalance, multilingual needs and confidence calibration.
- Improve extraction and response prompts through human scoring as well as structural checks.
- Evaluate alternative local models with an explicit memory, quality and timing budget.
- Add production authentication, secure deployment, monitoring alerts and tested backups.
- Integrate external business systems only with permission checks and auditable action confirmation.
- Extend the implemented local registry with managed deployment stages, independent validation and tested operational alerting.
- Expand the completed desktop and narrow-screen checks into cross-browser accessibility testing and a representative user study.

## 16 3 Conclusion

FeedbackOps demonstrates a complete local complaint-management workflow using Streamlit, Python, SQLite, supervised text classification and genuine local Generative AI. Its four phases and subsequent MLOps and usability extensions connect customer input to prediction, support review, recorded resolution, customer feedback and measured model improvement. The implementation shows how MLOps can be applied in an understandable student project without adding unnecessary services.

The latest complete automated suite passed 86 tests in 169.92 seconds. The classifier reached 1.000 accuracy and macro F1 on the fixed synthetic holdout. Real generation experiments exposed substantial limitations, so human review remains essential. The project is suitable for a local academic demonstration of integration and responsible measurement; production effectiveness requires representative data, stronger operational controls and further evaluation.

# References

[1] Scikit-learn documentation. Feature extraction and text feature extraction. https://scikit-learn.org/stable/modules/feature_extraction.html. Accessed 1 November 2026.

[2] Scikit-learn documentation. Linear models and Logistic Regression. https://scikit-learn.org/stable/modules/linear_model.html. Accessed 1 November 2026.

[3] Streamlit documentation. Framework documentation. https://docs.streamlit.io/. Accessed 1 November 2026. Streamlit supplies the Python interface, widgets and native charts used by the application.

[4] Hugging Face. HuggingFaceTB SmolLM2 360M Instruct model card. https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct. Accessed 1 November 2026. The project records the exact downloaded revision separately.

[5] SQLite documentation. SQLite Foreign Key Support. https://www.sqlite.org/foreignkeys.html. Accessed 1 November 2026.

[6] Pydantic documentation. Models. https://docs.pydantic.dev/latest/concepts/models/. Accessed 1 November 2026.

[7] FeedbackOps project evidence. reports/evaluation.json and reports/phase1_verification.md through reports/phase4_verification.md. Local implementation and executed verification records, October 2026; November extension and UX verification records are listed below.

[8] FeedbackOps generation evidence. reports/genai_live_checks.json, reports/genai_live_checks_initial.json and reports/prompt_regression.json. Actual local outputs, task statuses, versions and measurements, October 2026.

[9] FeedbackOps source code. app.py, backend, training, ui, tests and .github/workflows/ci.yml. Primary implementation evidence for the architecture and controls described in this report.

[10] FeedbackOps November evidence. reports/mlops_extension_verification.md, reports/data_quality.json and reports/user_experience_verification.md. Recorded data checks, isolated lifecycle results, automated tests and browser verification, 1 November 2026.

[11] FeedbackOps operating guides. MLOPS_TEACHER_GUIDE.md and docs/user_guide.md. Role selection, daily workflows, professor demonstration and source publication instructions.

# Appendix A Demonstration script

## A1 Preparation

Before the presentation, start the app, confirm that the full title is visible and use only synthetic complaint details. Have a customer account and a separately created support account ready. Keep the evaluation and prompt-comparison reports available. Do not rely on retraining or downloading weights during a short demonstration. Generation can take tens of seconds or fail; the saved-ticket and manual-response paths remain part of the demonstration.

## A2 Suggested ten minute sequence

| Approximate time | Demonstration action | Explain to the examiner |
| --- | --- | --- |
| 0 to 1 minute | Show account-type choices and choose Customer | One app, different saved role permissions |
| 1 to 3 minutes | Submit a new payment complaint | Validation, classifier, rules and transaction |
| 3 to 4 minutes | Read the receipt and tracking page | Ticket identity and persistent public history |
| 4 to 6 minutes | Sign in as support and start review | Staff ownership of decisions and corrections |
| 6 to 7 minutes | Inspect, edit and publish a draft | Genuine generation with explicit review |
| 7 to 8 minutes | Record outcome and resolve | Evidence requirement and allowed transition |
| 8 to 9 minutes | Confirm or reopen as customer | Feedback and resolution cycle |
| 9 to 10 minutes | Show monitoring and prompt results | MLOps and honest interpretation |

Use this sample complaint: My payment was deducted twice, but I still have not received an order confirmation. The baseline demonstration expects Payment, Payment Support, High suggested priority and Open initial status. Treat the displayed result as the observed output and record differences if the active artifact has changed.

For a simulated Payment resolution, start Under Review, record Payment outcome confirmation with a clearly marked Simulated outcome and provide a public update consistent with that simulation. Do not claim a bank refund actually occurred. If showing reopening, submit unresolved feedback and explain why the new cycle requires fresh evidence.

## A3 Additional MLOps demonstration

Allow another five minutes for the November additions. Show the valid training dataset and the blocked practice CSV. Explain the issue rows and download the quality JSON. Compare the similar and changed practice drift batches, pointing out that they do not create live tickets. If recent live tickets are below 30, explain the Not enough data result rather than presenting an accuracy estimate.

Run the isolated lifecycle script before class, then select Isolated demonstration under Model versions and rollback. Point to the candidate, archive and promotion/rollback events. Explain that rollback restores the model and its matching evaluation report, while existing tickets keep their original prediction versions. Show the latest test evidence. If a real GitHub Actions run has subsequently completed, show its commit and artifacts; otherwise explain the prepared workflow accurately.

## A4 Evidence to capture

Capture the complaint receipt, reviewed response, resolution or reopening, quality and drift results, model events and test output. Use actual screens and label simulated outcomes clearly.

# Appendix B Dataset dictionary

| Dataset column | Meaning | Classifier use |
| --- | --- | --- |
| ticket_id | Synthetic ticket identifier | Excluded |
| customer_id | Synthetic customer identifier | Excluded |
| order_id | Synthetic order reference | Excluded |
| complaint_text | Customer issue description | Input feature |
| issue_category | One of seven categories | Target label |
| issue_subtype | More detailed issue description | Excluded |
| priority | Dataset priority value | Excluded |
| assigned_team | Dataset department value | Excluded |
| order_value_inr | Order value in Indian rupees | Excluded |
| days_since_order | Days elapsed since ordering | Excluded |
| customer_tier | Dataset customer segment | Excluded |
| channel | Source channel | Excluded |
| ticket_status | Dataset status | Excluded |
| resolution_type | Dataset resolution category | Excluded |
| created_at | Dataset creation timestamp | Excluded |
| resolved_at | Dataset resolution timestamp | Excluded |
| resolution_minutes | Dataset resolution duration | Excluded |
| sla_target_minutes | Dataset service target | Excluded |
| customer_rating | Dataset customer rating | Excluded |

Dataset column meanings describe the supplied training file. They are not all fields in the live complaint form. In particular, the live entered transaction amount is an optional operational field and is not used as an input to the category classifier.

# Appendix C Viva preparation

## C1 Why use two different AI models

The classifier predicts a category from labeled examples. The language model generates proposed extraction and response text. Their jobs and evaluations differ, so they are separate components. A high classifier score says nothing about the factual accuracy of a generated response.

## C2 Is the classifier a hardcoded lookup

No. A fitted TF-IDF and Logistic Regression pipeline transforms new complaint text and predicts from learned weights. Team routing and priority suggestions are explicit rules, and those rules should be identified separately from machine learning during the demonstration.

## C3 Why is the classifier score perfect

All 150 synthetic held-out examples were classified correctly. The dataset contains repeated styles and templates, so even an exact-duplicate-free random split can be easy. This is not evidence of perfect real-world performance. A diverse independent test set is the next evaluation step.

## C4 What makes this an MLOps project

It includes a shared data quality gate, reproducible data splitting, saved versions and checksums, prediction records, verified labels, monitoring, descriptive drift signals, prompt comparison, approved-example retraining, explicit promotion, validated rollback and an isolated lifecycle demonstration. Configured CI prepares repeatable checks. The project does not claim that a remote workflow or production deployment was executed.

## C5 Can generated text issue a refund

No. Generation creates text. Publication adds a public update. Resolution records a reviewed outcome under the workflow. Real payment or courier actions are not integrated, and simulated outcomes must be labeled.

## C6 What happens when the model fails

The complaint is committed first. The attempt records failure or rejection, and support can continue manually. A manual response is labeled as manual rather than represented as model output.

## C7 Why is review required even after validation

Validation checks structure and some risky patterns. It cannot establish whether every detail is correct. The real model checks showed accepted outputs with missing or confused information, so support review is an evidence-based requirement.

## C8 Does every customer reply retrain the model

No. Category verification and explicit training approval are separate support decisions. Retraining is a manual command that creates a candidate. Promotion requires a separate deliberate command after benchmark review.

## C9 What is the difference between confidence and accuracy

Confidence is a probability-like score for one prediction. Accuracy is the fraction of predictions that agree with known labels in an evaluated set. A model can be confident and wrong, so the two measures must not be treated as interchangeable.

## C10 What should be improved next

Collect representative reviewed data, evaluate template-independent splits, improve generation through human scoring, extend browser checks into a formal user study and add production security and operations before public use.


# Appendix D Verified interface screenshots

## D1 Customer welcome page

![customer screenshot](reports/signin_preview.png)

Figure 2 shows the actual customer welcome page after the November update. The account choice appears before the form, and the complete app title is visible. The capture shows the top viewport; fields below it remain reachable by scrolling.

## D2 Support welcome page

![support screenshot](reports/support_signin_preview.png)

Figure 3 shows Support staff selected. The instructions and sign-in heading refer to the support workspace and public customer registration is absent.

## D3 Narrow screen welcome page

![mobile screenshot](reports/signin_mobile_preview.png)

Figure 4 records the 615 by 556 viewport check. The full brand and the two role choices remain visible. Promotional content is hidden on this layout; sign-in fields are further down the page. This single viewport check does not establish support for all devices.
