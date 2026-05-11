# Domain 4: Prompt Engineering & Structured Output
## Claude Certified Architect (Foundations) — Study Notes

> **Exam weight:** 20% of total score
> **Format:** Scenario-based multiple choice
> **Primary scenarios:** Claude Code for CI/CD, Structured Data Extraction
> **Key trap:** Wrong answers sound like good engineering. Right answers require knowing which technique applies to which specific problem.

---

## Overview

| # | Topic | The Core Trap |
|---|-------|---------------|
| 4.1 | Explicit Criteria | Vague instructions feel safe but cause cascading trust failures |
| 4.2 | Few-Shot Prompting | More instructions ≠ more consistency |
| 4.3 | Structured Output & tool_use | Syntax reliability ≠ semantic reliability |
| 4.4 | Validation-Retry Loops | Retrying unfixable problems wastes cycles |
| 4.5 | Batch Processing | Batch isn't always better, even when it's cheaper |
| 4.6 | Multi-Instance Review | Self-review has a structural blind spot |

---

## Task Statement 4.1: Explicit Criteria

### Core Principle

When instructing Claude to flag, report, or filter — **categorical criteria beat confidence-based instructions every time.**

**Wrong (vague):**
```
"Be conservative."
"Only report high-confidence findings."
"Avoid false positives."
```

These feel like good engineering. They are not. Claude has no shared definition of "conservative" with you. Different runs, different interpretations.

**Right (categorical):**
```
"Flag a comment only when the described behaviour contradicts the actual code behaviour.
Report bugs and security vulnerabilities.
Skip style preferences, naming conventions, and local patterns."
```

### The False Positive Trust Problem

One noisy category **poisons trust in all categories.**

**Scenario:** Code review tool flags security issues, logic bugs, and style comments. Style has 65% false positive rate. Developers start dismissing everything, including critical security alerts.

**Wrong fix:** Lower confidence thresholds globally. Add "be more careful" to the prompt.

**Right fix:** Temporarily disable the high-false-positive category (style) while iterating on its prompts separately. Leave security and logic running.

This restores developer trust immediately. Iterate on style prompts in isolation. Re-enable when precision is acceptable.

### Severity Calibration

Prose descriptions of severity are insufficient. Define severity with **actual code examples** for each level.

**Wrong:**
```
"Critical: issues that could cause significant harm.
Minor: small problems with low impact."
```

**Right:**
```python
# CRITICAL — authentication bypass: attacker controls admin access
def is_admin(user_id):
    return user_id == request.args.get('admin_id')  # user-controlled input

# MINOR — variable shadowing: confusing but not harmful
def process(data):
    data = data.strip()  # shadows parameter, but behaviour is correct
```

The code example is the spec. Prose descriptions leave room for drift. Code examples do not.

### Check Questions & Answers

**Q: A developer tells you "just tell Claude to be more careful about false positives." What's the specific problem with this instruction?**

The problem is that "be more careful" gives Claude no categorical definition to work with. Two runs of the same prompt can interpret "careful" differently. The fix is replacing vague confidence language with explicit categorical rules: what to flag, what to skip, with code examples for severity levels.

**Q: Your review tool has three categories: security, performance, style. Style has 70% false positives. What's the immediate tactical fix?**

Disable style temporarily, iterate on those prompts separately, re-enable when precision is acceptable. Security and performance keep running untouched.

---

## Task Statement 4.2: Few-Shot Prompting

### Core Principle

When instructions alone produce inconsistent output, **few-shot examples are the most effective fix** — not more instructions, not confidence thresholds.

Once you have a reasonably clear instruction set, the next lever is examples. Adding more instructions feels like the engineering response — it isn't.

### When to Deploy Few-Shot

Three specific triggers:

1. **Inconsistent formatting across runs** — Instructions describe the format. Output varies anyway. Add examples, don't rewrite instructions.
2. **Inconsistent judgment on ambiguous cases** — Claude makes different calls on edge cases. Examples show which call to make and why.
3. **Extraction returning null/empty for fields that exist** — Information is present but in an unexpected format. Examples showing varied document structures fix this.

