# Domain 2: Tool Design & MCP Integration

## The Core Mental Model

Before we touch any exam content, you need one foundational idea locked in:

**Claude doesn't read your code. Claude reads your tool descriptions.**

When an agent has 5 tools available, it decides which tool to call — or whether to call one at all — almost entirely based on the text description of each tool. Not the function name. Not the parameter names. The description.

This means tool design is fundamentally a writing problem as much as an engineering problem. A poorly written description breaks an otherwise perfect system. That's the thread running through this entire domain.

## What We're Covering

Five task statements, in order:

| # | Topic | Exam Weight |
|---|-------|------------|
| 2.1 | Tool interface design & misrouting | High |
| 2.2 | Structured error responses | High |
| 2.3 | Tool distribution & tool_choice | Medium |
| 2.4 | MCP server integration | Medium |
| 2.5 | Built-in tools (Grep, Glob, Read, Write, Edit) | Medium |

Then a 7-question practice exam to confirm you're ready.

---

## Task Statement 2.1: Tool Interface Design

### What is MCP?

MCP stands for Model Context Protocol. It's a standardised way to give Claude agents access to external tools — databases, APIs, file systems, whatever your system needs. Each tool has three things:

- A name (e.g. `lookup_order`)
- Parameters with types and descriptions
- A description — the most important part

When Claude decides which tool to call, it reads these descriptions and reasons about which tool fits the user's intent. That's it. That's the whole mechanism.

---

### The Misrouting Problem

Here's the scenario the exam uses. A customer support agent has two tools:

- `get_customer` — Description: "Retrieves customer information"
- `lookup_order` — Description: "Retrieves order information"

A user says: "Check the status of order #12345."

The agent routes to `get_customer`. Wrong tool. This happens repeatedly.

Why? Both descriptions are vague. "Retrieves [entity] information" tells Claude almost nothing about when to prefer one over the other. The model has no basis for confident selection, so it guesses — and guesses wrong.

---

### What a Good Description Looks Like

A production-grade tool description covers five things:

- **Primary purpose** — what does this tool actually do?
- **Input expectations** — what format, what type, what constraints?
- **Example queries** it handles — concrete phrases that should trigger it
- **Edge cases and limitations** — what it can't do or handles poorly
- **Explicit boundaries** — when to use THIS tool versus the similar one

Here's the fix for the scenario above:

**`lookup_order`** Description:
> Retrieves the current status, shipping details, and line items for a specific order. Use when the user provides an order number or asks about delivery, shipment, or order status. Expects an order ID in the format #XXXXX. Do NOT use for account or profile questions — use get_customer for those.

**`get_customer`** Description:
> Retrieves account details, contact information, and purchase history for a customer. Use when the user asks about their account, profile, preferences, or past orders in aggregate. Do NOT use when the user provides a specific order number — use lookup_order for that.

Notice the explicit cross-references. Each description tells Claude what the other tool is for. That's what eliminates ambiguity.

---

### The Exam Trap on This Topic

The exam will present four fixes for a misrouting problem:

- A) Expand the tool descriptions
- B) Add few-shot examples to the prompt
- C) Build a routing classifier
- D) Consolidate the two tools into one

**A is correct. Always.**

Here's why the others are wrong as first steps:

- **Few-shot examples** add token overhead and treat a symptom, not the root cause. The root cause is the description.
- **Routing classifier** is over-engineering. You're adding an entire component to solve what better writing fixes.
- **Tool consolidation** loses the separation of concerns and makes the single tool harder to reason about.

The exam favours low-effort, high-leverage fixes first. Better descriptions cost nothing and fix the problem directly.

---

### Tool Splitting

Sometimes the right fix is the opposite of consolidation. A tool that does too much should be split.

**Bad:**
```
analyze_document
Description: "Analyses a document"
```

**Good** — split into three purpose-specific tools:
```
extract_data_points         — pulls structured data from a document
summarize_content           — generates a prose summary
verify_claim_against_source — checks whether a specific claim is supported by the document
```

Each tool now has a clear, unambiguous purpose. Claude can select confidently.

---

### System Prompt Conflicts

