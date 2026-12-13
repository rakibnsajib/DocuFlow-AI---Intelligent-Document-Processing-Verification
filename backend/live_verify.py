"""Exercise upload API, PostgreSQL queue, worker, validation, and Chroma."""
import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.search import semantic
from app.worker import run_once

ROOT = Path(__file__).parent / "tests" / "fixtures"
NAMES = ("invoice.pdf", "invoice.jpg", "invoice.png", "invoice.tiff", "invoice.xlsx", "invoice.xls", "invoice.csv")
EXPECTED = json.loads((ROOT / "manifest.jsonl").read_text(encoding="utf-8").splitlines()[0])["expected"]
client = TestClient(app)

results = []
for name in NAMES:
    with (ROOT / name).open("rb") as stream:
        response = client.post("/documents", files={"files": (name, stream)})
    assert response.status_code == 202, (name, response.status_code, response.text)
    doc_id = response.json()[0]["id"]
    start = time.perf_counter()
    for _ in range(10):
        assert run_once()
        current = client.get(f"/documents/{doc_id}").json()
        if current["status"] in {"complete", "failed"}:
            break
    elapsed = time.perf_counter() - start
    doc = client.get(f"/documents/{doc_id}").json()
    prediction = doc["invoices"][0] if doc["invoices"] else {}
    correct = sum(str(prediction.get(field) or "").casefold() == str(value).casefold() for field, value in EXPECTED.items())
    results.append({"file": name, "id": doc_id, "status": doc["status"], "seconds": round(elapsed, 3), "correct_fields": correct, "evaluated_fields": len(EXPECTED), "validation": doc["validation"], "error": doc["error"]})

keyword = client.get("/documents", params={"q": "DEMO-2026-001"})
semantic_ids = semantic("Acme Office Supplies invoice")
count = len(results)
successes = sum(row["status"] == "complete" for row in results)
report = {"documents": count, "field_accuracy": sum(row["correct_fields"] for row in results) / (count * len(EXPECTED)), "mean_processing_seconds": sum(row["seconds"] for row in results) / count, "success_rate": successes / count, "failure_rate": (count - successes) / count, "keyword_result_count": len(keyword.json()), "semantic_result_count": len(semantic_ids), "results": results}
print(json.dumps(report, indent=2))
