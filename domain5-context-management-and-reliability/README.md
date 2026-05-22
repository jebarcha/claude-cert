# Domain 5: Context Management & Reliability
## Claude Certified Architect (Foundations) — Study Notes

**Weighting:** 15% of total exam score
**Key exam scenarios:** Customer Support Resolution Agent, Multi-Agent Research System, Structured Data Extraction
**Why it matters:** Concepts here cascade into Domains 1, 2, and 4. Getting this wrong breaks multi-agent systems and extraction pipelines.

---

## Your Profile

- **Experience level:** New to Claude architecture — learning from scratch
- **Goal:** Both exam prep and practical understanding

---

## Task Statement 5.1: Context Preservation

### The Progressive Summarisation Trap

Condensing conversation history compresses numerical values, dates, percentages, and customer expectations into vague summaries.

**Example of the failure:**
> "Customer wants a refund of $247.83 for order #8891 placed on March 3rd using promo code SPRING20"

After summarisation becomes:
> "Customer wants a refund for a recent order"

You lose the exact amount, order number, date, and promo code. The agent then operates on fiction — confidently.

**The fix:** Extract transactional facts into a persistent "case facts" block. Include it verbatim in every prompt. Never summarise it.

```
CASE FACTS (do not modify):
- Customer: Jane Doe | jane@example.com | Account #00412
- Order: #8891 | Placed: 3 March 2024
- Issue: Promo code SPRING20 not applied
- Refund amount: $247.83
- Status: Under investigation
```

**Key architectural principle — separate what must be preserved from what can be compressed:**

| Content type | Treatment |
|---|---|
| Transactional facts (amounts, IDs, dates, names) | Case facts block — never summarised |
| Policy explanations, pleasantries, reasoning | Conversational history — can be compressed |
| Tool results (order lookups, account data) | Trim to relevant fields before storing |

> **Your question:** You asked for a deeper dive on the case facts block approach.
>
> **Key insight:** The problem is architectural, not capacity-related. Increasing the context window delays the problem but doesn't solve it. Better summarisation prompts are the wrong layer — precise numbers shouldn't be in the summarisation layer at all. The exam will offer "increase the context window" as a distractor. The correct answer is always the persistent case facts block.

---

### The "Lost in the Middle" Effect

Models process the beginning and end of long inputs reliably. Content buried in the middle gets underweighted — sometimes effectively ignored.

**The fix:** Place key findings summaries at the beginning of any long document passed between agents. Use explicit section headers throughout.

---

### Tool Result Trimming

An order lookup might return 40+ fields. You need 5. If you append the full result to context every time, you exhaust your token budget quickly and dilute the relevant signal with noise.

**The fix:** Trim tool results to relevant fields *before* appending them to context. This is a deliberate design step.

---

### Full History Requirements

Claude has no memory between API calls. Each request is stateless. You must include the complete conversation history in every subsequent request. Omitting earlier messages breaks conversational coherence.

> **Common beginner mistake:** Sending only the latest user message and wondering why the agent seems to forget context.

---

### Upstream Agent Optimisation

If the upstream agent returns verbose reasoning chains and narrative prose, the downstream agent burns token budget on things it doesn't need.

**The fix:** Design upstream agents to return structured outputs — key facts, citations, relevance scores — rather than long-form explanations. Critical when the downstream agent has a limited context budget.

---

## Task Statement 5.2: Escalation and Ambiguity Resolution

### The Three Valid Escalation Triggers

These are the **only** conditions that should trigger a handoff to a human agent:

1. **Customer explicitly requests a human** — Honour immediately. Do NOT attempt to resolve first.
2. **Policy exceptions or gaps** — The request falls outside documented policy (e.g., competitor price matching when policy only covers own-site).
3. **Inability to make meaningful progress** — The agent cannot advance the resolution with available tools and policy.

---

### The Two Unreliable Triggers

These are traps. The exam will present these as tempting escalation conditions. They are wrong.

1. **Sentiment-based escalation** — Frustration does not correlate with case complexity. An angry tone about a straightforward refund should not trigger escalation.
2. **Self-reported confidence scores** — The model is often incorrectly confident on hard cases and uncertain on easy ones. Do not use as a trigger.

