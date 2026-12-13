"""Render the measured synthetic-dataset report from saved live evidence."""
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "dataset_evidence"
scores = json.loads((OUT / "scores.json").read_text(encoding="utf-8"))
pairs = json.loads((OUT / "cross_pair_scores.json").read_text(encoding="utf-8"))
checks = json.loads((OUT / "integration_checks.json").read_text(encoding="utf-8"))
stress = json.loads((OUT / "stress_parser.json").read_text(encoding="utf-8"))
postfix_path = OUT / "postfix_scores.json"
postfix = json.loads(postfix_path.read_text(encoding="utf-8")) if postfix_path.exists() else []

notes = {
    "01": "All labeled fields and items correct; original PDF preview captured.",
    "02": "Explicit zero tax retained; first vector encoder initialization inflated elapsed time.",
    "03": "BDT amount and currency correct.",
    "04": "Invoice fields correct; one of two line items incorrect.",
    "05": "Subtotal missing and both line items incorrect.",
    "06": "Simulated photo extracted correctly.",
    "07": "PNG receipt extracted correctly.",
    "08": "TIFF scan extracted correctly.",
    "09": "Rotated image OCR failed to recover labeled invoice fields.",
    "10": "Blurred image yielded only one correct invoice field and no correct items.",
    "11": "XLSX processing failed; neither expected invoice was created.",
    "12": "Legacy XLS produced one correct invoice and an extra incomplete invoice; items wrong.",
    "13": "CSV produced one of two expected invoices; two of four items correct.",
    "14": "Source invoice extracted correctly.",
    "15": "Reference extracted correctly; duplicate-number warning reflects shared test workspace.",
    "16": "Main invoice fields correct; an extra incomplete invoice and wrong item were produced.",
    "17": "Expected cross-document subtotal and total differences flagged.",
    "18": "Printed total mismatch and cross-document total difference flagged.",
    "19": "Printed total mismatch flagged without changing source value.",
    "20": "Absent tax stayed null; zero-equivalent total check flagged mismatch. No dedicated missing-tax flag.",
    "21": "Invoice number stayed null and missing-number issue was flagged.",
    "22": "Both line-item arithmetic and subtotal issues were flagged.",
    "23": "Invalid printed total stayed null and missing-total issue was flagged.",
    "24": "Duplicate supplier and invoice number flagged after case 01.",
    "25": "Failure: truncated PDF was marked complete with zero invoices and no error.",
    "26": "Unsupported text upload rejected with HTTP 415.",
    "27": "Three-page invoice split into three invoices; six of 18 items correct.",
    "29": "Main fields correct, but an extra invoice was produced; expected cross-document differences flagged.",
}

image_extra = {
    "12": ["12_invoice_2.png"],
    "16": ["16_invoice_2.png"],
    "19": ["19_validation.png"],
    "20": ["20_validation.png"],
    "21": ["21_validation.png"],
    "22": ["22_validation.png"],
    "23": ["23_validation.png"],
    "24": ["24_validation.png"],
    "25": ["25_validation.png"],
    "27": ["27_invoice_2.png", "27_invoice_3.png"],
    "29": ["29_invoice_2.png"],
}

def pct(a, b):
    return f"{a / b * 100:.1f}%" if b else "n/a"

def case_no(row):
    return row["file"].split("/")[-1][:2]

field_correct = sum(r["correct_fields"] for r in scores)
field_total = sum(r["labeled_fields"] for r in scores)
item_correct = sum(r["correct_line_items"] for r in scores)
item_total = sum(r["labeled_line_items"] for r in scores)
matched = sum(r["matched_invoices"] for r in scores)
expected = sum(r["expected_invoices"] for r in scores)
actual = sum(r["actual_invoices"] for r in scores)
times = sorted(r["elapsed_seconds"] for r in scores)

