# Gemini Desktop Swarm (`swarm`)

**English** | [简体中文](./README.zh-CN.md)

Bring Google Antigravity's native `/swarm` multi-agent orchestration workflow to **Gemini Desktop** (macOS, Web, and Mobile Tasks), complete with parallel specialist subagents, a file-backed `#seq` message board, independent peer verification, and a live interactive HTML Swarm Board rendered directly in **Canvas**.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/board-graph-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/board-overview-light.png">
    <img src="docs/assets/board-overview-light.png" alt="Gemini Desktop Swarm Board — Overview and Graph Replay" width="100%">
  </picture>
</p>

<details>
<summary>Preview: Dark Mode Graph Replay &amp; Simplified Chinese UI (EN / 中文 live toggle)</summary>
<p align="center">
  <img src="docs/assets/board-graph-dark.png" alt="Swarm Board Graph Replay in Dark Mode" width="49%">
  <img src="docs/assets/board-zh-feed.png" alt="Swarm Board Feed in Simplified Chinese" width="49%">
</p>
</details>

## Why This Exists

Google Antigravity's built-in `/swarm` plugin relies on Antigravity-only engine tools (`swarm`, `post_message`, `read_board`, `swarm_wait`) and a local Node.js Sidecar UI (`swarm_board`), so it cannot be installed directly into Gemini Desktop.

**`swarm`** ports the full `/swarm` methodology onto Gemini Desktop's native primitives — **zero external dependencies, zero Node.js sidecars, and zero polling**:

| Antigravity `/swarm` | `swarm` on Gemini Desktop |
| --- | --- |
| `swarm add` named parallel workers | Native parallel **Subagents** with role-based naming (`parser`, `verifier`, `researcher`) and `send_message` steering |
| `post_message` / `read_board` / `#seq` | File-backed `state.json` + `board.jsonl` managed by `scripts/swarm_board.py` with monotonic `#seq` IDs, tags, and channels |
| `swarm_wait` zero-token sleep | Event-driven subagent wakeups (zero polling) with batch transcript reconciliation |
| Sidecar `swarm_board` live UI | Self-contained HTML dashboard (`scripts/render_board.py`) rendered in **Canvas**, faithfully replicating Antigravity's monochrome Hub UI (`Overview`, `Board`, `Members`, `Graph` with step replay, and `Raw` inspector) |
| `native_swarm_sizing` & coordination | High-concurrency sizing tiers (`Solo` / `Focused 2-3+1` / `Standard 5-8 + 1-2 Verifiers` / `Large 8-12+ + 2-3 Verifiers`) with Wave-1 fan-out and zero blocking scout phases |
| `workspace:"share"` isolation | Disjoint file ownership for Connected Folders + `git worktree` isolation for parallel repo builds |
| `swarm_narrator` / `swarm_monitor` | Zero-extra-token deterministic board scripts + context-compaction and stall recovery protocols |

## Repository Structure

```text
gemini-desktop-swarm/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── scripts/
│   └── package_skill.sh                # Packages skills/swarm into dist/swarm.zip
└── skills/
    └── swarm/                          # Self-contained Gemini Desktop Skill package
        ├── SKILL.md                    # Core Coordinator instructions & routing rules
        ├── references/
        │   ├── worker-briefs.md        # Cold-start brief templates (Author, Verifier, Researcher, Horse-Race, Synthesizer)
        │   └── board-protocol.md       # Board schema, #seq referencing, compaction & stall recovery
        └── scripts/
            ├── swarm_board.py          # Deterministic CLI for state.json & board.jsonl
            └── render_board.py         # Interactive HTML Swarm Board renderer for Canvas
```

## Installation

### Option 1: Upload to Gemini Desktop (Recommended)

1. Package the skill into a ZIP archive:

   ```bash
   ./scripts/package_skill.sh
   ```

2. Open Gemini Desktop → left sidebar **Customize** → **Skills** → **Create** → **Upload**.
3. Upload `dist/swarm.zip` (or the `skills/swarm/` folder).

### Option 2: Direct Skill Import in Chat

Ask Gemini in Gemini Desktop to import and save `skills/swarm/` as a personal skill. Once active, trigger it anytime with `/swarm`.

## Usage Examples

- **Parallel multi-module engineering**
  > `/swarm Refactor the auth middleware, API router, and integration tests in parallel, with an independent verifier checking diffs and test results before merging.`
- **Multi-track research & fact verification**
  > `/swarm Research three Go QUIC libraries in parallel (performance, ecosystem, TLS 1.3 support), verify every figure with an independent verifier, and render the Swarm Board.`
- **Competitive "horse-racing" UI builds**
  > `/swarm Spin up 3 builders in parallel to prototype three distinct dashboard layouts (editorial minimal, data-dense, mobile-first), then compare trade-offs.`

## Canvas Swarm Board

`scripts/render_board.py` generates a single-file, zero-CDN interactive HTML board designed for Gemini Desktop's Canvas side panel (with automatic light/dark theme support):

- **Overview**: Goal card, `Needs attention` alert branch, live Workstreams list, and expandable progress ring.
- **Board**: Quiet chat-style message feed with `#seq` badges, `#channel` tabs, search, sender/tag dropdowns, and member filter chips.
- **Members**: Roster cards showing status dots (`working`, `waiting`, `blocked`, `done`, `retired`), roles, owned paths, and latest `#seq`.
- **Graph**: Interactive SVG handoff graph with step-by-step timeline scrubber, playback speed controls (`0.5×`–`4×`), and `Expand @all` toggle.
- **Raw**: Built-in `state.json` / `board.jsonl` inspector with one-click Copy.

## Local Smoke Test

```bash
TMP_SWARM=$(mktemp -d)
python3 skills/swarm/scripts/swarm_board.py init \
  --dir "$TMP_SWARM" --title "Demo Swarm" --goal "Verify board CLI and Canvas renderer" \
  --channel backend --channel qa

python3 skills/swarm/scripts/swarm_board.py add-member \
  --dir "$TMP_SWARM" --name parser --role "Parser Author" --channel backend \
  --owns src/parser.py --workstream ws-parser --brief "Implement parser slice and pass unit tests."

python3 skills/swarm/scripts/swarm_board.py post \
  --dir "$TMP_SWARM" --from parser --to coordinator --channel backend --tag done \
  --workstream ws-parser --ws-state done --text "Implemented parser; 12/12 tests passed."

python3 skills/swarm/scripts/render_board.py \
  --dir "$TMP_SWARM" --out "$TMP_SWARM/swarm_board.html"

open "$TMP_SWARM/swarm_board.html"
```

## Related Projects

- **[Pebble Bot](https://github.com/jarvisluk/Pebble-Bot)** ([Homepage](https://jarvisluk.github.io/Pebble-Bot/)) — Local-first distributed multi-agent orchestrator across macOS, iOS, Android, and Web over a Pure-Go QUIC mesh, reusing your existing Claude Code, Codex, OpenCode, Antigravity, and 10 AI coding harnesses with zero duplicate billing.

## License

[MIT](./LICENSE)
