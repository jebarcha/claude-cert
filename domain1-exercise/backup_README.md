# AGENTIC ARCHITECTURE

## The Core Idea: What Is an Agent?

A regular API call is a single exchange. You send a message, Claude responds, done.

An agent is different. It's a loop. Claude receives a task, decides it needs to do something (search the web, query a database, run code), does it, looks at the result, then decides what to do next — and keeps going until the task is complete.

Think of it like hiring a researcher. You don't give them a script. You give them a goal, access to tools, and they figure out the steps.

That loop is the foundation of everything in this domain.

---

## Task Statement 1.1: The Agentic Loop

### How the loop actually works

Every iteration of the loop follows the same four steps:

1. **Step 1**: You send a request to Claude via the Messages API.
2. **Step 2**: Claude responds. You inspect one specific field in the response: `stop_reason`.
3. **Step 3**: If `stop_reason` is `"tool_use"` — Claude wants to call a tool. You execute the tool, take the result, append it to the conversation history, and send the whole thing back to Claude. Go to Step 1.
4. **Step 4**: If `stop_reason` is `"end_turn"` — Claude is done. You present the final response to the user.

That's it. The loop is driven entirely by `stop_reason`. Claude tells you when it's finished. You don't decide — Claude does.

### Visual Loop Flow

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

### Critical Detail

Tool results must be appended to the conversation history. Claude has no memory between API calls. If you don't include the tool result in the next message, Claude has no idea what happened. It's reasoning from scratch every time.

---

## The Three Exam Traps

The exam will offer you plausible-sounding alternatives to `stop_reason`. All three are wrong. Memorise why.

### Trap 1: Parsing natural language to detect completion

Checking whether Claude said something like "I've finished your research" or "Here is your final answer." 

**Why it fails**: Language is ambiguous. Claude might use those phrases mid-task. `stop_reason` is unambiguous. It's a machine signal, not a sentence.

### Trap 2: Arbitrary iteration caps as the primary stopping mechanism

Stopping after exactly 10 loops regardless of what Claude signalled.

**Why it fails**: This is wrong in both directions — it cuts off tasks that need 11 iterations, and wastes compute on tasks that finished at 3. The model signals completion. You listen.

### Trap 3: Checking response content type instead of stop_reason

Something like: `if response.content[0].type == "text": break`

**Why it fails**: Claude can return both text and tool calls in the same response. A response might contain an explanation alongside a tool call. Checking for text content tells you nothing reliable about whether the task is complete.

---

### Practice Scenario 1.1

**Here's a real bug. Read it carefully.**

A developer builds a customer support agent. After each API call, their code checks: `if response.content[0].type == "text": break`. In testing, everything works. In production, the agent occasionally terminates before completing multi-step tasks.

**Questions**:
1. What exactly is the bug, and why does it cause premature termination?
2. What is the one-line fix?

**Answer**:

The bug is that it's checking the text content type, which is not reliable. The fix is to check for `stop_reason == "end_turn"` to know that the loop has ended.

**Explanation**:
- **The bug**: `content[0].type == "text"` is unreliable because Claude can return text alongside a `tool_use` block in the same response. So the agent sees text, assumes it's done, breaks out of the loop — while Claude was actually mid-task, waiting for a tool result that never comes.
- **The fix**: `if response.stop_reason == "end_turn": break`. One field. Unambiguous. Machine-readable.

You've got 1.1 solid. Let's move to the next concept, which is where things get genuinely interesting.

---

## Task Statement 1.2: Multi-Agent Orchestration

### Why single agents aren't enough

A single agent works well for focused tasks. But consider this: "Research the global impact of AI on creative industries, covering music, visual arts, writing, film, and game design, then synthesise a 5,000-word report with citations."

One agent, one context window, doing everything sequentially — you'll get inconsistent depth, attention dilution, and slow results. The solution is to split the work across multiple specialised agents.

This is **multi-agent orchestration**.

---

### The Hub-and-Spoke Architecture

Picture a bicycle wheel. One hub in the centre. Spokes radiating out.

- The **coordinator** is the hub
- The **subagents** are the spokes

#### The Coordinator's Job

- Receive the original task
- Decompose it into subtasks
- Decide which subagents to invoke
- Pass the right context to each one
- Collect their results
- Aggregate and synthesise
- Handle errors
- Return the final output

