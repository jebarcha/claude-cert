# Domain 3: Claude Code Configuration & Workflows
### Claude Certified Architect (Foundations) — Study Notes
**Worth 20% of total exam score**

---

> These notes cover all 6 task statements with your answers, corrections, and the hands-on build exercise.

---

## Task Statement 3.1: CLAUDE.md Hierarchy

### The Three Levels

| Level | Location | Shared via Git? | Who gets it? |
|---|---|---|---|
| User-level | `~/.claude/CLAUDE.md` | ❌ Never | Only you, on your machine |
| Project-level | `.claude/CLAUDE.md` or root `CLAUDE.md` | ✅ Yes | Everyone who clones the repo |
| Directory-level | `src/payments/CLAUDE.md` | ✅ Yes | When working in that specific directory |

**User-level** — personal preferences, never committed to git, new team members never receive these.

**Project-level** — team-wide standards: API naming conventions, testing requirements, architecture decisions. This is where shared standards belong.

**Directory-level** — module-specific rules that don't apply to the whole codebase.

---

### The Exam's Favourite Trap

> Developer A's Claude Code follows the team's API naming conventions perfectly. Developer B joined last week and gets inconsistent naming on the same repo. What is the root cause?

**Root cause:** The instructions are in Developer A's user-level config (`~/.claude/CLAUDE.md`), not in the project-level config (`.claude/CLAUDE.md`). Developer B cloned the repo and received nothing.

**Fix:** Move the instructions to `.claude/CLAUDE.md` so they are version-controlled and shared.

---

### Modular Organisation

**@import syntax** — keeps CLAUDE.md lean, imports topic-specific files:
```markdown
@import .claude/rules/testing.md
@import .claude/rules/api-conventions.md
```

**`.claude/rules/` directory** — organise rules by topic:
```
.claude/
  rules/
    testing.md
    api-conventions.md
    deployment.md
```

---

### Debugging: /memory Command

Use `/memory` to see exactly which memory files are loaded in the current session. If an expected file is missing, that is your root cause for inconsistent behaviour.

---

### Your Answers — 3.1

**Q1. Your team has a rule: all API endpoints must be prefixed with `/v2/`. Where does this rule belong?**

> ✅ **Your answer:** This rule belongs at the project repository level (`.claude/CLAUDE.md`).
>
> **Correct.** It needs to be version-controlled so every developer receives it automatically when they clone the repo.

---

**Q2. A developer runs `/memory` and notices `.claude/rules/api-conventions.md` is not listed. What does that tell you?**

> ✅ **Your answer:** That tells me why it is failing to apply those rules, and we should check it is imported in our CLAUDE.md.
>
> **Correct.** You identified both the symptom (file not loaded) and the fix (check the @import statement). That is the full diagnostic chain.

---

## Task Statement 3.2: Custom Slash Commands and Skills

### Directory Structure

| Location | Scope | Shared? |
|---|---|---|
| `.claude/commands/` | Project-scoped | ✅ Via version control |
| `~/.claude/commands/` | Personal | ❌ Never |
| `.claude/skills/name/SKILL.md` | Project-scoped skill | ✅ Via version control |
| `~/.claude/skills/name/SKILL.md` | Personal skill variant | ❌ Never |

---

### Skill Frontmatter Options

```yaml
---
context: fork
allowed-tools: [read, search]
argument-hint: "Enter the module name to analyse"
---
```

**`context: fork`** — runs the skill in an isolated sub-agent context. Verbose output stays contained. Main conversation stays clean. Use for codebase analysis, brainstorming, anything noisy.

**`allowed-tools`** — restricts which tools the skill can use. Prevents destructive actions. A read-only analysis skill should not be able to write files.

**`argument-hint`** — prompts the developer for required parameters when the skill is invoked without arguments. Prevents silent failures.

---

### The Critical Distinction

| | Skills | CLAUDE.md |
|---|---|---|
| **When active** | On-demand, when invoked | Always loaded, every session |
| **Purpose** | Task-specific workflows | Universal standards |
| **Example** | "Run a security audit on this module" | "All functions must have JSDoc comments" |

**Trap:** Putting task-specific procedures in CLAUDE.md wastes tokens every session. Putting universal standards in a skill means they only apply when someone remembers to invoke it.

---

### Your Answers — 3.2

**Q3. A team wants a `/standup` command available to every developer automatically. Where does the command file go?**

