# DocFlow synthetic dataset evaluation

**Run date:** 2026-12-13 (Asia/Dhaka). **Dataset:** [DocuFlow_Test_Dataset](../../DocuFlow_Test_Dataset/README.md). All documents are synthetic. This report records the saved first-pass output before manual correction.

## Scope and method

Numbered cases 01–27 and 29 were uploaded through the live API and processed by the running worker, PostgreSQL, ChromaDB and Groq integration. Case 28 was measured separately at the local PDF parser and segmenter, with zero AI requests. Browser screenshots show the corresponding document review screens. Results were scored against the supplied `ground_truth.json`; invoice matching used invoice number, with a single-record fallback when that number was missing. Eight labeled invoice fields were scored per expected invoice: number, date, supplier, customer, currency, subtotal, tax and total. Strings were normalized for whitespace/case; numeric values had 0.01 tolerance. A line item counted as correct only when its description, quantity, unit price and amount matched. The shared workspace can affect duplicate and cross-document warnings. Timings include upload, queue and processing, and are sequential run measurements, not throughput under concurrent load.

## Measured summary

| Measure | Result |
|---|---:|
| Non-stress cases exercised | 28/28 |
| Expected invoices matched | 25/28 (89.3% recall) |
| Matched invoices / produced invoices | 25/30 (83.3% record precision) |
| Labeled invoice fields correct | 181/224 (80.8%) |
| Labeled line items fully correct | 37/66 (56.1%) |
| Missing / extra line items | 29 / 19 |
| Cases with expected invoices that completed | 25/26 |
| Case elapsed time, median / mean / nearest-rank p95 | 8.349 / 19.465 / 74.448 s |
| Five expected cross-document outcomes | 5/5 |

The 184.752 s case 02 includes first-time vector encoder startup. The observed timing distribution is therefore specific to this run. Field accuracy includes missing expected invoices as incorrect; rejected/corrupt cases have no labeled invoice fields. Record precision/recall measure invoice identity matching, not field correctness.

## Case results