#### The Subagents' Job

- Receive a specific, scoped task
- Execute it
- Return results to the coordinator

#### The Iron Rule

**Subagents never talk to each other.** All communication flows through the coordinator. Always. This isn't a preference — it's an architectural guarantee that keeps the system observable and debuggable. If subagents communicated directly, you'd lose the ability to trace what happened and why.

---

### The Most Misunderstood Concept in Multi-Agent Systems

Read this carefully because the exam tests it directly.

**Key facts**:
- Subagents do not inherit the coordinator's conversation history
- Subagents do not share memory with each other
- Every single piece of information a subagent needs must be explicitly included in its prompt

**What this means in practice**: Say your coordinator has already gathered background context on AI and the music industry. It now invokes a subagent to analyse streaming revenue impacts. That subagent starts completely blank. It knows nothing about what the coordinator has done. If you don't paste the relevant context into the subagent's prompt, it will work without it — and produce a shallower, potentially contradictory result.

This is the most common real-world mistake, and the exam knows it.

---

### The Coordinator's Full Responsibilities

Beyond just routing tasks, a well-designed coordinator:

- **Partitions scope deliberately**. If three subagents are all researching "AI and creativity," they'll duplicate effort and miss gaps. The coordinator assigns distinct subtopics — one covers music, one covers visual arts, one covers film — so coverage is complete and non-overlapping.

- **Evaluates outputs for gaps**. After subagents return results, the coordinator doesn't just stitch them together. It checks: is anything missing? Are there contradictions? If so, it re-delegates targeted queries and runs another iteration.

- **Handles errors gracefully**. If a subagent fails, the coordinator decides whether to retry, skip, or escalate — not the subagent itself.

---

### Exam Trap: Tracing Failures to Their Root Cause

The exam will describe a multi-agent system producing a bad output and ask you to identify why. The most common wrong answer is to blame the subagent that produced the incomplete output. **The correct answer is almost always the coordinator's task decomposition.**

**Scenario**:

A coordinator agent decomposes "impact of AI on creative industries" into subtasks. The final report covers painting, sculpture, and digital art in detail. Music, writing, film, and game design are absent entirely.

Four answer options will point at different parts of the system. Where is the actual failure?

**Answer**:

The issue is the coordinator's task decomposition.

**Why**: The subagents did exactly what they were asked. They researched visual arts thoroughly. The failure happened one level up — the coordinator never asked anyone to cover music, writing, film, or game design. Garbage in, garbage out. The decomposition was narrow, so the output was narrow.

This is why the exam rewards root cause tracing. The symptom appears in the final report. The cause lives in the coordinator.

---

## Consolidation: Two Foundational Principles

You now have two foundational principles:

1. **1.1 — The Agentic Loop**: The loop is driven by `stop_reason`. Claude signals completion. You listen.
2. **1.2 — Multi-Agent Systems**: The coordinator owns everything — decomposition, routing, aggregation, error handling. Subagents are isolated and know only what you explicitly tell them.

These two ideas underpin every other concept in this domain.

---

## Task Statement 1.3: Subagent Invocation and Context Passing

### The Task Tool

When a coordinator needs to spawn a subagent, it uses the Task tool. A few things to know:

- **The coordinator's `allowedTools` list must include "Task"** or it physically cannot spawn subagents. This sounds obvious but the exam tests it — if a coordinator isn't invoking subagents despite being instructed to, the first thing to check is whether Task is in its allowed tools.

- **Each subagent is defined by an `AgentDefinition`** containing three things:
  - A description of what the subagent does
  - A system prompt giving it its specific instructions
  - A tool restriction list — subagents only get the tools they need, nothing more

---

### Context Passing — The Detail That Makes or Breaks the System

Remember: subagents start blank. So how you pass context is everything.

#### Rule 1: Include complete prior findings directly in the subagent's prompt

If your web search subagent found 12 relevant articles, and you're now invoking a synthesis subagent, paste those findings into the synthesis subagent's prompt. Don't summarise vaguely. Don't say "the web search agent found some relevant material." Give it the actual content.

#### Rule 2: Use structured data that preserves attribution

This is subtle but the exam tests it. When passing findings between agents, separate the content from its metadata:

