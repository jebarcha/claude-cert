# Domain 2: Tool Design & MCP Integration
### Claude Certified Architect (Foundations) — Study Notes
**Weight:** 18% of total exam score | **Passing score:** 720/1000

---

## Overview

This domain covers how Claude agents select and use tools, how tools communicate failures, and how MCP servers are configured and integrated. The exam favours **low-effort, high-leverage fixes as first steps**.

Five task statements:

| # | Topic |
|---|-------|
| 2.1 | Tool Interface Design & Misrouting |
| 2.2 | Structured Error Responses |
| 2.3 | Tool Distribution & tool_choice |
| 2.4 | MCP Server Integration |
| 2.5 | Built-in Tools (Grep, Glob, Read, Write, Edit) |

---

## Core Mental Model

**Claude doesn't read your code. Claude reads your tool descriptions.**

When an agent has tools available, it decides which tool to call almost entirely based on the text description of each tool. Not the function name. Not the parameter names. The *description*.

Tool design is fundamentally a writing problem as much as an engineering problem. A poorly written description breaks an otherwise perfect system.

---

## Task Statement 2.1: Tool Interface Design

### What is MCP?

MCP stands for **Model Context Protocol**. It is a standardised way to give Claude agents access to external tools — databases, APIs, file systems, and so on.

Each tool has three things:
- A **name** (e.g. `lookup_order`)
- **Parameters** with types and descriptions
- A **description** — the most important part

### The Misrouting Problem

Two tools with near-identical descriptions cause selection confusion. Example:

```
get_customer    — "Retrieves customer information"
lookup_order    — "Retrieves order information"
```

User says: *"Check the status of order #12345."* Agent routes to `get_customer`. Wrong tool.

Both descriptions are vague. The model has no basis for confident selection.

### What a Good Tool Description Includes

1. **Primary purpose** — what does this tool actually do?
2. **Input expectations** — format, type, constraints
3. **Example queries it handles** — concrete phrases that should trigger it
4. **Edge cases and limitations** — what it cannot do or handles poorly
5. **Explicit boundaries** — when to use THIS tool versus the similar one

### The Fix

```
lookup_order
"Retrieves the current status, shipping details, and line items for a 
specific order. Use when the user provides an order number or asks about 
delivery, shipment, or order status. Expects an order ID in format #XXXXX. 
Do NOT use for account or profile questions — use get_customer for those."

get_customer
"Retrieves account details, contact information, and purchase history for 
a customer. Use when the user asks about their account, profile, preferences, 
or past orders in aggregate. Do NOT use when the user provides a specific 
order number — use lookup_order for that."
```

Notice the explicit cross-references. Each description tells Claude what the *other* tool is for.

### The Exam Trap

Four fixes presented for misrouting:

| Fix | Verdict |
|-----|---------|
| Expand tool descriptions | ✅ Correct first step |
| Add few-shot examples to prompt | ❌ Token overhead, treats symptom not cause |
| Build a routing classifier | ❌ Over-engineered as a first step |
| Consolidate tools into one | ❌ Too much effort, loses separation of concerns |

**Rule:** low effort, high leverage first. Better descriptions cost nothing and fix the problem directly.

### Tool Splitting

Sometimes the right fix is splitting an overly generic tool:

```
analyze_document  →  extract_data_points
                     summarize_content
                     verify_claim_against_source
```

Each tool now has a clear, unambiguous purpose.

### System Prompt Conflicts

After updating tool descriptions, always audit the system prompt. Keyword-sensitive instructions can override well-written descriptions and reintroduce misrouting.

---

### Check Questions & Answers

**Q1.** An agent has `search_knowledge_base` and `search_tickets`, both described as "Searches for relevant records." A user asks about open tickets and the agent calls the wrong tool. What is the correct first fix?

> **Answer:** Improve the descriptions of both tools. Add explicit boundaries so each description clearly states what class of queries it handles and cross-references the other tool. The fix is not specific to the login bug — it needs to cover the whole class of ticket-related queries.