> ✅ **Your answer:** The command should go at the project repository level (`.claude/commands/standup.md`).
>
> **Correct.**

---

**Q4. A developer creates a skill that analyses the entire codebase for security vulnerabilities and produces hundreds of lines of output. What frontmatter option should they set?**

> ✅ **Your answer:** The frontmatter option useful in this case is `context: fork` so it runs in a separate sub-agent with the verbose info contained.
>
> **Correct.** Note the exact YAML key is `context: fork` — the exam will show you YAML snippets and test the syntax precisely.

---

**Q5. What is the difference between putting a coding standard in CLAUDE.md versus putting it in a skill?**

> ✅ **Your answer:** Putting a coding standard in CLAUDE.md will be loaded and available throughout all the project. A skill is invoked when required.
>
> **Correct.** Always-loaded versus on-demand. That is the core distinction.

---

## Task Statement 3.3: Path-Specific Rules

### How They Work

Files live in `.claude/rules/` with YAML frontmatter specifying which file paths trigger them:

```yaml
---
paths: ["**/*.test.tsx"]
---

# Test Conventions

Use the AAA pattern: Arrange, Act, Assert.
Mock all external dependencies at the module boundary.
```

The rule loads **only** when Claude Code is editing a file matching the glob pattern. When editing `payment.service.ts`, these rules are invisible. When editing `payment.service.test.tsx`, they load automatically.

---

### Key Advantage Over Directory-Level CLAUDE.md

**Directory-level CLAUDE.md** applies to files in that one directory only. For test files spread across 50 directories, you need 50 files.

**Path-specific rules with globs** match files spread across the entire codebase. One file catches every `*.test.tsx` regardless of where it lives.

---

### Token Efficiency

Path-scoped rules only load when editing matching files. Instructions that are not relevant to the current file never enter the context window. Root `CLAUDE.md` loads everything every session, relevant or not.

---

### Glob Pattern Precision — Critical Exam Trap

| Pattern | What it catches |
|---|---|
| `**/*.tf` | All `.tf` files anywhere in the codebase ✅ |
| `terraform/**/*` | Only files under the `terraform/` directory ⚠️ |

Use extension-based globs (`**/*.tf`) when files are scattered across multiple directories. Use directory-based globs (`terraform/**/*`) only when everything lives under one root folder.

---

### Your Answers — 3.3

**Q6. Write the YAML frontmatter for a Terraform rule that applies to all `.tf` files scattered across multiple directories.**

> ⚠️ **Your answer:** `terraform/**/*`
>
> **Partially correct — but wrong glob pattern.** Your pattern only catches files under the `terraform/` directory. Since the Terraform files are also in `modules/` and `environments/`, the correct pattern is:
>
> ```yaml
> ---
> paths: ["**/*.tf"]
> ---
> ```
>
> Extension-based globs beat directory-based globs when files are scattered. Memorise this distinction — the exam will put both options in front of you.

---

**Q7. A developer argues: "We can just put all conventions in root CLAUDE.md — it's simpler." What are the two concrete downsides?**

> ✅ **Your answer:** We will have a very large CLAUDE.md and it will not be organised. Path-specific rules save tokens — for example, rules for tests, Terraform, and other configurations only load when relevant.
>
> **Correct.** The two downsides are: (1) maintainability — one massive file becomes hard to manage, and (2) token inefficiency — all rules load every session regardless of relevance.

---

## Task Statement 3.4: Plan Mode vs Direct Execution

### Decision Framework

**Use Plan Mode when:**
- Large-scale changes touching many files
- Multiple valid approaches exist (need to evaluate before committing)
- Architectural decisions required
- Blast radius is unknown
- Unfamiliar codebase

**Use Direct Execution when:**
- Scope is clear and limited
- Single file or single function
- The correct approach is already known
- Stack trace points to a specific line

**Use Combination (Plan then Execute) when:**
- Large task with partially understood scope
- You need to explore first, then implement confidently

---

### The Explore Subagent

Isolates verbose discovery output from the main conversation. Returns summaries only. Use during multi-phase tasks to prevent **context window exhaustion**. This exact phrase appears in exam questions.

---

### Your Answers — 3.4

**Q8. Restructure a monolith into microservices across a 200,000-line codebase.**