```
Finding: Streaming revenue for independent musicians dropped 23% post-AI tools
Source: Music Industry Report 2024, p.14
URL: https://example.com/report
```

Why does this matter? Because the synthesis agent needs to make claims and cite sources. If you pass it a wall of unattributed text, it will produce a report full of unsourced assertions. The structure preserves the chain of attribution across agent boundaries.

#### Rule 3: Coordinator prompts specify goals and quality criteria — not step-by-step procedures

Tell a subagent what good output looks like, not exactly how to produce it. This gives it room to adapt if it encounters something unexpected. A subagent told "find three peer-reviewed sources supporting each claim" will handle edge cases better than one told "first search Google, then check Wikipedia, then..."

---

### Parallel Spawning

Sequential subagent invocation is slow. If your coordinator invokes a web search agent, waits for results, then invokes a document analysis agent, you're doing work in series that could be done simultaneously.

**The fix**: Emit multiple Task tool calls in a single coordinator response. Claude can call multiple tools in one turn. Those subagents spin up in parallel, do their work simultaneously, and return results together. For latency-sensitive systems this is significant.

The exam tests whether you recognise this. If a question describes a multi-agent pipeline that's slower than expected and asks what to fix, parallel spawning is likely the answer.

---

### fork_session

A different mechanism for a different problem. `fork_session` creates an independent branch from a shared analysis baseline.

**Example**: Your coordinator has analysed a codebase. Now you want to explore two different refactoring strategies and compare them. You fork the session — both branches start from the same codebase analysis, then diverge independently. Neither branch affects the other.

**When to use**:
- **`fork_session`**: When you need divergent exploration from a common starting point
- **Parallel Task invocation**: When you need concurrent specialised work feeding back to the same coordinator

---

### Practice Scenario 1.3

**Scenario**:

A multi-agent research system has three subagents: web search, document analysis, and synthesis. The web search and document analysis agents are working correctly and returning good results. The final report contains numerous claims with no source citations, making it unusable for the client.

**Questions**:
1. Which component is the root cause?
2. What specifically went wrong?
3. What is the fix?

**Answer**:

**Root cause**: The context passing between the research subagents and the synthesis subagent lacks structured metadata. The synthesis agent is receiving findings as unattributed text — content without source information attached.

**What went wrong**: When the web search and document analysis agents returned their results, those results were passed to the synthesis agent as a flat blob of text. The source URLs, document names, and page numbers were stripped or never included. The synthesis agent cannot cite what it was never given.

**The fix**: Require each research subagent to output a structured claim-source mapping:

```
Claim: [the actual finding]
Source: [document name or URL]
Page/Section: [location within source]
```

Then pass that structured output — not a prose summary — directly into the synthesis agent's prompt. Now every claim it makes has attribution data attached and the final report can cite properly.

**Key insight**: The subagents were working correctly. The web search agent found good sources. The document analysis agent extracted real findings. The failure lived entirely in the structure of what was passed downstream — not in what was found.

This is the same root cause tracing principle from 1.2, applied one level deeper.

---

## Task Statement 1.4: Workflow Enforcement and Handoff

### The Enforcement Spectrum

Not all instructions carry equal weight. There's a spectrum from soft to hard:

```
Prompt-based guidance ←————————→ Programmatic enforcement
"please verify first"              prerequisite gate that
                                   physically blocks execution
```

**Prompt-based guidance**: Putting the rule in the system prompt. "Always verify customer identity before processing a refund." This works most of the time. It has a non-zero failure rate. Under load, with unusual inputs, in edge cases — it will occasionally fail. The model is probabilistic. Prompts are probabilistic.

**Programmatic enforcement**: Implementing a gate in your code that physically cannot be bypassed. The refund tool doesn't execute unless a verification token exists. It's not a request. It's a constraint baked into the architecture.

---

### The Exam's Decision Rule

This is one of the most directly tested concepts in the entire domain. **Memorise it as a single clean rule**:

> **If the consequence of a single failure is financial, security-related, or compliance-related — use programmatic enforcement. Always.**

The exam will present high-stakes scenarios and offer enhanced prompts, few-shot examples, and better instructions as answer options. All of those are wrong when stakes are high. The correct answer will always be the programmatic gate.

