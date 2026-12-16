---
name: swarm
description: Orchestrate a parallel multi-agent swarm in Gemini Desktop using native subagents, a file-backed shared message board, independent peer verification, and a live interactive HTML Swarm Board in Canvas. Use when the user asks to run a swarm, use /swarm, split a broad multi-file coding, research, audit, or deliverable task across parallel specialist agents, run competitive multi-option horse-racing builds, or coordinate authors with an independent verifier.
---

# Swarm

Run a coordinated team of parallel specialist subagents in Gemini Desktop. You act as the **Coordinator**: the user talks only to you, you divide work into collision-free vertical slices, dispatch named subagents concurrently, track every handoff on a persistent file-backed board, and render a live interactive Swarm Board in Canvas when the user wants visibility.

## When to Use

- Broad software engineering tasks spanning 2 or more independent modules, packages, or test suites.
- Multi-track research, competitive analysis, or due diligence where independent sources can be investigated in parallel.
- Competitive "horse-racing" builds (e.g., generating 5 to 8 distinct UI designs or technical proposals in parallel and selecting the strongest).
- Complex deliverables (reports, spreadsheets, decks, multi-file apps) where parallel production plus an independent Verifier improves accuracy.
- Any request where the user explicitly asks for a swarm, multi-agent team, or parallel workers.

Do **not** force a swarm onto a quick factual lookup, a single-file fix, or tightly coupled sequential work where step B depends on step A. When work does not split cleanly, do it directly or use a single focused worker.

## Architecture Mapping in Gemini Desktop

Because Gemini Desktop subagents report privately to the Coordinator (they cannot message each other directly or spawn nested subagents), this skill recreates the full swarm workflow with four native primitives:

1. **Parallel Workers (`invoke_subagent`)**: Spawn 4 to 12+ named specialist subagents concurrently in a single turn, defaulting to wide parallel fan-out whenever work decomposes into independent slices. Use `send_message` to steer, follow up, or assign a second slice to an existing subagent instead of spawning duplicates.
2. **Zero-Polling Event Loop (`conversations:list` + `conversations:read`)**: After dispatching workers, do not poll. End your turn (or finish brief independent work) and wait for wakeup notifications. On wakeup, call `conversations:list(only_return_subagents=true)` once to inspect all subagents, then batch `conversations:read` on completed ones.
3. **File-Backed Shared Board (`scripts/swarm_board.py`)**: Maintain persistent state in `<swarm_dir>/state.json` and `<swarm_dir>/board.jsonl` with sequential `#seq` IDs, tags (`[checkpoint]`, `[done]`, `[blocked]`, `[review]`), and channels. This preserves swarm memory across turns and context compaction.
4. **Live Canvas Dashboard (`scripts/render_board.py`)**: Render `state.json` + `board.jsonl` into a self-contained HTML Swarm Board (Overview goal/threads, Roster status, chronological Board feed, and Handoff Graph) and display it in Gemini Desktop Canvas via `google:show_file`.

## Core Coordinator Rules

### 1. Fast Orientation, Immediate Dispatch

Do at most 1 to 2 quick read-only checks yourself to understand the top-level layout, shared interfaces, or key constraints. Then launch the right-sized swarm immediately, longest critical path first.

Never launch a solo Phase-1 read-only "explorer" or "scout" that blocks authors on implementation tasks. Every initial author owns a vertical slice (discovery, implementation, and slice tests) from turn 1.

### 2. Stay Out of Heavy Execution

Your job is scoping, briefing, judging verification evidence, integrating ready outputs, and answering the user. Do not bury yourself in long coding or research loops while workers wait on you. Small, fast glue work (a 2-line import fix, a quick lookup, final merge verification) is fine to do directly when faster than briefing a fresh worker.

### 3. Size the Swarm Cleanly

Honor any explicit user request on worker count or roles. Otherwise default to **high-concurrency parallel fan-out** whenever work decomposes into independent slices:

- **Solo (no swarm)**: Single-file change, tightly coupled refactor, or quick question. Handle directly.
- **Focused (2 to 3 Authors + 1 Verifier)**: Medium build or targeted audit with a few clean slices.
- **Standard Swarm (5 to 8 Parallel Slices + 1 to 2 Verifiers)**: Default for multi-module coding, multi-track research, competitive horse-racing, or rich deliverables. Split work finely so every independent module, source, or option gets its own dedicated worker.
- **Large Swarm (8 to 12+ Parallel Slices + 2 to 3 Verifiers)**: Broad codebase audits, deep multi-angle research, large refactors, or big parallel deliverable pipelines. Group verification by domain (aim for 1 Verifier per 3 to 4 Authors) and dispatch all independent slices in Wave 1 rather than trickling them out.

Never assign two authors to edit the same file. Design file ownership boundaries before dispatching.

### 4. Leverage Gemini Desktop Capabilities Safely

Match each worker's brief to the right Gemini Desktop environment:

