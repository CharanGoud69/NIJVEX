# NIJVEX v2 — UI refresh

**Scope:** Appearance, page composition, and a small mobile-navigation enhancement only. No changes were made to the verification/payment backend.

## Updated pages
- Home: branded hero with an explicitly illustrative verification preview, 3 verification tools, payment CTA, notice board, registry list.
- Admin: record counters, on-page sidebar, original-PDF/UPI registration, public notice publishing, text registration, payment review queue, activity log.
- Sign-in: two-column authentication page.
- Payment page/status: clarified pending review flow and status badges.
- Notice board/details/compare: streamlined public notices, text comparison, QR area, and differences.
- Results: consistent and cautious messaging for PDFs, texts, UPI IDs, and payments.
- Responsive layouts: laptop, tablet, and mobile.

## Safeguards
- Flask `app.py` intentionally retained intact.
- No real credentials, bank records or database were shipped in this ZIP.
- Existing `campusproof.db` and `EDUSHIELD_DB_PATH` environment variable remain for backward compatibility.
- The demo preview displayed on the homepage is an illustration, **not** a live verification claim.
- No duplicate-UTR automatic blocking is implemented by this UI release.

## Validation performed here
- Jinja compilation/render checks for all templates using simulated values.
- Checked CSRF hidden fields and all forms in the updated HTML.
- CSS and JavaScript syntax checks.
- Browser previews of the home/admin/payment/login pages and desktop/mobile horizontal overflow checks.

**Not yet performed:** Live Flask smoke tests in this environment because Flask could not be installed here. Run `python smoke_test.py` locally before replacing your working version.
