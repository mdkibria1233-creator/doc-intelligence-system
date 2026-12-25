import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is not set in the .env file.")

client = genai.Client(api_key=api_key)


def extract_invoice_data(raw_text: str) -> dict:
    """Use Gemini API to extract structured invoice fields as JSON without hallucinating missing data."""
    prompt = f"""
    You are an expert AI document intelligence system. Extract the following fields from the provided document text.
    Return ONLY a valid JSON object matching the exact schema below.

    Rules:
    - If a field is missing, unclear, or not present in the text, set its value to null. Do NOT invent or guess values.
    - Convert numeric values (subtotal, tax, total, quantity, unit_price, line_total) to numbers (float) where possible, otherwise null.
    - Keep dates in YYYY-MM-DD format if clearly identifiable, otherwise keep the original string or null.

    JSON Schema:
    {{
        "invoice_number": string or null,
        "invoice_date": string or null,
        "supplier_name": string or null,
        "customer_name": string or null,
        "currency": string or null,
        "subtotal": float or null,
        "tax": float or null,
        "total": float or null,
        "line_items": [
            {{
                "description": string or null,
                "quantity": float or null,
                "unit_price": float or null,
                "line_total": float or null
            }}
        ]
    }}

    Document Text:
    \"\"\"
    {raw_text}
    \"\"\"
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        raise RuntimeError(f"AI extraction failed: {str(e)}")