# Claude Certified Architect — Domain 1
# Agentic Architecture & Orchestration
> **Exam weight: 27%** — Single most important domain.
> Passing score: 720/1000. Scenario-based multiple choice.

---

## My Familiarity Starting Point
**None** — started from scratch with no prior experience building agentic systems.

---

## Core Mental Model

A regular API call is a single exchange. You send a message, Claude responds, done.

An **agent** is different. It's a loop. Claude receives a task, decides it needs to *do something* (search the web, query a database, run code), does it, looks at the result, then decides what to do next — and keeps going until the task is complete.

---

## Task Statement 1.1 — Agentic Loops

### How the loop works

Every iteration follows the same four steps:

1. Send a request to Claude via the Messages API
2. Inspect the `stop_reason` field in the response
3. If `stop_reason == "tool_use"` → execute the tool, append the result to conversation history, send back to Claude
4. If `stop_reason == "end_turn"` → Claude is done, present the final response

```
You → [send task] → Claude
                      ↓
              inspect stop_reason
                /              \
        "tool_use"           "end_turn"
            ↓                    ↓
      execute tool(s)       present result
            ↓
      append result to
      conversation history
            ↓
      send back to Claude
      (repeat from top)
```

**Critical:** Tool results must be appended to the conversation history. Claude has no memory between API calls.

### The Three Exam Traps

| Trap | Why it's wrong |
|---|---|
| Parsing natural language to detect completion (e.g. "I'm done") | Language is ambiguous. `stop_reason` is a machine signal. |
| Arbitrary iteration caps as primary stopping mechanism | Cuts off useful work or runs unnecessary iterations. The model signals completion. |
| Checking `response.content[0].type == "text"` | Claude can return text AND tool_use in the same response. |

### Practice Scenario — My Answer

**Bug:** The agent checks `response.content[0].type == "text"` to decide when to stop. This is unreliable because Claude can return text *alongside* a `tool_use` block in the same response. The agent sees text, assumes it's done, breaks — while Claude was mid-task waiting for a tool result.

**Fix:** Check `response.stop_reason == "end_turn"` instead. One field. Unambiguous. Machine-readable.

---

## Task Statement 1.2 — Multi-Agent Orchestration

### Hub-and-Spoke Architecture

```
         [Coordinator]
        /      |       \
  [Agent A] [Agent B] [Agent C]
```

- The **coordinator** sits at the centre
- **Subagents** are spokes invoked for specialised tasks
- ALL communication flows through the coordinator — subagents never talk to each other

### Coordinator responsibilities
- Task decomposition
- Deciding which subagents to invoke
- Passing context to them
- Aggregating results
- Error handling
- Iterative refinement — evaluate output for gaps, re-delegate, repeat

### The Most Misunderstood Concept

> **Subagents do NOT inherit the coordinator's conversation history.**
> **Subagents do NOT share memory with each other.**
> **Every piece of information a subagent needs must be explicitly included in its prompt.**

### Exam Trap — Root Cause Tracing

The exam describes a multi-agent system producing bad output and asks *why*. The wrong answer blames the subagent. The correct answer almost always traces to **the coordinator's task decomposition**.

### Practice Scenario — My Answer

> A report on "renewable energy technologies" only covers solar and wind, missing geothermal, tidal, biomass, and nuclear fusion.

**My answer:** The issue is the coordinator's task decomposition.

**Why correct:** The subagents did exactly what they were asked. The failure happened one level up — the coordinator never assigned anyone to cover the missing topics. The symptom appears in the final report. The cause lives in the coordinator.

---

## Task Statement 1.3 — Subagent Invocation and Context Passing

### The Task Tool

- Mechanism for spawning subagents from a coordinator
- The coordinator's `allowedTools` **must include "Task"** or it cannot spawn subagents
- Each subagent has an `AgentDefinition` with: description, system prompt, tool restrictions

### Context Passing Rules

1. **Include complete prior findings directly in the subagent's prompt** — not vague summaries
2. **Use structured data that preserves attribution:**

```
Claim: Streaming revenue dropped 23% post-AI tools
Source: Music Industry Report 2024
URL: https://example.com/report
Page: p.14
```

3. **Coordinator prompts specify goals and quality criteria — not step-by-step procedures**

### Parallel Spawning

- Emit multiple Task tool calls in a **single coordinator response** to spawn subagents simultaneously
- Faster than sequential invocation
- The exam tests latency awareness

### fork_session

- Creates independent branches from a shared analysis baseline
- Use for exploring divergent approaches from a common starting point
- Each fork operates independently after the branching point

### Practice Scenario — My Answer

> Synthesis agent produces a report with no source citations. Web search and document analysis subagents are working correctly.

**My answer:** The coordinator is not sending structured data. Sending the source and findings will help.