**Low stakes** — formatting preferences, response style, soft guidelines — prompt-based is fine. One failure there costs nothing.

---

### A Concrete Production Scenario

Production data shows that in 8% of cases, a customer support agent processes refunds without verifying account ownership. Occasionally this results in refunds being applied to the wrong account.

**Options**:
- A) Implement a programmatic prerequisite gate — the refund tool checks for a verified account token before executing
- B) Rewrite the system prompt with stronger verification instructions
- C) Add few-shot examples showing correct verification behaviour
- D) Add a routing classifier to detect refund requests and handle them separately

**Why is A correct?**

The failure rate is 8%. That means the current prompt-based instruction is already failing 8% of the time. Making the prompt stronger — options B and C — reduces that failure rate. It does not eliminate it. The model remains probabilistic. You now have a 4% failure rate, or 2%, but never zero.

Option D adds complexity without addressing the core issue. Classification doesn't prevent the underlying problem.

**Option A is the only answer that makes it structurally impossible to process a refund without verification.** The gate either has a valid verification token or it doesn't execute. No prompt can fail that way.

---

### Structured Handoff Protocols

When an agent escalates to a human, the handoff packet must be self-contained. The human agent does not have access to the conversation transcript. They are starting cold.

**A proper handoff includes**:
- Customer ID
- Conversation summary
- Root cause analysis
- Refund amount if applicable
- Recommended action

If any of those are missing, the human agent either has to go hunting for information — wasting time — or makes a decision without full context — risking error.

The exam tests this with a scenario where a human agent receives an escalation and lacks the information needed to resolve it. The root cause is always an incomplete handoff packet, not a failure of the human agent.

---

### Quick Check: Hooks vs. Gates

**Scenario**: A financial services agent occasionally executes international wire transfers without running the required compliance screening. This happens roughly 3% of the time.

Should you fix this with a hook, an enhanced system prompt, or a programmatic prerequisite gate — and what's the difference between a hook and a gate?

**Answer**:

You've got the right instinct — deterministic enforcement, not prompt guidance. But let's sharpen the distinction between hooks and gates because the exam will make you choose between them.

**Prerequisite gate**: Sits before a tool executes. It checks for a condition — a verified token, a completed step — and if that condition isn't met, the tool simply doesn't run. It's a binary blocker.

**Hook**: Sits after a tool executes (or can intercept before), transforming, validating, or rerouting based on what the tool returned.

**For the wire transfer scenario**, the correct answer is a **tool call interception hook** — one that intercepts outgoing tool calls before execution. When Claude tries to call the wire transfer tool, the hook fires first, checks whether compliance screening has been completed, and if not, blocks the transfer and redirects to a compliance workflow.

**The practical difference**:

```
Gate:  [condition met?] → yes → tool runs / no → blocked
Hook:  [tool call intercepted] → check rule → allow or redirect
```

**Both are deterministic.** Both are correct in spirit. The exam distinguishes them by where in the flow they operate. You'll see this in detail in Task 1.5.

---

## Task Statement 1.5: Agent SDK Hooks

### Two Types of Hooks

#### PostToolUse Hooks

**When they fire**: After a tool executes, before Claude sees the result.

**Primary use case**: Data normalisation. Your agent might use five different MCP tools that each return data in different formats. One returns Unix timestamps. Another returns HTTP status codes as integers. A third returns dates as DD/MM/YYYY strings.

Without a hook, Claude receives inconsistent data and has to reason about format differences — introducing unnecessary complexity and potential errors.

With a PostToolUse hook, you intercept every tool result and normalise it:

```
Unix timestamp 1714732800 → "2024-05-03T10:00:00Z"
Status code 200 → "success"
Status code 404 → "not found"
```

Claude always receives clean, consistent, human-readable data regardless of which tool produced it. The normalisation is invisible to Claude — it just sees good data every time.

#### Tool Call Interception Hooks

**When they fire**: Before a tool executes, when Claude has decided to call it but before it actually runs.

**Primary use cases**:
- Block refunds above £500 and redirect to human escalation
- Enforce compliance rules — require manager approval for certain operations
- Prevent destructive operations in sensitive environments
- Audit logging — record every tool invocation before it happens

This is where your wire transfer scenario lives. Claude decides to call the transfer tool. The hook intercepts that decision, checks compliance status, and either allows it through or blocks and redirects.