| Case | Scenario | Status; invoices found/expected | Fields | Items | Time (s) | Finding | Screenshot |
|---|---|---|---:|---:|---:|---|---|
| 01 | Correct digital invoice | complete; 1/1 | 8/8 | 2/2 | 18.292 | All labeled fields and items correct; original PDF preview captured. | [View](screenshots/01_fields.png) |
| 02 | Zero tax is a real value, not a missing field | complete; 1/1 | 8/8 | 2/2 | 184.752 | Explicit zero tax retained; first vector encoder initialization inflated elapsed time. | [View](screenshots/02_fields.png) |
| 03 | Currency and thousands separators | complete; 1/1 | 8/8 | 2/2 | 4.118 | BDT amount and currency correct. | [View](screenshots/03_fields.png) |
| 04 | Image-only PDF: OCR required | complete; 1/1 | 8/8 | 1/2 | 74.448 | Invoice fields correct; one of two line items incorrect. | [View](screenshots/04_fields.png) |
| 05 | Low-quality scanned PDF | complete; 1/1 | 7/8 | 0/2 | 6.159 | Subtotal missing and both line items incorrect. | [View](screenshots/05_fields.png) |
| 06 | Simulated photographed invoice | complete; 1/1 | 8/8 | 2/2 | 10.372 | Simulated photo extracted correctly. | [View](screenshots/06_fields.png) |
| 07 | PNG receipt | complete; 1/1 | 8/8 | 2/2 | 26.337 | PNG receipt extracted correctly. | [View](screenshots/07_fields.png) |
| 08 | TIFF scan | complete; 1/1 | 8/8 | 2/2 | 40.214 | TIFF scan extracted correctly. | [View](screenshots/08_fields.png) |
| 09 | 90-degree rotation | complete; 1/1 | 0/8 | 0/2 | 20.127 | Rotated image OCR failed to recover labeled invoice fields. | [View](screenshots/09_fields.png) |
| 10 | Moderate blur and downsampling | complete; 1/1 | 1/8 | 0/2 | 4.156 | Blurred image yielded only one correct invoice field and no correct items. | [View](screenshots/10_fields.png) |
| 11 | Two invoices and four line items on two sheets | failed; 0/2 | 0/16 | 0/4 | 8.504 | XLSX processing failed; neither expected invoice was created. | [View](screenshots/11_fields.png) |
| 12 | Actual BIFF8 legacy XLS with two sheets | complete; 2/1 | 8/8 | 0/2 | 4.617 | Legacy XLS produced one correct invoice and an extra incomplete invoice; items wrong. | [View](screenshots/12_fields.png) |
| 13 | CSV grouped by invoice identifier; header fields repeated per line item | complete; 1/2 | 8/16 | 2/4 | 4.039 | CSV produced one of two expected invoices; two of four items correct. | [View](screenshots/13_fields.png) |
| 14 | Cross verification source PDF | complete; 1/1 | 8/8 | 1/1 | 6.050 | Source invoice extracted correctly. | [View](screenshots/14_fields.png) |
| 15 | Matching PDF reference | complete; 1/1 | 8/8 | 1/1 | 4.045 | Reference extracted correctly; duplicate-number warning reflects shared test workspace. | [View](screenshots/15_fields.png) |
| 16 | Matching Excel reference | complete; 2/1 | 8/8 | 0/1 | 16.105 | Main invoice fields correct; an extra incomplete invoice and wrong item were produced. | [View](screenshots/16_fields.png) |
| 17 | Internally valid PDF but differs from source | complete; 1/1 | 8/8 | 1/1 | 10.095 | Expected cross-document subtotal and total differences flagged. | [View](screenshots/17_fields.png) |
| 18 | CSV total differs from PDF and fails financial check | complete; 1/1 | 8/8 | 1/1 | 8.057 | Printed total mismatch and cross-document total difference flagged. | [View](screenshots/18_fields.png) |
| 19 | Subtotal + tax mismatch | complete; 1/1 | 8/8 | 2/2 | 7.001 | Printed total mismatch flagged without changing source value. | [View](screenshots/19_fields.png) |
| 20 | Missing tax must remain null | complete; 1/1 | 8/8 | 2/2 | 8.194 | Absent tax stayed null; zero-equivalent total check flagged mismatch. No dedicated missing-tax flag. | [View](screenshots/20_fields.png) |
| 21 | Missing invoice number must remain null | complete; 1/1 | 8/8 | 2/2 | 4.041 | Invoice number stayed null and missing-number issue was flagged. | [View](screenshots/21_fields.png) |
| 22 | Line amount differs from quantity times price and line amounts sum to wrong subtotal | complete; 1/1 | 8/8 | 2/2 | 16.090 | Both line-item arithmetic and subtotal issues were flagged. | [View](screenshots/22_fields.png) |
| 23 | Non-numeric total must be null/invalid and flagged | complete; 1/1 | 8/8 | 2/2 | 10.086 | Invalid printed total stayed null and missing-total issue was flagged. | [View](screenshots/23_fields.png) |
| 24 | Byte-identical duplicate of 01; upload original first | complete; 1/1 | 8/8 | 2/2 | 6.738 | Duplicate supplier and invoice number flagged after case 01. | [View](screenshots/24_fields.png) |
| 25 | Truncated invalid PDF must fail safely | complete; 0/0 | 0/0 | 0/0 | 2.031 | Failure: truncated PDF was marked complete with zero invoices and no error. | [View](screenshots/25_fields.png) |
| 26 | Unsupported extension must be rejected | HTTP 415; 0/0 | 0/0 | 0/0 | 0.066 | Unsupported text upload rejected with HTTP 415. | [View](screenshots/26_rejected_upload.png) |
| 27 | One invoice spans three pages; 18 distinct line items | complete; 3/1 | 5/8 | 6/18 | 28.146 | Three-page invoice split into three invoices; six of 18 items correct. | [View](screenshots/27_fields.png) |
| 29 | PDF versus Excel: internally valid but different subtotal and total | complete; 2/1 | 8/8 | 0/1 | 12.128 | Main fields correct, but an extra invoice was produced; expected cross-document differences flagged. | [View](screenshots/29_fields.png) |

**Status caveats:** Case 25 should fail but was marked complete with no invoices. Case 26 was rejected as expected. Case 20's ground truth calls for a `missing_tax` flag; the implemented policy keeps tax null and checks the total with zero, producing a total mismatch instead. Cases 12, 16, 27 and 29 produced extra invoice records. These are failures, despite some correctly extracted fields. The XLSX failure in 11 and missing invoice in 13 reduce recall.

## Cross-document comparisons

| Source vs reference | Expected | Actual | Backend differences | Evidence |
|---|---|---|---|---|
| 14 vs 15 | match | match | none | [Screenshot](screenshots/compare_1.png) |
| 14 vs 16 | match | match | none | [Screenshot](screenshots/compare_2.png) |
| 14 vs 17 | mismatch | mismatch | subtotal differs across documents, total differs across documents | [Screenshot](screenshots/compare_3.png) |
| 14 vs 18 | mismatch | mismatch | total differs across documents | [Screenshot](screenshots/compare_4.png) |
| 14 vs 29 | mismatch | mismatch | subtotal differs across documents, total differs across documents | [Screenshot](screenshots/compare_5.png) |

All five pair classifications matched. The backend comparison surfaced subtotal/total differences for 17 and 29, but did not explicitly report their line-item unit-price or amount differences. Its comparison output should not be read as full line-item verification. The workspace UI compares the first invoice's core fields and also omits line items.

## Live integration checks

