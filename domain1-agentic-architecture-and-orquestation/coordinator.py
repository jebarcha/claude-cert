import anthropic
import json
from subagents import run_web_search_subagent, run_document_analysis_subagent

client = anthropic.Anthropic()


def check_prerequisite_gate(web_findings: list, doc_findings: list) -> bool:
    """
    Programmatic prerequisite gate.
    Physically blocks synthesis until both subagents have returned results.
    This is not a prompt instruction — it is a code-level constraint.
    """
    if not web_findings:
        print("\n  [GATE] BLOCKED — Web search subagent returned no findings.")
        return False
    if not doc_findings:
        print(
            "\n  [GATE] BLOCKED — Document analysis subagent returned no findings.")
        return False
    print("\n  [GATE] PASSED — Both subagents completed. Proceeding to synthesis.")
    return True


def build_synthesis_prompt(topic: str, web_findings: list, doc_findings: list) -> str:
    """
    Build a structured context prompt for the synthesis agent.
    All findings include source attribution — claim-source mappings preserved.
    """
    web_section = "\n".join([
        f"- Claim: {f['claim']}\n  Source: {f['source']} | URL: {f['url']} | Ref: {f['page']}"
        for f in web_findings
    ])
    doc_section = "\n".join([
        f"- Claim: {f['claim']}\n  Source: {f['source']} | URL: {f['url']} | Ref: {f['page']}"
        for f in doc_findings
    ])

    return f"""You are synthesising research on: {topic}

WEB RESEARCH FINDINGS:
{web_section}

DOCUMENT ANALYSIS FINDINGS:
{doc_section}

Write a concise research summary. For every claim you include, cite its source using (Source, Page) format.
Every claim must be traceable to the findings above."""


def run_coordinator(request: dict) -> str:
    """
    Coordinator agent.
    Orchestrates subagents, enforces the prerequisite gate,
    passes structured context, and synthesises the final report.
    """
    topic = request.get("topic")
    document = request.get("document")

    print(f"\n[COORDINATOR] Received request. Topic: {topic}")
    print("[COORDINATOR] Decomposing task and invoking subagents...")

    # Invoke both subagents — in a production system these would run in parallel
    web_findings = run_web_search_subagent(topic)
    doc_findings = run_document_analysis_subagent(document, topic)

    # Prerequisite gate — programmatic, not prompt-based
    if not check_prerequisite_gate(web_findings, doc_findings):
        return "Synthesis blocked: one or more subagents failed to return findings."

    # Build structured synthesis prompt with full attribution
    synthesis_prompt = build_synthesis_prompt(
        topic, web_findings, doc_findings)

    print("\n[COORDINATOR] Invoking synthesis...")

    # Synthesis — single call, no tools needed
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": synthesis_prompt}]
    )

    return response.content[0].text