**Refined answer:** Root cause is the **structure of context passed to the synthesis subagent**. Findings were passed as unattributed text — content without source metadata. The fix: require each research subagent to output structured claim-source mappings, then pass that structure (not prose) to the synthesis agent.

---

## Task Statement 1.4 — Workflow Enforcement and Handoff

### The Enforcement Spectrum

```
Prompt-based guidance ←————————→ Programmatic enforcement
"please verify first"              prerequisite gate that
                                   physically blocks execution
```

- **Prompt-based:** Works most of the time. Non-zero failure rate. Probabilistic.
- **Programmatic:** Baked into the architecture. Cannot be bypassed. Deterministic.

### The Exam's Decision Rule

> **If the consequence of a single failure is financial, security-related, or compliance-related → use programmatic enforcement. Always.**

The exam will offer enhanced prompts and few-shot examples as answer options for high-stakes scenarios. Reject them.

### Practice Scenario — My Answer

> 8% of refunds are processed without verifying account ownership.

**Correct answer: A) Programmatic prerequisite gate**

- B) Stronger system prompt — reduces failure rate, never eliminates it
- C) Few-shot examples — same problem as B
- D) Routing classifier — adds complexity without fixing the core issue
- A) Gate makes it **structurally impossible** to process a refund without a verified identity token

### Structured Handoff Protocols

When escalating to a human agent, the handoff packet must be **self-contained**. The human does not have the conversation transcript. Must include:
- Customer ID
- Conversation summary
- Root cause analysis
- Refund amount (if applicable)
- Recommended action

---

## Task Statement 1.5 — Agent SDK Hooks

### Two Types of Hooks

**PostToolUse hooks** — fire *after* a tool executes, before Claude sees the result
- Use case: normalise heterogeneous data (Unix timestamps → ISO 8601, status codes → strings)
- Claude always receives clean, consistent data regardless of which tool produced it

**Tool call interception hooks** — fire *before* a tool executes
- Use case: block refunds above £500, enforce compliance rules, prevent irreversible operations
- The hook intercepts Claude's decision to call the tool and can block or redirect

### Decision Framework

```
Business rule must be followed 100% of the time?
        ↓ yes                    ↓ no
    Use a hook              Use a prompt
  (deterministic)          (probabilistic)
```

### Hook vs Gate

| | Gate | Hook |
|---|---|---|
| **When it fires** | Before tool runs — checks a prerequisite condition | Intercepts the tool call itself before execution |
| **What it does** | Blocks if condition not met (e.g. no verified token) | Checks rule, then allows or redirects |
| **Deterministic?** | Yes | Yes |

### Practice Scenario — My Answer

> Cloud infrastructure agent occasionally terminates staging resources when asked to clean up development environments. Deletion is irreversible.

**My answer:**
1. A **pre-execution (tool call interception) hook** — fires before the deletion tool runs
2. It checks the environment tag on the target resource — blocks if it reads anything other than `"development"`

**Why not PostToolUse:** The resource is already deleted. No undo. Must intercept before execution.

**Key principle:** Irreversible operations always get a pre-execution hook.

---

## Task Statement 1.6 — Task Decomposition Strategies

### Two Patterns

**Fixed Sequential Pipeline (Prompt Chaining)**
- Predetermined steps, always in the same order
- Best for: predictable, structured tasks
- Advantage: consistent and reliable
- Limitation: cannot adapt to unexpected findings

**Dynamic Adaptive Decomposition**
- Generate subtasks based on what is discovered at each step
- Best for: open-ended investigation tasks
- Advantage: adapts to the problem
- Limitation: less predictable

### The Attention Dilution Problem

Processing too many files in a single pass produces inconsistent depth:
- Detailed feedback for some files, shallow for others
- Same pattern flagged as critical in one file, approved in another
- Obvious bugs missed in later files

**Fix: Multi-pass architecture**
- **Pass 1:** Per-file local analysis — each file gets its own focused context window
- **Pass 2:** Cross-file integration pass — looks at data flow, patterns across files, architecture

Order matters. Pass 1 produces consistent local findings that Pass 2 then reasons across.

### Practice Scenario — My Answer

> Code review of 14 files: detailed for files 1-4, thin for 5-10, misses null pointer in file 12, flags identical code as a security risk in file 3 but approves it in file 9.

1. **Problem:** Attention dilution due to a large set of files
2. **What it tells me:** It's an architectural issue, not a model quality issue
3. **Fix:** Multi-pass architecture with 2 passes minimum

---

## Task Statement 1.7 — Session State and Resumption

### Three Options

| Option | When to use |
|---|---|
| `--resume <session-name>` | Prior context still valid, files unchanged, work genuinely continuing |
| `fork_session` | Need to explore divergent approaches from a common starting point |
| Fresh start + summary injection | Tool results stale, files changed, or context degraded over long session |

