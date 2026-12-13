# DocuFlow / CareGuide — synthetic invoice test dataset

All 29 numbered files are synthetic fixtures, not real business documents. All dates, company names, and amounts are example data. Upload numbered files only; keep this README, manifest and ground-truth JSON outside your application. Do not include them in RAG indexing.

## Test order

1. Upload 01–03 individually: verify PDF preview, metadata, extracted fields and calculations. File 01: INV-1001, subtotal USD 1,000, tax 100, total 1,100. File 02: zero tax, not null. File 03: BDT 14,375 total.
2. Upload 04–10: run OCR on image-only PDFs, simulated photographed, rotated, blurry and TIFF images; check OCR results against labels. Review hard examples if confidence is low. The scans and photo are simulated, not physical scanner/camera captures.
3. Upload 11–13: check XLSX, genuine legacy XLS, CSV. File 11 has two invoices and two sheets (join records with matching invoice IDs). File 12 has one invoice and two sheets. File 13 has two invoices with repeated invoice-level fields per line item; do not double-count.
4. Cross-verify 14 vs 15 and 16 (matches), 14 vs 17, 18, and 29 (mismatches). Compare each pair separately or in an isolated workspace. These intentionally share the same invoice ID; distinguish cross-document matching from duplicate rejection.
5. Upload 19–23 individually for validation. Missing/invalid fields must remain null, not guessed. Never auto-correct source amounts without recording the change. Upload 01 before 24 to test exact-file duplicate detection.
6. Upload 25–26: corrupt PDF and unsupported text file; verify graceful errors and no crash or phantom data.
7. Upload 27: one invoice, three pages, 18 line items (USD 1,298 subtotal, USD 55 tax, USD 1,353 total).
8. Optional, run 28 separately on a fresh workspace: 1,000 pages and 1,000 invoices (one per page). Measure progress, latency, memory, failures and extracted invoice count. Do not send all pages to Groq blindly; keep the test within configured request, rate and cost limits. The file tests digital PDF scale, not a 1,000-page OCR scan.

## Ground truth and evaluation

- `ground_truth.json`: one object per numbered file, with invoice fields, line items, intended validation flags and contextual expected status.
- `test_manifest.csv`: compact test checklist; stress test is marked separately.
- `cross_verification_expected.json`: exact pairwise expected differences.

Record the raw extracted fields before manual corrections, normalize whitespace/date formatting/currency and numeric representation, and compare against ground truth (amounts in major currency units, numeric tolerance 0.01). Explicit zero is different from null. Compare line-item quantities, prices and amounts and count missed and extra items; avoid matching different invoices by their position when invoice IDs are available. Report field accuracy = correctly extracted labeled fields / total labeled fields. Report precision/recall separately if extra or missing records occur. Score ordinary readable documents separately from stress files, intentionally corrupt/rejected files, and degraded scans. Evaluate missing and invalid fields separately. Status/error labels in the manifest are conceptual, not an assertion of backend enum names. A degraded-quality document may legitimately require review. A source record may have a deliberately wrong printed value: extraction and validation are separate measurements.

## Example RAG questions

Use a small clean index with just 01–03 and ask:
- What is the total on invoice INV-1001? (USD 1,100)
- Which invoice has zero tax? (INV-1002)
- What is the total in BDT on invoice INV-1003? (BDT 14,375)
- Who supplied INV-1001? (ABC Technologies)
- What is the purchase order number on INV-1001? (Not stated; do not invent.)

In a separate clean index containing only source file 14:
- What is the total of INV-001? (USD 5,500)
- How many computer workstations were purchased? (5)

Check citations/source document names and make sure conflicting versions are not silently combined. Test validation and cross-verification results in their own workspace.

## End-to-end checklist

- Single and batch upload, seven supported file extensions.
- Processing progress/status; OCR fallback; classification; original document preview.
- Review extracted fields against the source; edit and save corrections; confirm persisted values after reload.
- Validation messages; cross-document comparison; error recovery and duplicate handling.
- Semantic retrieval / Q&A with source evidence; safe failure for unavailable external AI.
- Reopen app and verify persisted data; export only if implemented.
- Capture actual timings, field accuracy and walkthrough evidence after testing your application.

This dataset does not constitute a completed benchmark: fixtures were generated and checked independently of the CareGuide backend. No real model/API/database processing results are claimed.
