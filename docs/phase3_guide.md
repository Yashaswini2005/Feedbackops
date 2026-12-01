# Phase 3 — Local Generative AI in the same FeedbackOps app

## Is this one application?

Yes. `app.py` remains the single entry point. Customers submit and track complaints;
support staff review the same tickets in their workspace. Both roles share SQLite.
The model is a Python integration, not a separate website or server.

Streamlit provides a browser-based application at localhost. No React, Node.js,
cloud account or paid API is required. Phase 4 will finish the planned MLOps
monitoring, prompt regression and GitHub Actions work. The completed academic
project will still launch with `streamlit run app.py`. Public hosting and production
authentication are outside the current local academic prototype.

## What Phase 3 adds

- Genuine local Hugging Face language-model inference on CPU.
- Two tasks: complaint fact extraction and polite initial response drafting.
- Pydantic validation of structured details and a conservative response guard.
- Separate `prompt_v1.txt` and `prompt_v2.txt` with checksums stored per attempt.
- SQLite records of successful, invalid, rejected, unavailable and failed attempts.
- Staff editing, saving and explicit publication to customer ticket history.
- A manual response option if generation fails, clearly labelled as manual.

The ticket is committed before inference. Model errors cannot undo the complaint.
Details, original generated text and errors are visible only to support staff.
Customers see their normal receipt and staff-published updates, not raw model output.

## Windows setup in VS Code

The development session installs these dependencies and downloads the model while
building Phase 3. If that completed on this computer, skip to **Run and demonstrate**.
The verified development run completed installation/download and passed 56 automated
tests. Three real-model examples completed validation, with remaining factual/wording
errors documented in `reports/phase3_verification.md`; validation is not an accuracy score.
For a fresh environment, open the existing FeedbackOps folder and run:

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps"
.\.venv\Scripts\python.exe -m pip install --no-cache-dir "torch>=2.6,<3" --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements-genai.txt
.\.venv\Scripts\python.exe -m scripts.download_genai
```

The first command installs CPU-only PyTorch. The second installs Transformers.
The third downloads the public `HuggingFaceTB/SmolLM2-360M-Instruct` model once
into `models/genai`. Internet is needed for installation/download, not complaint
inference afterward. No Hugging Face account, token or credit card is needed.
Expect a substantial one-time download and several GB of free disk space for
Python packages and model files. CPU inference speed depends on your laptop.
Do not commit the downloaded model or local databases to GitHub.

## Run and demonstrate

1. Stop the old Streamlit process with Ctrl+C, then restart:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

2. Sign in as your existing customer and submit a new complaint:

```text
My payment of INR 3500 was deducted, but my order failed.
```

3. Wait for the receipt and copy the ticket number. The first inference loads the
   model and can take longer. The app runs extraction and response drafting locally.
4. Sign out and sign in as support. In Ticket Management choose that ticket.
5. Find **Complaint details and response assistant**. Review the extracted issue,
   amount and order status against the original complaint. These are suggestions.
6. Review the generated response in **Review / edit response draft**. Edit it if
   necessary and click **Save response draft**.
7. Read the **Saved response to publish**, check the review confirmation, then click
   **Publish reviewed response**. Publication adds a customer-visible update; it
   does not resolve the ticket or perform a refund/account action.
8. Sign back in as the customer and track the same ticket to see the published reply.
9. For a Phase 1/2 ticket, click **Generate / retry local AI** to process its existing
   complaint, or **Start a manual response** to write without calling the model.
10. To inspect a prompt change, choose v1 or v2 before generating. Each attempt and
    its prompt version stays in the history. The full labeled regression comparison
    is part of Phase 4; selecting a prompt here does not automatically replace the
    application's configured default.

## Failures and limitations

If extraction is invalid, its original raw text is retained but not presented as
validated details. If a generated draft is rejected, staff can write a manual reply.
The app never swaps in a template and labels it as generated output. A pending
record can remain if the app is stopped during inference; support can retry it.

The small English model can misunderstand complaints, miss facts, emit malformed
JSON, invent details or produce an unsuitable response. The amount check only
verifies that the number appears in the complaint; it cannot prove its meaning.
The response guard catches some unsupported completion claims, deadlines and
secret requests, but cannot prove factual correctness. Human review remains
required. Initial response drafts cannot be used to announce completed sensitive
actions; actual resolution belongs in the existing recorded-action workflow.

Inference uses a token limit and a soft time limit per generation. A soft limit
is checked between model steps, so it is not a strict wall-clock deadline. The
first model load may also take time. The input text is limited for model context;
long complaints can be truncated. There are no hosted inference calls or model
tools that execute refunds, change accounts or contact couriers.

## Main files and functions

| File | Purpose |
|---|---|
| `requirements-genai.txt` | Optional local inference dependencies, separate from CI/unit-test requirements |
| `backend/genai.py` | Loads the local model once, runs the two tasks, validates output and reports failures |
| `backend/genai_service.py` | Records attempts, checks roles, saves staff edits and publishes reviewed responses |
| `ui/genai.py` | Staff-only assistant inside the existing ticket detail screen |
| `prompts/prompt_v1.txt` | Initial extraction/response instructions |
| `prompts/prompt_v2.txt` | Revised instructions with extraction examples and clearer limits |
| `scripts/download_genai.py` | Downloads safetensors/tokenizer/config and records the exact model revision |
| `scripts/check_local_genai.py` | Runs three actual local-model examples and records their real outputs |
| `tests/test_genai.py` | Offline validation, failure handling, permissions and publication tests |

`extract_complaint` and `generate_response` invoke the same genuine model for two
different tasks. `analyse_complaint` validates each task independently, so a bad
extraction need not discard a valid response. `run_ticket_genai` records an attempt
before inference and updates it afterward without keeping SQLite locked while
the model runs. `save_response_draft` preserves the original generation separately
from staff edits. `publish_response` requires explicit review and stores a public
history update without changing ticket status.

## Verify and record your testing

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.check_local_genai
```

Pytest uses explicit test doubles and temporary databases; it does not download or
pretend to test model quality. The second command runs the actual local model and
saves measured outputs/times in `reports/genai_live_checks.json`. It exits with a
failure if none of the three examples completes both tasks successfully.

For your college evidence, capture the customer complaint, support-only extracted
details, generated response before editing, saved reviewed response, and the reply
visible in customer tracking. Label manual responses and simulated support actions
accurately. Use demo data and omit private account details from shared screenshots.

## Primary references

- [Official SmolLM2 model card](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct)
- [Hugging Face local model download documentation](https://huggingface.co/docs/huggingface_hub/guides/download)
- [Transformers installation](https://huggingface.co/docs/transformers/main/en/installation)
