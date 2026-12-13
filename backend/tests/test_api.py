from fastapi.testclient import TestClient

from app.main import app


def test_health_and_unsupported_upload():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    response = client.post("/documents", files=[("files", ("bad.exe", b"x", "application/octet-stream"))])
    assert response.status_code == 415


def test_rejects_forged_pdf():
    client = TestClient(app)
    response = client.post("/documents", files=[("files", ("fake.pdf", b"not a pdf", "application/pdf"))])
    assert response.status_code == 415
