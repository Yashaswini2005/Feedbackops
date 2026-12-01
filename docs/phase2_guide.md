# Phase 2 — Tracking and support management

## What was added

Customers can track their own complaint, read its history, filter My Tickets by
category/status, rate a resolution and reopen an unresolved complaint. Support
staff get separate navigation, an actual-record dashboard, category/priority/status/
department/date filters and an editable ticket detail screen. They can correct
classification, reassign, change priority, add private notes, post customer updates,
escalate and record resolution actions.

No new dependencies, retraining or replacement dataset is needed. SQLite migration
preserves Phase 1 accounts and tickets. GenAI and MLOps dashboards are later phases.

## Run in VS Code, step by step

1. Open the existing FeedbackOps folder in VS Code.
2. Stop the previous app in its terminal with **Ctrl+C**, if it is running there.
3. Open Terminal → New Terminal. Check you are in this folder:

```powershell
cd "C:\Users\Vinayaka\OneDrive\Documents\New project\FeedbackOps"
```

4. Create a support account once:

```powershell
.\.venv\Scripts\python.exe -m scripts.create_support
```

Press Enter to accept `SUPPORT001`, `Demo Support` and `support@example.com`, or
enter your own demo details. Choose a password of at least 10 characters. It is
hidden while typing. No default password is supplied. This account has the support
role; your Phase 1 customer account keeps the customer role. If the support account
already exists, skip account creation and use its existing credentials.

5. Run the application:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. If that port is occupied, add `--server.port 8502` and
open http://localhost:8502. Use the same login screen for either account; the stored
role determines which pages appear. You never need to type `FeedbackOps\` before
`.venv` when your terminal is already inside the FeedbackOps folder.

## Demonstrate the complete workflow

1. Sign in as your Phase 1 customer and submit a new double-payment complaint.
   Save its FB-prefixed ticket number.
2. Open **Track Complaint**, paste the number and click **Find ticket**. You see
   Open status and the first registration update. Other customers cannot see it.
3. Sign out and sign in as the support account. **Support Dashboard** shows live
   ticket counts, complaint categories, ticket statuses and daily volume.
4. Open **Ticket Management**, use the filters and choose the ticket. Review the
   original complaint, predicted category, confidence and model version.
5. Set **Ticket status → Assigned**, add a customer update and save. Then change
   it to **Under Review** and save. Only permitted next statuses appear.
6. To demonstrate a human correction, choose a different **Review complaint
   category** and save. The original ML prediction stays unchanged and correction
   history records the staff member, corrected category and model version. For
   the payment demonstration, return it to Payment afterward and save.
7. Add an **Internal support note** and a separate **Customer-visible update**.
   Customer tracking shows only the public update. Awaiting Customer and Escalated
   can also be demonstrated through the status dropdown.
8. In the Payment workflow, choose **Payment outcome confirmation** under
   **Record support action**. Leave evidence as **Simulated** for an academic demo.
   Enter an outcome such as “Simulated duplicate transaction checked; demonstration
   reversal outcome recorded.” Choose **Resolved** and add a customer-visible update
   explicitly describing the simulated outcome. Save.
9. Sign in as the customer again and track the ticket. It now shows Resolved, the
   updated history and an explicitly labelled simulated support action.
10. Submit a rating and **Yes** if it is solved: the ticket becomes Closed. To
    demonstrate reopening, choose **No — reopen my ticket** instead: it becomes
    Under Review. Both decisions and the rating are stored in SQLite.
11. Sign back in as staff to view the customer feedback. A reopened complaint needs
    a new final outcome action before it can be resolved again.

**Expected safety check:** Trying Resolved without a final outcome action or without
a customer update shows an error and leaves the ticket unchanged. An investigation
action alone is insufficient. Verified means that the staff member manually checked
the outcome; no payment, courier or account service is connected.

## Understand the important functions

- `init_database` adds tables/columns when missing; running it again is safe.
- `require_support` reads the account role from SQLite before staff operations.
- `update_ticket` validates a change, checks its history revision, records category
  corrections and actions, then updates the ticket and history in one transaction.
- `get_customer_history` checks ticket ownership and returns only public notes.
- `submit_resolution_feedback` saves a rating once per resolution cycle, then closes
  or reopens the ticket in the same transaction.
- `WORKFLOWS` is an ordinary Python dictionary of checklists and action names.
- `TRANSITIONS` is an ordinary Python dictionary of permitted next statuses.
- `ui/customer.py` and `ui/support.py` build Streamlit screens around these functions.

Private notes are for internal discussion. Action outcomes are public, because
customers need to see what was recorded; do not put secrets in an action outcome.
Timeline timestamps and daily charts are explicitly labelled UTC.

## Tests

In a second VS Code terminal run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary databases and do not change your live customer records. They
check migration, role restrictions, status transitions, corrections, note privacy,
resolution evidence, ratings, ownership, stale staff edits and reopening. AppTest
also clicks actual customer/support Streamlit widgets to exercise the workflow.
Executed Phase 2 results are recorded in `reports/phase2_verification.md`.

## What comes next

Phase 3 adds a small free local Hugging Face model for complaint extraction and
response drafting, JSON validation, versioned prompts and recorded generation
failures. The existing support workflow will continue to control real actions.
