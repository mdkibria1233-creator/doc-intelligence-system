from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, JSON
from app.database import Base


class Document(Base):
    """Stores document metadata, raw OCR/extracted text, structured JSON, and validation status."""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # pdf, jpg, png, xlsx, csv, etc.
    status = Column(String, default="pending")  # pending, processing, completed, failed
    extraction_method = Column(String, nullable=True)  # digital_pdf, ocr_fallback, image_ocr, excel_parser
    page_count = Column(Integer, default=1)
    raw_text = Column(Text, nullable=True)

    # Structured fields extracted by AI
    invoice_number = Column(String, index=True, nullable=True)
    invoice_date = Column(String, nullable=True)
    supplier_name = Column(String, index=True, nullable=True)
    customer_name = Column(String, nullable=True)
    currency = Column(String, nullable=True)
    subtotal = Column(Float, nullable=True)
    tax = Column(Float, nullable=True)
    total = Column(Float, nullable=True)
    extracted_json = Column(JSON, nullable=True)

    # Validation results
    is_valid = Column(Boolean, default=True)
    needs_manual_review = Column(Boolean, default=False)
    validation_errors = Column(JSON, default=list)
    validation_warnings = Column(JSON, default=list)
    error_message = Column(Text, nullable=True)  # For failed jobs

    # Processing metrics & timestamps
    processing_time_sec = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)