### How to Construct Good Examples

**Volume:** 2–4 examples targeted at ambiguous scenarios. Don't waste examples on obvious cases.

**Critical: always show reasoning.**

```
Input: "The fix resolves the issue by checking bounds before array access"

Reasoning: Comment describes what the code does, not a contradiction.
The code does check bounds before access. Skip.
Output: { "flag": false }

---

Input: "This function handles all edge cases safely"

Reasoning: Comment claims safety. Code has no null check on line 4 —
null input causes unhandled exception. Contradiction between claim and behaviour.
Output: { "flag": true, "severity": "critical" }
```

Without reasoning: Claude pattern-matches your examples.
With reasoning: Claude understands the principle and generalises to cases it hasn't seen.

### The Hallucination Reduction Effect

Extraction tasks fail when documents vary in structure (inline citations vs bibliographies, prose vs tables). Few-shot examples covering both structures dramatically reduce:
- Empty fields for information that exists
- Invented values for fields Claude can't locate

Examples don't just improve formatting — they teach Claude where to look in unfamiliar document layouts.

### The Exam Trap

Scenario presents inconsistent output. Options:
- A) Add more detailed instructions
- B) Lower the temperature
- **C) Add few-shot examples with reasoning for the ambiguous cases ← CORRECT**
- D) Add a confidence threshold filter

**C is correct.** Instructions tell Claude what to do. Examples show Claude how to handle the specific cases that are going wrong.

### Check Questions & Answers

**Q: Contract extraction returns inconsistent or null results for "payment terms" — appears as prose in some contracts, as a table in others. Fix?**

Add few-shot examples showing both formats, with reasoning explaining that payment terms can appear anywhere — look for the substance, not the format. The reasoning is what enables generalisation to a third format not yet anticipated.

```
Input (prose): "Payment is due net 30 from the date of invoice"
Reasoning: Payment terms appear as narrative prose. "net 30 from invoice date"
is the complete terms statement despite not being in a structured field.
Output: { "payment_terms": "net 30 from invoice date" }

---
Input (table):
| Term     | Value  |
| Payment  | Net 60 |
Reasoning: Payment terms appear in structured table. Value maps directly.
Output: { "payment_terms": "net 60" }
```

---

## Task Statement 4.3: Structured Output with tool_use

### The Reliability Hierarchy

| Method | Syntax reliability |
|--------|--------------------|
| Prompt-based JSON | Can produce malformed JSON — unclosed brackets, trailing commas, markdown fences |
| tool_use with JSON schema | Syntax errors eliminated entirely |

tool_use is structurally more reliable than prompt instructions for JSON output.

### What tool_use Does NOT Prevent

tool_use solves syntax. It does not solve semantics. Three failure modes that survive a valid schema:

**1. Semantic errors**
```json
{
  "line_items": [{"amount": 100}, {"amount": 200}],
  "total": 250
}
```
Schema valid. Maths wrong.

**2. Field placement errors**
```json
{
  "billing_address": "John Smith",
  "contact_name": "123 Main Street"
}
```
Schema valid. Values swapped.

**3. Fabrication**
Source document doesn't contain a VAT number. Schema marks it required with no null option. Claude invents one rather than failing. **This is the most dangerous and most exam-tested.**

### Preventing Fabrication: Schema Design

Use optional and nullable fields for information that may not exist in the source.

```json
{
  "name": "extract_invoice",
  "parameters": {
    "properties": {
      "invoice_number": { "type": "string" },
      "vat_number":     { "type": ["string", "null"] },
      "payment_terms":  { "type": ["string", "null"] }
    },
    "required": ["invoice_number"]
  }
}
```

`vat_number` is nullable. Claude returns `null` honestly rather than fabricating. Required field with no null option = incentivising hallucination.

**Two additional schema patterns:**

```json
"confidence": { "enum": ["high", "low", "unclear"] }
```
Use `"unclear"` for genuinely ambiguous extractions rather than forcing a guess.