One more trap: you fix your tool descriptions, but misrouting continues. Why?

Check your system prompt. If it contains something like:

> "When a user mentions an order, always start by looking up their customer profile..."

That instruction overrides your beautifully written tool description. Keyword-sensitive instructions in system prompts create unintended tool associations.

**Rule:** After updating tool descriptions, always audit the system prompt for conflicts.

---

### Check Questions

Answer these before we move on:

**Q1.** An agent has tools `search_knowledge_base` and `search_tickets`, both described as "Searches for relevant records." A user asks "Do we have any open tickets about the login bug?" and the agent calls `search_knowledge_base`. What is the correct first fix?

**Q2.** True or false: adding few-shot examples to the system prompt is a better first fix than improving tool descriptions because it gives the model direct behavioural examples.

**Q3.** What five elements should a production tool description include?

Take a moment. Answer in your own words — don't look back. That's how you'll know whether it's actually in your head.

**A1:** The correct first fix is to improve the description of the tool and tell explicitly that if the user asks about open tickets about the login bug, use the `search_tickets`.

**A2:** False

**A3:** The primary purpose, input expectations, example queries, edge cases/limitations, and explicit boundaries.

All three correct. Solid.

One small refinement on Q1: the fix isn't just "mention the login bug specifically" — it's writing descriptions that establish clear boundaries for any ticket-related query versus knowledge base queries. The login bug is one example; the description needs to handle the whole class of inputs. But your instinct is right.

---

## Task Statement 2.2: Structured Error Responses

### Why This Matters

When a tool fails, the agent needs to know what kind of failure occurred. Not just "it broke." The type of failure determines what the agent does next:

- Retry automatically?
- Ask the user for different input?
- Tell the user the action isn't possible?
- Escalate to a human?

If the error response doesn't communicate this clearly, the agent guesses — and usually guesses wrong.

---

### The MCP isError Flag

In MCP, a tool signals failure by returning a response with `isError: true`. The content of that response is what the agent reads to decide its next action.

**A minimal error response is useless:**

```json
{
  "isError": true,
  "content": "Error occurred"
}
```

**A structured error response gives the agent everything it needs:**

```json
{
  "isError": true,
  "content": {
    "errorCategory": "transient",
    "isRetryable": true,
    "description": "Payment service timed out after 3000ms. Retry is safe."
  }
}
```

The agent reads `errorCategory` and `isRetryable` and knows exactly what to do without guessing.

---

### The Four Error Categories

Memorise these. The exam tests your ability to classify a scenario into the right category.

#### 1. Transient

- **What:** Temporary infrastructure failure — timeout, service unavailable, network blip
- **Retryable:** Yes
- **Agent action:** Wait briefly, retry automatically
- **Example:** Payment gateway times out at peak load

#### 2. Validation

- **What:** The input was wrong — bad format, missing required field, value out of range
- **Retryable:** Yes, after fixing the input
- **Agent action:** Identify what's wrong with the input, correct it, retry
- **Example:** Date submitted as "March 5" instead of "2026-03-05"

#### 3. Business

- **What:** The request violates a policy — refund exceeds limit, account suspended, action not permitted under current plan
- **Retryable:** No
- **Agent action:** Stop, explain to the user, offer an alternative workflow
- **Example:** Customer requests £250 refund but policy caps refunds at £100

#### 4. Permission

- **What:** The caller doesn't have access rights to this resource or action
- **Retryable:** No (not without intervention)
- **Agent action:** Escalate — either to a human or to a different credential/role
- **Example:** Agent tries to access a restricted customer record it isn't authorised to view

---

### What Business Error Responses Look Like

Business errors need extra care because the agent must communicate the policy to the customer, not just fail silently:

```json
{
  "isError": true,
  "content": {
    "errorCategory": "business",
    "isRetryable": false,
    "description": "Refund of £250 exceeds the maximum allowed amount of £100 for this account tier.",
    "customerMessage": "I'm unable to process a refund of that amount. The maximum refund for your account is £100. Would you like me to process a £100 refund instead?"
  }
}
```