- Keyword search: HTTP 200, 2 results, matched case 01, 0.011 s.
- Semantic search: HTTP 200, 20 results, matched case 01, 14.882 s. The shared index contained earlier workspace documents, so this is an integration check, not clean-index retrieval accuracy.
- Audited no-op correction on case 20 returned HTTP 200; tax remained null after reload, invoice fields were unchanged, and an audit event was recorded. [History screenshot](screenshots/correction_history.png).
- Browser CSV export produced 65 rows, including existing workspace records. The raw export is excluded from this repository because it is not dataset-only evidence or an accuracy source.
- No RAG question-answer endpoint with cited answers is implemented; the dataset's example Q&A prompts therefore remain untested. Search result retrieval does not establish answer accuracy or citation quality.

## Case 28: parser-only stress measurement

The 1,000-page PDF yielded 1000 parsed pages and 1000 invoice segments in 6.838 s parsing plus 0.007 s segmentation. Python heap peak was 18.76 MB; AI requests: 0. [Source page screenshot](screenshots/28_source_page.png). This does not measure full extraction, database persistence, index load, UI responsiveness, or concurrent throughput.

## Targeted rerun after processing fixes

10 affected cases were uploaded again through the live API after header-aware spreadsheet parsing, same-ID page grouping, zero-page PDF rejection and rotated-image OCR fallback were added. This is a targeted regression run, not a replacement for the 28-case baseline above. In this subset, 11/11 expected invoices were matched, 81/88 labeled fields and 33/35 line items matched, and the corrupted PDF failed. Raw responses and timings are in [postfix results](postfix_results.json) and [postfix scores](postfix_scores.json).

| Case | Status; invoices found/expected | Fields | Items | Time (s) | Screenshot |
|---|---|---:|---:|---:|---|
| 09 | complete; 1/1 | 8/8 | 2/2 | 16.170 | [View](screenshots/postfix_09_fields.png) |
| 10 | complete; 1/1 | 1/8 | 0/2 | 20.408 | [View](screenshots/postfix_10_fields.png) |
| 11 | complete; 2/2 | 16/16 | 4/4 | 4.140 | [View](screenshots/postfix_11_fields.png) |
| 12 | complete; 1/1 | 8/8 | 2/2 | 78.280 | [View](screenshots/postfix_12_fields.png) |
| 13 | complete; 2/2 | 16/16 | 4/4 | 2.030 | [View](screenshots/postfix_13_fields.png) |
| 16 | complete; 1/1 | 8/8 | 1/1 | 2.022 | [View](screenshots/postfix_16_fields.png) |
| 18 | complete; 1/1 | 8/8 | 1/1 | 2.022 | [View](screenshots/postfix_18_fields.png) |
| 25 | failed; 0/0 | 0/0 | 0/0 | 4.030 | [View](screenshots/postfix_25_fields.png) |
| 27 | complete; 1/1 | 8/8 | 18/18 | 8.049 | [View](screenshots/postfix_27_fields.png) |
| 29 | complete; 1/1 | 8/8 | 1/1 | 2.024 | [View](screenshots/postfix_29_fields.png) |

Duplicate and cross-document warnings in the rerun reflect the shared workspace, which contains the original benchmark uploads and earlier records. Case 12 took 78.280 s while the restarted vector encoder warmed up. Rotation recovery made case 09 fully correct; case 10 remained a blurred-image OCR failure (1/8 fields, 0/2 items). The full dataset accuracy after these fixes is unmeasured; no full-run metric is inferred from this subset.

## Screenshot gallery

The images below are browser captures of the saved document review UI. Screenshots show the rendered output, while [raw API results](live_results.json), [field-level scores](scores.json), [pair results](cross_pair_scores.json), [integration checks](integration_checks.json), and [stress results](stress_parser.json) retain the underlying measurements.

<details><summary>Case 01: Correct digital invoice</summary>

![Case 01: 01_fields.png](screenshots/01_fields.png)

</details>

<details><summary>Case 02: Zero tax is a real value, not a missing field</summary>

![Case 02: 02_fields.png](screenshots/02_fields.png)

</details>

<details><summary>Case 03: Currency and thousands separators</summary>

![Case 03: 03_fields.png](screenshots/03_fields.png)

</details>

<details><summary>Case 04: Image-only PDF: OCR required</summary>

![Case 04: 04_fields.png](screenshots/04_fields.png)

</details>

<details><summary>Case 05: Low-quality scanned PDF</summary>

![Case 05: 05_fields.png](screenshots/05_fields.png)

</details>

<details><summary>Case 06: Simulated photographed invoice</summary>

![Case 06: 06_fields.png](screenshots/06_fields.png)

</details>

<details><summary>Case 07: PNG receipt</summary>

![Case 07: 07_fields.png](screenshots/07_fields.png)

</details>