### The Stale Context Problem

Resuming after code modifications causes the agent to reason from cached tool results that no longer reflect reality. The agent isn't broken — it's working correctly with bad data.

**Wrong fix:** Re-explore everything from scratch — wasteful.

**Correct fix:** Fresh start with injected summary containing:
- Valid prior findings (preserve what's still good)
- Specific identification of changed files
- What changed in those files (targeted re-analysis, not broad re-exploration)

### Practice Scenario — My Answer

> Developer resumes session after modifying 3 files. Agent gives contradictory advice about those files.

1. **Root cause:** Stale tool results — the agent ran analysis against the old code. Those cached results are in the conversation history and look valid to the model.
2. **Approach:** Fresh start with summary injection
3. **Summary should contain:** Valid prior findings + identification of changed files + what changed

**Refined:** "The summary should contain the changes made" is correct but incomplete. It should also preserve all the valid findings about unchanged files so the new session starts informed.

---

## Domain 1 Practice Exam
Q1. A customer support agent processes refunds. Audit logs show that 6% of refunds are processed without completing identity verification, occasionally crediting the wrong account. 
The engineering team proposes rewriting the system prompt with explicit, step-by-step verification instructions.
What is the most appropriate fix?
- A) Implement a programmatic gate that requires a verified identity token before the refund tool executes
- B) Rewrite the system prompt with stronger, more explicit verification instructions
- C) Add few-shot examples demonstrating correct verification behaviour before refund processing
- D) Implement a PostToolUse hook that checks verification status after the refund completes

Q2. An agentic loop implementation checks if `response.content[0].type == "text"` to determine when to exit the loop. 
In production, the agent occasionally stops mid-task without completing its work.
What is the root cause?
- A) The model is returning malformed responses that confuse the loop logic
- B) Claude can return text content alongside `tool_use` blocks in the same response, making content type an unreliable termination signal
- C) The loop is hitting an iteration cap before the task completes
- D) The conversation history is not being appended correctly between iterations

Q3. A multi-agent research system produces a report on "the future of renewable energy." The report covers solar and wind in exhaustive detail. 
Geothermal, tidal, biomass, and hydrogen are entirely absent. All subagents completed successfully with no errors. Where is the root cause?
- A) The web search subagent used search queries that returned biased results favouring solar and wind
- B) The synthesis subagent did not request additional information from the other subagents
- C) The coordinator's task decomposition assigned only solar and wind as research subtopics
- D) The document analysis subagent filtered out sources unrelated to its initial parameters

Q4. A coordinator agent is spawning subagents sequentially — invoking the web search agent, waiting for results, then invoking the document analysis agent. 
The pipeline is too slow for production latency requirements.
What is the correct architectural fix?
- A) Increase the timeout limits on each subagent invocation
- B) Emit multiple Task tool calls in a single coordinator response to spawn subagents in parallel
- C) Combine the web search and document analysis functions into a single subagent
- D) Use fork_session to run the subagents in separate branches

Q5. A synthesis subagent produces a report containing numerous unsourced claims. 
Investigation shows the web search and document analysis subagents are both returning accurate, well-sourced findings.
What is the root cause and fix?
- A) The synthesis subagent's system prompt does not instruct it to include citations; add citation instructions
- B) The findings passed to the synthesis subagent lack structured metadata linking claims to sources; require subagents to output structured claim-source mappings
- C) The coordinator is summarising subagent outputs before passing them forward, losing source detail; pass raw outputs instead
- D) The synthesis subagent needs access to the original source URLs via a web fetch tool

Q6. An agent SDK manages cloud infrastructure. The agent occasionally terminates running production database instances when asked to scale down development environments, because it misclassifies environment types. Database termination is irreversible.
Which solution correctly addresses this?
- A) Add a PostToolUse hook that logs the environment type after termination for audit purposes
- B) Rewrite the system prompt to include explicit environment classification rules
- C) Implement a tool call interception hook that checks the environment tag before the termination tool executes
- D) Add a routing classifier that detects termination requests and routes them to a separate handling pipeline

Q7. A developer has run a long session analysing a codebase. They then modify four files and resume the session. 
The agent begins giving advice that contradicts the new structure of the modified files.
What is the correct resolution?
- A) Resume the session and ask the agent to re-analyse all files from scratch
- B) Fork the session to create a clean branch without the stale context
- C) Start a fresh session, inject a summary of valid prior findings, and identify the four changed files for targeted re-analysis
- D) Clear the conversation history and resubmit the original task