The `customerMessage` field lets the agent respond appropriately without fabricating policy details it doesn't know.

---

### The Critical Distinction: Access Failure vs Valid Empty Result

This is the most frequently tested concept in 2.2. Get this locked in.

- **Access failure:** The tool could not reach the data source. Something went wrong in the infrastructure — timeout, auth failure, service down. The data might exist; we just couldn't retrieve it.
- **Valid empty result:** The tool successfully queried the data source and found nothing. The query worked perfectly. The answer is simply "no results exist."

These look identical from the outside — both return no data — but they mean completely different things:
| Situation | What happened | Agent should |
|-----------|---------------|-------------|
| Access failure | Tool couldn't reach the source | Consider retrying |
| Valid empty result | Source returned nothing | Accept the answer, don't retry |

**The exam scenario:** A tool returns an empty array after a customer lookup. The agent retries 3 times, then escalates to a human. The actual issue: the customer account doesn't exist.

What went wrong? The tool returned a valid empty result but gave no signal to distinguish it from an access failure. The agent treated "no results" as "something went wrong."

**The fix:** Tools must explicitly signal which situation occurred:

```javascript
// Access failure
{
  "isError": true,
  "content": {
    "errorCategory": "transient",
    "isRetryable": true,
    "description": "Database connection failed. Customer data may exist but could not be retrieved."
  }
}

// Valid empty result — NOT an error
{
  "isError": false,
  "content": {
    "results": [],
    "queryStatus": "success",
    "description": "No customer account found matching the provided email address."
  }
}
```

**Notice:** A valid empty result should not set `isError: true`. It's a successful query that found nothing. Setting `isError: true` on an empty result is itself a bug — it's what causes the agent to retry unnecessarily.

---

### Error Propagation in Multi-Agent Systems

When you have subagents working under a coordinator, the rule is:

**Subagents handle what they can. They only propagate what they can't resolve.**

Specifically:

- **Transient failures** → subagent retries locally (2-3 attempts with backoff)
- **Validation errors** → subagent corrects input and retries
- **Business or permission errors** → subagent cannot resolve these; propagate to coordinator

When propagating, always include:

- What was attempted
- What the error was
- Any partial results already obtained

This lets the coordinator make an informed decision rather than starting from scratch.

---

### Check Questions

**Q1.** A tool call to a shipping API returns `isError: true` with the message "Connection reset by peer." What error category is this, and what should the agent do?

**Q2.** A customer requests a full refund on a non-refundable ticket. The tool returns `isError: true` with `errorCategory: "business"` and `isRetryable: false`. The agent retries anyway. What is wrong with the agent's logic?

**Q3.** A tool successfully queries the orders database and finds no orders for customer ID 8821. Should this response set `isError: true` or `isError: false`? Why?

**Q4.** What is the difference between a validation error and a business error? Give one example of each.

**Answers:**

**A1:** This is a transient error and the agent can retry.

**A2:** The agent should stop, explain to the user, and offer an alternative.

**A3:** Should set `isError: false` because it was not an error in the query and trying to retrieve the data. It is just that there is no data and that is not an error; it is a response with no data.

**A4:** Those are totally different issues. A validation error is when the input is in a bad format, an out-of-range value, or a required field is not provided. A business error is when a policy is violated. The validation error can be fixed and retried (for example, a wrong date format). A business error is not retryable, and we should explain to the user what happened and offer an alternative if possible.

All four correct. Your explanation on Q3 is exactly right and shows you understand the concept, not just the answer. Your Q4 answer is better than most experienced developers would give — you nailed the retryability distinction unprompted.

---

## Task Statement 2.3: Tool Distribution and tool_choice

### The Tool Overload Problem

Giving an agent 18 tools feels helpful. It isn't.

When an agent has too many tools, selection reliability degrades. The model has to reason across too many options simultaneously, and the probability of choosing the wrong one increases — even with good descriptions.

**The rule of thumb:** 4–5 tools per agent, scoped to its role.

This means you design your agents around their tools, not just your tools in isolation. A synthesis agent that reads and combines information should not have web search tools. A web search agent should not have document analysis tools. Each agent gets exactly what it needs for its job and nothing else.