> ✅ **Your answer:** Plan mode.
>
> **Correct — and combination is also defensible.** For something this large you would plan the architecture, then execute in phases. If the exam offers "combination" as an option for large architectural changes, that answer is equally valid.

---

**Q9. Fix a null pointer exception — the stack trace points to line 47 of `user.service.ts`.**

> ✅ **Your answer:** Direct execution.
>
> **Correct.** Scope is clear, location is known, approach is obvious.

---

**Q10. Migrate from Winston to Pino logging library across 30 files, where the API differences are partially understood but the full blast radius is unknown.**

> ✅ **Your answer:** Combination — first plan, then execute.
>
> **Correct.** "Partially understood but full blast radius unknown" is the signal for plan first, then execute. That phrasing is practically a definition of when combination mode applies.

---

## Task Statement 3.5: Iterative Refinement

### Technique Hierarchy (in order of effectiveness)

**1. Concrete input/output examples**

Show 2–3 before/after examples instead of describing the transformation in prose:

```
Input:  getUserById(id)
Output: get_user_by_id(id)

Input:  fetchOrderHistory(userId, limit)
Output: fetch_order_history(user_id, limit)
```

The model generalises from examples more reliably than from descriptions. Descriptions are ambiguous. Examples are not. Use this first when Claude Code interprets your instructions inconsistently.

**2. Test-driven iteration**

Write failing tests first. Share the failures with Claude Code. Pass/fail output is unambiguous feedback — no interpretation required.

**3. Interview pattern**

Before implementing, ask Claude Code to ask you questions:
> "Before you write any code, ask me everything you need to know to do this correctly."

Surfaces considerations you would miss, especially in unfamiliar domains.

---

### Batching vs Sequencing Feedback

**Batch into one message** when fixes interact — changing one affects the others. Claude Code needs to reason about them holistically.

**Sequential iteration** when issues are independent — fixing one does not affect any other.

Getting this wrong wastes cycles. Sending interacting fixes one at a time means Claude Code solves the first, then has to re-solve it when the second correction changes the constraints.

---

### Your Answers — 3.5

**Q11. A developer has described a code transformation three times in prose. Each time Claude Code interprets it differently. What should they try?**

> ⚠️ **Your answer:** Send all changes together in batch into one message.
>
> **Incorrect — you described the batching technique from a different part of the lesson.** When Claude Code interprets a description differently each time, the fix is to switch from prose to **concrete input/output examples**. Show 2–3 before/after examples of the transformation. The model generalises from examples more reliably than from descriptions because examples eliminate ambiguity. There is nothing to misinterpret in an example.

---

**Q12. Claude Code produces a response with four issues. Two variable naming issues interact with each other. Two formatting issues are independent. How should the developer send corrections?**

> ⚠️ **Your answer:** Give a few examples so Claude interprets a pattern.
>
> **Incorrect — this question is testing batching vs sequencing, not the examples technique.** The correct answer is:
> - **Batch the two naming issues** into a single message — they interact, so Claude Code must reason about both simultaneously
> - **Send the formatting issues sequentially** — they are independent, no risk of interference
>
> The key signal in any exam question on this topic: the word "interact" or any description of one fix affecting another. That is your trigger for batching.

---

## Task Statement 3.6: CI/CD Integration

### The -p Flag

```bash
claude -p "Review this PR for security vulnerabilities"
```

Runs Claude Code in non-interactive (print) mode. **Without `-p`, the CI job hangs indefinitely waiting for input.** This is the most commonly tested fact in this task statement. Memorise it.

---

### Structured CI Output

```bash
claude -p "Analyse this PR" --output-format json
```

Produces machine-parseable structured findings. Automated systems can post findings as inline PR comments.

---

### Session Context Isolation

The same Claude session that generated code is less effective at reviewing its own changes. It retains reasoning context that makes it less likely to question its decisions.

**Use an independent review instance** for code review — not the session that wrote the code.

---

### Incremental Review Context

When re-running reviews after new commits, include prior review findings in context and instruct Claude to report only new or still-unaddressed issues. This prevents duplicate comments that erode developer trust.

---

### CLAUDE.md for CI

Document testing standards, valuable test criteria, and available fixtures in CLAUDE.md. CI-invoked Claude Code uses this to generate high-quality tests. Without it, test generation produces low-value boilerplate.

---

### CI Script Location

CI scripts live in `.github/workflows/` — the standard GitHub Actions location.

