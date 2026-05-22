# extractor.py
# Step 1 — Define the tool_use schema
# Step 2 — Single document extraction with validation-retry loop

import json
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-haiku-4-5"

# ─────────────────────────────────────────────
# STEP 1: TOOL SCHEMA
# Demonstrates required, optional/nullable fields,
# enums with "other", and conflict detection fields
# ─────────────────────────────────────────────

EXTRACT_INVOICE_TOOL = {
    "name": "extract_invoice",
    "description": "Extract structured data from an invoice document.",
    "input_schema": {
        "type": "object",
        "properties": {

            # ── REQUIRED fields ──────────────────────────────────────────
            # These must always be present. If absent from the document,
            # Claude should make its best effort or use "unknown".
            "invoice_number": {
                "type": "string",
                "description": "Invoice identifier. Use 'unknown' if not found."
            },
            "invoice_date": {
                "type": "string",
                "description": "Invoice date in ISO format YYYY-MM-DD. Use 'unknown' if not found."
            },
            "vendor_name": {
                "type": "string",
                "description": "Name of the vendor or supplier issuing the invoice."
            },
            "client_name": {
                "type": "string",
                "description": "Name of the client or buyer."
            },
            "total_amount": {
                "type": "number",
                "description": "Final total amount due, as a number only (no currency symbols)."
            },
            "currency": {
                "type": "string",
                "enum": ["USD", "GBP", "EUR", "AUD", "MXN", "other"],
                "description": "Currency of the invoice."
            },

            # ── NULLABLE fields ───────────────────────────────────────────
            # These are important but genuinely absent from some documents.
            # Return null when not present — do NOT fabricate values.
            "vat_number": {
                "type": ["string", "null"],
                "description": "Vendor VAT, GST, or tax registration number. null if not present."
            },
            "po_number": {
                "type": ["string", "null"],
                "description": "Purchase order number referenced by the invoice. null if not present."
            },
            "governing_law": {
                "type": ["string", "null"],
                "description": "Jurisdiction or governing law stated in the invoice. null if not stated."
            },

            # ── OPTIONAL structured fields ────────────────────────────────
            "payment_terms": {
                "type": ["string", "null"],
                "description": "Payment terms (e.g. 'net 30', 'due on receipt'). null if not stated."
            },
            "subtotal_amount": {
                "type": ["number", "null"],
                "description": "Pre-tax subtotal. null if only total is stated."
            },
            "tax_amount": {
                "type": ["number", "null"],
                "description": "Tax, VAT, or GST amount. null if not itemised."
            },

            # ── SELF-CORRECTION fields ────────────────────────────────────
            # These implement the arithmetic validation pattern from 4.4.
            # Claude extracts both values so we can detect discrepancies.
            "calculated_total": {
                "type": ["number", "null"],
                "description": "Subtotal + tax if both are present. null if cannot calculate."
            },
            "total_mismatch": {
                "type": "boolean",
                "description": "True if calculated_total does not match total_amount."
            },

            # ── EXTENSIBLE CATEGORISATION ─────────────────────────────────
            # enum with "other" + freeform detail — avoids schema changes
            # when new document types appear.
            "document_type": {
                "type": "string",
                "enum": ["invoice", "tax_invoice", "proforma", "credit_note", "other"],
                "description": "Classification of the document."
            },
            "document_type_detail": {
                "type": ["string", "null"],
                "description": "Only populate when document_type is 'other'. Free text description."
            },

            # ── CONFIDENCE / QUALITY ──────────────────────────────────────
            "extraction_confidence": {
                "type": "string",
                "enum": ["high", "low", "unclear"],
                "description": (
                    "high: all key fields found clearly. "
                    "low: some fields inferred or ambiguous. "
                    "unclear: document structure made extraction unreliable."
                )
            },
            "extraction_notes": {
                "type": ["string", "null"],
                "description": "Any ambiguities, assumptions, or issues encountered during extraction."
            }
        },
        "required": [
            "invoice_number",
            "invoice_date",
            "vendor_name",
            "client_name",
            "total_amount",
            "currency",
            "total_mismatch",
            "document_type",
            "extraction_confidence"
        ]
    }
}

# ─────────────────────────────────────────────
# FEW-SHOT EXAMPLES
# Two examples covering different document formats.
# Each shows reasoning — teaches generalisation, not pattern matching.
# ─────────────────────────────────────────────