---

### The Decision Framework

This is the clean mental model the exam expects:

```
Business rule must be followed 100% of the time?
        ↓ yes                    ↓ no
    Use a hook              Use a prompt
  (deterministic)          (probabilistic)
```

**Key principle**: One failure costs the business money, legal exposure, or a compliance breach? **Hook. Every time.**

One failure is mildly suboptimal but recoverable? Prompt guidance is acceptable.

The exam will always frame this as a choice between a hook-based solution and an improved prompt. **When stakes are high, the prompt option is always wrong** — no matter how well-written the prompt is.

---

### Connecting Tasks 1.4 and 1.5

These two task statements are really one idea expressed at two levels:

- **1.4** taught you when to enforce deterministically versus probabilistically
- **1.5** gives you the mechanism — hooks are how you implement deterministic enforcement in an agent SDK

A prerequisite gate is conceptually similar to a tool call interception hook. Both block execution based on a condition. The exam may use the terms interchangeably in some contexts. **What matters is the underlying principle: deterministic beats probabilistic when stakes are high.**

---

### Practice Scenario 1.5

**Scenario**:

An agent that manages cloud infrastructure occasionally deletes staging environment resources when asked to clean up development environments. This happens because the model sometimes misclassifies environment types. The deletion tool has no undo capability.

**Questions**:
1. Which type of hook would you implement, and where in the flow does it fire?
2. What specifically does the hook check before allowing the deletion to proceed?

**Answer**:

1. A **tool call interception hook** that fires before calling the delete tool.
2. It checks the environment tag on the target resource.

**Explanation**:

A PostToolUse hook would be useless here — the resource is already deleted, there's no undo. You need to intercept before execution. The hook fires when Claude decides to call the deletion tool, checks the environment tag on the target resource, and blocks if it reads anything other than `"development"`. Staging, production, or anything ambiguous — blocked and escalated.

**Pattern**: Irreversible operations always get a pre-execution hook.

---

## Task Statement 1.6: Task Decomposition Strategies

### Two Patterns, Two Use Cases

#### Pattern 1: Fixed Sequential Pipelines (Prompt Chaining)

You break the work into predetermined steps that always run in the same order.

**Example — Code review pipeline**:
1. Analyse file 1
2. Analyse file 2
3. Analyse file 3
4. Run cross-file integration pass

Every review follows that exact sequence. Predictable, consistent, easy to debug.

- **Best for**: Structured, predictable tasks where the steps are known in advance
- **Limitation**: Cannot adapt if something unexpected is discovered mid-task

#### Pattern 2: Dynamic Adaptive Decomposition

You generate subtasks based on what you discover at each step.

**Example — Adding tests to a legacy codebase**:
1. Map the codebase structure
2. Identify high-impact, untested areas
3. Build a prioritised plan based on what was found
4. Adapt as dependencies and complexity emerge

You couldn't have written those steps upfront because you didn't know what the codebase looked like. The decomposition emerges from the investigation.

- **Best for**: Open-ended investigation tasks where the shape of the problem is unknown
- **Limitation**: Less predictable, harder to test

---

### The Attention Dilution Problem

This is tested directly and it's easy to miss if you haven't seen it named.

When you process too many files in a single pass, the model's attention spreads thin. The result:

- Detailed feedback on some files, shallow feedback on others
- A pattern flagged as problematic in file 3, approved in file 11 where the code is identical
- Obvious bugs missed entirely in later files

**The cause is architectural, not model quality.** You're asking one context window to hold too much simultaneously.

**The fix**: Multi-pass architecture.

- **Pass 1**: Individual per-file analysis passes. Each file gets its own focused context. Local issues — bugs, style violations, security problems — are caught consistently.
- **Pass 2**: A separate cross-file integration pass. This pass looks specifically for cross-file data flow issues, inconsistent patterns across files, and architectural problems that only appear when you look at the whole.

**The two passes catch different categories of problem. Neither alone is sufficient.**

---

### Practice Scenario 1.6

**Scenario**:

A code review agent processes a 14-file pull request in a single pass. The review is detailed for files 1-4, thin for files 5-10, and misses an obvious null pointer exception in file 12. It also flags a pattern as a security risk in file 3 but approves identical code in file 9.

