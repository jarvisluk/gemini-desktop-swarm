# Swarm Board Protocol & Recovery

This protocol defines the file-backed state that keeps a Gemini Desktop swarm structured, inspectable, and resilient across long runs and context compaction.

## Directory Layout

Store each swarm run in its own isolated directory (`$SWARM_DIR`):

- Cloud VM sandbox tasks: `/working_dir/<conversation_id>/artifacts/file_generation/ttl=63d/intermediate/swarm_<slug>/`
- Local connected repository tasks: `<repo>/.swarm/<slug>/` (make sure `.swarm/` is ignored in `.gitignore`)

Files inside `$SWARM_DIR`:

- `state.json`: Swarm metadata, goal, phase, channels, roster (with conversation IDs, ownership, and live states), workstreams, and open attention items.
- `board.jsonl`: Append-only chronological log of every brief, checkpoint, handoff, review, decision, and completion post, each with a monotonic `#seq` integer.

## Member States

Keep member states strictly within this closed set:

- `working`: Subagent is currently running in the background.
- `waiting`: Subagent finished its last turn and is idle/reusable via `send_message`.
- `blocked`: Subagent hit a blocker, missing input, or user confirmation card.
- `done`: Subagent completed all assigned work and passed verification.
- `retired`: Subagent was replaced or no longer needed.

## Post Tags

Prefix meaningful board events with structured tags so both the Coordinator and Canvas Dashboard can filter and highlight them:

- `brief`: Initial or follow-up task assignment.
- `checkpoint`: Runnable milestone or intermediate progress update.
- `done`: Completed slice with verification evidence.
- `review`: Verifier pass/fail report.
- `blocked`: Missing info, failed dependency, or error needing Coordinator action.
- `decision`: Coordinator or user decision affecting multiple slices.
- `stall`: Recovery action taken when a worker stalled or looped.

## Referencing by `#seq`

Every board entry receives a sequential ID (`#1`, `#2`, `#3`, ...).

- Reference earlier posts by `#seq` in board messages and Canvas cards instead of duplicating long reports.
- When relaying information to a subagent (which cannot read the main chat), include the `#seq` ID plus the exact distilled facts or file path it needs.

## Channels

For small swarms (1 to 4 workers), keep everything in `main`.

For larger swarms (5+ workers or 2+ independent workstreams), create named channels (e.g., `backend`, `frontend`, `research`, `qa`) so `main` stays clean for top-level goals, cross-area decisions, and final delivery.

## Compaction & Stall Recovery

### Recovering After Context Compaction

If conversation history is compacted mid-swarm:

1. Run `python3 scripts/swarm_board.py summary --dir "$SWARM_DIR"` to restore the current goal, roster, workstreams, and recent `#seq` posts.
2. Call `conversations:list(only_return_subagents=true)` to reconcile live subagent statuses against `state.json`.
3. Resume the coordination loop without re-doing completed work.

### Detecting and Breaking Stalls

A swarm is stalled when every worker is `waiting` or `blocked`, nobody is `working`, and the goal is not `done`.

1. Inspect the latest `#seq` posts and unread subagent transcripts.
2. If a worker missed an instruction or looped, send one concise corrective `send_message` referencing the exact requirement.
3. If a worker is stuck on a user confirmation card, notify the user clearly rather than spawning a duplicate worker.
4. If a worker repeatedly fails, mark it `retired` and spawn a fresh worker with a narrower, sharper brief.