```json
"category":        { "enum": ["bug", "security", "performance", "other"] },
"category_detail": { "type": ["string", "null"] }
```
Use `"other"` + freeform detail string for extensible categorisation. Avoids schema changes every time a new category appears.

### tool_choice: Three Modes

| Mode | Behaviour | Use When |
|------|-----------|----------|
| `"auto"` | Default. May return text instead of tool call | General use |
| `"any"` | Must call a tool, chooses which | Guaranteed structured output, document type unknown |
| `{"type": "tool", "name": "..."}` | Must call this specific tool | Mandatory first step in a pipeline |

**Key distinction:**
- Unknown document type, need structured output → `"any"`
- Known document type, specific tool required → `{"type": "tool", "name": "..."}`

### Check Questions & Answers

**Q: Invoice extraction uses tool_use with strict schema. All fields required, no nulls. Fabricated VAT numbers appearing on invoices that don't contain them. Schema fix?**

Make the field nullable:
```json
"vat_number": { "type": ["string", "null"] }
```
Remove from `required`. Claude can now return `null` honestly.

**Q: Pipeline receives three document types, each with its own extraction tool, mixed unclassified stream. Need guaranteed structured output. Which tool_choice?**

`"any"` — guarantees a tool call is made, lets Claude select the appropriate tool based on the document received. `{"type": "tool", "name": "..."}` would force the wrong tool on two of three document types.

---

## Task Statement 4.4: Validation-Retry Loops

### The Core Pattern

When extraction fails validation, send back a package containing three things:

```
1. The original source document
2. The failed extraction output
3. The specific validation error
```

Claude uses the error message to self-correct.

### The Retry Effectiveness Boundary ← Most Important Concept

**Retries ARE effective for:**
- Format mismatches — date returned as "Jan 5 2024" when schema expects "2024-01-05"
- Structural errors — value placed in wrong field
- Misplaced values — billing address in contact name field

**Retries ARE NOT effective for:**
- Information genuinely absent from the source document

If the VAT number isn't in the invoice, retrying produces a fabricated one. The fix is upstream — make the field nullable in the schema.

**The diagnostic rule:**
> Retries produce fabricated values → information is absent → fix the schema upstream
> Retries produce correct values → information was present but extracted incorrectly → retry loop is the right tool

### detected_pattern Fields

```json
{
  "finding": "null check missing before array access",
  "severity": "critical",
  "detected_pattern": "array_access_without_null_check",
  "line": 42
}
```

Tracks which code construct triggered the finding. When developers dismiss findings, you can analyse which patterns get dismissed most. Drives prompt improvements over time based on systematic data.

### Self-Correction Flows

**Arithmetic validation:**
```json
{
  "line_items": [{"amount": 100}, {"amount": 200}],
  "calculated_total": 300,
  "stated_total": 250,
  "total_mismatch": true
}
```
Extract both. Flag the discrepancy. Don't silently pass bad data downstream.

**Conflict detection:**
```json
{
  "payment_terms_clause": "net 30",
  "payment_terms_schedule": "net 60",
  "conflict_detected": true
}
```
Source contains contradictory information. Surface it rather than picking one arbitrarily.

### Check Questions & Answers

**Q: Contract extraction returns null for `governing_law` on 30% of documents. Retry loop triggers and produces fabricated jurisdictions. What's happening and what's the fix?**

The retry loop is the right tool for the wrong problem. `governing_law` is genuinely absent from 30% of documents — those contracts don't state a governing jurisdiction. Retrying with error feedback on absent information doesn't self-correct, it fabricates.

The schema marks `governing_law` as required with no null option. Claude can't return null, so it invents a value.

**Fix:** Schema change, not retry logic.
```json
"governing_law": { "type": ["string", "null"] }
```
Remove from `required`. Claude returns `null` honestly. Validation accepts null as legitimate. No retry needed.

`detected_pattern` is useful for tracking code construct dismissal patterns over time — it does not apply to this extraction scenario.

---

## Task Statement 4.5: Batch Processing

### Message Batches API — Four Facts to Memorise