```yaml
# .github/workflows/claude-review.yml
name: Claude Code Review

on:
  pull_request:
    types: [opened, synchronize]

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run Claude Security Review
        run: claude -p "Review this PR for security vulnerabilities" --output-format json
```

Three things to notice:
1. `-p` flag — non-interactive mode, prevents the job hanging
2. `--output-format json` — structured output for automated processing
3. Triggers on `pull_request` — runs on every PR opened or updated

---
## Domain 3 Practice Exam
Q1. Your team stores API naming conventions in `~/.claude/CLAUDE.md` on the lead developer's machine. 
A new developer joins, clones the repo, and Claude Code ignores all naming conventions. What is the root cause?
- A) The new developer needs to reinstall Claude Code
- B) The conventions are in user-level config and are never shared via git
- C) The .claude/ directory was not committed to the repo
- D) The new developer needs to run /memory to load the conventions

Q2. A developer uses `/memory` and notices `.claude/rules/terraform.md` is not listed despite the file existing on disk. What is the most likely cause?
- A) Path-specific rule files cannot be verified with /memory
- B) The glob pattern in the frontmatter is incorrect
- C) The file is not imported via @import in the project CLAUDE.md
- D) The file must be in the root directory to be recognised

Q3. A team wants a `/security-check` command available to all developers automatically when they clone the repo. 
A developer also wants a personal `/my-security-check` with extra steps that should not affect teammates. Where does each file go?
- A) Both in .claude/commands/
- B) Both in ~/.claude/commands/
- C) Team command in ~/.claude/commands/, personal in .claude/commands/
- D) Team command in .claude/commands/, personal in ~/.claude/commands/

Q4. A codebase has Terraform files spread across `infrastructure/`, `modules/`, and `environments/` directories. 
The team wants Terraform conventions to apply whenever any .tf file is edited. Which frontmatter is correct?
- A) paths: ["terraform/**/*"]
- B) paths: ["**/*.tf"]
- C) paths: ["infrastructure/**/*", "modules/**/*", "environments/**/*"]
- D) paths: ["*.tf"]

Q5. A developer needs to migrate an authentication library across a large codebase. 
The new library has a different API and the full number of affected files is unknown. What is the correct approach?
- A) Direct execution — library migrations follow a standard pattern
- B) Plan mode only — map every affected file before touching anything
- C) Plan mode to understand the full scope, then direct execution to implement
- D) Use the Explore subagent to generate a file list, then skip planning

Q6.During a large refactoring task, a developer notices the main conversation context is filling up with hundreds of lines of codebase discovery output. 
What is the correct tool to address this?
- A) Start a new Claude Code session for each phase
- B) Switch to plan mode to reduce output verbosity
- C) Use `context: fork` in the project CLAUDE.md
- D) Use the Explore subagent to isolate discovery output and return only summaries

Q7. A developer has described a desired code transformation four times in prose. Each time Claude Code produces a different result. What should they do first?
- A) Batch all four previous descriptions into one message
- B) Use the interview pattern — have Claude Code ask clarifying questions
- C) Provide 2–3 concrete input/output examples of the transformation
- D) Write failing tests and share the output with Claude Code

Q8. A CI pipeline runs the following and hangs indefinitely every time:
```
claude "Analyse this PR for security issues"
```
What is the correct fix?
- A) Add a timeout flag to prevent indefinite waiting
- B) Move the step to run after merge rather than on pull request
- C) Add the -p flag to run Claude Code in non-interactive mode
- D) Add --output-format json to prevent Claude from waiting for input


---
## Domain 3 Practice Exam Results

| Q | Answer | Concept |
|---|---|---|
| 1 | B ✓ | CLAUDE.md hierarchy |
| 2 | C ✓ | Memory import configuration |
| 3 | D ✓ | Commands directory scoping |
| 4 | B ✓ | Path-specific rules |
| 5 | C ✓ | Plan vs direct execution |
| 6 | D ✓ | Subagent context isolation |
| 7 | C ✓ | Iterative refinement examples |
| 8 | C ✓ | CI/CD pipeline flags |

---

## Last-Minute Exam Checklist

Things most likely to cost marks if forgotten:

