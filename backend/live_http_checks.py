"""Run against separately started API and worker processes."""
import json
import time

import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(timeout=20) as client:
    health = client.get(f"{BASE}/health")
    health.raise_for_status()
    upload = client.post(f"{BASE}/documents", files={"files": ("broken.pdf", b"%PDF corrupt", "application/pdf")})
    assert upload.status_code == 202, upload.text
    bad_id = upload.json()[0]["id"]

    def wait_for_failure():
        for _ in range(60):
            record = client.get(f"{BASE}/documents/{bad_id}").json()
            if record["status"] == "failed":
                return record
            time.sleep(1)
        raise TimeoutError("Worker did not mark corrupt PDF failed within 60 seconds")

    failed = wait_for_failure()
    retry = client.post(f"{BASE}/documents/{bad_id}/reprocess")
    assert retry.status_code == 202, retry.text
    failed_again = wait_for_failure()
    history = client.get(f"{BASE}/documents/{bad_id}/history").json()
    assert any(event["kind"] == "requeued" for event in history)

    rows = client.get(f"{BASE}/documents", params={"q": "invoice.pdf"}).json()
    good = next(row for row in rows if row["status"] == "complete" and row["invoices"])
    correction = client.patch(f"{BASE}/documents/{good['id']}/corrections", json={"invoice_index": 0, "invoice": good["invoices"][0], "reason": "Live API correction verification"})
    assert correction.status_code == 200, correction.text
    audit = client.get(f"{BASE}/documents/{good['id']}/history").json()
    assert any(event["kind"] == "corrected" for event in audit)
    semantic = client.get(f"{BASE}/documents", params={"q": "office supplier", "semantic": "true"})
    semantic.raise_for_status()
    print(json.dumps({"health": health.json(), "corrupt_upload_status": failed["status"], "retry_status": failed_again["status"], "failed_attempt_events": sum(event["kind"] == "failed" for event in history), "correction_audited": True, "semantic_result_count": len(semantic.json())}, indent=2))
