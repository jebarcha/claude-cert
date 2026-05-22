# batch_processor.py
# Step 4 — Submit documents as a batch via the Message Batches API
# Step 5 — Poll until complete
# Step 6 — Handle results and failures by custom_id

import json
import time
import anthropic
from extractor import EXTRACT_INVOICE_TOOL, SYSTEM_PROMPT, validate_extraction

client = anthropic.Anthropic()
MODEL = "claude-haiku-4-5"


# ─────────────────────────────────────────────
# STEP 4: BUILD AND SUBMIT BATCH
# ─────────────────────────────────────────────

def build_batch_request(invoice_id: str, document_text: str) -> dict:
    """
    Builds a single batch request object.
    custom_id maps this request to its result — order is not guaranteed.
    """
    return {
        "custom_id": invoice_id,
        "params": {
            "model": MODEL,
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "tools": [EXTRACT_INVOICE_TOOL],
            "tool_choice": {"type": "tool", "name": "extract_invoice"},
            "messages": [
                {
                    "role": "user",
                    "content": f"Extract data from this invoice:\n\n{document_text}"
                }
            ]
        }
    }


def submit_batch(invoices: list[dict]) -> str:
    """
    Submits all invoices as a single batch.
    Returns the batch_id for polling.
    
    Note: Batch API is for latency-tolerant workflows.
    Do not use for pre-merge checks or real-time extractions.
    """
    requests = [
        build_batch_request(inv["id"], inv["text"])
        for inv in invoices
    ]

    print(f"Submitting batch of {len(requests)} documents...")

    batch = client.messages.batches.create(requests=requests)

    print(f"Batch submitted. ID: {batch.id}")
    print(f"Status: {batch.processing_status}")
    print(f"Request counts: {batch.request_counts}")

    return batch.id


# ─────────────────────────────────────────────
# STEP 5: POLL UNTIL COMPLETE
# ─────────────────────────────────────────────

def poll_until_complete(batch_id: str, poll_interval_seconds: int = 30) -> None:
    """
    Polls the batch until processing_status == "ended".
    
    The Batches API has no latency SLA — results arrive within 24 hours.
    poll_interval_seconds: how often to check (30s is reasonable for small batches)
    """
    print(f"\nPolling batch {batch_id}...")

    while True:
        batch = client.messages.batches.retrieve(batch_id)

        counts = batch.request_counts
        print(
            f"  Status: {batch.processing_status} | "
            f"processing={counts.processing} "
            f"succeeded={counts.succeeded} "
            f"errored={counts.errored} "
            f"expired={counts.expired}"
        )

        if batch.processing_status == "ended":
            print("Batch processing complete.\n")
            break

        time.sleep(poll_interval_seconds)


# ─────────────────────────────────────────────
# STEP 6: PROCESS RESULTS AND HANDLE FAILURES
# ─────────────────────────────────────────────

def process_batch_results(batch_id: str) -> tuple[dict, list]:
    """
    Retrieves results and separates successes from failures.
    
    Returns:
        successes: dict mapping custom_id → extracted data
        failures:  list of dicts describing failed requests
    
    Four result types:
        succeeded — extraction completed
        errored   — API or request error (fixable by resubmission)
        canceled  — batch was canceled before this request ran
        expired   — 24-hour window elapsed before this request ran
    """
    successes = {}
    failures = []

    for result in client.messages.batches.results(batch_id):
        custom_id = result.custom_id
        result_type = result.result.type

        if result_type == "succeeded":
            message = result.result.message

            # Extract the tool call output
            tool_use_block = next(
                (block for block in message.content if block.type == "tool_use"),
                None
            )

            if tool_use_block:
                extracted = tool_use_block.input

                # Run validation even on batch results
                errors = validate_extraction(extracted)
                if errors:
                    # Validation failed — treat as failure for resubmission
                    failures.append({
                        "custom_id": custom_id,
                        "failure_type": "validation_error",
                        "errors": errors,
                        "partial_extraction": extracted
                    })
                else:
                    successes[custom_id] = extracted
            else:
                failures.append({
                    "custom_id": custom_id,
                    "failure_type": "no_tool_call",
                    "errors": ["Model returned text instead of tool call"]
                })

        elif result_type == "errored":
            error = result.result.error
            failures.append({
                "custom_id": custom_id,
                "failure_type": "api_error",
                "errors": [f"{error.type}: check request params for this document"]
            })

        elif result_type == "expired":
            failures.append({
                "custom_id": custom_id,
                "failure_type": "expired",
                "errors": ["24-hour window elapsed. Resubmit as a new batch."]
            })

        elif result_type == "canceled":
            failures.append({
                "custom_id": custom_id,
                "failure_type": "canceled",
                "errors": ["Batch was canceled before this request ran."]
            })

    return successes, failures