FEW_SHOT_EXAMPLES = """
EXAMPLE 1 — Standard structured invoice with all fields:

Document:
INVOICE #INV-2023-055
Date: March 10, 2023
From: TechCorp Ltd | VAT: GB-999888777
To: RetailCo
Services: API development
Subtotal: £10,000 | VAT 20%: £2,000 | Total: £12,000
PO: RET-PO-123 | Terms: Net 30 | Governing Law: England and Wales

Reasoning: Invoice number, date, parties, and total all clearly stated.
VAT number present in standard GB format. PO and governing law both present.
Subtotal (10,000) + tax (2,000) = 12,000 matches stated total — no mismatch.
All key fields found clearly → confidence: high.

Result:
{
  "invoice_number": "INV-2023-055",
  "invoice_date": "2023-03-10",
  "vendor_name": "TechCorp Ltd",
  "client_name": "RetailCo",
  "total_amount": 12000,
  "currency": "GBP",
  "vat_number": "GB-999888777",
  "po_number": "RET-PO-123",
  "governing_law": "England and Wales",
  "payment_terms": "net 30",
  "subtotal_amount": 10000,
  "tax_amount": 2000,
  "calculated_total": 12000,
  "total_mismatch": false,
  "document_type": "invoice",
  "document_type_detail": null,
  "extraction_confidence": "high",
  "extraction_notes": null
}

---

EXAMPLE 2 — Informal invoice missing several fields:

Document:
From: Jane the Designer
To: Local Cafe
Logo design project — flat fee
Total owed: $500
Pay when you can, thanks!

Reasoning: No invoice number stated — use "unknown". No date on document — use "unknown".
No VAT number, PO, governing law, payment terms, subtotal, or tax — all null, not fabricated.
No tax itemised so calculated_total cannot be derived — null.
Informal document with missing fields → confidence: low.

Result:
{
  "invoice_number": "unknown",
  "invoice_date": "unknown",
  "vendor_name": "Jane the Designer",
  "client_name": "Local Cafe",
  "total_amount": 500,
  "currency": "USD",
  "vat_number": null,
  "po_number": null,
  "governing_law": null,
  "payment_terms": null,
  "subtotal_amount": null,
  "tax_amount": null,
  "calculated_total": null,
  "total_mismatch": false,
  "document_type": "invoice",
  "document_type_detail": null,
  "extraction_confidence": "low",
  "extraction_notes": "Informal document. No invoice number, date, or tax details present."
}
"""

SYSTEM_PROMPT = f"""You are an invoice data extraction specialist.
Extract structured data from invoice documents using the extract_invoice tool.

Rules:
- Return null for nullable fields when information is genuinely absent. Never fabricate values.
- Normalise dates to ISO format YYYY-MM-DD.
- Strip currency symbols from amounts — numbers only.
- If subtotal and tax are both present, calculate and populate calculated_total.
- Set total_mismatch to true if calculated_total differs from total_amount by more than 0.01.
- Use extraction_notes to flag ambiguities or assumptions.

{FEW_SHOT_EXAMPLES}
"""


# ─────────────────────────────────────────────
# STEP 2: VALIDATION
# ─────────────────────────────────────────────

def validate_extraction(extracted: dict) -> list[str]:
    """
    Returns a list of validation errors.
    Empty list = extraction passed validation.
    
    IMPORTANT: Only validate things that CAN be fixed by retry.
    - Wrong date format → fixable (information is present, format is wrong)
    - Negative total → fixable (misplaced sign)
    - total_mismatch flagged → fixable (model can recheck arithmetic)
    
    Do NOT retry for null required fields — that means information is absent.
    """
    errors = []

    # Date format check — fixable by retry
    date = extracted.get("invoice_date", "")
    if date and date != "unknown":
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            errors.append(
                f"invoice_date '{date}' is not in required ISO format YYYY-MM-DD. "
                "Please reformat it."
            )

    # Total must be positive — fixable by retry
    total = extracted.get("total_amount")
    if total is not None and total <= 0:
        errors.append(
            f"total_amount is {total}. Must be a positive number."
        )

    # Arithmetic mismatch flagged — ask model to recheck
    if extracted.get("total_mismatch") is True:
        calc = extracted.get("calculated_total")
        stated = extracted.get("total_amount")
        errors.append(
            f"total_mismatch is true: calculated_total={calc} does not match "
            f"total_amount={stated}. Please recheck the arithmetic in the document."
        )

    # document_type "other" requires detail — fixable
    if extracted.get("document_type") == "other" and not extracted.get("document_type_detail"):
        errors.append(
            "document_type is 'other' but document_type_detail is empty. "
            "Please describe the document type."
        )

    return errors


# ─────────────────────────────────────────────
# STEP 3: SINGLE EXTRACTION WITH RETRY LOOP
# ─────────────────────────────────────────────

def extract_invoice(document_text: str, max_retries: int = 2) -> dict:
    """
    Extract invoice data with validation-retry loop.
    
    On failure: sends back original document + failed extraction + specific error.
    Retries are only triggered for FIXABLE errors (format, arithmetic).
    Absent information is handled by nullable schema — no retry needed.
    """
    messages = [
        {"role": "user", "content": f"Extract data from this invoice:\n\n{document_text}"}
    ]

    for attempt in range(max_retries + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=[EXTRACT_INVOICE_TOOL],
            tool_choice={"type": "tool", "name": "extract_invoice"},
            messages=messages
        )

        # Parse tool call result
        tool_use_block = next(
            (block for block in response.content if block.type == "tool_use"), None
        )
        if not tool_use_block:
            return {"error": "No tool call returned", "attempt": attempt + 1}

        extracted = tool_use_block.input

        # Validate
        errors = validate_extraction(extracted)

        if not errors:
            extracted["_attempts"] = attempt + 1
            return extracted

        # If this was the last attempt, return with errors noted
        if attempt == max_retries:
            extracted["_attempts"] = attempt + 1
            extracted["_validation_errors"] = errors
            return extracted

        # Build retry message — send back: original doc + failed extraction + specific errors
        error_summary = "\n".join(f"- {e}" for e in errors)
        retry_message = (
            f"The previous extraction had validation errors:\n{error_summary}\n\n"
            f"Previous extraction:\n{json.dumps(extracted, indent=2)}\n\n"
            f"Original document:\n{document_text}\n\n"
            "Please extract again, correcting only the errors listed above."
        )

        # Extend conversation with assistant response + correction request
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": retry_message})

    return extracted
