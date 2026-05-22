# main.py
# Full pipeline entry point.
# Run with: python main.py
#
# Prerequisites (Windows 11 PowerShell):
#   pip install anthropic
#   $env:ANTHROPIC_API_KEY = "your-key-here"
#
# What this script does, step by step:
#   1. Run a single extraction with validation-retry (synchronous — shows the loop clearly)
#   2. Submit all 10 invoices as a batch
#   3. Poll until batch completes
#   4. Process results — separate successes from failures by custom_id
#   5. Resubmit only failures

import json
from documents import INVOICES
from extractor import extract_invoice
from batch_processor import (
    submit_batch,
    poll_until_complete,
    process_batch_results,
    resubmit_failures,
    print_summary
)


def demo_single_extraction():
    """
    STEP 1: Demonstrate synchronous extraction with validation-retry.
    Uses inv-001 (complete invoice) to show the happy path.
    Uses inv-008 (minimal invoice) to show nullable fields returning null.
    """
    print("\n" + "="*60)
    print("STEP 1: SINGLE EXTRACTION DEMO (synchronous)")
    print("="*60)

    for invoice_id in ["inv-001", "inv-008"]:
        invoice = next(inv for inv in INVOICES if inv["id"] == invoice_id)
        print(f"\nExtracting {invoice_id}...")

        result = extract_invoice(invoice["text"])

        print(f"  Attempts: {result.get('_attempts', 1)}")
        print(f"  Vendor:   {result.get('vendor_name')}")
        print(f"  Total:    {result.get('currency')} {result.get('total_amount')}")
        print(f"  VAT No:   {result.get('vat_number')}")     # null for inv-008
        print(f"  PO No:    {result.get('po_number')}")      # null for inv-008
        print(f"  Gov Law:  {result.get('governing_law')}")  # null for inv-008
        print(f"  Mismatch: {result.get('total_mismatch')}")
        print(f"  Confidence: {result.get('extraction_confidence')}")

        if result.get("_validation_errors"):
            print(f"  Validation errors after retries: {result['_validation_errors']}")

        if result.get("extraction_notes"):
            print(f"  Notes: {result.get('extraction_notes')}")


def run_batch_pipeline():
    """
    STEPS 2–5: Full batch pipeline.
    
    Reminder from Domain 4:
    - Use batch for latency-tolerant workflows (nightly reports, weekly audits)
    - Use synchronous for blocking workflows (pre-merge checks, real-time extraction)
    """
    print("\n" + "="*60)
    print("STEP 2: SUBMITTING BATCH")
    print("="*60)

    batch_id = submit_batch(INVOICES)

    print("\n" + "="*60)
    print("STEP 3: POLLING UNTIL COMPLETE")
    print("(polling every 30 seconds — up to 24 hours max)")
    print("="*60)

    poll_until_complete(batch_id, poll_interval_seconds=30)

    print("\n" + "="*60)
    print("STEP 4: PROCESSING RESULTS")
    print("="*60)

    successes, failures = process_batch_results(batch_id)

    print_summary(successes, failures)

    # Save successful extractions to file
    with open("results_successful.json", "w") as f:
        json.dump(successes, f, indent=2)
    print("\nSuccessful extractions saved to results_successful.json")

    # Save failures for analysis
    with open("results_failures.json", "w") as f:
        json.dump(failures, f, indent=2)
    print("Failures saved to results_failures.json")

    # ─────────────────────────────────────────
    # STEP 5: RESUBMIT FAILURES
    # Key principle: only resubmit failed documents, identified by custom_id.
    # Never reprocess the entire batch.
    # ─────────────────────────────────────────
    if failures:
        print("\n" + "="*60)
        print("STEP 5: RESUBMITTING FAILURES")
        print("="*60)

        retry_batch_id = resubmit_failures(failures, INVOICES)

        if retry_batch_id:
            print(f"\nPolling retry batch {retry_batch_id}...")
            poll_until_complete(retry_batch_id, poll_interval_seconds=30)

            retry_successes, retry_failures = process_batch_results(retry_batch_id)

            print(f"\nRetry results: {len(retry_successes)} recovered, {len(retry_failures)} still failing")

            # Merge retry successes into main results
            successes.update(retry_successes)

            # Save final combined results
            with open("results_final.json", "w") as f:
                json.dump(successes, f, indent=2)
            print("Final combined results saved to results_final.json")

            if retry_failures:
                print("\nPersistently failing documents (require manual review):")
                for f in retry_failures:
                    print(f"  {f['custom_id']}: {f['errors']}")
    else:
        print("\nAll documents extracted successfully on first pass.")


if __name__ == "__main__":
    # Step 1: Single extraction demo — shows retry loop and nullable fields
    demo_single_extraction()

    # Steps 2–5: Full batch pipeline
    run_batch_pipeline()
