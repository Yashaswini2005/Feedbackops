# Executed Phase 3 checks

Verified on 14 October 2026 in the existing FeedbackOps environment.

## Automated integration and UI tests

- Final command: `.venv\Scripts\python.exe -m pytest -q`.
- Result: **56 passed in 75.32 seconds**, exit code 0.
- Covers all Phase 1/2 workflows plus extraction schema validation, invented amount
  rejection, unsafe draft rejection, missing model/runtime failure handling,
  attempt persistence, role checks, manual response labelling, staff edits,
  stale draft publication, explicit review and duplicate-publication prevention.
- Streamlit AppTest generated a draft through an explicitly fake test adapter,
  edited/saved it, verified publication was refused without review, published it
  after confirmation, and signed in as the customer to read the public response.
  The ticket stayed Open and raw model details stayed out of customer pages.
- Test doubles are confined to tests. Pytest does not establish actual model quality.
- Compilation completed successfully and package dependency checks reported no
  broken requirements.

## Genuine local-model checks

- Public model: `HuggingFaceTB/SmolLM2-360M-Instruct`.
- Downloaded revision: `a10cc1512eabd3dde888204e902eca88bddb4951`.
- Safetensors weights were downloaded and verified against the publisher's SHA-256.
- Runtime: CPU-only PyTorch 2.14.1+cpu, Transformers 4.57.6.
- Command: `.venv\Scripts\python.exe -m scripts.check_local_genai`.
- Inference used local model files with `local_files_only=True`; no hosted inference
  service was used.
- Actual outputs/times are in `reports/genai_live_checks.json`.

| New complaint | Extraction validation | Response validation | Measured total time |
|---|---|---|---|
| INR 3500 deducted, order failed | Passed | Passed | 36.99 seconds |
| Parcel arrived with cracked phone screen | Passed | Passed | 13.79 seconds |
| Payment deducted twice, no order confirmation | Passed | Passed | 13.16 seconds |

The first measurement includes model loading. These three examples are smoke
checks, not representative performance/accuracy estimates. Passing validation
does **not** prove semantic correctness: the first output missed the explicit
failed order status, and the product response called it a delivery complaint.
Staff review and editing are required.

An earlier real-model run is retained in `reports/genai_live_checks_initial.json`.
It contained one rejected draft claiming prior transaction review and one extraction
missing required fields. The prompt was revised and the guard strengthened before
the final run. Both reports store their actual prompt checksum, so they are not
misrepresented as runs of identical prompt content. This is not a full v1/v2
regression study; that remains a Phase 4 task.

## Persistence and boundaries

The actual local database migration preserved existing account, ticket, prediction
and history counts. No test accounts or fabricated live tickets were inserted into
the customer's database. New complaints commit before generation; generation
attempts record pending/success/failure status separately. Customers see responses
only after staff explicitly save and publish them. Generation/publication never
changes ticket status or performs refund, shipment or account actions.

Dedicated MLOps monitoring, 30–50 labeled prompt regression examples, reviewed
retraining and GitHub Actions remain for Phase 4. No remote CI run or public
deployment is claimed.
