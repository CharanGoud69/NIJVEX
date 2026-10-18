# NIJVEX — Clean Merge

Read MERGE_NOTES.md for the combined release and UI cleanup.
Read TRUST_DESK_V5.md for the underlying features.

College notice and payment authenticity verification. Flask + SQLite + SHA-256.
This version is a single-college pilot candidate, not a production-certified service.

## Windows: easiest start
Extract the complete ZIP, open NIJVEX, double-click START_DEMO.bat.
Python must already be installed with the `py` launcher. Internet is needed to install dependencies.
Open http://127.0.0.1:5000 . Demo login: demo_admin / CampusDemo2026!
This launcher enables local DEMO MODE. Never expose this demo account publicly.

## Manual start (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:NIJVEX_DEMO="1"
python run_demo.py
```
Linux/macOS: create and activate a venv, install requirements, then run `python run_demo.py`.

## What changed
- Case-insensitive, atomic duplicate UTR protection, including references in migrated databases.
- Payment decisions require review notes; verification requires receiving-record confirmation.
- Final payment decisions cannot be overwritten through the review screen.
- Punctuation-preserving text matching: decimal points and UPI punctuation remain significant.
- PDF and public notice withdrawal with a reason, retained history and warnings on existing links/results.
- College operations dashboard and student concern investigation queue.
- Administrator activity CSV export, protected by login and safe against CSV formula injection.
- Persistent per-IP POST rate limiting, existing CSRF protection, and explicit demo-mode banner.
- Non-demo startup requires a strong secret and an administrator password supplied through environment variables.

## Existing projects / data
Back up your entire old folder before upgrading. This ZIP contains no database.
Copy your existing campusproof.db into the new NIJVEX folder while the old app is stopped.
The legacy filename is deliberately retained to avoid losing access to old records.
NIJVEX_DB_PATH can specify another absolute database path; EDUSHIELD_DB_PATH remains a compatibility fallback.
Schema additions are automatic. Existing duplicate payment records are preserved for manual review;
new submissions cannot reuse their references. Old text hashes used unsafe punctuation removal and
are no longer trusted for matching. Re-register original texts to create version-2 fingerprints.
Previously registered PDFs and public notices remain available.

## Non-demo configuration
Use a clean database for the pilot. Set NIJVEX_DEMO=0, SECRET_KEY to a random secret of at least
32 characters, DEMO_ADMIN_USER to your chosen username, and DEMO_ADMIN_PASSWORD to a unique
password of at least 12 characters. These legacy admin variable names remain for compatibility.
Existing account passwords are NOT changed by environment variables. Do not reuse a database
containing the demo account for a real college pilot. Never commit secrets.
Use HTTPS and HTTPS_ONLY=1 behind an appropriately configured production WSGI server.
For non-demo configuration, launch app.py with the required environment variables.
The included app.py launcher binds to localhost and is for development/demonstration.
Do not use the Flask development server as public production hosting.

## Validation
Run `python -m unittest discover -p 'test_*.py'` from this folder.
Tests create a temporary database and do not modify your project database.
See DEMO_GUIDE.md for a presentation and manual test sequence.

## Exact boundaries
- SHA-256 checks file equality against the registry; it does not independently establish the issuer.
- Text matching normalizes Unicode, case and whitespace, while retaining punctuation. It is not OCR.
- An unknown or different document is not automatically fraudulent.
- A matching UPI address is only a match to the configured college record, not bank ownership validation.
- Payment verification is a human review, not a bank API integration. Students provide references;
  staff must confirm amount, student association and receiving account before approving.
- API clients MUST inspect registry_state. A WITHDRAWN source must never be presented as current.
- Public reports are unverified and may contain abusive submissions. No automated external alerts.
- Audit events are ordinary database records, not immutable or cryptographically tamper-proof.
- Rate limits use the direct remote IP. Shared college networks may share limits. Proxy configuration
  requires deployment-specific review; do not blindly trust X-Forwarded-For.
- No multi-college isolation, staff roles, MFA, student authentication, bank integration or ERP integration.
  Payment lookup still uses roll number plus UTR; replace it with authenticated student access before a real pilot.
- Keep real student/financial data out until access control, retention, backups and institutional approval are settled.