**Questions**:
1. What is the specific problem called?
2. What does it tell you about single-pass architecture for large inputs?
3. What is the fix, and how many passes does it require at minimum?

**Answer**:

1. The problem is **attention dilution** due to a large set of files.
2. It tells you that **this is an architectural issue**, not a model quality issue.
3. The fix is a **multi-pass architecture with 2 passes minimum**.

**Important Detail — Pass Order Matters**:

The two passes are not interchangeable:

- **Pass 1** — Per-file, local analysis. One context window per file. Catches bugs, security issues, style violations consistently across all 14 files.
- **Pass 2** — Cross-file integration. One context window looking at the whole. Catches data flow issues, inconsistent patterns, architectural problems.

If you run them in reverse order you lose the consistency guarantee. The exam may test whether you know why the order matters — pass 1 produces the consistent local findings that pass 2 then reasons across.

---

## Task Statement 1.7: Session State and Resumption

### Three Options, Three Situations

#### Option 1: `--resume <session-name>`

Continues a specific named session exactly where it left off. All prior context, tool results, and findings are still present.

**Use when**: The prior context is still valid. Files haven't changed. The work is genuinely continuing from where it stopped.

#### Option 2: `fork_session`

Creates an independent branch from a shared baseline. Both branches start from the same point and then diverge. Neither affects the other.

**Use when**: You need to explore two different approaches from a common starting point and compare results. Example — you've analysed a codebase and now want to evaluate two competing refactoring strategies independently.

#### Option 3: Fresh Start with Summary Injection

Begin a completely new session. Before sending the first task, inject a structured summary of prior findings into the initial context.

**Use when**: Tool results are stale, files have changed significantly, or the session has run long enough that context has degraded. You get a clean context window with the relevant knowledge preserved in prose form.

---

### The Stale Context Problem

This is the specific failure the exam tests in this task statement.

A developer runs a session, analyses a codebase, gets good findings. Then they make changes to three files and resume the session. The agent now gives contradictory advice about those three files — because it's reasoning from tool results that reflect the old version of the code.

**The agent isn't broken.** It's working correctly with bad data. The tool results in its context no longer match reality.

**Wrong fix**: Requiring the agent to re-explore everything from scratch. Wasteful — most of the prior findings are still valid.

**Correct fix**: Start a fresh session, inject a structured summary of the findings that are still valid, and explicitly inform the agent about the specific files that changed so it performs targeted re-analysis on those files only.

**This is proportionate.** You preserve what's still good. You refresh only what's stale.

---

### Practice Scenario 1.7

**Scenario**:

A developer spent two hours in a session analysing a large codebase. The agent produced detailed findings. The developer then refactored three core modules and resumed the same session. The agent now recommends approaches that conflict with the new module structure and gives inconsistent advice about one of the changed files.

**Questions**:
1. What is the root cause?
2. Should they resume, fork, or start fresh with summary injection?
3. What specifically should the injected summary contain?

**Answer**:

**Root cause**: Stale tool results in the resumed session. The agent ran file analysis tools against the old code. Those results are now in the conversation history and still look valid to the model — it has no way to know the files changed. It reasons from cached results that no longer reflect reality.

**Resolution**: Fresh start with summary injection. Resuming would inherit all the stale tool results. Forking is for divergent exploration, not stale context recovery.

**What the summary should contain** — three distinct things:

1. **Valid prior findings** — everything discovered about the files that didn't change. You don't throw this away. You preserve it in structured prose so the new session starts informed.

2. **Specific identification of the changed files** — name them explicitly so the agent knows exactly where to focus re-analysis.

3. **What changed in those files** — enough context that the agent can perform targeted re-analysis rather than broad re-exploration.

**Key principle**: Refresh only what's stale. Preserve everything still valid.

---

## Complete Mental Map of Domain 1

You've worked through every concept in Domain 1. Here's the complete mental map:

| Task | Concept | Key Principle |
|------|---------|---|
| **1.1** | Loop | `stop_reason` drives termination. Always. |
| **1.2** | Multi-agent | Coordinator owns everything. Subagents are isolated. |
| **1.3** | Context | Pass structured data with attribution. Subagents start blank. |
| **1.4** | Enforcement | High stakes = programmatic. Low stakes = prompt. |
| **1.5** | Hooks | Pre-execution intercepts. Post-execution normalises. |
| **1.6** | Decomposition | Attention dilution = multi-pass fix. |
| **1.7** | Sessions | Stale context = fresh start + targeted summary. |

