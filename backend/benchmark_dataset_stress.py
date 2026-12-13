"""Measure parsing of the optional 1,000-page fixture without AI requests."""
import json
import time
import tracemalloc
from pathlib import Path

from app.processing import invoice_segments, parse_document


root = Path(__file__).resolve().parent.parent
source = root / "DocuFlow_Test_Dataset" / "09_large_pdf" / "28_stress_1000_pages.pdf"
output = root / "docs" / "dataset_evidence" / "stress_parser.json"
tracemalloc.start()
start = time.perf_counter()
pages = parse_document(source)
parsed = time.perf_counter()
groups = invoice_segments(pages)
finished = time.perf_counter()
_, peak = tracemalloc.get_traced_memory()
result = {"source": str(source.relative_to(root)), "pages_parsed": len(pages),
          "invoice_segments": len(groups), "parse_seconds": round(parsed - start, 3),
          "segmentation_seconds": round(finished - parsed, 3),
          "python_heap_peak_mb": round(peak / 1024 / 1024, 2),
          "ai_requests": 0, "scope": "local parser and segmentation only"}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