| Property | Value |
|----------|-------|
| Cost saving | 50% vs synchronous API |
| Processing window | Up to 24 hours |
| Latency SLA | None guaranteed |
| Multi-turn tool calling | Not supported within a single request |

"No latency SLA" means results arrive unpredictably within 24 hours. "No multi-turn tool calling" means workflows requiring tool → result → tool cannot run in a single batch request.

### The Matching Rule

| Workflow | Correct API | Reason |
|----------|-------------|--------|
| Pre-merge code review | Synchronous | Developer is blocked waiting |
| Nightly security audit | Batch | No one waiting, results needed by morning |
| Overnight report generation | Batch | Latency-tolerant |
| Weekly test generation | Batch | Latency-tolerant |
| Real-time data extraction | Synchronous | User waiting for response |

### The Exam Scenario

Engineering manager proposes switching all Claude API calls to batch to cut costs 50%. Sounds financially reasonable.

**Why it's wrong:** Pre-merge checks and real-time extractions cannot absorb unpredictable latency. Switching these to batch breaks the workflow regardless of cost savings.

**Correct answer:** Migrate latency-tolerant workflows to batch. Keep blocking workflows synchronous.

### custom_id and Failure Handling

Batch results do not return in submission order. `custom_id` is how you match results to requests.

```json
{ "custom_id": "invoice-2024-0042", "request": { ... } }
```

**Failure handling sequence:**
1. Identify failed documents by `custom_id`
2. Diagnose the failure — oversized document, malformed input, etc.
3. Resubmit only failures with modifications
4. Never resubmit the entire batch

**Prevention:** Refine prompts on a small sample set (20–40 documents) before any large batch run. Discovering a prompt problem after 10,000 documents is expensive. Discovering it on 20 is not.

### Check Questions & Answers

**Q: Three workflows: pre-merge code reviewer, nightly vulnerability report, weekly documentation generator. Which belong on batch?**

Nightly vulnerability report and weekly documentation generator — both are latency-tolerant with no one waiting for immediate results. Pre-merge reviewer stays synchronous because developers are blocked waiting for the result.

**Q: Submit batch of 500 invoice extractions. 47 fail. Strategy?**

Two distinct actions:

- **Recovery (now):** Identify the 47 failures by `custom_id`. Diagnose each failure type. Resubmit only those 47 with targeted fixes. The 453 successes are not reprocessed.
- **Prevention (next run):** Refine prompts on a small sample (20–40 documents) before the next large batch run.

---

## Task Statement 4.6: Multi-Instance Review

### The Self-Review Limitation

A model reviewing its own output in the same session retains the reasoning context from producing that output. It already "knows" why it made each decision — structurally less likely to question those decisions.

**Fix:** An independent instance with no prior context reviews the output cold. No stake in original decisions, no access to the reasoning that produced them. Catches subtle issues the original instance would rationalise away.

### Multi-Pass Architecture

**Problems with single-pass review of large codebases:**
- **Attention dilution:** Early files get more attention than late files. Quality degrades.
- **Contradictory findings:** Same pattern flagged in file A, ignored in file C because context shifted.

**Correct architecture:**

```
Pass 1: Per-file local analysis
  → Separate instance per file
  → Consistent depth regardless of file position
  → Findings stored per file

Pass 2: Cross-file integration analysis
  → Single instance reviews all per-file findings
  → Catches data flow issues that span files
  → Identifies contradictions across findings
```

Per-file passes guarantee consistency. The integration pass catches what local passes can't see — a value set in file A flowing unsanitised into file B.

### Confidence-Based Routing

```json
{
  "finding": "potential race condition in cache update",
  "severity": "high",
  "confidence": "low",
  "reasoning": "depends on whether external lock is held — cannot determine from this file alone"
}
```

Low-confidence findings route to human review rather than being automatically actioned or silently dropped. Calibrate thresholds using labelled validation sets.

### Check Questions & Answers

**Q: Single Claude instance across 80-file repository in one pass. Inconsistent finding quality between early and late files, same vulnerability pattern flagged in some files but missed in others. Fix?**

