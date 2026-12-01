# Executed Phase 1 checks

Verified on 13 October 2026 using Python 3.13.14, Streamlit 1.65.0,
Scikit-learn 1.9.1, Pandas 2.3.3, Pydantic 2.14.1 and Pytest 9.1.1.

- Supplied dataset copy has the same SHA-256 checksum as the original.
- Training used 600 rows and evaluated 150 held-out rows with seed 42.
- Synthetic accuracy, macro precision, macro recall and macro F1: 1.000.
- No exact complaint text overlap was found across the two splits; similar synthetic
  templates can still inflate evaluation performance.
- `python -m training.evaluate`: held-out accuracy 1.000, exit code 0.
- `python -m pytest -q`: **22 passed in 14.02 seconds**, exit code 0.
- Streamlit AppTest signed in, submitted the new double-payment complaint through
  actual form widgets, checked the success receipt, opened My Tickets and checked
  the persisted row. Empty complaint submission showed an error without a new row.
- Backend tests cover fresh predictions, unfamiliar low-confidence text, routing,
  priority, validation, unique ticket IDs, stored predictions/history, password
  authentication, ownership restrictions and failure without a partial ticket.

The initial sandbox test run failed because temporary folders could not be accessed.
The suite was rerun outside that restriction and passed. Test SQLite databases are
temporary and do not populate the customer's live database.

GenAI, support status changes, human corrections and resolution are planned for
later phases and were not claimed as tested here. No GitHub repository was created
and no remote GitHub Actions run occurred.