<details><summary>Case 08: TIFF scan</summary>

![Case 08: 08_fields.png](screenshots/08_fields.png)

</details>

<details><summary>Case 09: 90-degree rotation</summary>

![Case 09: 09_fields.png](screenshots/09_fields.png)

</details>

<details><summary>Case 10: Moderate blur and downsampling</summary>

![Case 10: 10_fields.png](screenshots/10_fields.png)

</details>

<details><summary>Case 11: Two invoices and four line items on two sheets</summary>

![Case 11: 11_fields.png](screenshots/11_fields.png)

</details>

<details><summary>Case 12: Actual BIFF8 legacy XLS with two sheets</summary>

![Case 12: 12_fields.png](screenshots/12_fields.png)

![Case 12: 12_invoice_2.png](screenshots/12_invoice_2.png)

</details>

<details><summary>Case 13: CSV grouped by invoice identifier; header fields repeated per line item</summary>

![Case 13: 13_fields.png](screenshots/13_fields.png)

</details>

<details><summary>Case 14: Cross verification source PDF</summary>

![Case 14: 14_fields.png](screenshots/14_fields.png)

</details>

<details><summary>Case 15: Matching PDF reference</summary>

![Case 15: 15_fields.png](screenshots/15_fields.png)

</details>

<details><summary>Case 16: Matching Excel reference</summary>

![Case 16: 16_fields.png](screenshots/16_fields.png)

![Case 16: 16_invoice_2.png](screenshots/16_invoice_2.png)

</details>

<details><summary>Case 17: Internally valid PDF but differs from source</summary>

![Case 17: 17_fields.png](screenshots/17_fields.png)

</details>

<details><summary>Case 18: CSV total differs from PDF and fails financial check</summary>

![Case 18: 18_fields.png](screenshots/18_fields.png)

</details>

<details><summary>Case 19: Subtotal + tax mismatch</summary>

![Case 19: 19_fields.png](screenshots/19_fields.png)

![Case 19: 19_validation.png](screenshots/19_validation.png)

</details>

<details><summary>Case 20: Missing tax must remain null</summary>

![Case 20: 20_fields.png](screenshots/20_fields.png)

![Case 20: 20_validation.png](screenshots/20_validation.png)

</details>

<details><summary>Case 21: Missing invoice number must remain null</summary>

![Case 21: 21_fields.png](screenshots/21_fields.png)

![Case 21: 21_validation.png](screenshots/21_validation.png)

</details>

<details><summary>Case 22: Line amount differs from quantity times price and line amounts sum to wrong subtotal</summary>

![Case 22: 22_fields.png](screenshots/22_fields.png)

![Case 22: 22_validation.png](screenshots/22_validation.png)

</details>

<details><summary>Case 23: Non-numeric total must be null/invalid and flagged</summary>

![Case 23: 23_fields.png](screenshots/23_fields.png)

![Case 23: 23_validation.png](screenshots/23_validation.png)

</details>

<details><summary>Case 24: Byte-identical duplicate of 01; upload original first</summary>

![Case 24: 24_fields.png](screenshots/24_fields.png)

![Case 24: 24_validation.png](screenshots/24_validation.png)

</details>

<details><summary>Case 25: Truncated invalid PDF must fail safely</summary>

![Case 25: 25_fields.png](screenshots/25_fields.png)

![Case 25: 25_validation.png](screenshots/25_validation.png)

</details>

<details><summary>Case 26: Unsupported extension must be rejected</summary>

![Case 26: 26_rejected_upload.png](screenshots/26_rejected_upload.png)

</details>

<details><summary>Case 27: One invoice spans three pages; 18 distinct line items</summary>

![Case 27: 27_fields.png](screenshots/27_fields.png)

![Case 27: 27_invoice_2.png](screenshots/27_invoice_2.png)

![Case 27: 27_invoice_3.png](screenshots/27_invoice_3.png)

</details>

<details><summary>Case 29: PDF versus Excel: internally valid but different subtotal and total</summary>

![Case 29: 29_fields.png](screenshots/29_fields.png)

![Case 29: 29_invoice_2.png](screenshots/29_invoice_2.png)

</details>

<details><summary>Case 28: stress source page</summary>

![Case 28 source page](screenshots/28_source_page.png)

</details>

## Reproduce scoring and report

From the project root in PowerShell, with the configured backend environment and services running:

```powershell
cd backend
.\.venv\Scripts\python.exe evaluate_dataset_live.py  # Live run; creates new documents and incurs model requests
.\.venv\Scripts\python.exe score_dataset_live.py
.\.venv\Scripts\python.exe render_dataset_report.py
```

The saved results are the evidence for this report; rerunning against a different workspace or model state may produce different results. Screenshot capture uses `frontend/e2e/capture_dataset.mjs`. The parser-only stress script is `backend/benchmark_dataset_stress.py`.
