"""Run the supplied numbered dataset against the live local API, excluding Groq stress load."""
import argparse
import csv
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "DocuFlow_Test_Dataset"
OUT = ROOT / "docs" / "dataset_evidence"
STATE = OUT / "live_results.json"
API = "http://127.0.0.1:8000"


def save(rows, state=STATE):
    OUT.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", help="Comma-separated case numbers; default is every non-stress case")
    parser.add_argument("--output", type=Path, default=STATE)
    args = parser.parse_args()
    selected = set(args.cases.split(",")) if args.cases else None
    manifest = list(csv.DictReader((DATASET / "test_manifest.csv").open(encoding="utf-8-sig", newline="")))
    rows = json.loads(args.output.read_text(encoding="utf-8")) if args.output.exists() else {}
    with httpx.Client(timeout=60) as client:
        for case in manifest:
            name = case["file"]
            if case["stress_test"].lower() == "true" or name in rows or (selected and path_case_number(name) not in selected):
                continue
            started = time.perf_counter()
            path = DATASET / name
            with path.open("rb") as stream:
                response = client.post(f"{API}/documents", files={"files": (path.name, stream)})
            result = {"file": name, "scenario": case["scenario"], "expected_status": case["expected_status"],
                      "upload_http_status": response.status_code, "started_at_utc": datetime.now(UTC).isoformat()}
            if response.status_code == 202:
                result["document_id"] = response.json()[0]["id"]
                deadline = time.monotonic() + 240
                while time.monotonic() < deadline:
                    document = client.get(f"{API}/documents/{result['document_id']}").json()
                    if document["status"] in ("complete", "failed"):
                        result["document"] = document
                        break
                    time.sleep(2)
                else:
                    result["timed_out"] = True
            else:
                result["error_response"] = response.json()
            result["elapsed_seconds"] = round(time.perf_counter() - started, 3)
            rows[name] = result
            save(rows, args.output)
            status = result.get("document", {}).get("status", f"HTTP {response.status_code}")
            count = len(result.get("document", {}).get("invoices", []))
            print(f"{name}: {status}, {count} invoice(s), {result['elapsed_seconds']} s", flush=True)


def path_case_number(name):
    return Path(name).name[:2]


if __name__ == "__main__":
    main()
