# System Testing & Evaluation Report

## 1. Automated Test Suite Results

Automated API and validation tests were executed using **Pytest (`pytest-9.2.0`)** on **Python 3.15.3 (Windows 64-bit)**.

- **Command:** `cd backend && py -m pytest`
- **Total Tests Collected:** 4
- **Passed:** 4 (100% pass rate)
- **Failed:** 0 (0% failure rate)
- **Total Execution Time:** 5.78 seconds

### Test Coverage Summary
| Test Case | Endpoint / Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- |
| `test_list_documents_returns_200` | `GET /api/documents` | Returns HTTP `200 OK` and a JSON list | PASS |
| `test_upload_rejects_empty_request` | `POST /api/documents/upload` (no file) | Returns HTTP `422 Unprocessable Entity` | PASS |
| `test_reprocess_invalid_id_returns_404` | `POST /api/documents/999999/reprocess` | Returns HTTP `404` / `400` | PASS |
| `test_correct_invalid_id_returns_404` | `PUT /api/documents/999999/correct` | Returns HTTP `404` / `400` | PASS |

*Note: 1 minor `DeprecationWarning` originated internally from `pymupdf` (`typing.ByteString`), with zero impact on functionality.*

## 2. Document Processing & Pipeline Evaluation

The end-to-end pipeline was manually evaluated across multiple real-world document types:
- **Digital PDFs (PyMuPDF):** Extracted cleanly with instant text parsing.
- **Scanned Documents & Images (Tesseract OCR):** Successfully processed `.jpg` images after configuring the Windows Tesseract binary path (`C:\Program Files\Tesseract-OCR\tesseract.exe`), returning `Completed` status.
- **AI Information Extraction (Gemini `gemini-3.5-flash-lite`):** Produced structured JSON matching the required schema (`invoice_number`, `invoice_date`, `supplier_name`, `customer_name`, `subtotal`, `tax`, `total`, `currency`, `line_items`) for both English and Bengali documents without inventing missing values.
- **Validation & Review Workflow:** Missing required fields reliably triggered the `Needs Review` flag, and manual corrections via `PUT /api/documents/{id}/correct` triggered instant re-validation.