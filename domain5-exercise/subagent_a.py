# subagent_a.py
# Subagent A: retrieves structured source findings.
# Returns structured claim-source mappings, NOT prose.
# Simulates a timeout on one source to demonstrate error propagation.

from dotenv import load_dotenv
import anthropic
import os
import json
from case_facts import get_case_facts_block

load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def run(simulate_timeout: bool = False) -> dict:
    """
    Retrieves source findings for the case query.

    If simulate_timeout is True, one source will fail with a 
    structured error context block instead of returning data.

    Returns a dict with:
    - findings: list of structured claim-source objects
    - errors: list of structured error context objects  
    - coverage_notes: list of strings flagging gaps
    """

    case_facts = get_case_facts_block()

    # We simulate two sources. If timeout is triggered, Source B fails.
    source_a_data = """
    Source A result:
    Claim: Global EV market share reached 18% in 2023
    Source URL: https://example-bloombergnef.com/ev-outlook-2024
    Document: BloombergNEF Electric Vehicle Outlook 2024
    Excerpt: New passenger vehicle sales showed EV penetration of 18% globally in 2023
    Publication date: January 2024
    Methodology: New passenger vehicle sales only
    """

    source_b_data = """
    Source B result:
    Claim: Global EV market share reached 31% in 2023  
    Source URL: https://example-iea.org/gevo2024
    Document: IEA Global EV Outlook 2024
    Excerpt: EV share of total new car registrations reached 31% across tracked markets
    Publication date: April 2024
    Methodology: New car registrations across IEA-tracked markets only
    """

    # Build the prompt — note case facts injected at the top
    timeout_instruction = ""
    if simulate_timeout:
        timeout_instruction = """
        SIMULATION: Source B is unavailable due to a connection timeout.
        For Source B, do NOT return findings. Instead return a structured 
        error context object in the errors array with:
        - failure_type: "transient"
        - what_was_attempted: the Source B query
        - partial_results: null
        - alternative_approaches: "retry after 30s or use cached index"
        """

    prompt = f"""
{case_facts}

You are a research subagent. Your job is to process the sources below and 
return ONLY a JSON object — no prose, no preamble, no markdown fences.

{timeout_instruction}

Sources to process:
{source_a_data}
{"" if simulate_timeout else source_b_data}

Return this exact JSON structure:
{{
  "findings": [
    {{
      "claim": "string",
      "source_url": "string", 
      "document_name": "string",
      "excerpt": "string",
      "publication_date": "string",
      "methodology": "string"
    }}
  ],
  "errors": [
    {{
      "failure_type": "string",
      "what_was_attempted": "string",
      "partial_results": "string or null",
      "alternative_approaches": "string"
    }}
  ],
  "coverage_notes": ["string"]
}}

If there are no errors, return an empty errors array.
If there are no coverage notes, return an empty array.
Account ID for audit trail: {os.getenv("ANTHROPIC_API_KEY", "")[:8]}... (session: SESSION-2024-001)
"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result = json.loads(raw)
    return result
