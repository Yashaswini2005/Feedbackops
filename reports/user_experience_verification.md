# User experience verification — 1 November 2026

## Changes

- Customer / Support staff choice before sign-in, with role-specific instructions.
- Role mismatch guidance without granting access to the wrong workspace.
- Customer registration remains customer-only; staff creation remains administrative.
- Plain-language ticket table headings, readable order-based ticket choices,
  actionable empty states, clear-filter buttons and status next steps.
- Dashboard shortcuts and support workflow instructions.
- Previously saved feedback is shown instead of another feedback form for the
  same resolution cycle. A later cycle can receive new feedback.
- Visible app title and compact sign-in layout on narrow screens.

## Automated verification

The full test suite passed: **86 passed in 169.92 seconds**.

New tests in `tests/test_user_experience.py` cover both account-role mismatch
directions followed by successful correct-role login, blank sign-in, staff signup
visibility, clearing customer search filters, readable table headings, selecting
an owned complaint without typing its ID, saved feedback, ownership protection
and feedback separation between resolution cycles. Existing support-login UI
tests now select Support staff explicitly.

Tests use isolated fixtures rather than changing live complaints or the active model.

## Browser verification

The running local app was restarted after the final stylesheet update. Browser
inspection verified the complete FeedbackOps title, Customer and Support staff
choices, and the Support staff sign-in heading with customer signup absent.
At a 615 × 556 viewport, the title and role choices remain visible; promotional
content is hidden so the sign-in controls require less scrolling. The temporary
viewport override was reset after checking.

Saved previews:

- `signin_preview.png`: customer welcome page at the normal desktop viewport.
- `support_signin_preview.png`: selected support role and corresponding sign-in page.
- `signin_mobile_preview.png`: narrow-screen header and account choices.

These are automated functional and browser checks, not a formal usability study.
