# Walkthrough script

Use `frontend/e2e/workspace.spec.ts` for the browser flow. The current [dataset report](dataset_evidence/REPORT.md) includes per-case browser screenshots and measured results. The earlier video is obsolete.

For a walkthrough with representative business documents:

1. Show PostgreSQL, Chroma, API, worker, and frontend running in separate Windows terminals.
2. Upload one digital PDF, one scanned image, one spreadsheet, and one CSV.
3. Show queued and processing progress, then the extracted fields and source pages.
4. Open a document with validation issues. Explain null fields and manual review.
5. Correct a field with a reason and show the history entry.
6. Search by keyword and semantic query.
7. Reprocess a deliberately failed document and show the resulting status.
8. Run the automated tests and labeled evaluation command, showing their actual output.