def resubmit_failures(
    failures: list[dict],
    original_invoices: list[dict]
) -> str:
    """
    Resubmit only the failed documents — not the entire batch.
    
    Key principle: custom_id lets us identify exactly which documents failed.
    We never reprocess the documents that already succeeded.
    """
    if not failures:
        print("No failures to resubmit.")
        return None

    # Build a lookup from the original invoices
    invoice_lookup = {inv["id"]: inv["text"] for inv in original_invoices}

    failed_ids = [f["custom_id"] for f in failures]
    print(f"\nResubmitting {len(failed_ids)} failed documents: {failed_ids}")

    resubmit_requests = []
    for failure in failures:
        custom_id = failure["custom_id"]
        doc_text = invoice_lookup.get(custom_id)

        if not doc_text:
            print(f"  WARNING: No source document found for {custom_id}. Skipping.")
            continue

        # For validation errors, include the error detail in the retry prompt
        if failure["failure_type"] == "validation_error":
            error_detail = "\n".join(f"- {e}" for e in failure["errors"])
            retry_prompt = (
                f"The previous extraction had validation errors:\n{error_detail}\n\n"
                f"Please extract this invoice again, correcting the errors above:\n\n{doc_text}"
            )
        else:
            # For API errors or expired, just retry clean
            retry_prompt = f"Extract data from this invoice:\n\n{doc_text}"

        resubmit_requests.append(
            build_batch_request(custom_id, retry_prompt)
        )

    if not resubmit_requests:
        print("No requests to resubmit after filtering.")
        return None

    batch = client.messages.batches.create(requests=resubmit_requests)
    print(f"Resubmission batch submitted. ID: {batch.id}")
    return batch.id


# ─────────────────────────────────────────────
# REPORTING
# ─────────────────────────────────────────────

def print_summary(successes: dict, failures: list) -> None:
    """Print a clean summary of batch results."""
    print("\n" + "="*60)
    print(f"BATCH RESULTS SUMMARY")
    print("="*60)
    print(f"Succeeded: {len(successes)}")
    print(f"Failed:    {len(failures)}")
    print()

    if successes:
        print("── SUCCESSFUL EXTRACTIONS ──────────────────────────────")
        for custom_id, data in successes.items():
            confidence = data.get("extraction_confidence", "?")
            vendor = data.get("vendor_name", "?")
            total = data.get("total_amount", "?")
            currency = data.get("currency", "?")
            po = data.get("po_number") or "none"
            gov = data.get("governing_law") or "not stated"
            mismatch = "⚠ MISMATCH" if data.get("total_mismatch") else "ok"

            print(
                f"  {custom_id:10} | {vendor:30} | "
                f"{currency} {total:>10} | "
                f"total={mismatch} | "
                f"confidence={confidence} | "
                f"PO={po} | law={gov}"
            )

    if failures:
        print("\n── FAILURES ────────────────────────────────────────────")
        for failure in failures:
            print(
                f"  {failure['custom_id']:10} | "
                f"type={failure['failure_type']:20} | "
                f"errors={failure['errors']}"
            )

    print("="*60)