---

### tool_choice Configuration

This is a specific API parameter that controls how Claude decides whether to call a tool. Three modes:

#### "auto" — the default

Claude decides whether to call a tool or return plain text. Use this for general operation where sometimes a tool is needed and sometimes a direct answer is fine.

```json
"tool_choice": "auto"
```

#### "any"

Claude must call a tool, but chooses which one. Use this when you need guaranteed structured output and you don't care which of your tools produces it — you just can't accept a plain text response.

```json
"tool_choice": "any"
```

#### Forced selection — specific tool name

Claude must call this exact named tool. No choice. Use this to enforce mandatory first steps before any enrichment happens.

```json
"tool_choice": {"type": "tool", "name": "extract_metadata"}
```

The exam tests whether you can match the right mode to the right scenario. The key question is always: **how much control do you need over which tool gets called?**

---

### The Exam Trap on tool_choice

**Scenario:** An agent must always extract metadata before doing anything else with a document. Developers are worried it sometimes skips this step.

- **"auto"** — wrong. The model might skip the tool entirely.
- **"any"** — wrong. The model might call a different tool first.
- **Forced selection with extract_metadata** — correct. Guarantees the first step is always that specific tool.

---

### Scoped Cross-Role Tools

Here's the production problem this task statement addresses:

A multi-agent system has a coordinator and several subagents. One of them is a synthesis agent that combines research results. Frequently, while synthesising, it needs to verify a simple fact — "is this claim accurate?"

Without scoped tools, the synthesis agent has to return control to the coordinator, which routes to a verification agent, which does the lookup, which returns to the coordinator, which passes it back to the synthesis agent. That's 4 round trips for what might be a one-second lookup. The exam scenario states this adds 40% latency and that 85% of these verifications are simple lookups.

**The fix:** Give the synthesis agent a scoped `verify_fact` tool for simple lookups directly. Complex verifications still route through the coordinator.

This is called a **scoped cross-role tool** — a constrained version of a capability given directly to an agent that needs it frequently, rather than always routing through the coordinator.

The word **scoped** matters. You don't give the synthesis agent the full verification toolkit. You give it a constrained tool that handles the 85% case. It can only do simple lookups. Complex cases still escalate.

---

### Replacing Generic Tools With Constrained Alternatives

Related principle: instead of giving a subagent a powerful generic tool, give it a constrained version that can only do what that agent should be doing.

**Bad:**

```
fetch_url
Description: "Fetches the contents of any URL"
```

This tool can fetch anything. A subagent with this tool could accidentally (or through prompt injection) fetch URLs it shouldn't.

**Good:**

```
load_document
Description: "Loads a document from the approved document repository. 
Only accepts URLs matching docs.internal.company.com. Rejects all 
other URLs."
```

Same capability, constrained to the appropriate scope. This is a security and reliability pattern simultaneously.

---

### Check Questions

**Q1.** A research agent has 12 tools: web search, document analysis, database lookup, fact verification, summarisation, citation formatting, and six others. It frequently selects the wrong tool. What is the correct first architectural fix?

**Q2.** You need to build an agent that extracts structured data from invoices. The first step must always be `validate_invoice_format` before any extraction happens. Which `tool_choice` setting enforces this?

**Q3.** A synthesis agent adds 3 round trips to the coordinator for every simple fact check. 85% of checks are simple. What is the correct fix, and why not just route everything through the coordinator?

**Q4.** What is the difference between "any" and a forced specific tool in `tool_choice`?

**Answers:**

**A1:** The first architectural fix is to limit the agent to max 4-5 tools. More than that causes confusion and often results in selecting the wrong tool.

**A2:** `tool_choice` forced to a specific tool call with type `tool` and the tool name. This way always forces the use of that specific tool.

**A3:** The correct fix is to add a `fact_check` tool to the subagent so it can make that lookup verification directly.

**A4:** `"any"` can use any tool, whereas forced selection picks the specific one we want.

All four correct. Clean and precise.

