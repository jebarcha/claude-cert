# Claude Certified Architect (Foundations) — Study Notes

Complete exam preparation materials for the Claude Certified Architect certification. Each domain contains detailed study notes, practice questions, and hands-on build exercises.

**Exam weight:** 100 points | **Passing score:** 720/1000 | **Format:** Scenario-based multiple choice

---

## Domains Overview

This repository contains five domains covering all tested areas of agentic architecture, tool design, configuration, prompt engineering, and reliability.

| # | Domain | Weight | Status | Notes |
|---|--------|--------|--------|-------|
| 1 | **Agentic Architecture & Orchestration** | 27% | Complete ✓ | [Domain 1 README](domain1-agentic-architecture-and-orquestation/README.md) |
| 2 | **Tool Design & MCP Integration** | 18% | Complete ✓ | [Domain 2 README](domain2-tool-design-and-mpc-integration/README.md) |
| 3 | **Claude Code Configuration & Workflows** | 20% | Complete ✓ | [Domain 3 README](domain3-claudecode-config-and-workflows/README.md) |
| 4 | **Prompt Engineering & Structured Output** | 20% | Complete ✓ | [Domain 4 README](domain4-prompt-engineering-and-structure-output/README.md) |
| 5 | **Context Management & Reliability** | 15% | Complete ✓ | [Domain 5 README](domain5-context-management-and-reliability/README.md) |

---

## Quick Navigation

Each domain has its own `README.md` file with detailed notes:

### [Domain 1: Agentic Architecture & Orchestration](domain1-agentic-architecture-and-orquestation/README.md)
**27% of exam** — The foundation. Master loops, multi-agent orchestration, task decomposition.

**Key concepts:**
- Agentic loops and `stop_reason` termination
- Hub-and-spoke multi-agent architectures
- Coordinator responsibilities and subagent isolation
- Context passing with structured data
- Programmatic enforcement vs prompt-based guidance
- Agent SDK hooks (pre-execution and post-execution)
- Task decomposition strategies
- Session state and resumption

**Hands-on:** Multi-agent research system with web search and document analysis subagents, prerequisite gates, and PostToolUse normalization hooks.

**Practice exam:** 10/10

---

### [Domain 2: Tool Design & MCP Integration](domain2-tool-design-and-mpc-integration/README.md)
**18% of exam** — Tools are the language models read. Learn to design them right.

**Key concepts:**
- Tool interface design and misrouting fixes
- Structured error responses (transient, validation, business, permission)
- The distinction between access failure and valid empty results
- Tool distribution and `tool_choice` modes
- MCP server configuration (project vs personal scope)
- Environment variable expansion for credentials
- MCP resources vs tools
- Built-in tools: Grep, Glob, Read, Write, Edit
- Grep vs Glob distinction

**Hands-on:** MCP tool design lab with two tools demonstrating misrouting, then fixing descriptions. Tests all four error categories.

**Practice exam:** 6/7

---

### [Domain 3: Claude Code Configuration & Workflows](domain3-claudecode-config-and-workflows/README.md)
**20% of exam** — Configure Claude Code for consistent, team-wide, deterministic workflows.

**Key concepts:**
- CLAUDE.md hierarchy (user, project, directory levels)
- Custom slash commands and skills
- Path-specific rules with glob patterns
- Plan mode vs direct execution
- The Explore subagent for discovery isolation
- Iterative refinement techniques (examples over prose)
- CI/CD integration with the `-p` flag
- Session context inheritance

**Hands-on:** Build a complete `.claude/` structure with project-level CLAUDE.md, path-specific rules, commands, and skills.

**Practice exam:** 8/8

---

### [Domain 4: Prompt Engineering & Structured Output](domain4-prompt-engineering-and-structure-output/README.md)
**20% of exam** — The right technique for the right problem. Six task statements.

**Key concepts:**
- Explicit categorical criteria beat confidence language
- Few-shot prompting with reasoning
- Structured output via `tool_use` and JSON schemas
- Preventing hallucination (nullable fields, "unknown" enums)
- Validation-retry loops and their boundaries
- Batch API matching (cost vs latency tradeoff)
- Multi-instance review and the self-review blind spot
- Multi-pass architecture for consistent analysis

**Hands-on:** Invoice extraction pipeline with schema design, few-shot examples, validation-retry loops, and batch processing.

**Practice exam:** 8/8

---

### [Domain 5: Context Management & Reliability](domain5-context-management-and-reliability/README.md)
**15% of exam** — The glue. Makes other domains work at scale.

**Key concepts:**
- Context preservation and case facts blocks
- Progressive summarisation trap
- Escalation triggers (customer request, policy gaps, inability to progress)
- Sentiment-based escalation (unreliable)
- Structured error context (failure type, what attempted, partial results, alternatives)
- The two anti-patterns (silent suppression, workflow termination)
- Access failure vs valid empty result
- Codebase exploration and context degradation
- Scratchpad files and subagent delegation
- Confidence calibration (field-level, not document-level)
- Information provenance and claim-source mappings
- Conflict annotation (consumer decides, not arbitrary selection)