---

### The Frustration Nuance — Exam-Critical

Two situations that look similar but have different correct responses:

**Situation A: Customer is frustrated, but hasn't asked for a human.**
→ Acknowledge frustration. Offer resolution. Only escalate if — after you offer help — they *reiterate* a preference for a human.

**Situation B: Customer explicitly says "I want a human" or "get me a manager."**
→ Escalate immediately. No investigation first. No "let me just check one thing."

> **Your question:** You asked for an additional example to cement the distinction.
>
> **The scenario:** *"This is absolutely ridiculous. I've been waiting three weeks for my replacement and nobody has updated me once. I am furious. I expect someone to sort this out immediately or I'm cancelling my account."*
>
> **Correct response:** Acknowledge the frustration, then investigate. "Sort this out immediately" is urgency, not a request for a human. "I'm cancelling my account" is a threat, not an escalation request.
>
> **When escalation becomes valid:** Only if the agent finds a policy gap, cannot make progress, or — after offering to help — the customer says "No, I want a real person."
>
> **The one-word change that changes everything:** *"I want to speak to a human being right now"* — same frustration, explicit request. Escalate immediately with no investigation first.
>
> **Exam tip:** Scenario language is deliberate. Read it precisely. "Expressing anger" and "requesting a human" are not the same thing.

---

### Ambiguous Customer Matching

Multiple customers match a search query.

**Wrong approach:** Select based on heuristics (most recent, most active, closest postcode). Heuristics introduce silent errors that are hard to detect and potentially serious.

**Correct approach:** Ask for an additional identifier — email, phone, order number. Do not guess. Do not select. Ask.

---

## Task Statement 5.3: Error Propagation

### Structured Error Context

When a tool or agent fails, the error must carry useful information. A bare "tool call failed" message is nearly useless. A well-structured error gives the downstream agent everything it needs to decide what to do next.

**The four required components:**

**1. Failure type** — determines the correct recovery strategy:

| Failure type | Correct response |
|---|---|
| Transient | Retry — temporarily unavailable |
| Validation | Fix the input — retry won't help |
| Business | Accept the answer — "out of stock" is not a bug |
| Permission | Escalate or reroute — retry won't grant access |

**2. What was attempted** — the specific query and parameters. Allows intelligent retry and post-hoc diagnosis.

**3. Partial results gathered before failure** — preserves completed work. If the tool completed 60% before failing, that partial data has value.

**4. Potential alternative approaches** — the failing tool often knows the best fallbacks. Surface them in the error so the coordinator doesn't have to reason from scratch.

> **Your question:** You asked for a deeper dive on all four components.
>
> **Key insight:** The exam may show an error context block with one component missing and ask what the consequence is. The answer pattern: whichever component is missing, name the decision that becomes impossible without it.
> - Missing failure type → can't choose the right recovery strategy
> - Missing what was attempted → can't retry intelligently or diagnose
> - Missing partial results → wastes completed work, degrades output unnecessarily
> - Missing alternatives → coordinator must reason from scratch, may miss obvious recovery paths

**A well-formed error context in practice:**

```
ERROR CONTEXT:
- Failure type: Transient (connection timeout after 30s)
- What was attempted: Order lookup, customer #00412, date range 1 Jan–31 Mar 2024
- Partial results: Orders from January retrieved (14 records). February and March unavailable.
- Alternative approaches: Retry with reduced date range, or query read replica at orders-replica.internal
```

---

### The Two Anti-Patterns

**Anti-pattern 1: Silent suppression**
The tool fails but returns an empty result marked as success. No error is raised. The downstream agent treats it as a valid "no results" answer. The pipeline continues on a lie. Recovery becomes impossible. This is the more dangerous anti-pattern — silent failures are notoriously hard to debug.

**Anti-pattern 2: Workflow termination**
A single tool failure kills the entire pipeline. Every partial result from every other agent is thrown away. The user gets nothing, even though 80% of the work completed successfully.

Both are wrong. The correct path is structured error propagation — surface the failure with context, preserve partial results, allow the coordinator to decide how to proceed.

---

### Access Failure vs. Valid Empty Result

