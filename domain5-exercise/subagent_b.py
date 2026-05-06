# subagent_b.py
# Subagent B: analyses findings from Subagent A.
# Preserves claim-source mappings through synthesis.
# Handles conflicting sources by annotating both — never arbitrarily selecting one.
# Propagates error context and coverage gaps forward.

from dotenv import load_dotenv
import anthropic
import os
import json
from case_facts import get_case_facts_block

load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def run(subagent_a_output: dict) -> dict:
    """
    Analyses findings from Subagent A.

    Receives the full structured output from Subagent A including
    findings, errors, and coverage notes.

    Returns a structured analysis that:
    - Preserves all source attributions
    - Annotates conflicts rather than resolving them arbitrarily
    - Carries forward error context and coverage gaps
    """

    case_facts = get_case_facts_block()
    findings_json = json.dumps(subagent_a_output, indent=2)

    prompt = f"""
{case_facts}

You are an analysis subagent. You receive structured findings from a 
research subagent and produce a structured analysis.

CRITICAL RULES:
1. Preserve every source attribution exactly as received
2. If two sources report different figures for the same metric, 
   annotate BOTH with their sources — do not select one arbitrarily
3. Carry forward all errors and coverage notes from the input
4. Return ONLY a JSON object — no prose, no preamble, no markdown fences

Input findings from Subagent A:
{findings_json}

Return this exact JSON structure:
{{
  "analysis": {{
    "query": "restate the original query",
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
    "conflicts": [
      {{
        "metric": "string — what metric is in conflict",
        "source_a_value": "string",
        "source_a_attribution": "string",
        "source_b_value": "string", 
        "source_b_attribution": "string",
        "reason_for_difference": "string — methodology, scope, date, etc",
        "resolution": "consumer_to_decide"
      }}
    ],
    "errors_carried_forward": [],
    "coverage_gaps": ["string"],
    "confidence_note": "string — overall confidence assessment"
  }}
}}

If there are no conflicts, return an empty conflicts array.
"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result = json.loads(raw)
    return result