Q8. A coordinator agent decomposes a complex research task and invokes three subagents. 
The second subagent's findings are highly relevant to the third subagent's work, but the third subagent produces results that ignore the second subagent's conclusions entirely.
What is the most likely cause?
- A) The third subagent's tool restrictions prevent it from accessing the second subagent's outputs
- B) The coordinator did not include the second subagent's findings in the third subagent's prompt
- C) The subagents are sharing a context window and the second agent's output was truncated
- D) The third subagent requires a fork_session to access prior agent outputs

Q9. A code review agent processes a 20-file pull request in a single pass. Reviews are thorough for the first six files but become increasingly shallow. 
The agent approves a security vulnerability in file 18 that it correctly flagged as critical in file 4, where the code is identical.
What architectural pattern resolves this?
- A) Increase the model's context window to accommodate all 20 files simultaneously
- B) Implement per-file sequential analysis passes followed by a separate cross-file integration pass
- C) Use dynamic adaptive decomposition to let the agent decide which files to prioritise
- D) Split the pull request into two batches of 10 files and run separate review agents

Q10. A `PostToolUse` hook is implemented in an agent that uses five different data source tools. Each tool returns timestamps in a different format. 
The hook normalises all timestamps to ISO 8601 before the model processes the results.
What is the primary architectural benefit of this approach?
- A) It reduces the number of API calls required to complete each task
- B) It ensures the model receives consistent, clean data regardless of which tool produced it, removing format-handling complexity from the model's reasoning
- C) It prevents the model from calling tools that return malformed data
- D) It allows the model to call multiple tools simultaneously without format conflicts

---

## Domain 1 Practice Exam Results

| Q | Answer | Concept |
|---|---|---|
| 1 | A ✓ | Programmatic gate for high-stakes enforcement |
| 2 | B ✓ | `stop_reason` over content type checking |
| 3 | C ✓ | Root cause = coordinator decomposition |
| 4 | B ✓ | Parallel Task tool calls for latency |
| 5 | B ✓ | Structured context passing with attribution |
| 6 | C ✓ | Pre-execution hook for irreversible operations |
| 7 | C ✓ | Fresh start + targeted summary for stale context |
| 8 | B ✓ | Subagents start blank — explicit context required |
| 9 | B ✓ | Multi-pass architecture for attention dilution |
| 10 | B ✓ | PostToolUse hook normalises data before Claude sees it |

---

## Domain 1 Mental Map

```
1.1 Loop          → stop_reason drives termination. Always.
1.2 Multi-agent   → coordinator owns everything. Subagents are isolated.
1.3 Context       → pass structured data with attribution. Subagents start blank.
1.4 Enforcement   → high stakes = programmatic. Low stakes = prompt.
1.5 Hooks         → pre-execution intercepts. Post-execution normalises.
1.6 Decomposition → attention dilution = multi-pass fix.
1.7 Sessions      → stale context = fresh start + targeted summary.
```

---

## Build Exercise — Multi-Agent Research System

### What was built

A coordinator agent with:
- Web search subagent (isolated conversation loop)
- Document analysis subagent (isolated conversation loop)
- Structured context passing with claim-source metadata
- Programmatic prerequisite gate blocking synthesis until both subagents complete
- PostToolUse normalisation hook cleaning timestamps and status codes

### File structure

```
domain1-exercise/
├── coordinator.py   — orchestration, gate, synthesis prompt
├── subagents.py     — two isolated agentic loops
├── hooks.py         — PostToolUse normalisation
└── main.py          — entry point
```

### What each part proves

| What you see in output | Concept it proves |
|---|---|
| Each agent prints separately | Subagent isolation — separate loops, no shared history |
| `[HOOK]` lines firing after tools | PostToolUse normalisation before Claude sees data |
| `[GATE] PASSED` before synthesis | Programmatic prerequisite gate — deterministic |
| Citations in the final report | Structured context passing preserved attribution |
| `stop_reason` driving each loop | Task statement 1.1 — correct loop termination |

### Issues encountered and fixed

**Issue 1 — API key not setting on PowerShell**
`set ANTHROPIC_API_KEY=value` is CMD syntax. PowerShell requires:
```powershell
$env:ANTHROPIC_API_KEY = "your-key-here"
```

**Issue 2 — `BadRequestError: assistant message prefill`**
`response.content` returns Pydantic objects. Appending them directly caused the API to reject the message. Fix: serialise with `.model_dump()` before appending, and only append the assistant message inside the `tool_use` branch — immediately before tool results. This guarantees the conversation always ends with a user message before the next API call.

```python
# Correct pattern
messages.append({
    "role": "assistant",
    "content": [block.model_dump() for block in response.content]
})
# Then immediately append tool results
messages.append({"role": "user", "content": tool_results})
```

---

*Claude Certified Architect (Foundations) — Domain 1 Study Notes*