**Hands-on:** Multi-agent coordinator with two subagents demonstrating case facts preservation, structured error propagation, claim-source mappings, and conflict annotation. Two test scenarios: normal run and timeout simulation.

**Practice exam:** 6/6

---

## Study Strategy

### For Each Domain:
1. **Read the main notes** — all task statements, core concepts, exam traps
2. **Study the practice exam** — review your answer against the detailed explanations
3. **Run the build exercise** — hands-on confirms understanding
4. **Review the mental maps** — final summary for each domain

### Exam Focus Areas:
- **Domain 1 is highest weight (27%).** It cascades into all others. Nail this first.
- **Domains 2, 3, 4 are equal weight (18-20% each).** Master tool design, configuration, and prompt engineering in parallel.
- **Domain 5 is lowest weight (15%) but highest complexity.** Concepts here make Domains 1, 2, and 4 work at scale. Study after the others.

### Time Allocation:
- **Domain 1:** 2-3 hours (foundations + exercise)
- **Domain 2:** 1.5-2 hours (tool concepts are focused)
- **Domain 3:** 1-1.5 hours (configuration, hands-on is light)
- **Domain 4:** 2 hours (six task statements, one complex exercise)
- **Domain 5:** 2-2.5 hours (six concepts, dense capstone exercise)
- **Review:** 1 hour (mental maps, quick reference tables)

---

## Exam Mechanics

**Format:** Scenario-based multiple choice. Four options per question.

**Scoring:** Each correct answer = 1 point. Passing threshold = 720/1000 (72%).

**Question distribution (estimated):**
- Domain 1 (27%): ~27 questions
- Domain 2 (18%): ~18 questions
- Domain 3 (20%): ~20 questions
- Domain 4 (20%): ~20 questions
- Domain 5 (15%): ~15 questions

**Exam traps to memorise:**
- Using `response.content[0].type == "text"` to detect loop termination (wrong — use `stop_reason`)
- Prompt-based guidance for high-stakes enforcement (wrong — use programmatic gates)
- Sentiment-based escalation (wrong — customer must explicitly request human)
- Arbitrary selection between conflicting sources (wrong — annotate both)
- Single-pass review of large codebases (wrong — use per-file + integration pass)
- "Increase the context window" as a fix for context degradation (wrong — use architecture strategies)
- Retrying when information is genuinely absent (wrong — fix schema, not retry loop)

---

## Quick Reference Tables

### Error Categories (Domain 2)

| Category | Retryable | Agent action |
|----------|-----------|--------------|
| **Transient** | Yes | Retry automatically |
| **Validation** | Yes, after fixing | Correct and retry |
| **Business** | No | Stop, explain, offer alternative |
| **Permission** | No | Escalate or reroute |

### tool_choice Modes (Domain 4)

| Mode | Guarantees | Use when |
|------|-----------|----------|
| `"auto"` | Nothing — model decides | Default operation |
| `"any"` | A tool is called, model chooses | Guaranteed structured output needed |
| `{"type": "tool", "name": "X"}` | This specific tool is called | Mandatory first step |

### CLAUDE.md Hierarchy (Domain 3)

| Level | Location | Shared via git? | Who receives it? |
|-------|----------|-----------------|-----------------|
| User | `~/.claude/CLAUDE.md` | ❌ No | Only you |
| Project | `.claude/CLAUDE.md` | ✅ Yes | Everyone who clones |
| Directory | `src/module/CLAUDE.md` | ✅ Yes | When in that directory |

### Escalation Triggers (Domain 5)

| Trigger | Valid? | Correct response |
|---------|--------|-----------------|
| Customer explicitly requests human | ✅ Yes | Escalate immediately |
| Policy exception or gap | ✅ Yes | Escalate after documenting gap |
| Unable to make progress with available tools | ✅ Yes | Escalate with context |
| Customer is frustrated/angry | ❌ No | Acknowledge, attempt resolution |
| Model's self-reported confidence score | ❌ No | Use field-level calibration instead |

---

## Critical Distinctions (Exam Favorites)

| Distinction | Why it matters |
|---|---|
| `stop_reason` vs content type checking | `stop_reason` is machine signal; content type is ambiguous. Always use `stop_reason`. |
| Access failure vs valid empty result | Empty result IS an answer; access failure is a failure. Fix: check whether the tool reached the source. |
| Prompt-based guidance vs programmatic enforcement | Probabilistic vs deterministic. High-stakes (financial, security) always use programmatic. |
| Retry loop for absent data | Fabrication. Fix: schema (nullable fields), not retry loop. |
| Sentiment-based vs explicit escalation | Anger ≠ complexity. Only escalate on explicit request or policy gap. |
| Scratchpad files vs subagent delegation | Scratchpad solves memory problem. Subagents solve complexity problem. Use both. |
| Document-level vs field-level confidence | Document-level masks which specific fields are uncertain. Field-level enables surgical routing. |