- **User-level config is never shared via git** — new team members do not get it
- **`context: fork`** — exact YAML key, keeps verbose skill output out of main conversation
- **`**/*.tf` beats `terraform/**/*`** — extension-based globs for scattered files
- **`/memory`** — debugging tool for inconsistent session behaviour
- **`-p` flag is mandatory for CI** — without it the job hangs
- **Examples beat prose** — for consistent code transformations, show 2–3 before/after examples
- **Plan mode** when blast radius is unknown; **direct execution** when scope is clear
- **Batch interacting fixes; sequence independent fixes**

---

## Hands-On Build Exercise

### Project Structure to Create

```
claude-code-practice/
├── .claude/
│   ├── CLAUDE.md                          ← project-level, version-controlled
│   ├── commands/
│   │   └── standup.md                     ← shared team command
│   ├── rules/
│   │   ├── testing.md                     ← paths: ["**/*.test.tsx"]
│   │   └── api-conventions.md             ← paths: ["src/api/**/*.ts"]
│   └── skills/
│       └── analyse-codebase/
│           └── SKILL.md                   ← context: fork
├── .github/
│   └── workflows/
│       └── claude-review.yml              ← CI script with -p flag
└── src/
    ├── payments/
    │   ├── CLAUDE.md                      ← directory-level, module-specific
    │   ├── payment.service.ts
    │   └── payment.service.test.tsx
    ├── auth/
    │   ├── auth.service.ts
    │   └── auth.service.test.tsx
    └── api/
        ├── users.ts
        └── orders.ts
```

**Personal files (home directory — never committed):**
```
~/.claude/
├── CLAUDE.md                              ← personal preferences
└── commands/
    └── my-debug.md                        ← personal command
```

---

### File Contents

#### `.claude/CLAUDE.md`
```markdown
# Project Standards

All API endpoints must be prefixed with /v2/.
All functions must have JSDoc comments.
Use TypeScript strict mode throughout.

@import .claude/rules/testing.md
@import .claude/rules/api-conventions.md
```

#### `src/payments/CLAUDE.md`
```markdown
# Payments Module

All payment amounts must be handled in minor units (pence/cents).
Never log card numbers or CVV values.
All payment functions must have error handling for network timeouts.
```

#### `.claude/rules/testing.md`
```yaml
---
paths: ["**/*.test.tsx"]
---

# Test Conventions

Use the AAA pattern: Arrange, Act, Assert.
Mock all external dependencies at the module boundary.
Test file names must match the source file they test.
Each test must have a descriptive name explaining what it verifies.
```

#### `.claude/rules/api-conventions.md`
```yaml
---
paths: ["src/api/**/*.ts"]
---

# API Conventions

All endpoints must be prefixed with /v2/.
All responses must follow the { data, error, meta } envelope structure.
Validate all input parameters before processing.
```

#### `.claude/commands/standup.md`
```markdown
# Daily Standup Generator

Review recent git commits and generate a standup summary with three sections:
- What was completed yesterday
- What is planned for today
- Any blockers or dependencies

Keep each section to bullet points, maximum three items each.
```

#### `.claude/skills/analyse-codebase/SKILL.md`
```yaml
---
context: fork
allowed-tools: [read, search]
argument-hint: "Enter the module name to analyse (e.g. payments, auth)"
---

# Codebase Analysis Skill

Analyse the specified module for:
- Unused exports
- Missing error handling
- Functions without JSDoc comments
- Circular dependencies

Produce a structured report with findings grouped by severity.
```

#### `.github/workflows/claude-review.yml`
```yaml
name: Claude Code Review

on:
  pull_request:
    types: [opened, synchronize]

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run Claude Security Review
        run: claude -p "Review this PR for security vulnerabilities" --output-format json
```

---

### Setup Commands

```bash
# Create project
mkdir claude-code-practice
cd claude-code-practice
git init

# Create directory structure
mkdir -p src/payments src/auth src/api
mkdir -p .claude/rules .claude/commands .claude/skills/analyse-codebase
mkdir -p .github/workflows

# Create placeholder source files
touch src/payments/payment.service.ts
touch src/payments/payment.service.test.tsx
touch src/auth/auth.service.ts
touch src/auth/auth.service.test.tsx
touch src/api/users.ts
touch src/api/orders.ts

# Verify structure
find . -not -path './.git/*' | sort

# Commit project files (personal ~/.claude files are NOT committed — that's the point)
git add .
git commit -m "Add Claude Code configuration for exam practice"
```

---

## Other Excellent resource
https://claude-cert-arch-guide.moisesprat.dev/domain3
