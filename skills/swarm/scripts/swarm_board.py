#!/usr/bin/env python3
"""Deterministic CLI for managing a file-backed Gemini Desktop Swarm Board.

Maintains two files inside --dir:
  - state.json  : swarm goal, phase, channels, roster, workstreams, attention items
  - board.jsonl : append-only chronological message log with monotonic #seq IDs
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_MEMBER_STATES = {"working", "waiting", "blocked", "done", "retired"}
VALID_WS_STATES = {"queued", "active", "blocked", "review", "done", "failed"}
VALID_TAGS = {"brief", "checkpoint", "done", "review", "blocked", "decision", "stall", "info"}
VALID_SEVERITIES = {"high", "med", "low"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_state(swarm_dir: Path) -> dict[str, Any]:
    state_path = swarm_dir / "state.json"
    if not state_path.exists():
        raise SystemExit(f"Error: swarm state not found at {state_path}. Run `init` first.")
    return json.loads(state_path.read_text(encoding="utf-8"))


def save_state(swarm_dir: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    atomic_write_json(swarm_dir / "state.json", state)


def load_board(swarm_dir: Path) -> list[dict[str, Any]]:
    board_path = swarm_dir / "board.jsonl"
    if not board_path.exists():
        return []
    entries: list[dict[str, Any]] = []
    for line in board_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    return entries


def append_post(
    swarm_dir: Path,
    state: dict[str, Any],
    sender: str,
    text: str,
    *,
    to: str = "all",
    channel: str = "main",
    tag: str = "info",
    refs: list[int] | None = None,
) -> dict[str, Any]:
    seq = int(state.get("last_seq", 0)) + 1
    entry = {
        "seq": seq,
        "ts": utc_now(),
        "channel": channel,
        "from": sender,
        "to": to,
        "tag": tag,
        "text": text,
        "refs": refs or [],
    }
    board_path = swarm_dir / "board.jsonl"
    with board_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    state["last_seq"] = seq
    if sender in state["members"]:
        state["members"][sender]["last_seq"] = seq
        state["members"][sender]["updated_at"] = entry["ts"]
    return entry


def cmd_init(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    swarm_dir.mkdir(parents=True, exist_ok=True)
    now = utc_now()
    channels = {"main": {"topic": "Cross-area decisions and final handoffs", "archived": False}}
    for ch in args.channel or []:
        if ch and ch != "main":
            channels[ch] = {"topic": f"{ch} workstream", "archived": False}

    state: dict[str, Any] = {
        "version": 1,
        "title": args.title,
        "goal": args.goal,
        "status": "active",
        "phase": {"label": args.phase or "Kickoff", "index": 1, "total": args.total_phases},
        "created_at": now,
        "updated_at": now,
        "last_seq": 0,
        "channels": channels,
        "members": {
            "coordinator": {
                "name": "coordinator",
                "role": "Swarm Coordinator",
                "state": "working",
                "channel": "main",
                "owns": ["orchestration", "integration"],
                "conversation_id": "",
                "note": "Initializing swarm",
                "last_seq": 0,
                "updated_at": now,
            }
        },
        "workstreams": {},
        "attention": [],
    }
    (swarm_dir / "board.jsonl").write_text("", encoding="utf-8")
    entry = append_post(
        swarm_dir,
        state,
        "coordinator",
        f"Swarm initialized: {args.title} | Goal: {args.goal}",
        to="all",
        channel="main",
        tag="decision",
    )
    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "dir": str(swarm_dir), "seq": entry["seq"]}, ensure_ascii=False))


def cmd_add_member(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    name = args.name.strip().lower()
    if name in ("all", ""):
        raise SystemExit("Error: invalid member name.")
    if args.state not in VALID_MEMBER_STATES:
        raise SystemExit(f"Error: state must be one of {sorted(VALID_MEMBER_STATES)}")

    channel = args.channel or "main"
    if channel not in state["channels"]:
        state["channels"][channel] = {"topic": f"{channel} workstream", "archived": False}

    now = utc_now()
    state["members"][name] = {
        "name": name,
        "role": args.role,
        "state": args.state,
        "channel": channel,
        "owns": args.owns or [],
        "conversation_id": args.conversation_id or "",
        "note": args.note or "Dispatched",
        "last_seq": 0,
        "updated_at": now,
    }

    if args.workstream:
        ws_id = args.workstream
        state["workstreams"][ws_id] = {
            "id": ws_id,
            "title": args.workstream_title or args.role,
            "channel": channel,
            "owners": [name],
            "state": "active",
            "note": args.note or "In progress",
            "refs": [],
        }

    seq = None
    if args.brief:
        entry = append_post(
            swarm_dir,
            state,
            "coordinator",
            args.brief,
            to=name,
            channel=channel,
            tag="brief",
        )
        seq = entry["seq"]
        if args.workstream and args.workstream in state["workstreams"]:
            state["workstreams"][args.workstream]["refs"].append(seq)

    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "member": name, "seq": seq}, ensure_ascii=False))


def cmd_update_member(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    name = args.name.strip().lower()
    if name not in state["members"]:
        raise SystemExit(f"Error: unknown member '{name}'")
    member = state["members"][name]
    if args.state:
        if args.state not in VALID_MEMBER_STATES:
            raise SystemExit(f"Error: state must be one of {sorted(VALID_MEMBER_STATES)}")
        member["state"] = args.state
    if args.note is not None:
        member["note"] = args.note
    if args.conversation_id is not None:
        member["conversation_id"] = args.conversation_id
    member["updated_at"] = utc_now()
    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "member": member}, ensure_ascii=False))


def cmd_post(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    if args.tag not in VALID_TAGS:
        raise SystemExit(f"Error: tag must be one of {sorted(VALID_TAGS)}")
    channel = args.channel or "main"
    if channel not in state["channels"]:
        state["channels"][channel] = {"topic": f"{channel} workstream", "archived": False}
    refs = [int(r) for r in (args.ref or [])]
    entry = append_post(
        swarm_dir,
        state,
        args.sender.strip().lower(),
        args.text,
        to=(args.to or "coordinator").strip().lower(),
        channel=channel,
        tag=args.tag,
        refs=refs,
    )
    if args.workstream and args.workstream in state["workstreams"]:
        ws = state["workstreams"][args.workstream]
        ws["refs"].append(entry["seq"])
        if args.ws_state:
            if args.ws_state not in VALID_WS_STATES:
                raise SystemExit(f"Error: ws_state must be one of {sorted(VALID_WS_STATES)}")
            ws["state"] = args.ws_state
        if args.ws_note:
            ws["note"] = args.ws_note

    if args.sender.strip().lower() == "coordinator" and args.tag == "done" and args.close_swarm:
        state["status"] = "done"
        state["phase"]["label"] = "Completed"
        state["phase"]["index"] = state["phase"]["total"]
        state["members"]["coordinator"]["state"] = "done"
        state["members"]["coordinator"]["note"] = "Swarm completed"

    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "entry": entry}, ensure_ascii=False))


def cmd_workstream(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    if args.state not in VALID_WS_STATES:
        raise SystemExit(f"Error: state must be one of {sorted(VALID_WS_STATES)}")
    existing = state["workstreams"].get(args.id, {})
    refs = list(existing.get("refs", []))
    for r in args.ref or []:
        if int(r) not in refs:
            refs.append(int(r))
    state["workstreams"][args.id] = {
        "id": args.id,
        "title": args.title or existing.get("title", args.id),
        "channel": args.channel or existing.get("channel", "main"),
        "owners": args.owner or existing.get("owners", []),
        "state": args.state,
        "note": args.note if args.note is not None else existing.get("note", ""),
        "refs": refs,
    }
    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "workstream": state["workstreams"][args.id]}, ensure_ascii=False))


def cmd_attention(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    if args.resolve:
        state["attention"] = [a for a in state["attention"] if a["id"] != args.id]
    else:
        if args.severity not in VALID_SEVERITIES:
            raise SystemExit(f"Error: severity must be one of {sorted(VALID_SEVERITIES)}")
        item = {
            "id": args.id,
            "severity": args.severity,
            "title": args.title,
            "why": args.why or "",
            "refs": [int(r) for r in (args.ref or [])],
            "updated_at": utc_now(),
        }
        state["attention"] = [a for a in state["attention"] if a["id"] != args.id] + [item]
    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "attention_count": len(state["attention"])}, ensure_ascii=False))


def cmd_phase(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    state["phase"]["label"] = args.label
    if args.index is not None:
        state["phase"]["index"] = args.index
    if args.total is not None:
        state["phase"]["total"] = args.total
    if args.status:
        state["status"] = args.status
    save_state(swarm_dir, state)
    print(json.dumps({"ok": True, "phase": state["phase"], "status": state["status"]}, ensure_ascii=False))


def cmd_summary(args: argparse.Namespace) -> None:
    swarm_dir = Path(args.dir).expanduser().resolve()
    state = load_state(swarm_dir)
    posts = load_board(swarm_dir)
    recent = [p for p in posts if p["seq"] > args.since]
    if args.limit > 0:
        recent = recent[-args.limit :]

    print(f"Swarm: {state['title']} [{state['status']}]")
    print(f"Goal : {state['goal']}")
    p = state["phase"]
    print(f"Phase: {p['label']} ({p['index']}/{p['total']}) | Head: #{state['last_seq']}")
    print("\nRoster:")
    for m in state["members"].values():
        owns = ", ".join(m.get("owns", [])) or "-"
        cid = f" ({m['conversation_id']})" if m.get("conversation_id") else ""
        print(f"  - {m['name']} [{m['state']}] role={m['role']} ch=#{m['channel']} owns={owns}{cid} | {m.get('note', '')}")

    if state["workstreams"]:
        print("\nWorkstreams:")
        for ws in state["workstreams"].values():
            refs = ",".join(f"#{r}" for r in ws.get("refs", []))
            print(f"  - {ws['id']} [{ws['state']}] {ws['title']} ({','.join(ws.get('owners', []))}) {refs} | {ws.get('note', '')}")

    if state["attention"]:
        print("\nOpen Attention:")
        for att in state["attention"]:
            refs = ",".join(f"#{r}" for r in att.get("refs", []))
            print(f"  - [{att['severity']}] {att['id']}: {att['title']} {refs} - {att.get('why', '')}")

    print(f"\nRecent Board Posts (showing {len(recent)} of {len(posts)}):")
    for post in recent:
        refs = f" refs={[f'#{r}' for r in post['refs']]}" if post.get("refs") else ""
        print(f"  #{post['seq']} [{post['channel']}] {post['from']} -> @{post['to']} [{post['tag']}]{refs}: {post['text']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage a Gemini Desktop Swarm Board.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize a new swarm directory.")
    p_init.add_argument("--dir", required=True)
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--goal", required=True)
    p_init.add_argument("--phase", default="Kickoff")
    p_init.add_argument("--total-phases", type=int, default=4)
    p_init.add_argument("--channel", action="append", help="Extra channel name (repeatable).")
    p_init.set_defaults(func=cmd_init)

    p_add = sub.add_parser("add-member", help="Register a worker and optionally post its brief.")
    p_add.add_argument("--dir", required=True)
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--role", required=True)
    p_add.add_argument("--state", default="working")
    p_add.add_argument("--channel", default="main")
    p_add.add_argument("--owns", action="append", help="Owned file/area (repeatable).")
    p_add.add_argument("--conversation-id", default="")
    p_add.add_argument("--note", default="Dispatched")
    p_add.add_argument("--brief", default="", help="Optional brief text to log on the board.")
    p_add.add_argument("--workstream", default="", help="Optional workstream ID to create.")
    p_add.add_argument("--workstream-title", default="")
    p_add.set_defaults(func=cmd_add_member)

    p_upd = sub.add_parser("update-member", help="Update a member's state, note, or conversation ID.")
    p_upd.add_argument("--dir", required=True)
    p_upd.add_argument("--name", required=True)
    p_upd.add_argument("--state", default="")
    p_upd.add_argument("--note", default=None)
    p_upd.add_argument("--conversation-id", default=None)
    p_upd.set_defaults(func=cmd_update_member)

    p_post = sub.add_parser("post", help="Append a message to the board.")
    p_post.add_argument("--dir", required=True)
    p_post.add_argument("--from", dest="sender", required=True)
    p_post.add_argument("--to", default="coordinator")
    p_post.add_argument("--channel", default="main")
    p_post.add_argument("--tag", default="info")
    p_post.add_argument("--text", required=True)
    p_post.add_argument("--ref", action="append", help="Referenced #seq number (repeatable).")
    p_post.add_argument("--workstream", default="")
    p_post.add_argument("--ws-state", default="")
    p_post.add_argument("--ws-note", default="")
    p_post.add_argument("--close-swarm", action="store_true")
    p_post.set_defaults(func=cmd_post)

    p_ws = sub.add_parser("workstream", help="Create or update a workstream.")
    p_ws.add_argument("--dir", required=True)
    p_ws.add_argument("--id", required=True)
    p_ws.add_argument("--title", default="")
    p_ws.add_argument("--channel", default="")
    p_ws.add_argument("--owner", action="append")
    p_ws.add_argument("--state", required=True)
    p_ws.add_argument("--note", default=None)
    p_ws.add_argument("--ref", action="append")
    p_ws.set_defaults(func=cmd_workstream)

    p_att = sub.add_parser("attention", help="Add or resolve an attention item.")
    p_att.add_argument("--dir", required=True)
    p_att.add_argument("--id", required=True)
    p_att.add_argument("--severity", default="med")
    p_att.add_argument("--title", default="")
    p_att.add_argument("--why", default="")
    p_att.add_argument("--ref", action="append")
    p_att.add_argument("--resolve", action="store_true")
    p_att.set_defaults(func=cmd_attention)

    p_phase = sub.add_parser("phase", help="Update swarm phase or status.")
    p_phase.add_argument("--dir", required=True)
    p_phase.add_argument("--label", required=True)
    p_phase.add_argument("--index", type=int, default=None)
    p_phase.add_argument("--total", type=int, default=None)
    p_phase.add_argument("--status", default="")
    p_phase.set_defaults(func=cmd_phase)

    p_sum = sub.add_parser("summary", help="Print a concise board summary (useful after compaction).")
    p_sum.add_argument("--dir", required=True)
    p_sum.add_argument("--since", type=int, default=0)
    p_sum.add_argument("--limit", type=int, default=20)
    p_sum.set_defaults(func=cmd_summary)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