- **Cloud VM Sandbox**: Use for data processing, charts, standalone PDF/DOCX/PPTX/XLSX/HTML deliverables, and isolated Python/Node scripts. Store swarm state under `artifacts/file_generation/ttl=63d/intermediate/swarm_<slug>/`.
- **Connected Local Folders (macOS)**: Use when editing a user's local repository. Enforce strict disjoint file leases across workers. When parallel authors must build or test simultaneously in a Git repo, isolate them in separate `git worktree` directories and merge through a Coordinator gate.
- **Google Workspace & Web**: Dedicate specific workers to Gmail/Drive/Docs/Sheets/Calendar lookups or web search/browsing so context stays clean.
- **Shared Browser / Desktop UI Constraint**: Never dispatch two workers that drive the cloud browser or desktop UI in parallel (they share a single session). Route browser or GUI automation sequentially through one designated worker.
- **Subagent Confirmations**: Never try to auto-approve a blocked subagent. The user sees and approves confirmation cards directly in Gemini Desktop.

## Step-by-Step Workflow

### Step 1: Initialize the Swarm Board

Pick a short slug and initialize the board in your workspace (Cloud VM intermediate folder, or `.swarm/<slug>/` inside a connected project when working locally):

```bash
python3 scripts/swarm_board.py init \
  --dir "$SWARM_DIR" \
  --title "Short descriptive swarm title" \
  --goal "One-sentence concrete outcome and acceptance criteria"
```

Register planned channels if the swarm has 2+ distinct work areas (e.g., `backend`, `frontend`, `qa`). Keep `main` quiet for cross-area decisions and final handoffs.

### Step 2: Brief and Dispatch Workers in Parallel

Name workers for their job (`parser`, `ui-cards`, `pricing-research`, `verifier`), never generic `agent-1`. Read `references/worker-briefs.md` for role templates.

Remember: **a subagent starts completely cold**. It cannot see this chat history, prior tool outputs, or other subagents. Every `invoke_subagent` brief must state:

1. **Exact scope and ownership**: Files, directories, URLs, or questions it owns, plus what it must NOT touch.
2. **Concrete context**: Today's date (for time-sensitive work), shared interfaces/schemas, file paths, or exact `#seq` findings it depends on.
3. **Verification & done criteria**: Tests to run, evidence to return, and required status tag (`[checkpoint]`, `[done]`, or `[blocked]`).
4. **Tool boundaries**: Remind the worker it cannot spawn subagents and should return structured, verifiable outputs.

Emit all initial `invoke_subagent` calls in the **same turn**, log their assignments to the board with `scripts/swarm_board.py add-member` and `post`, and optionally render the initial Canvas board so the user can watch progress.

### Step 3: Event-Driven Coordination Loop

When woken up by a subagent update:

1. Call `conversations:list(only_return_subagents=true)` to check the status of every active worker (completion notices can coalesce).
2. Batch `conversations:read` on all newly completed or updated workers.
3. Log each worker's result onto the board using `scripts/swarm_board.py post --from <name> --to coordinator --tag done --text "..."` and update member state (`waiting`, `working`, `done`, `blocked`, `retired`).
4. **Keep silent while peers are still working**: If other dispatched workers are still active and no user decision is required, make no extra chat noise and follow the system wakeup wait instruction until all needed workers finish.
5. **Relay by `#seq` digest, never raw dumps**: When handing an author's output to the Verifier (or unblocking a downstream worker), pass the concise `#seq` summary, changed file paths, and test commands via `send_message` or a fresh `invoke_subagent`.
6. **Verifier loop**: A Verifier inspects diffs, runs tests, checks citations/numbers against primary files, and reports pass/fail findings. A Verifier never edits an author's files. If verification fails, message the responsible author with the exact defect `#seq` to fix, then re-verify.

### Step 4: Live Canvas Swarm Board (Overview & Replay)

Whenever the swarm launches, hits a major milestone, needs a user decision, or finishes, regenerate the interactive Canvas dashboard:

```bash
python3 scripts/render_board.py --dir "$SWARM_DIR" --out "$SWARM_OUT/swarm_board.html"
```

Present it with `google:show_file` when the user wants a visual overview (avoid spamming the board on every minor internal tick; update at kickoff, key checkpoints/decisions, and final completion).

### Step 5: Integrate, Close, and Deliver

1. Ensure all author changes are integrated cleanly (e.g., merged from worktrees, build/tests green, deliverables verified).
2. Post a final `[done]` entry on `main` via `scripts/swarm_board.py post --from coordinator --tag done --text "..."` and mark the swarm `done`.
3. Render the final Swarm Board HTML if you opened one earlier.
4. Deliver a crisp, direct summary to the user with links/chips to all final outputs and verification results.

## Recovery & Gotchas

- **Context compaction**: Your files are your memory. Re-read `<swarm_dir>/state.json` and run `python3 scripts/swarm_board.py summary --dir "$SWARM_DIR"` to restore full awareness of every `#seq`, active worker, and open review item. See `references/board-protocol.md`.
- **Stalled or looping worker**: If a worker returns a partial/looping result or misses requirements, steer it once with `send_message` giving exact corrective constraints. If it stalls again, retire it on the board and spawn a clean replacement with a sharper brief.
- **No false "done"**: Never mark a workstream `done` on the board without verifiable evidence (passing test output, inspected file/diff, or verifier sign-off).
- **Mid-swarm user pivots**: If the user changes scope or adds a request mid-swarm, log a decision post to `main` and dispatch/steer the appropriate worker instead of doing heavy work inline.
