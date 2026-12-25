# AI-Powered Document Intelligence System

An end-to-end automated document processing pipeline built with **FastAPI**, **React (Vite)**, **Tesseract OCR**, and **Google Gemini AI**. It supports multi-file uploads, OCR text extraction, structured JSON data extraction (including Bengali & English documents), automated validation, manual review/correction, and reprocessing.

## Features

- **Multi-Format Upload:** Supports `PDF`, `JPG`, `PNG`, `TIFF`, `XLSX`, `XLS`, and `CSV` files.
- **Hybrid Extraction Pipeline:** Uses **PyMuPDF** for digital PDFs, **Tesseract OCR** for scanned documents/images, and **Google Gemini** (`gemini-3.5-flash-lite`) for structured field extraction.
- **Automated Validation:** Checks for missing required fields (`invoice_number`, `invoice_date`, `supplier_name`, `total`) and flags documents as `Needs Review`.
- **Interactive Dashboard:** Built with React & Lucide icons featuring:
  - Real-time status monitoring (`Pending`, `Processing`, `Completed`, `Failed`) with auto-polling
  - Search and status filtering
  - Tabbed inspector (**Details & Review**, **Extracted JSON**, **Raw OCR Text**)
  - Manual correction form with instant re-validation
  - One-click document reprocessing

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, SQLite, PyMuPDF, Pytesseract, Google GenAI SDK
- **Frontend:** React, Vite, Lucide React, CSS3

## Project Structure

```text
doc-intelligence-system/
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   ├── ai_extractor.py
│   │   │   ├── document_processor.py
│   │   │   └── validator.py
│   │   ├── database.py
│   │   ├── main.py
│   │   └── models.py
│   ├── .env
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   └── package.json
└── README.md