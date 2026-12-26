# AI-Powered Document Intelligence System

An end-to-end automated document processing pipeline built with **FastAPI**, **React (Vite)**, **Tesseract OCR**, **PyMuPDF**, and **Google Gemini AI**. It supports multi-format uploads, hybrid OCR & text extraction, structured JSON extraction (including Bengali & English documents), automated validation, manual review/correction, search/filtering, and reprocessing.

---

## Key Features

- **Multi-Format Upload & Processing (Task 1):** Supports `PDF`, `JPG`, `PNG`, `TIFF`, `XLSX`, `XLS`, and `CSV` files with background processing.
- **Hybrid Extraction Pipeline:** Uses **PyMuPDF** for digital PDFs, **Tesseract OCR** for scanned documents/images, and structured parsing for Excel/CSV spreadsheets.
- **AI Information Extraction (Task 2):** Uses **Google Gemini (`gemini-3.5-flash-lite`)** to extract `invoice_number`, `invoice_date`, `supplier_name`, `customer_name`, `subtotal`, `tax`, `total`, `currency`, and `line_items` into strict structured JSON without hallucinating missing values.
- **Automated Data Validation (Task 3):** Identifies missing required fields, invalid numeric values, and flags incomplete/inconsistent records as `Needs Review`.
- **REST API & Background Tasks (Task 4):** FastAPI endpoints for upload, status tracking, search, manual correction, and reprocessing.
- **Database & Search (Task 5):** SQLite storage for document metadata, extracted text, structured JSON results, validation errors, and status history with real-time keyword and status filtering.
- **Interactive Frontend Dashboard (Task 6):** React dashboard with multi-file upload, auto-polling status badges, tabbed inspector (**Details & Review**, **Extracted JSON**, **Raw OCR Text**), manual correction form, and one-click reprocessing.

---

## System Architecture

```mermaid
flowchart LR
    A[React Frontend\nlocalhost:5173] -->|Upload / Search / Edit| B[FastAPI Backend\nlocalhost:8000]
    B -->|Store Metadata & Results| C[(SQLite Database\ndoc_intel.db)]
    B -->|Background Task| D{Document Processor}
    D -->|Digital PDF| E[PyMuPDF Text Extractor]
    D -->|Scanned PDF / Image| F[Tesseract OCR]
    D -->|Excel / CSV| G[Pandas / OpenPyXL]
    E & F & G --> H[Gemini AI Extractor\ngemini-3.5-flash-lite]
    H --> I[Data Validator\nMissing & Consistency Checks]
    I --> C