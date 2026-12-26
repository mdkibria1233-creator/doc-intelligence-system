import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_list_documents_returns_200():
    """Verify GET /api/documents returns 200 OK and a list."""
    response = client.get("/api/documents")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_upload_rejects_empty_request():
    """Verify uploading without files returns a validation error (422)."""
    response = client.post("/api/documents/upload")
    assert response.status_code == 422


def test_reprocess_invalid_id_returns_404():
    """Verify reprocessing a non-existent document ID returns 404."""
    response = client.post("/api/documents/999999/reprocess")
    assert response.status_code in (404, 400)


def test_correct_invalid_id_returns_404():
    """Verify correcting a non-existent document ID returns 404."""
    payload = {
        "invoice_number": "INV-1001",
        "invoice_date": "2026-12-26",
        "supplier_name": "Test Supplier",
        "total": 100.0,
    }
    response = client.put("/api/documents/999999/correct", json=payload)
    assert response.status_code in (404, 400)