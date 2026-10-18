# NIJVEX: a credible 5-minute demonstration

## Opening (30 seconds)
“Students receive college notices and payment requests through forwarded messages.
NIJVEX provides a college-controlled place to check those records before acting.
It can sit alongside an existing college portal; it does not replace that portal.”

## Live flow (3 minutes)
1. Log in as demo_admin. Register demo_files/official_notice.pdf as “Demo exam fee”.
2. Verify the same file as a student: exact match. Verify modified_notice.pdf: no exact match.
   Explain that no match is a reason to check with the office, not proof of fraud.
3. Publish the text from demo_files/official_message.txt under Fees. Open the notice and compare
   the altered message: show the changed amount and UPI address. Use the same link's QR.
4. Submit TEST20260001, student DEMO01, amount 1500. Submit again with lowercase reference:
   the duplicate is blocked. In admin, review using the synthetic ledger CSV. Enter a note and
   confirm records checked, then mark verified. Explain that this checkbox is not a bank connection.
5. In College overview, withdraw the notice with a reason. Reopen the same notice link:
   the warning follows the record. Submit a concern and resolve it in the investigation queue.
6. Export the activity history to show the administrator's recorded actions.

All sample payment destinations are fictional. Do not pay them. A localhost QR is reachable only
on the computer running the app; public/mobile use needs a correctly hosted trusted URL.

## Closing (30 seconds)
“Our next milestone is an approved, limited pilot with one department. We will measure whether
students can find the correct notice and whether staff can review issues with less manual effort.”

## Judge questions
Why not WhatsApp? It distributes messages but does not maintain this college-controlled verification registry.
Why not blockchain? This pilot needs accountable college publishing and correct receiving records first.
Is this AI? No. Integrity checks are deterministic; text differences are explainable. No inflated AI claims.
Does it prevent every scam? No. It reduces uncertainty when students consult the trusted college registry.
What if an admin is compromised? Current authority depends on the admin. MFA, staff roles and independent
security review are necessary before real deployment.
How does it integrate? Read-only notices and comparison endpoints are implemented. No live ERP integration exists.

## College pilot proposal
Ask for one department, one authorized staff sponsor and synthetic data first.
Run a two-week supervised usability trial before approving any real student/payment data.
Suggested targets (not measured results): 20 volunteers, 10 sample notices, all seeded tampering cases
explained correctly, duplicate references blocked, and all withdrawals visible through existing links.
Measure task completion, time to verify, support questions and staff review time. Record actual results.

Before real-data approval: authenticated student access; staff roles and MFA; independent security review;
college-controlled domain and HTTPS; tested backup/restore; approved retention/deletion process;
receiving-ledger review process; named support owner. Obtain the college's permission and agreed scope.
Do not promise automatic bank verification, guaranteed fraud detection, or hackathon prizes.
