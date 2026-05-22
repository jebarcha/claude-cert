# coordinator.py
# The coordinator orchestrates subagents A and B.
# It does not do research or analysis itself.
# It manages flow, handles errors, and produces the final report.

import subagent_a
import subagent_b
from case_facts import get_case_facts_block, CASE_FACTS
import json


def run(simulate_timeout: bool = False) -> dict:
    """
    Orchestrates the full pipeline:
    1. Inject case facts
    2. Run Subagent A (research)
    3. Handle any errors from A — do not terminate pipeline
    4. Run Subagent B (analysis) with A's output including errors
    5. Produce final report with full provenance
    """

    print("\n" + "="*60)
    print("COORDINATOR STARTING")
    print("="*60)
    print(get_case_facts_block())

    # ── Step 1: Run Subagent A ──────────────────────────────────
    print("► Running Subagent A (research)...")

    try:
        a_output = subagent_a.run(simulate_timeout=simulate_timeout)
        print(f"  Subagent A complete.")
        print(f"  Findings retrieved: {len(a_output.get('findings', []))}")
        print(f"  Errors encountered: {len(a_output.get('errors', []))}")

        if a_output.get('errors'):
            print("\n  ⚠ STRUCTURED ERROR CONTEXT FROM SUBAGENT A:")
            for err in a_output['errors']:
                print(f"    Failure type:      {err.get('failure_type')}")
                print(
                    f"    What attempted:    {err.get('what_was_attempted')}")
                print(f"    Partial results:   {err.get('partial_results')}")
                print(
                    f"    Alternatives:      {err.get('alternative_approaches')}")
            print()
            print("  ✓ Pipeline continuing with partial results (not terminating)")

    except Exception as e:
        # Even if Subagent A fails entirely, we propagate structured error
        # We do NOT terminate the pipeline
        print(f"  ✗ Subagent A failed entirely: {e}")
        a_output = {
            "findings": [],
            "errors": [{
                "failure_type": "transient",
                "what_was_attempted": f"Full research run for query: {CASE_FACTS['query']}",
                "partial_results": None,
                "alternative_approaches": "Retry Subagent A or fall back to cached results"
            }],
            "coverage_notes": ["Subagent A unavailable — no findings retrieved"]
        }

    # ── Step 2: Run Subagent B ──────────────────────────────────
    print("► Running Subagent B (analysis)...")

    try:
        b_output = subagent_b.run(subagent_a_output=a_output)
        print(f"  Subagent B complete.")

        analysis = b_output.get('analysis', {})
        conflicts = analysis.get('conflicts', [])

        if conflicts:
            print(f"  Conflicts detected and annotated: {len(conflicts)}")
            for c in conflicts:
                print(f"    Metric: {c.get('metric')}")
                print(
                    f"    {c.get('source_a_attribution')}: {c.get('source_a_value')}")
                print(
                    f"    {c.get('source_b_attribution')}: {c.get('source_b_value')}")
                print(f"    Reason: {c.get('reason_for_difference')}")
                print(f"    Resolution: {c.get('resolution')}")

    except Exception as e:
        print(f"  ✗ Subagent B failed: {e}")
        b_output = {"error": str(e)}

    # ── Step 3: Assemble final report ───────────────────────────
    final_report = {
        "case_facts": CASE_FACTS,
        "subagent_a_output": a_output,
        "subagent_b_output": b_output,
        "pipeline_notes": {
            "timeout_simulated": simulate_timeout,
            "findings_count": len(a_output.get('findings', [])),
            "errors_count": len(a_output.get('errors', [])),
            "conflicts_annotated": len(
                b_output.get('analysis', {}).get('conflicts', [])
            )
        }
    }

    return final_report