lines = [
    "# DocFlow synthetic dataset evaluation",
    "",
    "**Run date:** 2026-12-13 (Asia/Dhaka). **Dataset:** [DocuFlow_Test_Dataset](../../DocuFlow_Test_Dataset/README.md). All documents are synthetic. This report records the saved first-pass output before manual correction.",
    "",
    "## Scope and method",
    "",
    "Numbered cases 01–27 and 29 were uploaded through the live API and processed by the running worker, PostgreSQL, ChromaDB and Groq integration. Case 28 was measured separately at the local PDF parser and segmenter, with zero AI requests. Browser screenshots show the corresponding document review screens. Results were scored against the supplied `ground_truth.json`; invoice matching used invoice number, with a single-record fallback when that number was missing. Eight labeled invoice fields were scored per expected invoice: number, date, supplier, customer, currency, subtotal, tax and total. Strings were normalized for whitespace/case; numeric values had 0.01 tolerance. A line item counted as correct only when its description, quantity, unit price and amount matched. The shared workspace can affect duplicate and cross-document warnings. Timings include upload, queue and processing, and are sequential run measurements, not throughput under concurrent load.",
    "",
    "## Measured summary",
    "",
    "| Measure | Result |",
    "|---|---:|",
    f"| Non-stress cases exercised | {len(scores)}/28 |",
    f"| Expected invoices matched | {matched}/{expected} ({pct(matched, expected)} recall) |",
    f"| Matched invoices / produced invoices | {matched}/{actual} ({pct(matched, actual)} record precision) |",
    f"| Labeled invoice fields correct | {field_correct}/{field_total} ({pct(field_correct, field_total)}) |",
    f"| Labeled line items fully correct | {item_correct}/{item_total} ({pct(item_correct, item_total)}) |",
    f"| Missing / extra line items | {sum(r['missing_line_items'] for r in scores)} / {sum(r['extra_line_items'] for r in scores)} |",
    f"| Cases with expected invoices that completed | {sum(bool(r['expected_invoices']) and r['actual_status'] == 'complete' for r in scores)}/26 |",
    f"| Case elapsed time, median / mean / nearest-rank p95 | {statistics.median(times):.3f} / {statistics.mean(times):.3f} / {times[math.ceil(.95 * len(times)) - 1]:.3f} s |",
    f"| Five expected cross-document outcomes | {sum(p['pass'] for p in pairs)}/{len(pairs)} |",
    "",
    "The 184.752 s case 02 includes first-time vector encoder startup. The observed timing distribution is therefore specific to this run. Field accuracy includes missing expected invoices as incorrect; rejected/corrupt cases have no labeled invoice fields. Record precision/recall measure invoice identity matching, not field correctness.",
    "",
    "## Case results",
    "",
    "| Case | Scenario | Status; invoices found/expected | Fields | Items | Time (s) | Finding | Screenshot |",
    "|---|---|---|---:|---:|---:|---|---|",
]
for r in scores:
    n = case_no(r)
    primary = "26_rejected_upload.png" if n == "26" else f"{n}_fields.png"
    lines.append(f"| {n} | {r['scenario']} | {r['actual_status']}; {r['actual_invoices']}/{r['expected_invoices']} | {r['correct_fields']}/{r['labeled_fields']} | {r['correct_line_items']}/{r['labeled_line_items']} | {r['elapsed_seconds']:.3f} | {notes[n]} | [View](screenshots/{primary}) |")
lines += [
    "",
    "**Status caveats:** Case 25 should fail but was marked complete with no invoices. Case 26 was rejected as expected. Case 20's ground truth calls for a `missing_tax` flag; the implemented policy keeps tax null and checks the total with zero, producing a total mismatch instead. Cases 12, 16, 27 and 29 produced extra invoice records. These are failures, despite some correctly extracted fields. The XLSX failure in 11 and missing invoice in 13 reduce recall.",
    "",
    "## Cross-document comparisons",
    "",
    "| Source vs reference | Expected | Actual | Backend differences | Evidence |",
    "|---|---|---|---|---|",
]
for i, p in enumerate(pairs, 1):
    ref = Path(p["reference"]).name
    differences = ", ".join(p["backend_differences"]) or "none"
    lines.append(f"| 14 vs {ref[:2]} | {p['expected']} | {p['actual']} | {differences} | [Screenshot](screenshots/compare_{i}.png) |")