The problem is attention dilution, fixed with per-file analysis and cross-file integration analysis.

- **Inconsistent quality** → per-file passes with separate instances. Each file gets consistent depth regardless of position.
- **Same pattern flagged/missed inconsistently** → cross-file integration pass. One instance reviews all per-file findings together, surfaces contradictions, catches data flow issues spanning files.

---
## Domain 4 Practice Exam
Q1. Your code review tool flags three categories: security vulnerabilities, logic bugs, and style suggestions. 
Developers have stopped acting on security findings entirely. Investigation reveals style suggestions have a 70% false positive rate. What is the correct immediate action?
- A) Rewrite the system prompt to instruct Claude to be more precise across all categories
- B) Raise the confidence threshold globally to reduce noise
- C) Disable the style category and iterate on its prompts separately while keeping security and logic running
- D) Switch to a larger model to improve overall accuracy

Q2. Your contract extraction pipeline produces inconsistent results for the payment_terms field. Sometimes correctly populated, sometimes null, even when the information is clearly present. 
The field appears as prose in some contracts and as a structured table in others. What is the most effective fix?
- A) Rewrite the extraction instructions in more detail
- B) Add a validation-retry loop that flags null payment_terms and asks Claude to look again
- C) Add few-shot examples showing both formats with reasoning explaining where to look regardless of structure
- D) Lower the temperature to reduce variation between runs

Q3. You are building a document processing pipeline. Three document types arrive in a mixed unclassified stream: invoices, contracts, and purchase orders. 
Each has its own dedicated extraction tool. You need guaranteed structured output regardless of which document type arrives. Which tool_choice setting is correct?
- A) "auto"
- B) {"type": "tool", "name": "extract_invoice"}
- C) {"type": "tool", "name": "classify_document"}
- D) "any"

Q4. Your invoice extraction schema marks `purchase_order_number` as required with no null option. 35% of invoices are direct orders with no PO number. 
What will Claude do and what is the correct fix?
- A) Extraction will fail with a schema validation error. Fix: remove the field from the schema entirely.
- B) Claude will fabricate plausible-looking PO numbers. Fix: make the field nullable in the schema.
- C) Claude will return an empty string. Fix: add a validation-retry loop to catch empty strings.
- D) Claude will skip those invoices and return no output. Fix: add PO numbers to source documents before processing.

Q5. A validation-retry loop is returning fabricated values for `governing_law` on 40% of documents. 
The values are plausible jurisdictions not present in the source. 
You are currently sending back the original document, the failed extraction, and the specific validation error on each retry. 
What is the correct diagnosis and fix?
- A) The retry feedback prompt lacks enough detail. Fix: add more specific instructions to the retry message.
- B) The information is genuinely absent from those documents. Fix: make `governing_law` nullable and remove it from required fields.
- C) The model needs more examples of jurisdiction extraction. Fix: add few-shot examples covering different jurisdiction formats.
- D) The retry loop needs more attempts to converge. Fix: increase max retries from 2 to 5.

Q6. Your team runs four Claude workflows: a pre-merge code reviewer, a nightly dependency vulnerability audit, a real-time customer data extractor, and a weekly compliance report generator. 
An engineering manager proposes migrating all four to the Message Batches API to achieve 50% cost savings. Which workflows should be migrated?
- A) All four — the cost saving justifies accepting variable latency
- B) All four except the pre-merge code reviewer
- C) Nightly dependency audit and weekly compliance report only
- D) None — the Batches API does not support tool_use

Q7. A single Claude instance reviews an 80-file codebase in one pass. A security vulnerability in file 6 passes unsanitised user input into a function called in file 71. 
The review misses the connection entirely. Which architecture element specifically addresses this failure?
- A) Per-file local analysis passes using separate instances
- B) Confidence-based routing of low-confidence findings to human review
- C) Increasing the context window to fit all 80 files in a single pass
- D) A cross-file integration pass that reviews all per-file findings together

