# NIJVEX Clean Merge

The supplied NIJVEX_Admin_Command_Centre_v4(1).zip was compared file by file.
Its contents were identical to the v4 release already incorporated in Trust Desk v5.
This package therefore preserves the v4 Command Centre and the newer pilot features,
while simplifying presentation instead of adding duplicate sections.

## UI cleanup
- Four header destinations: verification hub, notices, payments and admin.
- Removed the extra three-card homepage shortcut row.
- Payment-link inspection is linked directly from the UPI tool.
- Trust guidance is linked beside verification tools; concern reporting remains in the footer.
- Four admin summary tiles; verified/rejected counts remain in the review breakdown and filters.
- Removed duplicate admin quick-action links; sidebar navigation remains.
- Notice excerpts are shortened visually; complete text remains on each notice page.

No backend or database behavior was changed in this merge.
All v5 features remain: duplicate UTR blocking, careful text matching, withdrawal,
report handling, notice search/bookmarks, UPI-link inspection and audit export.

## Start
Back up your existing project folder. Extract into a new folder.
Open NIJVEX and double-click START_DEMO.bat, or run python run_demo.py after installing requirements.
A new database uses demo_admin / CampusDemo2026! . Existing account credentials stay unchanged.
Read README.md before migrating an existing campusproof.db.

## Checks
All 11 automated backend/rendering tests passed. Both JavaScript files passed syntax checks.
Browser screenshot validation remains unavailable in this environment; visual appearance on
actual desktop and phone screens should be checked locally. This is not a production certification.