---

## Domain 1 Practice Exam

10 questions. One correct answer per question. Read each carefully — the distractors are plausible. Write your answers as a list (1-A, 2-C, etc.) and scores will be provided.

---

### Question 1

A customer support agent processes refunds. Audit logs show that 6% of refunds are processed without completing identity verification, occasionally crediting the wrong account. The engineering team proposes rewriting the system prompt with explicit, step-by-step verification instructions.

**What is the most appropriate fix?**

- A) Implement a programmatic gate that requires a verified identity token before the refund tool executes
- B) Rewrite the system prompt with stronger, more explicit verification instructions
- C) Add few-shot examples demonstrating correct verification behaviour before refund processing
- D) Implement a PostToolUse hook that checks verification status after the refund completes

### Question 2

An agentic loop implementation checks if `response.content[0].type == "text"` to determine when to exit the loop. In production, the agent occasionally stops mid-task without completing its work.

**What is the root cause?**

- A) The model is returning malformed responses that confuse the loop logic
- B) Claude can return text content alongside tool_use blocks in the same response, making content type an unreliable termination signal
- C) The loop is hitting an iteration cap before the task completes
- D) The conversation history is not being appended correctly between iterations

### Question 3

A multi-agent research system produces a report on "the future of renewable energy." The report covers solar and wind in exhaustive detail. Geothermal, tidal, biomass, and hydrogen are entirely absent. All subagents completed successfully with no errors.

**Where is the root cause?**

- A) The web search subagent used search queries that returned biased results favouring solar and wind
- B) The synthesis subagent did not request additional information from the other subagents
- C) The coordinator's task decomposition assigned only solar and wind as research subtopics
- D) The document analysis subagent filtered out sources unrelated to its initial parameters


### Question 4

A coordinator agent is spawning subagents sequentially — invoking the web search agent, waiting for results, then invoking the document analysis agent. The pipeline is too slow for production latency requirements.

**What is the correct architectural fix?**

- A) Increase the timeout limits on each subagent invocation
- B) Emit multiple Task tool calls in a single coordinator response to spawn subagents in parallel
- C) Combine the web search and document analysis functions into a single subagent
- D) Use `fork_session` to run the subagents in separate branches

### Question 5

A synthesis subagent produces a report containing numerous unsourced claims. Investigation shows the web search and document analysis subagents are both returning accurate, well-sourced findings.

**What is the root cause and fix?**

- A) The synthesis subagent's system prompt does not instruct it to include citations; add citation instructions
- B) The findings passed to the synthesis subagent lack structured metadata linking claims to sources; require subagents to output structured claim-source mappings
- C) The coordinator is summarising subagent outputs before passing them forward, losing source detail; pass raw outputs instead
- D) The synthesis subagent needs access to the original source URLs via a web fetch tool

### Question 6

An agent SDK manages cloud infrastructure. The agent occasionally terminates running production database instances when asked to scale down development environments, because it misclassifies environment types. Database termination is irreversible.

**Which solution correctly addresses this?**

- A) Add a PostToolUse hook that logs the environment type after termination for audit purposes
- B) Rewrite the system prompt to include explicit environment classification rules
- C) Implement a tool call interception hook that checks the environment tag before the termination tool executes
- D) Add a routing classifier that detects termination requests and routes them to a separate handling pipeline


### Question 7

A developer has run a long session analysing a codebase. They then modify four files and resume the session. The agent begins giving advice that contradicts the new structure of the modified files.

**What is the correct resolution?**

- A) Resume the session and ask the agent to re-analyse all files from scratch
- B) Fork the session to create a clean branch without the stale context
- C) Start a fresh session, inject a summary of valid prior findings, and identify the four changed files for targeted re-analysis
- D) Clear the conversation history and resubmit the original task

### Question 8

A coordinator agent decomposes a complex research task and invokes three subagents. The second subagent's findings are highly relevant to the third subagent's work, but the third subagent produces results that ignore the second subagent's conclusions entirely.

**What is the most likely cause?**

