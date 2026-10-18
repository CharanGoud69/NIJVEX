# NIJVEX Trust Desk upgrade

This release merges the Admin Command Centre v4 interface with the College Pilot backend.

## New features
- UPI payment-link inspection: destination, unverified display name, requested amount and note.
  Accepts upi://pay links only. Does not open links, contact banks or initiate payment.
  Duplicate fields, malformed addresses, unsupported currency and invalid amounts are rejected.
  Additional fields are listed as unevaluated; a match applies only to the payment address.
- Notice search by visible text or ID, category and status filters, and browser-local bookmarks.
  Bookmarks do not sync between devices; clearing browser storage removes them.
- Trust guide explaining PDF, text, UPI, withdrawal and payment-review result boundaries.
- Dark mint/navy interface, student tool shortcuts, responsive notice cards and payment inspector.
- Command Centre queue filtering/search from v4, with pilot review safeguards retained.
- Reviewed payments show their recorded decision rather than offering another review.
- Explicit run_demo.py launcher avoids missing demo environment configuration during local startup.

## Run
Back up the old folder first. Extract this ZIP into a new folder.
Double-click START_DEMO.bat on Windows, or install requirements and run `python run_demo.py`.
Open http://127.0.0.1:5000. Demo login on a new database: demo_admin / CampusDemo2026!
Existing passwords remain unchanged. The ZIP contains no database or real payment/student records.
Read README.md before migrating an existing database or preparing a college pilot.

## Try the new feature
Open “Inspect a payment link” from the homepage.
Paste this synthetic example (never make a payment):
upi://pay?pa=demo-college%40example&pn=Demo+College&am=1500&cu=INR
Change the address to someone-else%40example and compare the outcome.
Try repeated pa fields to see ambiguity rejected.

Publish sample notices, then try category filters, withdrawn-only filtering and bookmarking.
Bookmarks are convenience markers, not proof that a record is current. Check its status each time.

## Validation
11 automated tests passed: existing workflows plus UPI parsing, rejected ambiguous links,
unsupported amounts/currency, public-page rendering, CSRF and HTML escaping.
Both JavaScript files passed Node syntax checks.
See VALIDATION.md for the scope and any browser validation limitations.
