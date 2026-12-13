"""Score saved live API results against the supplied synthetic ground truth."""
import argparse
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "docs" / "dataset_evidence"
FIELDS = ("invoice_number", "invoice_date", "supplier_name", "customer_name", "currency", "subtotal", "tax", "total")
NUMERIC = {"subtotal", "tax", "total", "quantity", "unit_price", "amount"}


def equal(field, expected, actual):
    if expected is None or actual is None:
        return expected is None and actual is None
    if field in NUMERIC:
        try:
            return abs(Decimal(str(expected).replace(",", "")) - Decimal(str(actual).replace(",", ""))) <= Decimal("0.01")
        except InvalidOperation:
            return False
    return re.sub(r"\s+", " ", str(expected)).strip().casefold() == re.sub(r"\s+", " ", str(actual)).strip().casefold()


def align(expected, actual):
    """Match invoices by ID; use position only for a single missing-ID case."""
    remaining = list(actual)
    pairs = []
    for item in expected:
        match = next((candidate for candidate in remaining
                      if item.get("invoice_number") and equal("invoice_number", item["invoice_number"], candidate.get("invoice_number"))), None)
        if match is None and len(expected) == len(actual) == 1:
            match = remaining[0]
        if match is not None:
            remaining.remove(match)
        pairs.append((item, match))
    return pairs, remaining


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=EVIDENCE / "live_results.json")
    parser.add_argument("--output", type=Path, default=EVIDENCE / "scores.json")
    args = parser.parse_args()
    truth = json.loads((ROOT / "DocuFlow_Test_Dataset" / "ground_truth.json").read_text(encoding="utf-8"))["documents"]
    results = json.loads(args.results.read_text(encoding="utf-8"))
    scored = []
    for case in truth:
        name = case["file"]
        if name not in results:
            continue
        run = results[name]
        doc = run.get("document", {})
        predicted = doc.get("invoices", [])
        pairs, extra = align(case["invoices"], predicted)
        field_correct = field_total = item_correct = item_total = missing_items = extra_items = 0
        field_errors = []
        for expected, actual in pairs:
            for field in FIELDS:
                if field not in expected:
                    continue
                field_total += 1
                if actual is not None and equal(field, expected[field], actual.get(field)):
                    field_correct += 1
                else:
                    field_errors.append({"invoice": expected.get("invoice_number"), "field": field,
                                         "expected": expected[field], "actual": actual.get(field) if actual else None})
            wanted = expected.get("line_items", [])
            found = list(actual.get("line_items") or []) if actual else []
            for item in wanted:
                item_total += 1
                matched = next((x for x in found if equal("description", item.get("description"), x.get("description"))), None)
                if matched is None:
                    missing_items += 1
                else:
                    found.remove(matched)
                    if all(equal(field, item.get(field), matched.get(field)) for field in ("quantity", "unit_price", "amount")):
                        item_correct += 1
            extra_items += len(found)
        extra_items += sum(len(x.get("line_items") or []) for x in extra)
        scored.append({"file": name, "scenario": case["scenario"], "expected_status": case["expected_status"],
                       "actual_status": doc.get("status", f"HTTP {run['upload_http_status']}"),
                       "needs_review": doc.get("needs_review"), "expected_invoices": len(case["invoices"]),
                       "actual_invoices": len(predicted), "matched_invoices": sum(actual is not None for _, actual in pairs),
                       "correct_fields": field_correct, "labeled_fields": field_total, "field_errors": field_errors,
                       "correct_line_items": item_correct, "labeled_line_items": item_total,
                       "missing_line_items": missing_items, "extra_line_items": extra_items,
                       "expected_flags": case.get("expected_validation_errors", []),
                       "actual_validation": doc.get("validation", []), "elapsed_seconds": run["elapsed_seconds"],
                       "document_id": run.get("document_id")})
    args.output.write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")
    successful = [r for r in scored if r["expected_invoices"] and r["actual_status"] == "complete"]
    total_fields = sum(r["labeled_fields"] for r in scored if r["expected_invoices"])
    correct_fields = sum(r["correct_fields"] for r in scored)
    print(json.dumps({"cases_scored": len(scored), "processing_complete": len(successful),
                      "field_accuracy": correct_fields / total_fields if total_fields else None,
                      "correct_fields": correct_fields, "labeled_fields": total_fields,
                      "matched_invoices": sum(r["matched_invoices"] for r in scored),
                      "expected_invoices": sum(r["expected_invoices"] for r in scored),
                      "correct_line_items": sum(r["correct_line_items"] for r in scored),
                      "labeled_line_items": sum(r["labeled_line_items"] for r in scored)}, indent=2))


if __name__ == "__main__":
    main()