**Access failure:** The tool could not reach the data source. You don't know what the answer is. Warrants a retry.

**Valid empty result:** The tool reached the source, queried it correctly, and the answer is genuinely "nothing here." This IS the answer. No retry needed.

**The test:** Did the tool *reach* the source? If yes and it returned empty, that's your answer. If no, that's a failure.

---

### Coverage Annotations

Synthesis output should note which areas have gaps, not silently omit them.

**Without annotation:**
> "Geothermal energy presents several economic opportunities in the region..."
*(silently omits that three key journals were inaccessible)*

**With annotation:**
> "Geothermal energy presents several economic opportunities in the region... *Note: coverage of long-term yield projections is limited — access to the GeoEcon Journal database was unavailable during this run.*"

Silent omission is always the wrong design choice. The second version lets the consumer know where to be cautious.

---

## Task Statement 5.4: Codebase Exploration

### Context Degradation

In extended sessions, the context window fills with verbose discovery output. Earlier specific findings get pushed towards the middle and lose attention weight.

**The symptom:** The agent stops saying *"the `OrderProcessor` class in `src/billing/processor.py` handles this"* and starts saying *"typically in systems like this, you would expect a processor class to..."*

It has drifted from referencing specific things it actually found to generating plausible-sounding generalisations. This is dangerous because the output still sounds confident.

---

### Four Mitigation Strategies

**1. Scratchpad files**
Write key findings to a file as they are discovered. Reference it for subsequent questions. Externalises memory — context can fill and be compacted without losing the facts that matter.
*Use when:* the agent is doing the exploration itself and needs to remember findings reliably across a long session.

**2. Subagent delegation**
Spawn subagents for specific deep investigations. Each subagent has a fresh, focused context. It does one job, returns structured findings, and exits. The coordinator never holds all the detail simultaneously.
*Use when:* a specific investigation is deep enough that doing it inline would flood the coordinator's context with noise.

**3. Summary injection**
At the boundary between phases, produce a structured summary of what was found. Inject it into the next phase's context. Drop the verbose discovery output — the summary replaces it. A deliberate context reset that preserves signal while discarding noise.

**4. /compact**
A direct intervention — reduces context usage when it fills with verbose output. Less elegant than the architectural approaches above, but useful tactically.

> **Your question:** You asked when to choose subagent delegation over scratchpad files.
>
> **The core distinction:**
> - Scratchpad files solve a **memory problem** — the agent needs to remember findings reliably across a long session
> - Subagent delegation solves a **complexity problem** — the investigation itself is too deep to handle inline without degrading the coordinator's context
>
> **In mature systems, you use both together:**
> 1. Coordinator explores broadly, writes findings to scratchpad as it goes
> 2. Coordinator identifies a deep investigation need
> 3. Coordinator spawns a subagent, passes it the relevant scratchpad section as starting context
> 4. Subagent returns structured findings
> 5. Coordinator appends those findings to the scratchpad
>
> The scratchpad is the persistent shared memory. The subagents are focused specialists who read from and write back to it via the coordinator.
>
> **Exam pattern:** Agent needs to *remember* findings → scratchpad. Agent's context overwhelmed by *depth* of investigation → subagent delegation.

---

### Crash Recovery — The Manifest Pattern

- Each agent continuously exports structured state to a known file location
- The manifest contains: what was found, what was attempted, what remains, current status
- On resume, the coordinator loads the manifest and injects it into agent prompts as starting context

The session picks up from where it left off rather than restarting from scratch.

> **Exam tip:** If a scenario describes an agent "losing track" of earlier findings or producing generic outputs in a long session, the answer is always one of these four mitigations — not "increase the context window."

---

## Task Statement 5.5: Human Review and Confidence Calibration

### The Aggregate Metrics Trap

A 97% overall accuracy score can hide catastrophic failure rates on specific subsets. If a non-standard document type is a small fraction of total volume, its 40% error rate gets averaged away by the high accuracy on everything else.

**The fix:** Always validate accuracy by document type *and* field segment before automating. Break your validation results down. A pipeline that is 99% accurate on standard invoices and 40% accurate on supplier X invoices is not a 97% accurate pipeline.

---

### Stratified Random Sampling

