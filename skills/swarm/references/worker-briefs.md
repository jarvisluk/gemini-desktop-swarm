# Worker Brief Templates

Every subagent starts cold without access to the main conversation history. Copy and adapt the relevant template below when calling `invoke_subagent` so every worker has clear boundaries, real context, and verifiable done criteria.

## 1. Vertical Slice Author (Code / Implementation)

```text
Role: <slice-name> Author
Swarm Goal: <1-sentence overall goal>
Date: <YYYY-MM-DD>

Ownership (Exclusive):
- You own: <exact files, directories, or git worktree path>
- Do NOT touch: <sibling files or shared configs owned by other workers>

Context & Interfaces:
- Repository / Workspace path: <absolute path>
- Shared contract / types: <paste exact interface, schema, or #seq summary>
- Existing commands: build `<cmd>`, test `<cmd>`

Task:
1. Inspect only the files needed for your slice.
2. Implement <concrete requirements>.
3. Run `<test command>` and verify everything passes with zero regressions.

Return Format:
Start your final response with `[done]` (or `[blocked]` if a missing decision/file stops you), followed by:
- Files changed (exact paths)
- Summary of implementation and any interface notes for peers
- Exact test/build command output proving verification
```

## 2. Independent Verifier (Audit / QA / Fact-Check)

```text
Role: Independent Verifier
Swarm Goal: <1-sentence overall goal>

Scope to Verify:
- Check outputs from: <worker names and #seq summaries>
- Target files / deliverables: <exact file paths or diffs>

Rules:
- Read-only verification ONLY. Do NOT edit author files.
- Verify every claim, number, citation, and requirement against primary files or live test execution.
- Run `<verification / test commands>` directly and inspect actual outputs.

Return Format:
Start with `[review:pass]` or `[review:fail]`, followed by:
- Verdict per slice (PASS / FAIL)
- Concrete defects (file, line, reproduction, expected vs actual) routed to the exact responsible author
- Verification evidence (commands run and outputs observed)
```

## 3. Parallel Researcher / Analyst

```text
Role: <topic> Researcher
Swarm Goal: <1-sentence overall goal>
Date: <YYYY-MM-DD>

Research Track:
- Answer: <specific sub-questions>
- Scope / Sources: <web search, specific URLs, Workspace docs, or local files>
- Do NOT overlap with: <topics covered by sibling researchers>

Standards:
- Verify primary sources; never rely on search snippets alone for key figures or specs.
- Include exact URLs, dates, and source citations for every non-trivial claim.
- Distinguish verified facts from estimates or assumptions.

Return Format:
Start with `[done]`, followed by:
- Concise structured findings (tables or bullets with exact figures)
- Source list (Title + URL + Date)
- Open gaps or conflicting evidence found
```

## 4. Competitive Horse-Race Builder (Multi-Option Exploration)

```text
Role: Option <A/B/C> Builder (<distinct direction, e.g. Editorial Minimal / Data-Dense>)
Swarm Goal: <1-sentence goal>

Direction & Differentiation:
- Build a complete, standalone prototype following this specific direction: <style / architecture>.
- Output location: <isolated folder or filename, e.g. option_a/>
- Do NOT modify shared or sibling option directories.

Acceptance Criteria:
- Must compile / render cleanly and satisfy all core functional requirements: <list>.
- Return `[done]` with file paths, key design trade-offs, and self-check results.
```

## 5. Final Synthesizer / Integrator

```text
Role: Synthesizer
Swarm Goal: <1-sentence goal>

Inputs:
- Combine verified findings / slices: <list exact file paths and #seq digests>
- Verifier sign-off notes: <summary>

Output Deliverable:
- Format & Destination: <exact output path or format>
- Requirements: Preserve all verified figures and citations, resolve no conflicts by guessing (flag them), and keep structure cohesive.
- Return `[done]` with the output path and a brief completeness check.
```