---

## File Structure

```
.
├── README.md (this file)
├── domain1-agentic-architecture-and-orquestation/
│   ├── README.md                  # Agentic Architecture & Orchestration
│   ├── coordinator.py             # Hub-and-spoke orchestration
│   ├── subagents.py               # Isolated agentic loops
│   ├── hooks.py                   # PostToolUse normalization
│   └── main.py                    # Entry point
├── domain2-tool-design-and-mpc-integration/
│   ├── README.md                  # Tool Design & MCP Integration
│   ├── server_broken.py           # Misrouting demonstration
│   └── server_fixed.py            # Corrected tool descriptions
├── domain3-claudecode-config-and-workflows/
│   ├── README.md                  # Claude Code Configuration & Workflows
│   └── .claude/
│       ├── CLAUDE.md              # Project-level config
│       ├── commands/              # Slash commands
│       ├── rules/                 # Path-specific rules
│       └── skills/                # Custom skills
├── domain4-prompt-engineering-and-structure-output/
│   ├── README.md                  # Prompt Engineering & Structured Output
│   ├── documents.py               # Sample invoices
│   ├── extractor.py               # Schema + few-shot + validation-retry
│   ├── batch_processor.py         # Batch API integration
│   └── main.py                    # Entry point
├── domain5-context-management-and-reliability/
│   ├── README.md                  # Context Management & Reliability
│   ├── case_facts.py              # Persistent case facts block
│   ├── subagent_a.py              # Research with structured errors
│   ├── subagent_b.py              # Analysis with conflict annotation
│   ├── coordinator.py             # Orchestration without silent suppression
│   └── run.py                     # Tests: normal + timeout
└── venv/                          # Python virtual environment
```

---

## Getting Started

### Prerequisites
- Python 3.8+
- `anthropic` SDK (`pip install anthropic`)
- Valid `ANTHROPIC_API_KEY` environment variable
- Windows 11 (PowerShell) or Mac/Linux (bash)

### Clone and Set Up
```bash
# Clone the repository
git clone <repo-url>
cd claude-cert

# Create virtual environment
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install anthropic python-dotenv
```

### Run a Build Exercise
```bash
# Domain 1 multi-agent system
cd domain1-agentic-architecture-and-orquestation
python main.py

# Domain 4 invoice pipeline
cd domain4-prompt-engineering-and-structure-output
python main.py

# Domain 5 capstone
cd domain5-context-management-and-reliability
python run.py
```

---

## Key Insights from All Five Domains

1. **Architecture matters more than capacity.** A well-architected system with limited context beats a large context window with poor design. (Domain 5)

2. **Determinism is worth engineering for.** High-stakes decisions (refunds, deletions, compliance) must use programmatic enforcement, not prompts. (Domain 1)

3. **Claude reads your tool descriptions, not your function names.** Poor descriptions break selection reliability. (Domain 2)

4. **Instructions are not the first lever.** When output is inconsistent, examples fix it faster than better instructions. (Domain 4)

5. **Isolation scales reliability.** Subagents with fresh context outperform one big agent. (Domain 1, 5)

6. **Attribution lives in the data, not the prose.** Structured claim-source mappings survive summarisation; prose attributions do not. (Domain 5)

---

## Practice Exam Summary

| Domain | Practice score | Notes |
|--------|---|---|
| Domain 1 | 10/10 ✓ | All concepts solid |
| Domain 2 | 6/7 | One recovery on error handling nuance |
| Domain 3 | 8/8 ✓ | Exam ready |
| Domain 4 | 8/8 ✓ | Exam ready |
| Domain 5 | 6/6 ✓ | Exam ready |

**Overall:** 38/39 (97%) — Exam ready.

---

## Revision Checklist

Before the exam:

- [ ] Review mental map summaries from all five domains
- [ ] Memorise the critical distinctions table above
- [ ] Revisit Domain 1 — highest weight, highest impact
- [ ] Run all five build exercises once more
- [ ] Reread the practice exam answers, especially any you got wrong
- [ ] Note the exact YAML syntax for path-specific rules (Domain 3)
- [ ] Confirm you can distinguish sentiment-based vs explicit escalation (Domain 5)
- [ ] Review the error categories and what each signals (Domain 2)

---

## Support

For questions about specific domains or concepts, refer to the detailed README in each domain folder. Each contains:
- All task statement notes
- Practice exam questions with detailed explanations
- Common traps and how to avoid them
- Hands-on build exercises with step-by-step setup

---

**Status:** Complete. Ready for exam.

*Last updated: 2026-05-06*