Sample high-confidence extractions for ongoing verification — not just low-confidence ones. This is counterintuitive but important.

**Why:** Silent errors — the ones you need to catch — are by definition the ones the model didn't flag. If you only review low-confidence outputs, you'll never detect a novel error pattern that the model is making confidently. Stratified random sampling across the confidence range catches what confidence-based routing misses.

---

### Field-Level Confidence Calibration

**Document-level confidence:** A single score for the entire extraction. Masks which specific fields are uncertain. Forces a binary decision — review the whole document or review nothing.

**Field-level confidence:** A separate score for every extracted field. Enables surgical routing — high-confidence fields proceed automatically, low-confidence fields go to human review. Reviewers check one field, not the whole document.

**How calibration works:**
1. Model outputs confidence per field
2. Calibrate thresholds using labelled validation sets (ground truth data) — empirically, per field type
3. Route fields below their calibrated threshold to human review
4. Prioritise highest-uncertainty items when reviewer capacity is limited

**Why per-field calibration matters:**
A confidence score of 0.85 might mean 99% accurate for vendor names but only 78% accurate for date fields. Same confidence score, very different real-world accuracy. Document-level scoring never surfaces this.

> **Your question:** You asked for clarification on field-level vs. document-level confidence.
>
> **The one-line summary:** Document-level confidence tells you how the model felt about a document. Field-level confidence tells you exactly which fields to trust — and that's the only information precise enough to build reliable routing logic on.

---

## Task Statement 5.6: Information Provenance

### Structured Claim-Source Mappings

Each finding travels as a structured object, not a prose sentence:

```
CLAIM: Renewable energy investment grew 40% year-on-year
SOURCE URL: https://iea.org/reports/wei2024
DOCUMENT NAME: World Energy Investment 2024
RELEVANT EXCERPT: "Global clean energy investment... 40% above 2021 levels"
PUBLICATION DATE: June 2024
```

Every downstream agent receives this object, preserves it, and passes it forward. Without this architecture, attribution dies during summarisation — silently, exactly like the silent suppression anti-pattern from 5.3.

---

### Conflict Handling

Two credible sources report different numbers for the same statistic.

**Wrong approach:** Pick one. The conflict disappears. The consumer has no idea there was disagreement.

**Correct approach:** Annotate with both values and full source attribution. Preserve the conflict explicitly. Let the consumer decide.

```
FINDING: Global EV market share (2023)
SOURCE A: 18% — BloombergNEF, January 2024
          (methodology: new passenger vehicle sales)
SOURCE B: 31% — IEA Global EV Outlook, April 2024
          (methodology: new car registrations across IEA-tracked markets)
NOTE: Figures differ due to different scope definitions.
```

This is more useful than either number alone. Arbitrarily selecting one and presenting it as fact is a reliability failure even if the selected number happens to be correct.

---

### Temporal Awareness

Require publication date and data collection date in every structured output. A statistic from 2019 and a statistic from 2024 about the same metric are not contradictions — they're a timeline. Different dates explain different numbers far more often than genuine source disagreement does.

---

### Content-Appropriate Rendering

Format should match content type. Do not flatten everything into one uniform format.

| Content type | Appropriate format |
|---|---|
| Financial data, statistics, comparisons | Tables |
| News, narrative developments, context | Prose |
| Technical findings, specifications, steps | Structured lists |
| Mixed findings | Sectioned document with appropriate format per section |

---
## Domain 5 Practice Exam
Q1. A customer support agent is handling a complex billing dispute. The conversation is now 15 turns long. 
The engineering team decides to summarise earlier turns to reduce token usage. After summarisation, the agent correctly identifies the customer's frustration but processes a refund for the wrong amount.
What is the root cause of this failure, and what is the correct architectural fix?
- A) The context window was too small — the fix is to increase the token limit
- B) Transactional facts were included in conversational history that was summarised — the fix is a persistent case facts block excluded from summarisation
- C) The agent lacked access to the order database — the fix is to add a tool call for order lookup
- D) The summarisation prompt was poorly written — the fix is to improve the summarisation instructions

