import os
import fitz  # PyMuPDF
import pytesseract
# Point pytesseract to the default Windows Tesseract installation path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
from PIL import Image
import cv2
import numpy as np
import pandas as pd


def preprocess_image_for_ocr(image_bytes: bytes) -> Image.Image:
    """Apply grayscale, denoising, and Otsu thresholding to improve OCR accuracy."""
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("Corrupted or unreadable image file.")
    img = cv2.medianBlur(img, 3)
    _, thresh = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return Image.fromarray(thresh)


def extract_text_from_pdf(file_path: str) -> dict:
    """Extract text from multi-page digital PDFs, falling back to OCR for scanned pages."""
    doc = fitz.open(file_path)
    pages_text = []
    used_ocr = False

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text").strip()
        if len(text) < 20:  # Likely a scanned page if minimal embedded text is found
            pix = page.get_pixmap(dpi=300)
            img_bytes = pix.tobytes("png")
            processed_img = preprocess_image_for_ocr(img_bytes)
            text = pytesseract.image_to_string(processed_img)
            used_ocr = True
        pages_text.append(f"--- Page {page_num + 1} ---\n{text}")

    doc.close()
    return {
        "raw_text": "\n\n".join(pages_text),
        "page_count": len(pages_text),
        "method": "ocr_fallback" if used_ocr else "digital_pdf"
    }


def extract_text_from_image(file_path: str) -> dict:
    """Extract text from JPG, PNG, and TIFF images using OCR."""
    with open(file_path, "rb") as f:
        img_bytes = f.read()
    processed_img = preprocess_image_for_ocr(img_bytes)
    text = pytesseract.image_to_string(processed_img)
    return {
        "raw_text": text.strip(),
        "page_count": 1,
        "method": "image_ocr"
    }


def extract_from_spreadsheet(file_path: str, ext: str) -> dict:
    """Parse CSV and multi-sheet Excel files into structured data and raw text."""
    if ext == ".csv":
        df = pd.read_csv(file_path)
        return {
            "raw_text": df.to_csv(index=False),
            "sheets": {"Sheet1": df.fillna("").to_dict(orient="records")},
            "page_count": 1,
            "method": "csv_parser"
        }
    else:
        excel_file = pd.ExcelFile(file_path)
        all_sheets = {}
        text_parts = []
        for sheet_name in excel_file.sheet_names:
            df = excel_file.parse(sheet_name)
            all_sheets[sheet_name] = df.fillna("").to_dict(orient="records")
            text_parts.append(f"--- Sheet: {sheet_name} ---\n{df.to_csv(index=False)}")
        return {
            "raw_text": "\n\n".join(text_parts),
            "sheets": all_sheets,
            "page_count": len(excel_file.sheet_names),
            "method": "excel_parser"
        }


def process_document(file_path: str) -> dict:
    """Route the uploaded file to the appropriate extraction pipeline based on extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in [".jpg", ".jpeg", ".png", ".tiff", ".tif"]:
        return extract_text_from_image(file_path)
    elif ext in [".xlsx", ".xls", ".csv"]:
        return extract_from_spreadsheet(file_path, ext)
    else:
        raise ValueError(f"Unsupported file format: {ext}")