"""Evaluate against a supplied JSONL manifest; never substitute mock labels."""
import argparse
import json
import time
from pathlib import Path

from app.extraction import extract_invoice
from app.processing import invoice_segments, parse_document

FIELDS = ("invoice_number", "invoice_date", "supplier_name", "customer_name", "subtotal", "tax", "total", "currency")


def evaluate(manifest: Path):
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("Manifest contains no labeled examples")
    correct = total_fields = successes = 0
    timings = []
    errors = []
    for row in rows:
        start = time.perf_counter()
        try:
            pages = parse_document((manifest.parent / row["file"]).resolve())
            groups = invoice_segments(pages)
            if len(groups) != 1:
                raise ValueError("Evaluation row must contain exactly one invoice segment")
            prediction = extract_invoice("\n".join(page.text for page in groups[0]), [page.page for page in groups[0]])
            for field in FIELDS:
                if field in row["expected"]:
                    total_fields += 1
                    correct += str(getattr(prediction, field) or "").casefold() == str(row["expected"][field] or "").casefold()
            successes += 1
        except Exception as exc:
            errors.append({"file": row.get("file"), "error": f"{type(exc).__name__}: processing failed"})
        timings.append(time.perf_counter() - start)
    count = len(rows)
    return {"documents": count, "field_accuracy": correct / total_fields if total_fields else None, "evaluated_fields": total_fields, "mean_processing_seconds": sum(timings) / count, "success_rate": successes / count, "failure_rate": (count - successes) / count, "errors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.manifest), indent=2))