**Q2.** True or false: adding few-shot examples is a better first fix than improving tool descriptions.

> **Answer:** False. Few-shot examples add token overhead and treat the symptom, not the root cause. The root cause is the description.

**Q3.** What five elements should a production tool description include?

> **Answer:** Primary purpose, input expectations, example queries, edge cases/limitations, and explicit boundaries (when to use this tool versus similar ones).

---

## Task Statement 2.2: Structured Error Responses

### The MCP isError Flag

Tools signal failure by returning `isError: true`. The content tells the agent what to do next.

**Minimal (useless):**
```json
{
  "isError": true,
  "content": "Error occurred"
}
```

**Structured (production-grade):**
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

### The Four Error Categories

| Category | Cause | Retryable | Agent Action |
|----------|-------|-----------|--------------|
| **Transient** | Timeout, service unavailable, network blip | Yes | Retry automatically |
| **Validation** | Bad format, missing field, value out of range | Yes, after fixing input | Correct input, retry |
| **Business** | Policy violation, action not permitted | **No** | Stop, explain, offer alternative |
| **Permission** | Access denied, insufficient rights | No (without intervention) | Escalate to human or different credentials |

### Business Error Response Example

```json
{
  "isError": true,
  "content": {
    "errorCategory": "business",
    "isRetryable": false,
    "description": "Refund of £300 exceeds the maximum allowed refund of £100 for this account tier.",
    "customerMessage": "I'm unable to process a refund of that amount. The maximum refund for your account is £100. Would you like me to process a £100 refund instead?"
  }
}
```

### Critical Distinction: Access Failure vs Valid Empty Result

| Situation | What happened | isError | Agent should |
|-----------|--------------|---------|--------------|
| Access failure | Tool could not reach data source | `true` | Consider retrying |
| Valid empty result | Source returned nothing successfully | **`false`** | Accept the answer, do not retry |

These look identical from the outside — both return no data — but mean completely different things.

**The exam scenario:** agent retries 3 times after empty customer lookup, then escalates. Actual cause: customer account does not exist. The tool failed to distinguish a valid empty result from an access failure.

**The fix:**

```json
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

Setting `isError: true` on a valid empty result is itself a bug.

### Error Propagation in Multi-Agent Systems

- Transient failures → subagent retries locally
- Validation errors → subagent corrects and retries
- Business or permission errors → propagate to coordinator

When propagating, always include: what was attempted, what the error was, any partial results.

---

### Check Questions & Answers

**Q1.** A tool returns `isError: true` with "Connection reset by peer." What category and what should the agent do?

> **Answer:** Transient error. The agent can retry automatically.

**Q2.** A customer requests a refund on a non-refundable ticket. The tool returns `isRetryable: false`. The agent retries anyway. What is wrong?

> **Answer:** The agent should stop, explain the situation to the user, and offer an alternative. It is ignoring `isRetryable: false`.

**Q3.** A tool successfully queries the orders database and finds no orders for customer ID 8821. Should this set `isError: true` or `isError: false`?

> **Answer:** `isError: false`. It was not an error in the query — the tool worked correctly. There is simply no data. That is a successful query with no results, not a failure.

**Q4.** What is the difference between a validation error and a business error?

> **Answer:** A validation error is when the input is in a bad format, out of range, or a required field was not provided — it can be fixed and retried (e.g. wrong date format). A business error is when a policy is violated — it is not retryable. The agent should explain what happened and offer an alternative if possible.

---

## Task Statement 2.3: Tool Distribution and tool_choice

### The Tool Overload Problem

Giving an agent 18 tools degrades selection reliability. The model has to reason across too many options simultaneously.

**Rule of thumb: 4–5 tools per agent, scoped to its role.**

- A synthesis agent should not have web search tools
- A web search agent should not have document analysis tools
- Each agent gets exactly what it needs and nothing else

### tool_choice Configuration

| Mode | Behaviour | When to use |
|------|-----------|-------------|
| `"auto"` | Model decides whether to call a tool or return text | Default. General operation. |
| `"any"` | Model must call a tool but chooses which | When you need guaranteed structured output from any tool |
| `{"type": "tool", "name": "X"}` | Model must call this specific tool | To enforce mandatory first steps |

**Exam trap:** system prompt instructions like "always call X first" are not reliable enforcement. Only forced tool_choice guarantees it.

### Scoped Cross-Role Tools

**Problem:** a synthesis agent returns control to the coordinator for every simple fact verification, adding 3 round trips per task. 85% of verifications are simple lookups.

**Fix:** give the synthesis agent a scoped `verify_fact` tool for simple lookups. Complex verifications still route through the coordinator.

This is a **scoped cross-role tool** — a constrained version of a capability given directly to the agent that needs it frequently.

The word *scoped* matters. You do not give the full verification toolkit. You give a constrained tool that handles the 85% case.

### Replacing Generic Tools With Constrained Alternatives

```
fetch_url       →  load_document
"Fetches any URL"   "Loads from approved document repository only.
                     Validates URLs against docs.internal.company.com.
                     Rejects all other URLs."