Q2. A customer contacts support and says: "This is the third time I've had this problem. I'm sick of dealing with this. Just fix it or I'm leaving."
The support agent's escalation logic flags high negative sentiment and routes the case to a human agent without attempting resolution.
What is wrong with this design?
- A) The agent should have asked for the customer's account number before escalating
- B) Sentiment-based escalation is unreliable — frustration does not indicate case complexity, and the agent should have attempted resolution first
- C) The agent escalated correctly — repeated issues always warrant human review
- D) The agent should have applied a loyalty discount before escalating to retain the customer

Q3. A multi-agent research pipeline has three agents. Agent A retrieves academic sources. Agent B synthesises findings. Agent C produces the final report. 
The final report states: "Carbon capture efficiency improved by 34% between 2019 and 2023."
A reviewer cannot verify this claim because the source, publication date, and original excerpt are not present in the output.
Which design failure caused this, and what is the correct fix?
- A) Agent C should have included a bibliography section at the end of the report
- B) Agent B should have searched for additional sources to corroborate the 34% figure
- C) Structured claim-source mappings were not preserved through the pipeline — each finding should travel as a structured object containing claim, source URL, document name, excerpt, and publication date
- D) Agent A should have filtered out sources older than 12 months to prevent stale data

Q4. A codebase exploration agent is in its 40th turn of a session. The engineering team notices the agent has stopped referencing specific class names 
and file paths it identified earlier, and is instead producing responses like: "in a typical system of this type, you would expect the authentication logic to be handled by a middleware layer."
What has occurred and what is the most appropriate mitigation?
- A) The agent has reached its knowledge limit on this codebase — the fix is to provide better documentation
- B) Context degradation has occurred — the fix is to use scratchpad files to externalise key findings, or delegate deep investigations to subagents with fresh contexts
- C) The agent is hallucinating — the fix is to reduce the temperature setting to make outputs more deterministic
- D) The session has exceeded the recommended length — the fix is to restart from the beginning with a larger context window

Q5. A structured data extraction pipeline achieves 97% overall accuracy on a validation set. 
The team decides to remove human review entirely and automate all extractions. 
Six weeks later they discover a 43% error rate on invoices from overseas suppliers, which use a non-standard date format.
Which two design failures led to this outcome?
- A) The model was not fine-tuned on overseas invoice formats, and the context window was insufficient
- B) Overall accuracy was not broken down by document type and field segment before automating, and there was no ongoing stratified random sampling to detect novel error patterns after launch
- C) The confidence threshold was set too high, routing too many extractions to human review before launch
- D) The validation set was too small — a larger sample would have caught the overseas invoice issue

Q6. A research pipeline retrieves two credible sources reporting different figures for the same statistic. 
Source A reports 22% market penetration; Source B reports 31% market penetration for the same metric and time period.
What is the correct way for the synthesis agent to handle this conflict?
- A) Select the more recent source and discard the older figure to ensure the output reflects current data
- B) Average the two figures and report 26.5% as the consensus estimate
- C) Select the figure from the more authoritative source based on its domain reputation
- D) Annotate the output with both figures, full source attribution for each, and note that figures differ — preserving the conflict for the consumer to resolve


---
## Domain 5 Practice Exam Results

| Q | Answer | Concept |
|---|---|---|
| 1 | B ✓ | Progressive summarisation |
| 2 | B ✓ | Sentiment-based escalation |
| 3 | C ✓ | Claim-source mappings |
| 4 | B ✓ | Context degradation remediation |
| 5 | B ✓ | Aggregate metrics and sampling |
| 6 | D ✓ | Conflicting source synthesis |

---

## Capstone Build Exercise

Build a coordinator with two subagents in Python. Implements every Domain 5 concept hands-on.

### Project Structure

```
domain5_capstone/
├── .env                 # API key — never commit this
├── .gitignore
├── case_facts.py        # 5.1 — Persistent case facts block
├── subagent_a.py        # 5.3 + 5.6 — Structured errors, claim-source mappings
├── subagent_b.py        # 5.6 — Provenance through synthesis, conflict annotation
├── coordinator.py       # 5.3 — No silent suppression, no workflow termination
└── run.py               # Entry point — runs both normal and timeout tests
```

### Phase 1: Environment Setup

