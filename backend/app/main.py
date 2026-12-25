import os
import time
import shutil
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from dotenv import load_dotenv

from app.database import engine, Base, get_db, SessionLocal
from app.models import Document
from app.services.document_processor import process_document
from app.services.ai_extractor import extract_invoice_data
from app.services.validator import validate_invoice_data

load_dotenv()

# Create database tables automatically on startup
Base.metadata.create_all(bind=engine)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "../uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="AI-Powered Document Intelligence System",
    description="Automated OCR, AI extraction, validation, and searchable document API.",
    version="1.0.0",
)

# Enable CORS so the React/Next.js frontend can connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ManualCorrectionRequest(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    supplier_name: Optional[str] = None
    customer_name: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    line_items: Optional[list] = None


def run_document_pipeline(doc_id: int):
    """Background worker that processes a document, extracts invoice data, and validates it."""
    db = SessionLocal()
    start_time = time.time()
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        db.close()
        return

    try:
        doc.status = "processing"
        doc.error_message = None
        db.commit()

        # Step 1: Document Processing (PDF / OCR / Excel / CSV)
        proc_result = process_document(doc.file_path)
        doc.raw_text = proc_result["raw_text"]
        doc.page_count = proc_result["page_count"]
        doc.extraction_method = proc_result["method"]

        # Step 2: AI Information Extraction using Gemini
        extracted = extract_invoice_data(doc.raw_text)
        doc.extracted_json = extracted
        doc.invoice_number = extracted.get("invoice_number")
        doc.invoice_date = extracted.get("invoice_date")
        doc.supplier_name = extracted.get("supplier_name")
        doc.customer_name = extracted.get("customer_name")
        doc.currency = extracted.get("currency")
        doc.subtotal = extracted.get("subtotal")
        doc.tax = extracted.get("tax")
        doc.total = extracted.get("total")

        # Step 3: Check duplicate invoice numbers against existing records
        existing_rows = (
            db.query(Document.invoice_number)
            .filter(Document.id != doc.id, Document.invoice_number.isnot(None))
            .all()
        )
        existing_numbers = {r[0].strip() for r in existing_rows if r[0]}

        validation = validate_invoice_data(extracted, existing_numbers)
        doc.is_valid = validation["is_valid"]
        doc.needs_manual_review = validation["needs_manual_review"]
        doc.validation_errors = validation["errors"]
        doc.validation_warnings = validation["warnings"]

        doc.status = "completed"
    except Exception as e:
        doc.status = "failed"
        doc.error_message = str(e)
        doc.needs_manual_review = True
    finally:
        doc.processing_time_sec = round(time.time() - start_time, 2)
        db.commit()
        db.close()


@app.get("/")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "AI Document Intelligence System"}


@app.post("/api/documents/upload")
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload one or multiple documents and queue them for background processing."""
    uploaded_docs = []
    for file in files:
        ext = os.path.splitext(file.filename)[1].lower().replace(".", "")
        safe_filename = f"{int(time.time() * 1000)}_{file.filename}"
        file_path = os.path.join(UPLOAD_DIR, safe_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        doc = Document(
            filename=file.filename,
            file_path=file_path,
            file_type=ext,
            status="pending",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        background_tasks.add_task(run_document_pipeline, doc.id)
        uploaded_docs.append({"id": doc.id, "filename": doc.filename, "status": doc.status})

    return {"message": f"{len(uploaded_docs)} file(s) queued for processing.", "documents": uploaded_docs}


@app.get("/api/documents")
def list_documents(
    q: Optional[str] = Query(None, description="Keyword search across invoice fields and raw text"),
    status: Optional[str] = Query(None, description="Filter by status: pending, processing, completed, failed"),
    needs_review: Optional[bool] = Query(None, description="Filter documents needing manual review"),
    db: Session = Depends(get_db),
):
    """List and search processed documents with optional keyword and status filters."""
    query = db.query(Document)

    if status:
        query = query.filter(Document.status == status)
    if needs_review is not None:
        query = query.filter(Document.needs_manual_review == needs_review)
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                Document.filename.ilike(search_term),
                Document.invoice_number.ilike(search_term),
                Document.supplier_name.ilike(search_term),
                Document.customer_name.ilike(search_term),
                Document.raw_text.ilike(search_term),
            )
        )

    return query.order_by(Document.created_at.desc()).all()


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int, db: Session = Depends(get_db)):
    """Retrieve full details, extracted JSON, and validation results for a single document."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.put("/api/documents/{doc_id}/correct")
def correct_document(doc_id: int, payload: ManualCorrectionRequest, db: Session = Depends(get_db)):
    """Apply manual corrections to extracted fields and re-run validation."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    updated_data = doc.extracted_json.copy() if doc.extracted_json else {}
    updates = payload.model_dump(exclude_unset=True)

    for key, value in updates.items():
        updated_data[key] = value
        if hasattr(doc, key):
            setattr(doc, key, value)

    doc.extracted_json = updated_data

    # Re-validate after manual correction
    existing_rows = (
        db.query(Document.invoice_number)
        .filter(Document.id != doc.id, Document.invoice_number.isnot(None))
        .all()
    )
    existing_numbers = {r[0].strip() for r in existing_rows if r[0]}
    validation = validate_invoice_data(updated_data, existing_numbers)

    doc.is_valid = validation["is_valid"]
    doc.needs_manual_review = validation["needs_manual_review"]
    doc.validation_errors = validation["errors"]
    doc.validation_warnings = validation["warnings"]

    db.commit()
    db.refresh(doc)
    return {"message": "Correction saved and re-validated.", "document": doc}


@app.post("/api/documents/{doc_id}/reprocess")
def reprocess_document(doc_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Re-queue a failed or completed document for reprocessing."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status = "pending"
    doc.error_message = None
    db.commit()

    background_tasks.add_task(run_document_pipeline, doc.id)
    return {"message": "Document queued for reprocessing.", "id": doc.id, "status": doc.status}