One small addition to Q4 since this distinction is exam-critical: `"any"` guarantees a tool is called — useful when you need structured output and don't care which tool produces it. Forced selection guarantees this specific tool is called — useful when sequence matters. Both prevent plain text responses, but for different reasons.

---

## Task Statement 2.4: MCP Server Integration

### The Scoping Hierarchy

MCP servers are configured at two levels. Knowing which is which matters for the exam.

#### Project-level: .mcp.json

- Lives in the project repository
- Version-controlled
- Shared with the entire team
- When a developer clones the repo, they get the MCP configuration automatically
- Use this for: any MCP server the whole team needs — the Jira integration, the GitHub integration, the internal documentation server

#### User-level: ~/.claude.json

- Lives in the user's home directory
- Personal
- Not version-controlled
- Not shared
- Use this for: personal preferences, individual API keys, tools only that developer uses

**The exam tests whether you know which file to edit for a given scenario.**

**Rule:** If the team needs it, it goes in `.mcp.json`. If it's personal, it goes in `~/.claude.json`.

---

### Environment Variable Expansion

Credentials must never go into `.mcp.json` directly. The file is version-controlled — committing a token there exposes it to everyone with repo access.

The solution is environment variable expansion. `.mcp.json` supports `${VARIABLE_NAME}` syntax:

```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

The file contains the reference to the token, not the token itself. Each developer sets their own token locally in their environment. The repo stays clean.

This is the correct pattern. The exam will present alternatives — hardcoded tokens, separate secrets files, asking users to paste tokens — and expect you to identify environment variable expansion as correct.

---

### MCP Resources

Tools do things. Resources expose content.

An **MCP resource** is a content catalog — a structured view of available data that the agent can inspect without making exploratory tool calls.

Examples:

- A list of open Jira issues with summaries
- A documentation hierarchy showing available pages
- A database schema showing available tables and columns

Without resources, an agent has to call tools speculatively just to discover what data exists. With resources, the agent can see what's available upfront and make targeted tool calls.

**Why this matters for the exam:** Resources reduce unnecessary queries. If an agent is making too many exploratory tool calls, exposing data as MCP resources is the architectural fix.

---

### Build vs Use: The Community Server Decision

This is a judgment call the exam tests explicitly.

**Use existing community MCP servers when:**

- The integration is standard — Jira, GitHub, Slack, Google Drive
- The community server covers the operations you need
- You don't have team-specific workflows that require custom behaviour

**Build a custom MCP server when:**

- The integration is genuinely team-specific — your internal deployment system, your proprietary data platform
- Community servers exist but don't expose the specific operations you need
- You need custom authentication or access control logic

**The exam trap:** A developer immediately proposes building a custom Jira MCP server. The correct first response is to evaluate whether the community Jira MCP server meets the requirements. Custom builds cost time to build, test, and maintain. Community servers are already built and maintained.

**Rule:** Community servers first. Custom builds only when community servers genuinely can't do the job.

---

### Enhancing MCP Tool Descriptions

One practical issue: Claude has built-in tools like Grep, and your MCP server provides a more capable search tool. Claude might prefer Grep because it's familiar.

The fix is the same as 2.1: write MCP tool descriptions that explicitly distinguish your tool from the built-in alternative.

**`search_codebase`** Description:
> Searches the codebase using semantic understanding of code structure, including cross-file references and call graphs. More capable than text pattern matching for understanding code relationships. Use this instead of Grep when you need to understand how components interact, not just find text patterns.

The explicit comparison to Grep steers Claude toward the right tool for the right job.

---

### Check Questions

**Q1.** A team of 6 developers all need access to the same internal documentation MCP server. Where does the configuration go, and why?

**Q2.** A developer puts their personal GitHub token directly in `.mcp.json` and commits it. What is wrong with this, and what is the correct pattern?

**Q3.** An agent is making 8–10 exploratory tool calls at the start of every task just to understand what data is available. What MCP feature addresses this?

**Q4.** A team needs to integrate Claude with Jira. A senior developer says "we should build our own MCP server for full control." What is the correct first step, and when would building custom actually be justified?

**Answers:**

**A1:** The configuration goes in the project root as `.mcp.json` and should not expose sensitive info. The full answer is: `.mcp.json` in the project repository because it's version-controlled and shared with the team automatically when they clone the repo.

**A2:** This is an issue because we should not expose keys, tokens, and other sensitive data. We should use variables instead:
```json
"env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}" }
```

**A3:** Use **MCP Resources** — a feature that exposes content catalogs directly to the agent so agents don't need to explore speculatively.

**A4:** The correct first step is to evaluate whether the community Jira MCP server meets the requirements. Build custom only when community servers genuinely can't do the job.

---

#### Clarification on Q3: MCP Resources

**The Problem:** An agent starts every task by calling tools speculatively:

- "What tables exist in this database?" → tool call
- "What columns does the orders table have?" → tool call
- "What Jira projects are available?" → tool call
- "What documentation pages exist?" → tool call

It's not doing real work yet. It's just exploring to understand what's available. That's 8–10 wasted tool calls before anything useful happens.

**The Fix:** Resources are a feature of MCP that expose content catalogs directly to the agent — no tool call required.

Think of it as a menu the agent can read before ordering. Instead of asking "what's available?" through tool calls, the agent can see the answer upfront.

**Examples of what you'd expose as resources:**

- A Jira integration exposes: list of projects, open issue summaries
- A database integration exposes: schema — table names, column names, relationships
- A documentation server exposes: page hierarchy, available topics

The agent reads the resource, understands what exists, then makes targeted tool calls for what it actually needs.

| Concept | Problem it solves |
|---------|------------------|
| MCP Resources | Agent wastes calls discovering what data exists |
| Scoped cross-role tools | Agent wastes round trips to coordinator for simple operations |

So back to Q3: an agent making 8–10 exploratory calls to understand available data — the fix is **MCP Resources**.

---

## Task Statement 2.5: Built-in Tools

### Grep vs Glob — The Most Tested Distinction

These two tools sound similar. The exam exploits that. Get this locked in permanently:

- **Grep** searches file contents.
- **Glob** matches file paths.

That's the whole distinction. Everything else follows from it.

---

### Grep

Use when you need to find something inside files:

- Find all files that call a specific function: `grep "processPayment"`
- Find where a specific error message is thrown: `grep "Connection refused"`
- Find all files that import a specific module: `grep "from '../utils/auth'"`

Grep doesn't care about filenames. It opens files and reads what's inside them.

---

### Glob

Use when you need to find files by their name or path pattern:

- Find all test files: `**/*.test.tsx`
- Find all configuration files: `**/*.config.js`
- Find all files in a specific directory: `src/components/**/*.tsx`

Glob doesn't care about file contents. It matches paths against patterns.

---

### The Exam Scenario

A developer needs to:

1. Find all files that call a deprecated function `legacyAuth()`
2. Find all test files for those callers

**Correct tool sequence:**

- **Step 1** — Grep for `legacyAuth()` → returns list of files that call it, e.g. `src/login.ts`, `src/session.ts`
- **Step 2** — Glob for test files matching those names → `**/*.test.ts` filtered to `login.test.ts`, `session.test.ts`

Using Glob for step 1 would fail — Glob can't search inside files for function calls. Using Grep for step 2 would work but is inefficient — you'd be searching file contents when you just need to match filenames.

**Right tool, right job.**

---

### Read, Write, Edit

Three tools for working with file contents directly.

**Edit** — targeted modification using unique text matching. You give it a string that exists exactly once in the file, and the replacement text. Fast and precise.

```javascript
Find:    "const timeout = 3000"
Replace: "const timeout = 5000"
```

Use Edit by default. It's the efficient choice.

**When Edit fails:** Edit requires the search string to be unique in the file. If the same string appears multiple times, Edit can't determine which instance to replace. It fails.

**Fallback: Read + Write**

- **Read:** Loads the entire file into context
- **Write:** Writes the complete modified file back

This always works because you're replacing the whole file, not searching for a unique anchor. It's slower and uses more context, but it's reliable when Edit can't find a unique match.

**Rule:** Edit first. If Edit fails due to non-unique text, fall back to Read + Write.

---

### Incremental Codebase Understanding

This is a context budget problem. A large codebase might have hundreds of files. Reading all of them upfront would consume your entire context window before doing any useful work.

The correct approach is incremental:

- **Step 1** — Grep for entry points: Find the function definitions or import statements you care about. This gives you a small, targeted set of files to start with.
- **Step 2** — Read to follow the thread: Open those specific files. Follow imports. Trace the call flow from the entry points you found.

Never read all files upfront. This is a context-budget killer and the exam will present it as a trap answer.

**Tracing function usage across modules:**

- Grep for the exported function name to find where it's defined
- Grep for that name across the codebase to find all callers
- Read only the caller files you actually need

Surgical. Targeted. Context-efficient.

---

### Check Questions

**Q1.** A developer wants to find all TypeScript files in the `src/components` directory. Which tool — Grep or Glob — and what pattern?

**Q2.** A developer wants to find every file that imports `AuthService`. Which tool and why?

**Q3.** You try to use Edit to change a variable name but it fails. What is the likely cause and what is the correct fallback?

**Q4.** A new developer joins the team and wants to understand a large codebase by reading every file before starting work. What is wrong with this approach and what should they do instead?

**Answers:**

**A1:** Glob with pattern `**/*.ts` because Glob only searches for files matching a pattern.

**A2:** Grep is the correct tool because we search for content inside files.

**A3:** If Edit fails, the fallback is to use Read and Write.

**A4:** This is an issue because the context window is costly. Reading the entire codebase would consume the entire context window before doing any useful work.

All four correct. Strong answers throughout.

One small addition to Q3 — the reason Edit fails is worth remembering for the exam: the search string appears more than once in the file, so Edit can't determine which instance to replace. That's the specific cause, not just a generic failure.

---

You've now covered all five task statements. Let's find out where you actually stand.

---

## Domain 2 Practice Exam

7 questions. One correct answer each. Same format as the real exam.

Read each scenario carefully. The wrong answers are deliberately plausible.
7 questions. One correct answer each. Same format as the real exam.
Read each scenario carefully. The wrong answers are deliberately plausible.

---

### Q1

A customer support agent has two tools: `get_customer` (description: "Retrieves customer information") and `lookup_order` (description: "Retrieves order information"). The agent consistently routes order status queries to `get_customer`. What is the correct first fix?

- A) Add few-shot examples to the system prompt showing correct tool selection
- B) Build a routing classifier that pre-processes user queries before they reach the agent
- C) Expand both tool descriptions to include explicit boundaries, example queries, and cross-references to each other
- D) Consolidate both tools into a single `get_customer_and_order` tool

---

### Q2

An agent calls a tool to look up a customer record. The tool returns an empty array. The agent retries three times then escalates to a human operator. The human checks the database and confirms the customer account does not exist. What was the root cause of the incorrect behaviour?

- A) The tool should have returned `isError: true` with `errorCategory: "transient"` so the agent knew to retry
- B) The tool returned a valid empty result but did not distinguish it from an access failure, causing the agent to treat "no results" as "something went wrong"
- C) The agent's retry logic was too aggressive and should have a maximum of one retry
- D) The human escalation path should not be triggered by empty results under any circumstances

---

### Q3

A tool returns the following response:

```json
{
  "isError": true,
  "content": {
    "errorCategory": "business",
    "isRetryable": false,
    "description": "Refund of £300 exceeds the maximum allowed refund of £100 for this account tier."
  }
}
```

The agent retries the request twice before failing. What is wrong?

- A) The error category should be "validation" because the input amount was incorrect
- B) The agent is ignoring `isRetryable: false` — business errors are not retryable and require an alternative workflow
- C) The tool should not use `isError: true` for business rule violations
- D) The retry limit should be three attempts before treating an error as non-retryable

---

### Q4

A synthesis agent in a multi-agent system frequently needs to verify simple facts during document synthesis. Currently it returns control to the coordinator for every verification, adding 3 round trips per task. 85% of verifications are simple lookups. What is the correct fix?

- A) Give the synthesis agent all verification tools so it never needs to contact the coordinator
- B) Increase the coordinator's processing speed to reduce round-trip latency
- C) Give the synthesis agent a scoped `verify_fact` tool for simple lookups, routing complex verifications through the coordinator as before
- D) Merge the synthesis agent and verification agent into a single agent

---

### Q5

An agent must always call `validate_schema` as its first action before processing any document. Developers have observed it sometimes skips this step. Which `tool_choice` configuration enforces the mandatory first step?

- A) `"tool_choice": "auto"`
- B) `"tool_choice": "any"`
- C) `"tool_choice": {"type": "tool", "name": "validate_schema"}`
- D) Add an instruction to the system prompt: "Always call validate_schema first"

---

### Q6

A team of 5 developers needs to share an MCP server configuration for an internal documentation tool. A junior developer proposes storing each person's configuration in `~/.claude.json`. What is wrong with this approach and what is correct?

- A) `~/.claude.json` cannot store MCP configurations; use environment variables instead
- B) `~/.claude.json` is personal and not shared — the configuration should go in `.mcp.json` in the project repository so it is version-controlled and available to all team members
- C) The configuration should be stored in the system prompt so all agents have access to it
- D) Individual configurations in `~/.claude.json` are correct because each developer may need different tool access

---

### Q7

A developer needs to find all files that reference a deprecated function `oldPaymentFlow()` and then find the test files for each of those source files. What is the correct tool sequence?

- A) Glob to find files containing `oldPaymentFlow()`, then Grep to find their test files
- B) Grep to find files containing `oldPaymentFlow()`, then Glob to find test files matching those filenames
- C) Read every file in the codebase to identify references, then Grep for test files
- D) Grep to find files containing `oldPaymentFlow()`, then Grep again to find test files containing the same function name

---

Take your time. Give your answers as a list — Q1 through Q7.

---

## Exam Results Analysis

**Score: 6/7. You're exam-ready on this domain. Let's go through the results.**

### Q3 — The One to Revisit

You answered **C:** "The tool should not use `isError: true` for business rule violations."

That's wrong. `isError: true` is exactly correct for business errors. The tool genuinely could not complete the requested action — a refund that violates policy is a failed operation. `isError: true` is the right signal.

**The correct answer is B:** The agent is ignoring `isRetryable: false`.

The problem isn't how the tool responded. The tool responded perfectly — correct category, correct flag, clear description. The problem is the agent's behaviour. It retried despite being explicitly told not to. The structured error response did its job. The agent ignored it.

**This is an important distinction for the exam:**

| Situation | Root Cause |
|-----------|-----------|
| Error response is malformed or missing information | The tool is the problem |
| Error response is correct but the agent retries anyway | The agent logic is the problem |

In Q3, the tool response is correct. The agent logic is broken.

---

### Where You Stand

You have solid command of every task statement in this domain:

- **Tool descriptions and misrouting** — strong
- **Error categories and the access failure vs empty result distinction** — strong
- **tool_choice and scoped cross-role tools** — strong
- **MCP configuration and community vs custom servers** — strong
- **Grep vs Glob and the Read/Write/Edit fallback** — strong

The one gap is distinguishing between a broken tool response and broken agent logic when an error occurs. Keep that in mind when the exam presents a scenario where the error response looks correct — check whether the question is actually asking about what the agent does with it.

---

## Final Exam Reminders for Domain 2

Three principles the exam applies consistently:

1. **Low effort before high effort.** Better descriptions before routing classifiers. Community servers before custom builds. Scoped tools before architectural restructuring.

2. **Signal clearly, act correctly.** Tools must distinguish transient failures from valid empty results. Agents must respect `isRetryable: false`. These are separate responsibilities.

3. **Scope everything.** 4–5 tools per agent. Constrained tools over generic ones. Project config for shared resources, user config for personal ones.

---

## Exercise: Build and Test MCP Tools

### What You'll Build

Two MCP tools that are intentionally similar — a customer lookup and an order lookup — with vague descriptions that cause misrouting. You'll run them, observe the problem, then fix the descriptions and observe the difference.

We'll use Python with the official MCP SDK. No prior Python expertise needed — every line is explained.