```

Same capability, constrained to appropriate scope. A security and reliability pattern simultaneously.

---

### Check Questions & Answers

**Q1.** A research agent has 12 tools and frequently selects the wrong one. What is the correct first architectural fix?

> **Answer:** Reduce the agent to 4–5 tools scoped to its role. More than that causes confusion and inconsistent tool selection.

**Q2.** An agent must always call `validate_invoice_format` first. Which tool_choice setting enforces this?

> **Answer:** Forced specific tool: `{"type": "tool", "name": "validate_invoice_format"}`. This guarantees that exact tool is called first.

**Q3.** A synthesis agent adds 3 round trips to the coordinator for every simple fact check. 85% of checks are simple. What is the correct fix?

> **Answer:** Add a scoped `verify_fact` tool directly to the synthesis agent so it can handle simple lookups without coordinator round trips. Complex verifications still escalate.

**Q4.** What is the difference between `"any"` and a forced specific tool in tool_choice?

> **Answer:** `"any"` guarantees a tool is called but the model chooses which one — useful when you need structured output and any tool can provide it. Forced specific guarantees exactly that tool is called — useful when sequence matters and a particular tool must run first.

---

## Task Statement 2.4: MCP Server Integration

### The Scoping Hierarchy

| Level | File | Version-controlled | Shared |
|-------|------|-------------------|--------|
| Project | `.mcp.json` in project root | Yes | Yes — whole team |
| User | `~/.claude.json` | No | No — personal only |

**Rule:** if the team needs it, it goes in `.mcp.json`. If it is personal, it goes in `~/.claude.json`.

All tools from all configured servers are discovered at connection time and available simultaneously.

### Environment Variable Expansion

Credentials must never go into `.mcp.json` directly. The file is version-controlled — committing a token exposes it to everyone with repo access.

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

The file contains the *reference* to the token, not the token itself. Each developer sets their own token locally.

### MCP Resources

Tools do things. Resources *expose content*.

An MCP resource is a content catalog the agent can inspect without making exploratory tool calls:
- List of open Jira issues with summaries
- Documentation hierarchy
- Database schema — table names, column names, relationships

**When to use:** if an agent is making 8–10 exploratory tool calls at the start of every task just to understand what data exists, exposing that data as MCP resources is the fix.

### Build vs Use: The Community Server Decision

| Situation | Decision |
|-----------|----------|
| Standard integration — Jira, GitHub, Slack, Google Drive | Use community MCP server |
| Team-specific workflow community servers cannot handle | Build custom |
| Community server exists but misses specific operations | Build custom |

**Rule:** community servers first. Custom builds only when community servers genuinely cannot do the job.

### Enhancing MCP Tool Descriptions

If Claude prefers a built-in tool (like Grep) over your more capable MCP tool, fix the MCP tool description to explicitly distinguish it:

```
search_codebase
"Searches the codebase using semantic understanding of code structure,
including cross-file references and call graphs. More capable than text
pattern matching for understanding code relationships. Use this instead
of Grep when you need to understand how components interact, not just
find text patterns."
```

---

### Check Questions & Answers

**Q1.** A team of 6 developers all need access to the same internal documentation MCP server. Where does the configuration go?

> **Answer:** In `.mcp.json` in the project repository. It is version-controlled and shared with the team automatically when they clone the repo.

**Q2.** A developer puts their personal GitHub token directly in `.mcp.json` and commits it. What is wrong?

> **Answer:** Credentials should never be stored in version-controlled files. The correct pattern is environment variable expansion: `"GITHUB_TOKEN": "${GITHUB_TOKEN}"`. Each developer sets their own token locally in their environment.

**Q3.** An agent is making 8–10 exploratory tool calls at the start of every task to understand what data exists. What MCP feature addresses this?

> **Answer:** MCP Resources. They expose content catalogs directly to the agent so it can see what is available without making exploratory tool calls.

**Q4.** A team needs to integrate with Jira. A developer proposes building a custom MCP server. What is the correct first step?

> **Answer:** Evaluate whether the community Jira MCP server meets requirements. Community servers are already built and maintained. Build custom only when the community server genuinely cannot handle the team's specific workflows.

---

## Task Statement 2.5: Built-in Tools

### Grep vs Glob

| Tool | Searches | Use for |
|------|----------|---------|
| **Grep** | File *contents* | Finding function callers, locating error messages, finding import statements |
| **Glob** | File *paths* | Finding files by extension (`**/*.test.tsx`), locating config files |

**Grep** opens files and reads what is inside them.
**Glob** matches paths against naming patterns without reading file contents.

### The Exam Scenario

Task: find all files that call `legacyAuth()`, then find their test files.

1. **Grep** for `legacyAuth()` → returns `src/login.ts`, `src/session.ts`
2. **Glob** for `**/*.test.ts` filtered to `login.test.ts`, `session.test.ts`

Using Glob for step 1 would fail — Glob cannot search inside files. Using Grep for step 2 would work but is inefficient — you would be reading file contents when you only need to match filenames.

### Read, Write, Edit

| Tool | Purpose | When to use |
|------|---------|-------------|
| **Edit** | Targeted modification using unique text matching | Default — fast and precise |
| **Read** | Load entire file into context | When Edit fails |
| **Write** | Write complete file back | When Edit fails — use with Read |

**Edit fails** when the search string appears more than once in the file — it cannot determine which instance to replace.

**Fallback:** Read the full file, modify it, Write it back. Always works because you are replacing the whole file.

**Rule:** Edit first. If Edit fails due to non-unique text, fall back to Read + Write.

### Incremental Codebase Understanding

**Never read all files upfront.** This consumes the entire context window before doing any useful work.

**Correct approach:**

1. **Grep** for entry points — function definitions, import statements
2. **Read** to follow imports and trace call flows from those entry points
3. Only open files you actually need

**Tracing function usage across modules:**
1. Grep for the exported function name to find where it is defined
2. Grep for that name across the codebase to find all callers
3. Read only the caller files needed

---

### Check Questions & Answers

**Q1.** A developer wants to find all TypeScript files in `src/components`. Which tool and what pattern?

> **Answer:** Glob with pattern `**/*.ts`. Glob searches file paths by pattern — it does not need to open files.

**Q2.** A developer wants to find every file that imports `AuthService`. Which tool and why?

> **Answer:** Grep. We are searching for content inside files — Grep opens files and reads their contents.

**Q3.** Edit fails when trying to change a variable name. What is the likely cause and the correct fallback?

> **Answer:** The search string appears more than once in the file, so Edit cannot determine which instance to replace. The fallback is Read + Write: load the full file, modify it, write the complete file back.

**Q4.** A developer wants to read every file before starting work on a large codebase. What is wrong?

> **Answer:** The context window is costly. Reading the entire codebase would consume the context window before doing any useful work. The correct approach is incremental: Grep for entry points first, then Read only the files needed to trace the relevant flows.

---

## Domain 2 Practice Exam
Q1. A customer support agent has two tools: `get_customer` (description: "Retrieves customer information") and `lookup_order` (description: "Retrieves order information"). 
The agent consistently routes order status queries to `get_customer`. What is the correct first fix?
- A) Add few-shot examples to the system prompt showing correct tool selection
- B) Build a routing classifier that pre-processes user queries before they reach the agent  
- C) Expand both tool descriptions to include explicit boundaries, example queries, and cross-references to each other  
- D) Consolidate both tools into a single `get_customer_and_order` tool

Q2. An agent calls a tool to look up a customer record. The tool returns an empty array. The agent retries three times then escalates to a human operator. 
The human checks the database and confirms the customer account does not exist. What was the root cause of the incorrect behaviour?
- A) The tool should have returned `isError: true` with `errorCategory: "transient"` so the agent knew to retry
- B) The tool returned a valid empty result but did not distinguish it from an access failure, causing the agent to treat "no results" as "something went wrong"
- C) The agent's retry logic was too aggressive and should have a maximum of one retry
- D) The human escalation path should not be triggered by empty results under any circumstances

Q3. A tool returns the following response:
```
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
- B) The agent is ignoring isRetryable: false — business errors are not retryable and require an alternative workflow
- C) The tool should not use isError: true for business rule violations
- D) The retry limit should be three attempts before treating an error as non-retryable

Q4. A synthesis agent in a multi-agent system frequently needs to verify simple facts during document synthesis. 
Currently it returns control to the coordinator for every verification, adding 3 round trips per task. 
85% of verifications are simple lookups. What is the correct fix?
- A) Give the synthesis agent all verification tools so it never needs to contact the coordinator
- B) Increase the coordinator's processing speed to reduce round-trip latency
- C) Give the synthesis agent a scoped `verify_fact` tool for simple lookups, routing complex verifications through the coordinator as before
- D) Merge the synthesis agent and verification agent into a single agent

Q5. An agent must always call `validate_schema` as its first action before processing any document. 
Developers have observed it sometimes skips this step. Which `tool_choice` configuration enforces the mandatory first step?
- A) "tool_choice": "auto"
- B) "tool_choice": "any"
- C) "tool_choice": {"type": "tool", "name": "validate_schema"}
- D) Add an instruction to the system prompt: "Always call validate_schema first"

Q6. A team of 5 developers needs to share an MCP server configuration for an internal documentation tool. 
A junior developer proposes storing each person's configuration in `~/.claude.json`. What is wrong with this approach and what is correct?
- A) `~/.claude.json` cannot store MCP configurations; use environment variables instead
- B) `~/.claude.json` is personal and not shared — the configuration should go in `.mcp.json` in the project repository so it is version-controlled and available to all team members
- C) The configuration should be stored in the system prompt so all agents have access to it
- D) Individual configurations in ~/.claude.json are correct because each developer may need different tool access

Q7. A developer needs to find all files that reference a deprecated function `oldPaymentFlow()` and then find the test files for each of those source files. What is the correct tool sequence?
- A) Glob to find files containing `oldPaymentFlow()`, then Grep to find their test files
- B) Grep to find files containing `oldPaymentFlow()`, then Glob to find test files matching those filenames
- C) Read every file in the codebase to identify references, then Grep for test files
- D) Grep to find files containing `oldPaymentFlow()`, then Grep again to find test files containing the same function name

---
## Domain 2 Practice Exam Results

| Q | Answer | Concept |
|---|---|---|
| 1 | C ✓ | Tool descriptions and misrouting |
| 2 | B ✓ | Access failure vs valid empty result |
| 3 | B ✓ | Business error and isRetryable |
| 4 | C ✓ | Scoped cross-role tools |
| 5 | C ✓ | tool_choice forced selection |
| 6 | B ✓ | MCP server configuration scoping |
| 7 | B ✓ | Grep then Glob tool sequence |

---

## Key Exam Principles

**1. Low effort before high effort**
Better descriptions before routing classifiers. Community servers before custom builds. Scoped tools before architectural restructuring.

**2. Signal clearly, act correctly**
Tools must distinguish transient failures from valid empty results. Agents must respect `isRetryable: false`. These are separate responsibilities — a correct tool response and broken agent logic are different problems.

**3. Scope everything**
4–5 tools per agent. Constrained tools over generic ones. Project config for shared resources, user config for personal ones. Community servers before custom builds.

---

## Build Exercise: MCP Tool Design Lab

### Goal

Build two MCP tools with intentionally similar functionality, observe misrouting, fix the descriptions, then add all four error categories.

### Step 1: Environment Setup

```bash
mkdir mcp-tool-design
cd mcp-tool-design
python3 -m venv venv
source venv/bin/activate
pip install mcp
```

### Step 2: Broken Server (`server_broken.py`)

```python
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import asyncio
import json

app = Server("tool-design-demo")

@app.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_customer",
            description="Retrieves customer information",  # VAGUE
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer ID"}
                },
                "required": ["customer_id"]
            }
        ),
        types.Tool(
            name="lookup_order",
            description="Retrieves order information",  # VAGUE
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "The order ID"}
                },
                "required": ["order_id"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_customer":
        return [types.TextContent(type="text", text=json.dumps({
            "customer_id": arguments.get("customer_id"),
            "name": "Jane Smith", "email": "jane@example.com", "account_tier": "premium"
        }))]
    elif name == "lookup_order":
        return [types.TextContent(type="text", text=json.dumps({
            "order_id": arguments.get("order_id"),
            "status": "shipped", "item": "Laptop Stand", "delivery_date": "2026-05-08"
        }))]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
```

### Step 3: `.mcp.json` Configuration

```json
{
  "mcpServers": {
    "tool-design-demo": {
      "command": "python3",
      "args": ["server_broken.py"]
    }
  }
}
```

### Step 4: Test the Broken Version

Run these queries and note which tool Claude calls each time:

```
"What is the status of order #ORD-9921?"
"Check order #ORD-4452 for me"
"Look up order number ORD-7710"
"I need information about order #ORD-3301"
```

Observe Claude calling `get_customer` for order queries. That is the misrouting problem.

### Step 5: Fixed Server (`server_fixed.py`)

```python
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import asyncio
import json

app = Server("tool-design-demo-fixed")

@app.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_customer",
            description="""Retrieves account details, contact information, 
and purchase history for a customer account. Use when the user asks 
about their profile, account tier, email address, or overall purchase 
history in aggregate. Expects a customer ID in format CUST-XXXXX. 
Do NOT use when the user provides an order number or asks about a 
specific order status — use lookup_order for that.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer ID in format CUST-XXXXX"}
                },
                "required": ["customer_id"]
            }
        ),
        types.Tool(
            name="lookup_order",
            description="""Retrieves the current status, shipping details, 
and line items for a specific order. Use when the user provides an order 
number or asks about delivery, shipment tracking, or the status of a 
specific purchase. Expects an order ID in format ORD-XXXXX. 
Do NOT use for account or profile questions — use get_customer for those.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Order ID in format ORD-XXXXX"}
                },
                "required": ["order_id"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_customer":
        customer_id = arguments.get("customer_id")

        if customer_id == "CUST-TIMEOUT":
            return [types.TextContent(type="text", text=json.dumps({
                "errorCategory": "transient", "isRetryable": True,
                "description": "Database connection timed out after 3000ms. Retry is safe."
            }))]

        if not customer_id.startswith("CUST-"):
            return [types.TextContent(type="text", text=json.dumps({
                "errorCategory": "validation", "isRetryable": True,
                "description": f"Invalid customer ID format: '{customer_id}'. Expected format: CUST-XXXXX."
            }))]

        if customer_id == "CUST-RESTRICTED":
            return [types.TextContent(type="text", text=json.dumps({
                "errorCategory": "permission", "isRetryable": False,
                "description": "Access denied. This record requires elevated permissions. Escalate to a senior agent."
            }))]

        if customer_id == "CUST-NOTFOUND":
            # Valid empty result — NOT an error
            return [types.TextContent(type="text", text=json.dumps({
                "isError": False, "results": [], "queryStatus": "success",
                "description": "No customer account found matching the provided ID."
            }))]

        return [types.TextContent(type="text", text=json.dumps({
            "customer_id": customer_id, "name": "Jane Smith",
            "email": "jane@example.com", "account_tier": "premium"
        }))]

    elif name == "lookup_order":
        order_id = arguments.get("order_id")

        if order_id == "ORD-SHIPPED":
            return [types.TextContent(type="text", text=json.dumps({
                "errorCategory": "business", "isRetryable": False,
                "description": "Order cannot be cancelled — already dispatched.",
                "customerMessage": "I'm unable to cancel this order as it has already been shipped. I can help you arrange a return once it arrives."
            }))]

        return [types.TextContent(type="text", text=json.dumps({
            "order_id": order_id, "status": "shipped",
            "item": "Laptop Stand", "delivery_date": "2026-05-08"
        }))]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
```

### Step 6: Switch to Fixed Server

Update `.mcp.json`:

```json
{
  "mcpServers": {
    "tool-design-demo": {
      "command": "python3",
      "args": ["server_fixed.py"]
    }
  }
}
```

Restart your Claude session to pick up the new configuration.

### Step 7: Test Fixed Version

Same queries as Step 4 — Claude should now consistently call `lookup_order`.

Then test boundaries:

```
"What is Jane's account tier?"
"Show me the customer profile for CUST-0042"
```

Claude should call `get_customer` for these.

### Step 8: Test Each Error Category

```
"Look up customer CUST-TIMEOUT"      → Transient — retry possible
"Look up customer 12345"             → Validation — format problem
"Look up customer CUST-RESTRICTED"  → Permission — escalate
"Look up customer CUST-NOTFOUND"    → Valid empty result — do NOT retry
"Cancel order ORD-SHIPPED"          → Business — explain and offer alternative
```

Pay particular attention to `CUST-NOTFOUND`. With `isError: false` and `queryStatus: "success"`, Claude should accept the empty result immediately without retrying.

---

## Quick Reference

### Error Categories

| Category | Retryable | Agent Action |
|----------|-----------|--------------|
| Transient | Yes | Retry automatically |
| Validation | Yes, after fixing input | Correct input, retry |
| Business | No | Stop, explain, offer alternative |
| Permission | No | Escalate |

### tool_choice

| Value | Guarantees |
|-------|-----------|
| `"auto"` | Nothing — model decides |
| `"any"` | A tool is called, model chooses which |
| `{"type": "tool", "name": "X"}` | Exactly this tool is called |

### Grep vs Glob

| Tool | Searches | Example use |
|------|----------|-------------|
| Grep | File contents | Find all callers of `legacyAuth()` |
| Glob | File paths | Find all `**/*.test.tsx` files |

### MCP Configuration

| File | Scope | Version-controlled |
|------|-------|-------------------|
| `.mcp.json` | Project / team | Yes |
| `~/.claude.json` | Personal | No |

---

# Other Excellent resource
https://claude-cert-arch-guide.moisesprat.dev/domain2