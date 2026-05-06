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

## Domain 1 Practice Exam Results

**Score: 10/10**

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