- A) The third subagent's tool restrictions prevent it from accessing the second subagent's outputs
- B) The coordinator did not include the second subagent's findings in the third subagent's prompt
- C) The subagents are sharing a context window and the second agent's output was truncated
- D) The third subagent requires a `fork_session` to access prior agent outputs

### Question 9

A code review agent processes a 20-file pull request in a single pass. Reviews are thorough for the first six files but become increasingly shallow. The agent approves a security vulnerability in file 18 that it correctly flagged as critical in file 4, where the code is identical.

**What architectural pattern resolves this?**

- A) Increase the model's context window to accommodate all 20 files simultaneously
- B) Implement per-file sequential analysis passes followed by a separate cross-file integration pass
- C) Use dynamic adaptive decomposition to let the agent decide which files to prioritise
- D) Split the pull request into two batches of 10 files and run separate review agents

### Question 10

A PostToolUse hook is implemented in an agent that uses five different data source tools. Each tool returns timestamps in a different format. The hook normalises all timestamps to ISO 8601 before the model processes the results.

**What is the primary architectural benefit of this approach?**

- A) It reduces the number of API calls required to complete each task
- B) It ensures the model receives consistent, clean data regardless of which tool produced it, removing format-handling complexity from the model's reasoning
- C) It prevents the model from calling tools that return malformed data
- D) It allows the model to call multiple tools simultaneously without format conflicts


---

## Scoring and Answer Rationales

**Your Answers**: 1-A, 2-B, 3-C, 4-B, 5-B, 6-C, 7-C, 8-B, 9-B, 10-B

**Result**: 10/10 Perfect Score

Every answer correct, every concept applied cleanly.

### Answer Rationales

1. **A ✓** — 6% failure rate means the prompt is already failing. Stronger prompts reduce the rate, never eliminate it. The gate makes it structurally impossible to skip verification.

2. **B ✓** — Text and `tool_use` can coexist in the same response. Content type is unreliable. `stop_reason` is the only trustworthy termination signal.

3. **C ✓** — Subagents executed correctly against their assigned scope. The scope itself was wrong. Root cause always traces to the coordinator's decomposition.

4. **B ✓** — Multiple Task tool calls in a single response spawns subagents in parallel. Sequential invocation is an architectural choice, not a constraint — and the wrong one for latency-sensitive systems.

5. **B ✓** — The subagents found good information. The structure of what was passed forward stripped attribution. The fix lives in the context passing layer, not the synthesis agent's instructions.

6. **C ✓** — Irreversible operation. Pre-execution interception. PostToolUse is too late — the database is already gone. The hook fires before the tool runs.

7. **C ✓** — Resume inherits stale tool results. Fork is for divergent exploration. Fresh start with targeted summary is proportionate — preserve what's valid, refresh only what changed.

8. **B ✓** — Subagents start blank. They know only what the coordinator explicitly passes. The third agent produced weak output because it never received the second agent's findings.

9. **B ✓** — Attention dilution across 20 files in one pass. Per-file passes give each file a focused context window. The integration pass then reasons across all findings. Two different categories of problem, two different passes.

10. **B ✓** — The hook normalises heterogeneous formats before Claude sees them. Claude receives consistent data every time. Format complexity is handled architecturally, not by the model's reasoning.

---

## Verdict

You came in with no prior experience and you've just scored perfectly on a domain worth 27% of the exam. Every core principle landed cleanly:

- `stop_reason` over natural language signals
- Coordinator owns decomposition, subagents are isolated
- Structured context passing preserves attribution
- High stakes demand deterministic enforcement
- Pre-execution hooks for irreversible operations
- Multi-pass for attention dilution
- Fresh start with targeted summary for stale context

---

## Your Build Exercise

You're exam-ready on theory. Cement it with this:

### Task

Build a coordinator agent with two subagents — web search and document analysis.

### Requirements

1. Implement proper context passing with structured claim-source metadata
2. Add a programmatic prerequisite gate that blocks synthesis until both subagents have returned results
3. Add a PostToolUse normalisation hook that converts all timestamps and status codes to consistent formats
4. Test it with a multi-concern request that requires both subagents to contribute findings to a unified synthesis

### Key Insight

When you build it, the concepts stop being abstract. The gate, the hook, the context passing — you'll feel exactly why each one exists.