lines += [
    "",
    "All five pair classifications matched. The backend comparison surfaced subtotal/total differences for 17 and 29, but did not explicitly report their line-item unit-price or amount differences. Its comparison output should not be read as full line-item verification. The workspace UI compares the first invoice's core fields and also omits line items.",
    "",
    "## Live integration checks",
    "",
    f"- Keyword search: HTTP {checks['keyword']['http_status']}, {checks['keyword']['result_count']} results, matched case 01, {checks['keyword']['elapsed_seconds']:.3f} s.",
    f"- Semantic search: HTTP {checks['semantic']['http_status']}, {checks['semantic']['result_count']} results, matched case 01, {checks['semantic']['elapsed_seconds']:.3f} s. The shared index contained earlier workspace documents, so this is an integration check, not clean-index retrieval accuracy.",
    "- Audited no-op correction on case 20 returned HTTP 200; tax remained null after reload, invoice fields were unchanged, and an audit event was recorded. [History screenshot](screenshots/correction_history.png).",
    "- Browser CSV export produced 65 rows, including existing workspace records. The raw export is excluded from this repository because it is not dataset-only evidence or an accuracy source.",
    "- No RAG question-answer endpoint with cited answers is implemented; the dataset's example Q&A prompts therefore remain untested. Search result retrieval does not establish answer accuracy or citation quality.",
    "",
    "## Case 28: parser-only stress measurement",
    "",
    f"The 1,000-page PDF yielded {stress['pages_parsed']} parsed pages and {stress['invoice_segments']} invoice segments in {stress['parse_seconds']:.3f} s parsing plus {stress['segmentation_seconds']:.3f} s segmentation. Python heap peak was {stress['python_heap_peak_mb']:.2f} MB; AI requests: {stress['ai_requests']}. [Source page screenshot](screenshots/28_source_page.png). This does not measure full extraction, database persistence, index load, UI responsiveness, or concurrent throughput.",
    "",
    "## Screenshot gallery",
    "",
    "The images below are browser captures of the saved document review UI. Screenshots show the rendered output, while [raw API results](live_results.json), [field-level scores](scores.json), [pair results](cross_pair_scores.json), [integration checks](integration_checks.json), and [stress results](stress_parser.json) retain the underlying measurements.",
    "",
]
if postfix:
    post_fields = sum(r["correct_fields"] for r in postfix)
    post_labeled = sum(r["labeled_fields"] for r in postfix)
    post_items = sum(r["correct_line_items"] for r in postfix)
    post_labeled_items = sum(r["labeled_line_items"] for r in postfix)
    rerun = [
        "## Targeted rerun after processing fixes",
        "",
        (f"{len(postfix)} affected cases were uploaded again through the live API after header-aware spreadsheet parsing, same-ID page grouping, zero-page PDF rejection and rotated-image OCR fallback were added. This is a targeted regression run, not a replacement for the 28-case baseline above. In this subset, "
         f"{sum(r['matched_invoices'] for r in postfix)}/{sum(r['expected_invoices'] for r in postfix)} expected invoices were matched, {post_fields}/{post_labeled} labeled fields and {post_items}/{post_labeled_items} line items matched, and the corrupted PDF failed. Raw responses and timings are in [postfix results](postfix_results.json) and [postfix scores](postfix_scores.json)."),
        "",
        "| Case | Status; invoices found/expected | Fields | Items | Time (s) | Screenshot |",
        "|---|---|---:|---:|---:|---|",
    ]
    for r in postfix:
        n = case_no(r)
        rerun.append(f"| {n} | {r['actual_status']}; {r['actual_invoices']}/{r['expected_invoices']} | {r['correct_fields']}/{r['labeled_fields']} | {r['correct_line_items']}/{r['labeled_line_items']} | {r['elapsed_seconds']:.3f} | [View](screenshots/postfix_{n}_fields.png) |")
    rerun += [
        "",
        "Duplicate and cross-document warnings in the rerun reflect the shared workspace, which contains the original benchmark uploads and earlier records. Case 12 took 78.280 s while the restarted vector encoder warmed up. Rotation recovery made case 09 fully correct; case 10 remained a blurred-image OCR failure (1/8 fields, 0/2 items). The full dataset accuracy after these fixes is unmeasured; no full-run metric is inferred from this subset.",
        "",
    ]
    insert_at = lines.index("## Screenshot gallery")
    lines[insert_at:insert_at] = rerun
for r in scores:
    n = case_no(r)
    primary = "26_rejected_upload.png" if n == "26" else f"{n}_fields.png"
    files = [primary] + image_extra.get(n, [])
    lines += [f"<details><summary>Case {n}: {r['scenario']}</summary>", ""]
    for f in files:
        lines.append(f"![Case {n}: {f}](screenshots/{f})")
        lines.append("")
    lines += ["</details>", ""]
lines += [
    "<details><summary>Case 28: stress source page</summary>",
    "",
    "![Case 28 source page](screenshots/28_source_page.png)",
    "",
    "</details>",
    "",
    "## Reproduce scoring and report",
    "",
    "From the project root in PowerShell, with the configured backend environment and services running:",
    "",
    "```powershell",
    "cd backend",
    ".\\.venv\\Scripts\\python.exe evaluate_dataset_live.py  # Live run; creates new documents and incurs model requests",
    ".\\.venv\\Scripts\\python.exe score_dataset_live.py",
    ".\\.venv\\Scripts\\python.exe render_dataset_report.py",
    "```",
    "",
    "The saved results are the evidence for this report; rerunning against a different workspace or model state may produce different results. Screenshot capture uses `frontend/e2e/capture_dataset.mjs`. The parser-only stress script is `backend/benchmark_dataset_stress.py`.",
]

(OUT / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Rendered {len(scores)} live cases, {len(pairs)} pairs and stress case 28")