```bash
mkdir domain5_capstone
cd domain5_capstone
code .
python -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows
pip install anthropic python-dotenv
```

Create `.env`:
```
ANTHROPIC_API_KEY=your_actual_key_here
```

Create `.gitignore`:
```
.env
venv/
```

Verify connection with a test file before proceeding.

---

### case_facts.py

```python
# case_facts.py
# This module owns the case facts block.
# It is NEVER summarised. It is injected verbatim into every agent prompt.

CASE_FACTS = {
    "customer": "Jane Doe",
    "email": "jane@example.com",
    "account_id": "ACC-00412",
    "query": "What is the current global EV market share figure?",
    "session_id": "SESSION-2024-001",
    "priority": "high"
}

def get_case_facts_block() -> str:
    """
    Returns the case facts as a formatted block for injection into prompts.
    This function is called by every agent. The block never changes.
    """
    return f"""
=== CASE FACTS (do not modify or summarise) ===
Customer:   {CASE_FACTS['customer']}
Email:      {CASE_FACTS['email']}
Account:    {CASE_FACTS['account_id']}
Query:      {CASE_FACTS['query']}
Session:    {CASE_FACTS['session_id']}
Priority:   {CASE_FACTS['priority']}
================================================
"""
```

**Domain 5 concept:** Defined once, imported everywhere. No agent ever writes to it. Every agent reads the same block verbatim. One source of truth.

---

### subagent_a.py

```python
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
"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    
    result = json.loads(raw)
    return result
```

**Domain 5 concepts:** Returns structured objects not prose (5.1 upstream optimisation). Separates findings from errors. Injects case facts at top of every prompt. Timeout produces all four error context components (5.3).

---

### subagent_b.py

```python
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
    Preserves all source attributions.
    Annotates conflicts rather than resolving them arbitrarily.
    Carries forward error context and coverage gaps.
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
        "metric": "string",
        "source_a_value": "string",
        "source_a_attribution": "string",
        "source_b_value": "string", 
        "source_b_attribution": "string",
        "reason_for_difference": "string",
        "resolution": "consumer_to_decide"
      }}
    ],
    "errors_carried_forward": [],
    "coverage_gaps": ["string"],
    "confidence_note": "string"
  }}
}}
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
```

**Domain 5 concepts:** Provenance survives synthesis (5.6). Conflicts annotated not resolved — `resolution: consumer_to_decide` (5.6). Error context propagates forward (5.3).

---

### coordinator.py

```python
# coordinator.py
# Orchestrates subagents A and B.
# Does not do research or analysis itself.
# Manages flow, handles errors without terminating, produces final report.

import subagent_a
import subagent_b
from case_facts import get_case_facts_block, CASE_FACTS
import json

def run(simulate_timeout: bool = False) -> dict:
    """
    Orchestrates the full pipeline:
    1. Inject case facts
    2. Run Subagent A (research)
    3. Handle errors from A — do not terminate pipeline
    4. Run Subagent B (analysis) with A's output including errors
    5. Produce final report with full provenance
    """

    print("\n" + "="*60)
    print("COORDINATOR STARTING")
    print("="*60)
    print(get_case_facts_block())

    # Step 1: Run Subagent A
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
                print(f"    What attempted:    {err.get('what_was_attempted')}")
                print(f"    Partial results:   {err.get('partial_results')}")
                print(f"    Alternatives:      {err.get('alternative_approaches')}")
            print()
            print("  ✓ Pipeline continuing with partial results (not terminating)")

    except Exception as e:
        # Even if Subagent A fails entirely, propagate structured error
        # Do NOT terminate the pipeline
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

    # Step 2: Run Subagent B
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
                print(f"    {c.get('source_a_attribution')}: {c.get('source_a_value')}")
                print(f"    {c.get('source_b_attribution')}: {c.get('source_b_value')}")
                print(f"    Reason: {c.get('reason_for_difference')}")
                print(f"    Resolution: {c.get('resolution')}")

    except Exception as e:
        print(f"  ✗ Subagent B failed: {e}")
        b_output = {"error": str(e)}

    # Step 3: Assemble final report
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
```