Q8. You submit 1,000 documents to the Message Batches API. 94 fail. You also notice your prompt performed poorly on a category of edge cases you have since identified. 
What is the correct recovery and prevention strategy?
- A) Resubmit all 1,000 documents with an improved prompt to ensure consistency
- B) Identify the 94 failures by custom_id, resubmit only those with targeted fixes, and refine the prompt on a small sample before the next full batch run
- C) Resubmit the 94 failures immediately with the same prompt — transient errors often resolve on retry
-D) Process only the 906 successes and discard the failures to avoid additional API costs


---
## Domain 4 Practice Exam Results

| Q | Answer | Concept |
|---|---|---|
| 1 | C ✓ | Categorical isolation |
| 2 | C ✓ | Few-shot examples over instructions |
| 3 | D ✓ | Tool choice guarantees output |
| 4 | B ✓ | Schema fixes for missing data |
| 5 | B ✓ | Nullable fields vs fabrication |
| 6 | C ✓ | Audit timing and blocking |
| 7 | D ✓ | Cross-file integration |
| 8 | B ✓ | Batch resubmission and sampling |

---

## The Six Principles — Summary

| Principle | The Trap It Defeats |
|-----------|-------------------|
| Categorical criteria over confidence language | "Be more careful" sounds like good engineering |
| Few-shot examples over more instructions | Rewriting instructions feels like the engineering response |
| Nullable fields over retry loops for absent data | Retry loops sound like robust error handling |
| `"any"` for unknown document types | Named tool_choice sounds more precise |
| Synchronous for blocking, batch for latency-tolerant | 50% cost saving sounds universally good |
| Integration pass for cross-file issues | Bigger context window sounds like the technical fix |

---

## Practical Exercise: Invoice Extraction Pipeline

Built as four Python files demonstrating all Domain 4 concepts:

### File Structure
```
invoice_pipeline/
├── documents.py        — 10 sample invoices with varied formats and missing fields
├── extractor.py        — Tool schema + few-shot examples + validation-retry loop
├── batch_processor.py  — Batch submission, polling, result processing, failure handling
└── main.py             — Entry point tying all steps together
```

### Setup (Windows 11 PowerShell)
```powershell
mkdir invoice_pipeline
cd invoice_pipeline
pip install anthropic
$env:ANTHROPIC_API_KEY = "your-key-here"
python main.py
```

### Schema Design Demonstrated

```python
# REQUIRED — always present, use "unknown" if not found
"invoice_number": { "type": "string" }

# NULLABLE — important but genuinely absent from some documents
# Return null — do NOT fabricate
"vat_number":    { "type": ["string", "null"] }
"po_number":     { "type": ["string", "null"] }
"governing_law": { "type": ["string", "null"] }

# ENUM with "other" + freeform detail — extensible categorisation
"document_type":        { "enum": ["invoice", "tax_invoice", "proforma", "credit_note", "other"] }
"document_type_detail": { "type": ["string", "null"] }

# SELF-CORRECTION — arithmetic validation
"calculated_total": { "type": ["number", "null"] }
"total_mismatch":   { "type": "boolean" }
```

### Validation-Retry Logic

```python
# FIXABLE by retry (information present, format wrong):
# - Date not in ISO format
# - Negative total amount
# - total_mismatch flagged (arithmetic recheck)

# NOT fixable by retry (information absent):
# - null on a nullable field → this is correct behaviour
# Fix: schema change, not more retries
```

### Batch Pipeline Steps
1. Build requests with `custom_id` matching invoice ID
2. Submit via `client.messages.batches.create()`
3. Poll `processing_status` until `"ended"`
4. Separate successes from failures by `custom_id`
5. Resubmit only failures — never the full batch

### Key Observations When Running

- `inv-001` (complete invoice): all fields populated, `confidence: high`
- `inv-008` (minimal informal invoice): `vat_number`, `po_number`, `governing_law` all return `null` — nullable fields working correctly, no fabrication
- Retry loop only triggers for fixable errors (date format, arithmetic mismatch)
- Absent information handled by schema design, not by retry

---

## Other Excellent resource
https://claude-cert-arch-guide.moisesprat.dev/domain4