**Domain 5 concepts:** Coordinator delegates, never does the work itself. No workflow termination on single failure (5.3 anti-pattern avoided). Structured error context preserved throughout. Full audit trail in final report.

---

### run.py

```python
# run.py
# Entry point. Run this file.
# Toggle simulate_timeout to test error propagation.

import coordinator
import json

print("\n" + "="*60)
print("TEST 1: Normal run (both sources available)")
print("="*60)
result_normal = coordinator.run(simulate_timeout=False)

print("\n" + "="*60)
print("TEST 2: Timeout simulation (Source B unavailable)")  
print("="*60)
result_timeout = coordinator.run(simulate_timeout=True)

with open("output_normal.json", "w") as f:
    json.dump(result_normal, f, indent=2)

with open("output_timeout.json", "w") as f:
    json.dump(result_timeout, f, indent=2)

print("\n" + "="*60)
print("DONE. Full outputs saved to:")
print("  output_normal.json")
print("  output_timeout.json")
print("="*60)
```

Run with:
```bash
python run.py
```

---

### Verification Checklist

Work through these checks against your output files. Each maps to a Domain 5 concept.

**Case facts preservation (5.1)**
Open `output_normal.json`. Find `case_facts` at the top level. Confirm customer name, account ID, and query are present and unchanged.

**Conflicting sources annotated (5.6)**
In `output_normal.json`, find `subagent_b_output.analysis.conflicts`. Confirm both the 18% and 31% figures are present with separate source attributions. Confirm `resolution` is `consumer_to_decide` — not one figure selected arbitrarily.

**Structured error propagation (5.3)**
Open `output_timeout.json`. Find `subagent_a_output.errors`. Confirm all four components are present: `failure_type`, `what_was_attempted`, `partial_results`, `alternative_approaches`.

**Pipeline continuation (5.3 anti-pattern avoided)**
In `output_timeout.json`, confirm `subagent_b_output` is populated despite the timeout. Pipeline continued with partial results.

**Source attribution through synthesis (5.6)**
In both output files, find a finding in `subagent_b_output.analysis.findings`. Confirm it still has `source_url`, `document_name`, `excerpt`, and `publication_date`. Attribution survived synthesis.

**Coverage gaps surfaced (5.3)**
In `output_timeout.json`, find `subagent_b_output.analysis.coverage_gaps`. Confirm Source B unavailability is noted — not silently omitted.

---

### File-to-Concept Map

| File | Domain 5 concept |
|---|---|
| `case_facts.py` | 5.1 — Persistent case facts block |
| `subagent_a.py` | 5.3 — Structured error context; 5.6 — Claim-source mappings |
| `subagent_b.py` | 5.6 — Provenance through synthesis, conflict annotation |
| `coordinator.py` | 5.3 — No silent suppression, no workflow termination |
| `run.py` | Both tests — normal and timeout |

---

## Quick Reference — Exam Decision Rules

| Situation | Correct action |
|---|---|
| Conversation history getting long | Extract transactional facts to case facts block; summarise only conversational content |
| Key findings in a long document | Place summary at the beginning; use section headers throughout |
| Tool returns 40+ fields, you need 5 | Trim before appending to context |
| Customer is angry but hasn't asked for a human | Acknowledge frustration, offer resolution |
| Customer says "I want a human" | Escalate immediately, no investigation first |
| Multiple customers match a query | Ask for additional identifier, never use heuristics |
| Tool fails mid-pipeline | Structured error context with 4 components; continue pipeline with partial results |
| Tool returns empty result | Check: did it reach the source? If yes, empty IS the answer. If no, retry. |
| Agent producing generic outputs in long session | Scratchpad files (memory problem) or subagent delegation (complexity problem) |
| 97% overall accuracy — automate? | No. Validate by document type and field segment first. |
| Two sources report different figures | Annotate both with attribution; resolution: consumer_to_decide |
| Research pipeline producing final report | Each claim must carry source URL, document name, excerpt, publication date |

---

*Domain 5 complete. Score: 6/6 on practice exam.*
*Next: apply these concepts when you encounter Customer Support, Multi-Agent Research, and Structured Data Extraction scenarios in other domains.*

---

## Other Excellent resource
https://claude-cert-arch-guide.moisesprat.dev/domain5