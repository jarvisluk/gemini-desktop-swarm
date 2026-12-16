#!/usr/bin/env python3
"""Render a Gemini Desktop Swarm Board (state.json + board.jsonl) into a
self-contained interactive HTML dashboard faithfully replicating the native
Antigravity Swarm Board UI (Overview, Board, Members, Graph, Raw) with
built-in English / Simplified Chinese i18n switching.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="__HTML_LANG__">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__ - Swarm</title>
<style>
  /* Replicates Antigravity native Swarm Board quiet monochrome Hub aesthetic */
  :root {
    color-scheme: light;
    --sw-bg: var(--background, #f7f7f8);
    --sw-card: var(--card, #ffffff);
    --sw-secondary: var(--secondary, #e6e7e9);
    --sw-muted: var(--muted, #eff0f1);
    --sw-fg: var(--foreground, #1d1f21);
    --sw-fg-2: var(--secondary-foreground, #3d4348);
    --sw-fg-muted: var(--muted-foreground, #5d676f);
    --sw-fg-faint: var(--placeholder, #9da5ab);
    --sw-border: var(--border, rgba(0, 0, 0, 0.08));
    --sw-card-border: var(--card-border, rgba(0, 0, 0, 0.1));
    --sw-primary: var(--primary, #007acc);
    --sw-primary-fg: var(--primary-foreground, #ffffff);
    --sw-error: var(--error, #cb3d3d);
    --sw-success: #63984f;
    --sw-warning: #bca136;
    --sw-hover: color-mix(in srgb, var(--sw-fg) 5%, transparent);
    --sw-press: color-mix(in srgb, var(--sw-fg) 9%, transparent);
    --sw-ring: color-mix(in srgb, var(--sw-primary) 70%, transparent);
    --sw-line: color-mix(in srgb, var(--sw-fg) 8%, transparent);
    --sw-fill: color-mix(in srgb, var(--sw-fg) 6%, transparent);
    --sw-field: color-mix(in srgb, var(--sw-fg) 4.5%, transparent);
    --sw-font: var(--font-family, "Google Sans Flex", "Google Sans", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif);
    --sw-mono: var(--editor-font-family, "Google Sans Code", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace);
    --text-2xs: 11px;
    --text-xs: 12px;
    --text-sm: 13px;
    --text-base: 14px;
    --r-sm: 4px;
    --r-md: 6px;
    --r-lg: 8px;
    --pad-x: 16px;
    --col: 760px;
    --inline: max(var(--pad-x), calc((100% - var(--col)) / 2));
  }
  @media (prefers-color-scheme: dark) {
    :root {
      color-scheme: dark;
      --sw-bg: var(--background, #151619);
      --sw-card: var(--card, #1d1f24);
      --sw-secondary: var(--secondary, #2a2d34);
      --sw-muted: var(--muted, #22252b);
      --sw-fg: var(--foreground, #eceef2);
      --sw-fg-2: var(--secondary-foreground, #c9ced6);
      --sw-fg-muted: var(--muted-foreground, #929aa6);
      --sw-fg-faint: var(--placeholder, #646c78);
      --sw-border: var(--border, rgba(255, 255, 255, 0.09));
      --sw-card-border: var(--card-border, rgba(255, 255, 255, 0.11));
      --sw-primary: var(--primary, #4da3ff);
      --sw-error: var(--error, #e05c5c);
      --sw-success: #7aae66;
      --sw-warning: #cab43e;
      --sw-hover: color-mix(in srgb, var(--sw-fg) 6%, transparent);
      --sw-press: color-mix(in srgb, var(--sw-fg) 11%, transparent);
      --sw-fill: color-mix(in srgb, var(--sw-fg) 8%, transparent);
      --sw-field: color-mix(in srgb, var(--sw-fg) 6.5%, transparent);
    }
  }

  * { box-sizing: border-box; }
  html { background: var(--sw-bg); }
  body {
    margin: 0;
    font-family: var(--sw-font);
    font-size: var(--text-base);
    line-height: 1.5;
    color: var(--sw-fg);
    background: var(--sw-bg);
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }
  .hidden { display: none !important; }
  .spacer { flex: 1 1 auto; }
  button, input, select { font: inherit; color: inherit; }
  button { cursor: pointer; }
  :focus { outline: none; }
  :focus-visible { outline: 2px solid var(--sw-ring); outline-offset: 1px; }
  code, pre { font-family: var(--sw-mono); }
  code {
    font-size: 0.9em;
    padding: 1px 4px;
    border-radius: var(--r-sm);
    background: var(--sw-fill);
  }
  .icon {
    width: 16px; height: 16px; flex: none;
    fill: none; stroke: currentColor; stroke-width: 1.5;
    stroke-linecap: round; stroke-linejoin: round;
  }
  .icon .fill { fill: currentColor; stroke: none; }

  /* Sticky Header & Underline Tabs */
  .header {
    position: sticky; top: 0; z-index: 10;
    background: var(--sw-bg);
    border-bottom: 1px solid var(--sw-line);
    padding: 14px var(--inline) 0;
    display: flex; flex-direction: column; gap: 2px;
  }
  .header-row { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .swarm-title {
    flex: 1 1 auto; min-width: 0; margin: 0;
    font-size: var(--text-base); font-weight: 600; line-height: 20px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .lang-switch {
    flex: none;
    display: inline-flex; gap: 2px; padding: 2px;
    border-radius: var(--r-md); background: var(--sw-fill);
  }
  .lang-btn {
    height: 20px; padding: 0 7px; border: 0; border-radius: var(--r-sm);
    background: transparent; color: var(--sw-fg-muted);
    font-size: var(--text-2xs); font-weight: 500; line-height: 1;
  }
  .lang-btn.on {
    background: var(--sw-bg); color: var(--sw-fg);
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
  }
  .live {
    flex: none;
    display: inline-flex; align-items: center; gap: 6px;
    height: 20px; font-size: var(--text-xs); color: var(--sw-fg-muted);
  }
  .live-dot {
    position: relative; flex: none;
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--sw-success);
  }
  .live-dot::after {
    content: ""; position: absolute; inset: 0; border-radius: 50%;
    background: inherit; opacity: 0.5;
    animation: ping 2.4s cubic-bezier(0.22, 1, 0.36, 1) infinite;
  }
  .live.done .live-dot { background: var(--sw-fg-muted); }
  .live.done .live-dot::after { animation: none; }
  @keyframes ping { 0% { transform: scale(1); opacity: 0.5; } 70%, 100% { transform: scale(2.6); opacity: 0; } }

  .tabs {
    display: flex; gap: 20px; margin-top: 6px;
    overflow-x: auto; scrollbar-width: none;
  }
  .tabs::-webkit-scrollbar { display: none; }
  .tab {
    position: relative; flex: none;
    display: inline-flex; align-items: center; gap: 6px;
    height: 34px; padding: 0; border: 0; background: transparent;
    color: var(--sw-fg-muted); font-size: var(--text-sm); font-weight: 500;
    transition: color 0.12s ease;
  }
  .tab::after {
    content: ""; position: absolute; left: 0; right: 0; bottom: -1px;
    height: 2px; border-radius: 2px 2px 0 0; background: transparent;
    transition: background-color 0.12s ease;
  }
  .tab:hover, .tab.active { color: var(--sw-fg); }
  .tab.active::after { background: var(--sw-fg); }
  .tab-count {
    font-size: var(--text-xs); font-weight: 400;
    font-variant-numeric: tabular-nums; color: var(--sw-fg-muted);
  }

  .main { padding: 14px var(--inline) 36px; }
  .tab-body { display: none; }
  .tab-body.active { display: block; animation: fade-in 0.16s ease-out; }
  @keyframes fade-in { from { opacity: 0; } }

  /* Controls */
  .toolbar {
    display: flex; flex-direction: column; gap: 8px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--sw-line);
    margin-bottom: 14px;
  }
  .searchbar { display: flex; align-items: center; gap: 4px; }
  .search {
    flex: 1 1 auto; min-width: 0;
    display: flex; align-items: center; gap: 8px;
    height: 32px; padding: 0 10px; border-radius: var(--r-lg);
    background: var(--sw-field); border: 1px solid transparent;
    color: var(--sw-fg-muted);
  }
  .search:focus-within {
    background: var(--sw-bg);
    border-color: color-mix(in srgb, var(--sw-primary) 55%, transparent);
  }
  .search input {
    flex: 1; min-width: 0; height: 100%;
    border: 0; outline: none; background: transparent;
    font-size: var(--text-sm); color: var(--sw-fg);
  }
  .search input::placeholder { color: var(--sw-fg-muted); }

  .toolbar-row { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
  .select { position: relative; display: inline-flex; min-width: 0; }
  .select select {
    appearance: none; -webkit-appearance: none;
    height: 28px; max-width: 180px; padding: 0 22px 0 8px;
    border: 0; border-radius: var(--r-md); background: transparent;
    color: var(--sw-fg-muted); font-size: var(--text-sm); cursor: pointer;
  }
  .select select:hover { background: var(--sw-hover); color: var(--sw-fg); }
  .select select.set { color: var(--sw-fg); background: var(--sw-fill); }
  .select::after {
    content: ""; position: absolute; right: 8px; top: 50%;
    width: 6px; height: 6px; margin-top: -4px;
    border-right: 1.5px solid currentColor; border-bottom: 1.5px solid currentColor;
    color: var(--sw-fg-faint); transform: rotate(45deg); pointer-events: none;
  }
  .select.sm select { height: 26px; font-size: var(--text-xs); }
  .select option { background: var(--sw-card); color: var(--sw-fg); }

  .icon-btn, .ghost-btn, .pill-btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    border: 0; background: transparent; color: var(--sw-fg-muted);
    transition: background-color 0.12s ease, color 0.12s ease;
  }
  .icon-btn { width: 28px; height: 28px; border-radius: var(--r-md); }
  .ghost-btn { height: 28px; padding: 0 8px; border-radius: var(--r-md); font-size: var(--text-xs); }
  .icon-btn:hover, .ghost-btn:hover { background: var(--sw-hover); color: var(--sw-fg); }
  .icon-btn.play { background: var(--sw-fill); color: var(--sw-fg); }
  .pill-btn { height: 26px; padding: 0 10px; border-radius: 999px; font-size: var(--text-xs); }
  .pill-btn.on { color: var(--sw-fg); background: var(--sw-fill); }
  .btn-group { display: inline-flex; align-items: center; gap: 2px; }

  .switch {
    position: relative; display: inline-flex; align-items: center; gap: 6px;
    font-size: var(--text-xs); color: var(--sw-fg-muted); cursor: pointer; user-select: none;
  }
  .switch input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; }
  .switch-track {
    position: relative; width: 24px; height: 14px; border-radius: 999px;
    background: color-mix(in srgb, var(--sw-fg) 18%, transparent); transition: 0.15s ease;
  }
  .switch-track::after {
    content: ""; position: absolute; left: 2px; top: 2px; width: 10px; height: 10px;
    border-radius: 50%; background: var(--sw-bg); transition: transform 0.15s ease;
  }
  .switch input:checked + .switch-track { background: var(--sw-fg-2); }
  .switch input:checked + .switch-track::after { transform: translateX(10px); }

  .segmented {
    display: inline-flex; gap: 2px; padding: 2px; border-radius: var(--r-lg);
    background: var(--sw-fill);
  }
  .segmented button {
    height: 24px; padding: 0 10px; border: 0; border-radius: var(--r-md);
    background: transparent; color: var(--sw-fg-muted);
    font-family: var(--sw-mono); font-size: var(--text-2xs);
  }
  .segmented button.on {
    background: var(--sw-bg); color: var(--sw-fg);
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
  }

  .channel-tabs { display: flex; gap: 2px; overflow-x: auto; }
  .channel-tab {
    flex: none; display: inline-flex; align-items: center; gap: 6px;
    height: 26px; padding: 0 10px; border: 0; border-radius: var(--r-md);
    background: transparent; color: var(--sw-fg-muted); font-size: var(--text-xs);
  }
  .channel-tab:hover { background: var(--sw-hover); color: var(--sw-fg); }
  .channel-tab.on { background: var(--sw-fill); color: var(--sw-fg); font-weight: 500; }

  .agents { display: flex; gap: 4px; flex-wrap: wrap; }
  .chip {
    display: inline-flex; align-items: center; gap: 6px; height: 26px; padding: 0 10px;
    border-radius: 999px; border: 0; background: var(--sw-fill); color: var(--sw-fg);
    font-size: var(--text-xs);
  }
  .chip.dim { background: transparent; color: var(--sw-fg-faint); box-shadow: inset 0 0 0 1px var(--sw-line); }

  .status-dot {
    display: inline-block; flex: none; width: 7px; height: 7px; border-radius: 50%;
    background: transparent; box-shadow: inset 0 0 0 1.5px var(--sw-fg-faint);
  }
  .status-dot.working, .status-dot.active { background: var(--sw-success); box-shadow: none; }
  .status-dot.blocked, .status-dot.failed { background: var(--sw-error); box-shadow: none; }
  .status-dot.done { background: var(--sw-primary); box-shadow: none; }
  .status-dot.retired { background: var(--sw-fg-faint); box-shadow: none; opacity: 0.6; }

  /* Overview (o2 cards from hive.css) */
  .o2 { display: flex; flex-direction: column; gap: 12px; }
  .o2-goal, .o2-run, .o2-prog, .o2-lead {
    padding: 12px 14px; border-radius: 12px;
    background: var(--sw-card); border: 1px solid var(--sw-card-border);
  }
  .o2-glbl {
    font-size: 11px; font-weight: 600; letter-spacing: .04em;
    text-transform: uppercase; color: var(--sw-fg-muted);
  }
  .o2-goal > b { display: block; margin-top: 3px; font-size: 15px; font-weight: 600; line-height: 1.35; }
  .o2-goal > p { margin: 4px 0 0; font-size: 13px; color: var(--sw-fg-muted); }

  .o2-runh { display: flex; align-items: center; gap: 8px; font-size: 13px; }
  .o2-runh > b { font-weight: 600; }
  .o2-runh > em { font-style: normal; font-size: 12px; color: var(--sw-fg-muted); font-variant-numeric: tabular-nums; }
  .o2-runph {
    margin-left: auto; font-size: 11.5px; color: var(--sw-fg-muted);
    padding: 1px 8px; border-radius: 999px;
    background: color-mix(in srgb, var(--sw-secondary) 70%, transparent);
  }
  .o2-rundot {
    width: 8px; height: 8px; border-radius: 999px; background: var(--sw-primary);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--sw-primary) 20%, transparent);
  }
  .o2-runlist { list-style: none; margin: 10px 0 0; padding: 0; }
  .o2-runrow {
    display: flex; align-items: flex-start; gap: 10px; padding: 9px 0;
    border-top: 1px solid color-mix(in srgb, var(--sw-card-border) 75%, transparent);
  }
  .o2-runmain { flex: 1; min-width: 0; }
  .o2-runtop { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .o2-runt { font-size: 13px; font-weight: 600; }
  .o2-runnote { margin: 2px 0 0; font-size: 12px; color: var(--sw-fg-muted); }
  .o2-wchip {
    display: inline-flex; align-items: center; gap: 4px; height: 20px; padding: 0 7px;
    border-radius: 999px; font-size: 11px; font-weight: 500;
    color: var(--sw-fg-2); background: color-mix(in srgb, var(--sw-secondary) 75%, transparent);
  }

  .o2-prog { padding: 0; overflow: hidden; }
  .o2-progh {
    width: 100%; display: flex; align-items: center; gap: 9px; padding: 10px 14px;
    border: 0; background: transparent; text-align: left; font-size: 13px; color: var(--sw-fg-2);
  }
  .o2-progh:hover { background: var(--sw-hover); color: var(--sw-fg); }
  .o2-progt b { font-weight: 600; color: var(--sw-fg); }
  .o2-progr { margin-left: auto; display: inline-flex; align-items: center; gap: 8px; font-size: 12px; color: var(--sw-fg-muted); }
  .o2-progb { padding: 6px 14px 12px; border-top: 1px solid var(--sw-card-border); }

  .o2-br { position: relative; padding-left: 18px; }
  .o2-br::before {
    content: ""; position: absolute; left: 4px; top: 24px; bottom: 10px;
    width: 1.5px; background: color-mix(in srgb, var(--sw-warning) 60%, transparent);
  }
  .o2-br-h { display: flex; align-items: center; gap: 8px; margin: 0 0 8px -18px; font-size: 13px; font-weight: 600; }
  .o2-br-h i { width: 8px; height: 8px; border-radius: 50%; background: var(--sw-warning); }
  .o2-card {
    position: relative; padding: 10px 12px; border-radius: 10px; margin-bottom: 8px;
    background: color-mix(in srgb, var(--sw-warning) 6%, var(--sw-card));
    border: 1px solid color-mix(in srgb, var(--sw-warning) 45%, var(--sw-card-border));
  }
  .o2-card.high {
    background: color-mix(in srgb, var(--sw-error) 6%, var(--sw-card));
    border-color: color-mix(in srgb, var(--sw-error) 45%, var(--sw-card-border));
  }
  .o2-card::before {
    content: ""; position: absolute; left: -14px; top: 18px; width: 13px; height: 1.5px;
    background: color-mix(in srgb, var(--sw-warning) 60%, transparent);
  }

  /* Board Feed (exact quiet chat-style messages) */
  .feed { display: flex; flex-direction: column; }
  .msg { position: relative; padding: 2px 0; margin-top: 16px; }
  .feed > .msg:first-child { margin-top: 0; }
  .msg-head { display: flex; align-items: baseline; gap: 8px; min-height: 20px; line-height: 20px; }
  .msg-who { flex: 1 1 auto; min-width: 0; display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px; }
  .msg-author { font-size: var(--text-sm); font-weight: 600; color: var(--sw-fg); }
  .msg-to { display: inline-flex; align-items: center; gap: 4px; font-size: var(--text-xs); color: var(--sw-fg-muted); }
  .mention {
    padding: 0 4px; border-radius: var(--r-sm); font-weight: 500;
    color: var(--sw-fg); background: var(--sw-fill); white-space: nowrap;
  }
  .ref.seq-ref {
    padding: 0 5px; height: 18px; border-radius: var(--r-sm);
    font-family: var(--sw-mono); font-size: var(--text-xs); font-weight: 500;
    background: var(--sw-fill); color: var(--sw-fg-2);
  }
  .msg-channel {
    display: inline-flex; align-items: center; height: 18px; padding: 0 6px;
    border: 0; border-radius: 9px; font-family: var(--sw-mono); font-size: var(--text-2xs);
    background: color-mix(in srgb, var(--sw-primary) 12%, transparent); color: var(--sw-fg-2);
  }
  .tag-pill {
    font-family: var(--sw-mono); font-size: var(--text-2xs); padding: 0 5px;
    border-radius: var(--r-sm); background: var(--sw-fill); color: var(--sw-fg-muted);
  }
  .tag-pill.done { color: var(--sw-success); }
  .tag-pill.blocked, .tag-pill.stall { color: var(--sw-error); }
  .tag-pill.decision, .tag-pill.review { color: var(--sw-primary); }
  .msg .ts { flex: none; font-size: var(--text-xs); color: var(--sw-fg-muted); font-variant-numeric: tabular-nums; }
  .msg-body { margin-top: 2px; font-size: var(--text-base); line-height: 1.6; white-space: pre-wrap; overflow-wrap: anywhere; }

  /* Members */
  .members { display: flex; flex-direction: column; gap: 8px; }
  .member-row {
    display: flex; align-items: flex-start; gap: 12px; padding: 11px 14px;
    border-radius: 10px; background: var(--sw-card); border: 1px solid var(--sw-card-border);
  }
  .member-avatar {
    width: 34px; height: 34px; border-radius: 8px; flex: none;
    display: grid; place-items: center; font-weight: 600; font-size: 13px;
    background: var(--sw-secondary); color: var(--sw-fg-2);
  }
  .member-main { flex: 1; min-width: 0; }
  .member-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .member-name { font-size: var(--text-sm); font-weight: 600; }
  .member-name.retired { text-decoration: line-through; color: var(--sw-fg-muted); }
  .member-role { font-size: var(--text-xs); color: var(--sw-fg-muted); }
  .member-note { margin: 3px 0 0; font-size: var(--text-xs); color: var(--sw-fg-2); }
  .member-tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; }

  /* Graph & Replay */
  .player { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }
  .player-row { display: flex; align-items: center; gap: 6px; min-width: 0; flex-wrap: wrap; }
  .slider {
    flex: 1 1 auto; min-width: 100px; height: 16px; margin: 0 4px;
    appearance: none; -webkit-appearance: none; background: transparent; cursor: pointer;
  }
  .slider::-webkit-slider-runnable-track {
    height: 3px; border-radius: 999px; background: color-mix(in srgb, var(--sw-fg) 16%, transparent);
  }
  .slider::-webkit-slider-thumb {
    -webkit-appearance: none; width: 12px; height: 12px; margin-top: -4.5px;
    border-radius: 50%; background: var(--sw-fg); border: 2px solid var(--sw-bg);
  }
  .replay-label { font-size: var(--text-xs); color: var(--sw-fg-muted); font-variant-numeric: tabular-nums; }
  .graph { width: 100%; height: 340px; display: block; }
  .graph .node-box {
    fill: var(--sw-card); stroke: color-mix(in srgb, var(--sw-fg) 22%, transparent); stroke-width: 1;
  }
  .graph .node.hot .node-box { stroke: var(--sw-fg); stroke-width: 1.5; fill: var(--sw-fill); }
  .graph .node-label { fill: var(--sw-fg); font-size: 12px; font-weight: 500; }
  .graph .edge { fill: none; stroke: var(--sw-fg); stroke-opacity: 0.25; stroke-linecap: round; }
  .graph .edge.via-all { stroke-dasharray: 4 4; stroke-opacity: 0.16; }
  .graph .edge.cur { stroke-opacity: 0.85; }
  .graph .count {
    font-size: 10px; font-weight: 500; fill: var(--sw-fg-muted);
    paint-order: stroke; stroke: var(--sw-bg); stroke-width: 4px; stroke-linejoin: round;
  }
  .graph-legend {
    display: flex; flex-wrap: wrap; gap: 6px 16px; margin-top: 8px;
    font-size: var(--text-2xs); color: var(--sw-fg-muted);
  }
  .replay-caption {
    margin-top: 12px; padding: 10px 12px; border-radius: var(--r-lg);
    background: var(--sw-fill); font-size: var(--text-sm);
  }

  /* Raw */
  .raw-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
  .raw {
    margin: 0; padding: 12px; background: var(--sw-fill); border-radius: var(--r-lg);
    font-size: var(--text-xs); line-height: 1.6; white-space: pre-wrap; word-break: break-word;
    color: var(--sw-fg-2); overflow-x: auto;
  }
  .empty-state { padding: 36px 12px; text-align: center; font-size: var(--text-sm); color: var(--sw-fg-muted); }
</style>
</head>
<body>
  <div id="board" class="board">
    <header class="header">
      <div class="header-row">
        <h1 id="swarm-title" class="swarm-title"></h1>
        <div class="lang-switch" role="group" aria-label="Language">
          <button type="button" class="lang-btn" data-lang="en">EN</button>
          <button type="button" class="lang-btn" data-lang="zh">中文</button>
        </div>
        <span id="live" class="live" role="status">
          <span class="live-dot" aria-hidden="true"></span>
          <span id="live-label">Live</span>
        </span>
      </div>
      <nav class="tabs" role="tablist" aria-label="Swarm views">
        <button type="button" role="tab" data-tab="overview" class="tab active" aria-selected="true"><span data-i18n="tab_overview">Overview</span></button>
        <button type="button" role="tab" data-tab="feed" class="tab" aria-selected="false"><span data-i18n="tab_feed">Board</span><span id="tab-count-feed" class="tab-count"></span></button>
        <button type="button" role="tab" data-tab="members" class="tab" aria-selected="false"><span data-i18n="tab_members">Members</span><span id="tab-count-members" class="tab-count"></span></button>
        <button type="button" role="tab" data-tab="graph" class="tab" aria-selected="false"><span data-i18n="tab_graph">Graph</span></button>
        <button type="button" role="tab" data-tab="raw" class="tab" aria-selected="false"><span data-i18n="tab_raw">Raw</span></button>
      </nav>
    </header>

    <main class="main">
      <!-- Overview -->
      <section id="tab-overview" class="tab-body active" role="tabpanel">
        <div class="o2">
          <div class="o2-goal">
            <div class="o2-glbl" data-i18n="goal">Goal</div>
            <b id="ov-goal-title"></b>
            <p id="ov-goal-line"></p>
          </div>

          <div id="ov-attention-wrap" class="o2-br hidden">
            <div class="o2-br-h"><i></i><span data-i18n="needs_attention">Needs attention</span></div>
            <div id="ov-attention"></div>
          </div>

          <div class="o2-run">
            <div class="o2-runh">
              <span class="o2-rundot"></span>
              <b data-i18n="workstreams">Workstreams</b>
              <em id="ov-ws-count"></em>
              <span id="ov-phase" class="o2-runph"></span>
            </div>
            <ul id="ov-ws-list" class="o2-runlist"></ul>
          </div>

          <div id="ov-prog-card" class="o2-prog">
            <button id="ov-prog-toggle" type="button" class="o2-progh" aria-expanded="false">
              <svg width="18" height="18" viewBox="0 0 20 20" style="transform:rotate(-90deg);flex:none">
                <circle cx="10" cy="10" r="8" fill="none" stroke="var(--sw-secondary)" stroke-width="2.4" />
                <circle id="ov-ring-done" cx="10" cy="10" r="8" fill="none" stroke="var(--sw-success)" stroke-width="2.4" stroke-dasharray="0 50.3" stroke-linecap="round" />
              </svg>
              <span id="ov-prog-text" class="o2-progt"></span>
              <span id="ov-prog-right" class="o2-progr"></span>
            </button>
            <div id="ov-prog-body" class="o2-progb hidden"></div>
          </div>
        </div>
      </section>

      <!-- Board -->
      <section id="tab-feed" class="tab-body" role="tabpanel">
        <div class="toolbar">
          <div class="searchbar">
            <label class="search">
              <svg class="icon" viewBox="0 0 16 16"><circle cx="7" cy="7" r="4.25"/><path d="m10.25 10.25 3.25 3.25"/></svg>
              <input id="f-search" type="search" placeholder="Search posts, @member, #seq" autocomplete="off" />
            </label>
            <button id="f-toggle" type="button" class="icon-btn" aria-expanded="false" title="Filters">
              <svg class="icon" viewBox="0 0 16 16"><path d="M2.5 4.5h11M4.5 8h7M6.5 11.5h3"/></svg>
            </button>
          </div>
          <div id="channel-tabs" class="channel-tabs hidden"></div>
          <div id="filters" class="hidden" style="display:flex;flex-direction:column;gap:8px;">
            <div class="toolbar-row">
              <span class="select"><select id="f-agent"></select></span>
              <span class="select"><select id="f-tag"></select></span>
            </div>
            <div id="agents" class="agents"></div>
          </div>
        </div>
        <div id="feed" class="feed"></div>
      </section>

      <!-- Members -->
      <section id="tab-members" class="tab-body" role="tabpanel">
        <div id="members" class="members"></div>
      </section>

      <!-- Graph -->
      <section id="tab-graph" class="tab-body" role="tabpanel">
        <div class="player">
          <div class="player-row">
            <div class="btn-group">
              <button id="replay-start" type="button" class="icon-btn" title="Start">
                <svg class="icon" viewBox="0 0 16 16"><path d="M4 3.5v9"/><path class="fill" d="M12.5 3.8v8.4a.4.4 0 0 1-.62.33L6.3 8.33a.4.4 0 0 1 0-.66l5.58-4.2a.4.4 0 0 1 .62.33z"/></svg>
              </button>
              <button id="replay-back" type="button" class="icon-btn" title="Previous">
                <svg class="icon" viewBox="0 0 16 16"><path d="M10 3.5 5.5 8l4.5 4.5"/></svg>
              </button>
              <button id="replay-play" type="button" class="icon-btn play" title="Play / pause">▶</button>
              <button id="replay-fwd" type="button" class="icon-btn" title="Next">
                <svg class="icon" viewBox="0 0 16 16"><path d="M6 3.5 10.5 8 6 12.5"/></svg>
              </button>
            </div>
            <input id="replay-slider" class="slider" type="range" min="1" max="1" value="1" />
            <button id="replay-live" type="button" class="pill-btn on"><span class="live-dot"></span><span data-i18n="live">Live</span></button>
          </div>
          <div class="player-row">
            <span id="replay-label" class="replay-label"></span>
            <span class="spacer"></span>
            <label class="switch">
              <input type="checkbox" id="g-all" /><span class="switch-track"></span><span data-i18n="expand_all">Expand @all</span>
            </label>
            <span class="select sm"><select id="replay-speed">
              <option value="0.5">0.5×</option>
              <option value="1" selected>1×</option>
              <option value="2">2×</option>
              <option value="4">4×</option>
            </select></span>
          </div>
        </div>
        <svg id="graph" class="graph" viewBox="0 0 740 340"></svg>
        <div class="graph-legend">
          <span data-i18n="legend_mention">Solid arrow: @mention (width = count)</span>
          <span data-i18n="legend_all">Dashed arrow: via @all</span>
          <span data-i18n="legend_hot">Bold border: active in selected #seq</span>
        </div>
        <div id="replay-caption" class="replay-caption"></div>
      </section>

      <!-- Raw -->
      <section id="tab-raw" class="tab-body" role="tabpanel">
        <div class="raw-toolbar">
          <div class="segmented" role="group">
            <button type="button" data-raw="state" class="raw-btn on">state.json</button>
            <button type="button" data-raw="board" class="raw-btn">board.jsonl</button>
          </div>
          <span class="spacer"></span>
          <button id="raw-copy" type="button" class="ghost-btn" data-i18n="copy">Copy</button>
        </div>
        <pre id="raw" class="raw"></pre>
      </section>
    </main>
  </div>

<script>
const DATA = __DATA_JSON__;
const state = DATA.state;
const posts = DATA.posts;

const I18N = {
  en: {
    live: "Live",
    done: "Done",
    tab_overview: "Overview",
    tab_feed: "Board",
    tab_members: "Members",
    tab_graph: "Graph",
    tab_raw: "Raw",
    goal: "Goal",
    needs_attention: "Needs attention",
    workstreams: "Workstreams",
    no_workstreams: "No workstreams registered yet.",
    no_done_workstreams: "No completed workstreams yet.",
    ws_progress: (done, total) => `<b>${done}</b> of <b>${total}</b> workstreams done`,
    posts_updated: (n, ts) => `${n} posts · updated ${ts}`,
    search_placeholder: "Search posts, @member, #seq",
    filters: "Filters",
    all: "All",
    from_anyone: "From anyone",
    from_member: a => `From @${a}`,
    all_tags: "All tags",
    no_posts: "No matching board posts.",
    no_posts_yet: "No posts yet.",
    ref_prefix: r => `ref #${r}`,
    last_seq: s => `last #${s}`,
    replay_start: "Start",
    replay_prev: "Previous",
    replay_play: "Play / pause",
    replay_next: "Next",
    expand_all: "Expand @all",
    replay_label: (cur, total) => `Post #${cur} of ${total}`,
    legend_mention: "Solid arrow: @mention (width = count)",
    legend_all: "Dashed arrow: via @all",
    legend_hot: "Bold border: active in selected #seq",
    copy: "Copy",
    copied: "Copied",
    states: {
      working: "working", waiting: "waiting", blocked: "blocked",
      done: "done", retired: "retired", active: "active",
      queued: "queued", review: "review", failed: "failed"
    }
  },
  zh: {
    live: "运行中",
    done: "已完成",
    tab_overview: "概览",
    tab_feed: "消息板",
    tab_members: "成员",
    tab_graph: "关系图",
    tab_raw: "原始数据",
    goal: "目标",
    needs_attention: "需要关注",
    workstreams: "工作流",
    no_workstreams: "暂未登记工作流。",
    no_done_workstreams: "暂无已完成的工作流。",
    ws_progress: (done, total) => `已完成 <b>${done}</b> / <b>${total}</b> 个工作流`,
    posts_updated: (n, ts) => `${n} 条动态 · 更新于 ${ts}`,
    search_placeholder: "搜索消息、@成员、#编号",
    filters: "筛选",
    all: "全部",
    from_anyone: "全部成员",
    from_member: a => `来自 @${a}`,
    all_tags: "全部标签",
    no_posts: "没有匹配的消息。",
    no_posts_yet: "暂无消息。",
    ref_prefix: r => `引用 #${r}`,
    last_seq: s => `最新 #${s}`,
    replay_start: "回到开头",
    replay_prev: "上一条",
    replay_play: "播放 / 暂停",
    replay_next: "下一条",
    expand_all: "展开 @all",
    replay_label: (cur, total) => `第 #${cur} / ${total} 条消息`,
    legend_mention: "实线箭头：@定向消息（线宽 = 次数）",
    legend_all: "虚线箭头：@all 广播",
    legend_hot: "加粗边框：当前 #seq 活跃成员",
    copy: "复制",
    copied: "已复制",
    states: {
      working: "进行中", waiting: "待命", blocked: "阻塞",
      done: "已完成", retired: "已停用", active: "活跃",
      queued: "排队中", review: "验收中", failed: "失败"
    }
  }
};

let lang = DATA.lang || "en";
try {
  const saved = localStorage.getItem("swarm_board_lang");
  if (saved === "en" || saved === "zh") lang = saved;
} catch {}
let activeChannel = "";
let hiddenAgents = new Set();
let rawMode = "state";
let playTimer = null;

function t(key) { return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key; }
function stateLabel(st) { return (I18N[lang].states && I18N[lang].states[st]) || st; }

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

function shortTime(ts) {
  if (!ts) return "";
  const m = String(ts).match(/T(\d{2}:\d{2}:\d{2})/);
  return m ? m[1] : ts;
}

function applyStaticI18n() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.classList.toggle("on", btn.dataset.lang === lang);
  });
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const val = t(el.dataset.i18n);
    if (typeof val === "string") el.textContent = val;
  });
  document.getElementById("f-search").placeholder = t("search_placeholder");
  document.getElementById("f-toggle").title = t("filters");
  document.getElementById("replay-start").title = t("replay_start");
  document.getElementById("replay-back").title = t("replay_prev");
  document.getElementById("replay-play").title = t("replay_play");
  document.getElementById("replay-fwd").title = t("replay_next");
}

function renderHeader() {
  document.getElementById("swarm-title").textContent = state.title || "Swarm";
  const live = document.getElementById("live");
  const liveLbl = document.getElementById("live-label");
  if (state.status === "done") {
    live.classList.add("done");
    liveLbl.textContent = t("done");
  } else {
    live.classList.remove("done");
    liveLbl.textContent = t("live");
  }
  document.getElementById("tab-count-feed").textContent = posts.length ? String(posts.length) : "";
  const mCount = Object.keys(state.members || {}).length;
  document.getElementById("tab-count-members").textContent = mCount ? String(mCount) : "";
}

function renderOverview() {
  document.getElementById("ov-goal-title").textContent = state.title || "Swarm";
  document.getElementById("ov-goal-line").textContent = state.goal || "";
  const ph = state.phase || { label: "Active", index: 1, total: 4 };
  document.getElementById("ov-phase").textContent = `${ph.label} · ${ph.index}/${ph.total}`;

  const atts = state.attention || [];
  const attWrap = document.getElementById("ov-attention-wrap");
  if (atts.length) {
    attWrap.classList.remove("hidden");
    document.getElementById("ov-attention").innerHTML = atts.map(a => `
      <div class="o2-card ${esc(a.severity)}">
        <div style="font-size:13px;font-weight:600;">${esc(a.title)}</div>
        <div style="font-size:12.5px;color:var(--sw-fg-muted);margin-top:2px;">${esc(a.why || "")}</div>
        <div style="margin-top:6px;display:flex;gap:5px;flex-wrap:wrap;">
          ${(a.refs || []).map(r => `<span class="ref seq-ref">#${r}</span>`).join("")}
        </div>
      </div>`).join("");
  }

  const wsList = Object.values(state.workstreams || {});
  document.getElementById("ov-ws-count").textContent = `${wsList.length}`;
  const wsEl = document.getElementById("ov-ws-list");
  if (!wsList.length) {
    wsEl.innerHTML = `<li class="o2-runrow"><span class="o2-runnote">${esc(t("no_workstreams"))}</span></li>`;
  } else {
    wsEl.innerHTML = wsList.map(ws => `
      <li class="o2-runrow">
        <span class="status-dot ${esc(ws.state)}" style="margin-top:6px;"></span>
        <div class="o2-runmain">
          <div class="o2-runtop">
            <span class="o2-runt">${esc(ws.title)}</span>
            <span class="o2-wchip">${esc(stateLabel(ws.state))}</span>
            ${(ws.owners || []).map(o => `<span class="o2-wchip">@${esc(o)}</span>`).join("")}
            <span class="msg-channel">#${esc(ws.channel || "main")}</span>
          </div>
          <div class="o2-runnote">${esc(ws.note || "")} ${(ws.refs || []).map(r => `#${r}`).join(" ")}</div>
        </div>
      </li>`).join("");
  }

  const doneWs = wsList.filter(w => w.state === "done");
  const total = wsList.length;
  const pct = total ? doneWs.length / total : (state.status === "done" ? 1 : 0);
  const circ = 50.26;
  document.getElementById("ov-ring-done").setAttribute("stroke-dasharray", `${(pct * circ).toFixed(1)} ${circ}`);
  document.getElementById("ov-prog-text").innerHTML = t("ws_progress")(doneWs.length, total);
  document.getElementById("ov-prog-right").textContent = t("posts_updated")(posts.length, shortTime(state.updated_at));
  document.getElementById("ov-prog-body").innerHTML = doneWs.length
    ? doneWs.map(w => `<div style="padding:4px 0;font-size:12.5px;">✓ <b>${esc(w.title)}</b> <span style="color:var(--sw-fg-muted)">— ${esc(w.note || stateLabel("done"))}</span></div>`).join("")
    : `<div style="font-size:12.5px;color:var(--sw-fg-muted);">${esc(t("no_done_workstreams"))}</div>`;
}

function renderBoardControls() {
  const channels = Object.keys(state.channels || { main: {} });
  const chBar = document.getElementById("channel-tabs");
  if (channels.length > 1) {
    chBar.classList.remove("hidden");
    const counts = {};
    posts.forEach(p => { counts[p.channel] = (counts[p.channel] || 0) + 1; });
    chBar.innerHTML = [`<button class="channel-tab ${activeChannel === "" ? "on" : ""}" data-ch="">${esc(t("all"))} <span class="tab-count">${posts.length}</span></button>`]
      .concat(channels.map(c => `<button class="channel-tab ${activeChannel === c ? "on" : ""}" data-ch="${esc(c)}">#${esc(c)} <span class="tab-count">${counts[c] || 0}</span></button>`))
      .join("");
    chBar.querySelectorAll(".channel-tab").forEach(btn => {
      btn.addEventListener("click", () => {
        activeChannel = btn.dataset.ch;
        chBar.querySelectorAll(".channel-tab").forEach(b => b.classList.toggle("on", b === btn));
        renderFeed();
      });
    });
  }

  const agSel = document.getElementById("f-agent");
  const curAgent = agSel.value;
  const agents = Object.keys(state.members || {});
  agSel.innerHTML = `<option value="">${esc(t("from_anyone"))}</option>` +
    agents.map(a => `<option value="${esc(a)}">${esc(t("from_member")(a))}</option>`).join("");
  agSel.value = curAgent;

  const tagSel = document.getElementById("f-tag");
  const curTag = tagSel.value;
  tagSel.innerHTML = `<option value="">${esc(t("all_tags"))}</option>` +
    Array.from(new Set(posts.map(p => p.tag))).sort().map(tg => `<option value="${esc(tg)}">[${esc(tg)}]</option>`).join("");
  tagSel.value = curTag;

  const chipsEl = document.getElementById("agents");
  chipsEl.innerHTML = agents.map(a => {
    const m = state.members[a];
    const dim = hiddenAgents.has(a) ? " dim" : "";
    return `<button type="button" class="chip${dim}" data-agent="${esc(a)}"><span class="status-dot ${esc(m.state)}"></span>${esc(a)}</button>`;
  }).join("");
  chipsEl.querySelectorAll(".chip").forEach(btn => {
    btn.addEventListener("click", () => {
      const a = btn.dataset.agent;
      if (hiddenAgents.has(a)) hiddenAgents.delete(a); else hiddenAgents.add(a);
      btn.classList.toggle("dim", hiddenAgents.has(a));
      renderFeed();
    });
  });
}

function renderFeed() {
  const q = document.getElementById("f-search").value.trim().toLowerCase();
  const fromFilter = document.getElementById("f-agent").value;
  const tagFilter = document.getElementById("f-tag").value;
  const list = posts.filter(p => {
    if (activeChannel && p.channel !== activeChannel) return false;
    if (fromFilter && p.from !== fromFilter) return false;
    if (tagFilter && p.tag !== tagFilter) return false;
    if (hiddenAgents.has(p.from)) return false;
    if (q) {
      const hay = `#${p.seq} ${p.from} ${p.to} ${p.channel} ${p.tag} ${p.text}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const el = document.getElementById("feed");
  if (!list.length) {
    el.innerHTML = `<div class="empty-state">${esc(t("no_posts"))}</div>`;
    return;
  }
  el.innerHTML = list.map(p => `
    <article class="msg">
      <div class="msg-head">
        <div class="msg-who">
          <span class="msg-author">${esc(p.from)}</span>
          <span class="msg-to">→ <span class="mention">@${esc(p.to)}</span></span>
          <span class="ref seq-ref">#${p.seq}</span>
          ${p.channel && p.channel !== "main" ? `<span class="msg-channel">#${esc(p.channel)}</span>` : ""}
          <span class="tag-pill ${esc(p.tag)}">[${esc(p.tag)}]</span>
          ${(p.refs || []).map(r => `<span class="ref seq-ref">${esc(t("ref_prefix")(r))}</span>`).join("")}
        </div>
        <span class="ts">${esc(shortTime(p.ts))}</span>
      </div>
      <div class="msg-body">${esc(p.text)}</div>
    </article>`).join("");
}

function renderMembers() {
  const el = document.getElementById("members");
  const members = Object.values(state.members || {});
  el.innerHTML = members.map(m => `
    <div class="member-row">
      <div class="member-avatar">${esc((m.name || "?").slice(0, 2).toUpperCase())}</div>
      <div class="member-main">
        <div class="member-top">
          <span class="status-dot ${esc(m.state)}"></span>
          <span class="member-name ${esc(m.state)}">${esc(m.name)}</span>
          <span class="member-role">${esc(m.role)}</span>
          <span class="o2-wchip">${esc(stateLabel(m.state))}</span>
          <span class="msg-channel">#${esc(m.channel || "main")}</span>
        </div>
        <div class="member-note">${esc(m.note || "")}</div>
        <div class="member-tags">
          ${m.last_seq ? `<span class="ref seq-ref">${esc(t("last_seq")(m.last_seq))}</span>` : ""}
          ${(m.owns || []).map(o => `<code>${esc(o)}</code>`).join("")}
        </div>
      </div>
    </div>`).join("");
}

function renderGraph(maxSeq) {
  const svg = document.getElementById("graph");
  const expandAll = document.getElementById("g-all").checked;
  const names = Object.keys(state.members || { coordinator: {} });
  const cx = 370, cy = 170, rx = 250, ry = 115;
  const pos = { coordinator: { x: cx, y: cy } };
  const others = names.filter(n => n !== "coordinator");
  others.forEach((n, i) => {
    const ang = (2 * Math.PI * i) / Math.max(1, others.length) - Math.PI / 2;
    pos[n] = { x: cx + rx * Math.cos(ang), y: cy + ry * Math.sin(ang) };
  });

  const visible = posts.filter(p => p.seq <= maxSeq);
  const cur = visible[visible.length - 1];
  const edges = {};
  visible.forEach(p => {
    if (p.to === "all" && expandAll) {
      names.filter(n => n !== p.from).forEach(to => {
        const k = `${p.from}|${to}|1`;
        edges[k] = (edges[k] || 0) + 1;
      });
    } else if (pos[p.from] && pos[p.to] && p.from !== p.to) {
      const k = `${p.from}|${p.to}|0`;
      edges[k] = (edges[k] || 0) + 1;
    }
  });

  let out = `<defs>
    <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" opacity="0.55" />
    </marker>
  </defs>`;

  Object.entries(edges).forEach(([k, count]) => {
    const [from, to, viaAll] = k.split("|");
    const a = pos[from], b = pos[to];
    const isCur = cur && cur.from === from && (cur.to === to || (cur.to === "all" && viaAll === "1"));
    const mx = (a.x + b.x) / 2 + (b.y - a.y) * 0.08;
    const my = (a.y + b.y) / 2 - (b.x - a.x) * 0.08;
    const w = Math.min(3.5, 1.1 + count * 0.45);
    const cls = `edge${viaAll === "1" ? " via-all" : ""}${isCur ? " cur" : ""}`;
    out += `<path class="${cls}" d="M ${a.x} ${a.y} Q ${mx} ${my} ${b.x} ${b.y}" stroke-width="${w}" marker-end="url(#ah)" />`;
    if (count > 1 && viaAll === "0") {
      out += `<text class="count" x="${mx}" y="${my}" text-anchor="middle">${count}</text>`;
    }
  });

  names.forEach(name => {
    const p = pos[name];
    const m = state.members[name] || { state: "waiting" };
    const hot = cur && (cur.from === name || cur.to === name);
    const dotFill = m.state === "working" ? "var(--sw-success)" : (m.state === "done" ? "var(--sw-primary)" : "var(--sw-fg-faint)");
    out += `<g class="node${hot ? " hot" : ""}">
      <rect class="node-box" x="${p.x - 62}" y="${p.y - 19}" width="124" height="38" rx="8" />
      <circle cx="${p.x - 48}" cy="${p.y}" r="3.5" fill="${dotFill}" />
      <text class="node-label" x="${p.x + 4}" y="${p.y + 4}" text-anchor="middle">${esc(name)}</text>
    </g>`;
  });
  svg.innerHTML = out;

  document.getElementById("replay-label").textContent = t("replay_label")(maxSeq, posts.length);
  document.getElementById("replay-caption").innerHTML = cur
    ? `<strong>${esc(cur.from)}</strong> → <span class="mention">@${esc(cur.to)}</span> <span class="ref seq-ref">#${cur.seq}</span> <span class="tag-pill ${esc(cur.tag)}">[${esc(cur.tag)}]</span><div style="margin-top:4px;">${esc(cur.text)}</div>`
    : esc(t("no_posts_yet"));
}

function renderRaw() {
  const pre = document.getElementById("raw");
  if (rawMode === "state") {
    pre.textContent = JSON.stringify(state, null, 2);
  } else {
    pre.textContent = posts.map(p => JSON.stringify(p)).join("\n");
  }
}

function renderAll() {
  applyStaticI18n();
  renderHeader();
  renderOverview();
  renderBoardControls();
  renderFeed();
  renderMembers();
  const slider = document.getElementById("replay-slider");
  renderGraph(Number(slider.value) || posts.length);
  renderRaw();
}

function bindEvents() {
  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      lang = btn.dataset.lang === "zh" ? "zh" : "en";
      try { localStorage.setItem("swarm_board_lang", lang); } catch {}
      renderAll();
    });
  });

  document.querySelectorAll(".tab").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach(b => { b.classList.remove("active"); b.setAttribute("aria-selected", "false"); });
      document.querySelectorAll(".tab-body").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });

  document.getElementById("f-toggle").addEventListener("click", e => {
    const box = document.getElementById("filters");
    const open = box.classList.toggle("hidden") === false;
    e.currentTarget.setAttribute("aria-expanded", String(open));
  });
  ["f-search", "f-agent", "f-tag"].forEach(id => {
    document.getElementById(id).addEventListener("input", renderFeed);
  });

  document.getElementById("ov-prog-toggle").addEventListener("click", e => {
    const body = document.getElementById("ov-prog-body");
    const open = body.classList.toggle("hidden") === false;
    e.currentTarget.setAttribute("aria-expanded", String(open));
  });

  const slider = document.getElementById("replay-slider");
  slider.max = String(Math.max(1, posts.length));
  slider.value = String(Math.max(1, posts.length));
  const setSeq = v => {
    const clamped = Math.max(1, Math.min(Math.max(1, posts.length), v));
    slider.value = String(clamped);
    document.getElementById("replay-live").classList.toggle("on", clamped >= posts.length);
    renderGraph(clamped);
  };
  slider.addEventListener("input", () => setSeq(Number(slider.value)));
  document.getElementById("replay-start").addEventListener("click", () => setSeq(1));
  document.getElementById("replay-back").addEventListener("click", () => setSeq(Number(slider.value) - 1));
  document.getElementById("replay-fwd").addEventListener("click", () => setSeq(Number(slider.value) + 1));
  document.getElementById("replay-live").addEventListener("click", () => setSeq(posts.length));
  document.getElementById("g-all").addEventListener("change", () => renderGraph(Number(slider.value)));

  const playBtn = document.getElementById("replay-play");
  playBtn.addEventListener("click", () => {
    if (playTimer) { clearInterval(playTimer); playTimer = null; playBtn.textContent = "▶"; return; }
    let cur = Number(slider.value) >= posts.length ? 1 : Number(slider.value);
    setSeq(cur);
    playBtn.textContent = "❚❚";
    const speed = Number(document.getElementById("replay-speed").value) || 1;
    playTimer = setInterval(() => {
      cur += 1;
      if (cur > posts.length) { clearInterval(playTimer); playTimer = null; playBtn.textContent = "▶"; return; }
      setSeq(cur);
    }, Math.round(900 / speed));
  });

  document.querySelectorAll(".raw-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      rawMode = btn.dataset.raw;
      document.querySelectorAll(".raw-btn").forEach(b => b.classList.toggle("on", b === btn));
      renderRaw();
    });
  });

  document.getElementById("raw-copy").addEventListener("click", async e => {
    const text = document.getElementById("raw").textContent;
    try {
      await navigator.clipboard.writeText(text);
      e.currentTarget.textContent = t("copied");
      setTimeout(() => { e.currentTarget.textContent = t("copy"); }, 1200);
    } catch {}
  });
}

bindEvents();
renderAll();
</script>
</body>
</html>
"""


def detect_lang(state: dict[str, Any], requested: str) -> str:
    if requested in ("en", "zh"):
        return requested
    sample = f"{state.get('title', '')} {state.get('goal', '')}"
    return "zh" if re.search(r"[\u4e00-\u9fff]", sample) else "en"


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Swarm Board HTML for Gemini Desktop Canvas.")
    parser.add_argument("--dir", required=True, help="Swarm directory containing state.json and board.jsonl")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    parser.add_argument("--lang", choices=["auto", "en", "zh"], default="auto", help="Initial UI language (default: auto)")
    args = parser.parse_args()

    swarm_dir = Path(args.dir).expanduser().resolve()
    state = json.loads((swarm_dir / "state.json").read_text(encoding="utf-8"))
    board_path = swarm_dir / "board.jsonl"
    posts: list[dict[str, Any]] = []
    if board_path.exists():
        for line in board_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                posts.append(json.loads(line))

    resolved_lang = detect_lang(state, args.lang)
    payload = json.dumps({"state": state, "posts": posts, "lang": resolved_lang}, ensure_ascii=False).replace("</", "<\\/")
    rendered = (
        HTML_TEMPLATE
        .replace("__HTML_LANG__", "zh-CN" if resolved_lang == "zh" else "en")
        .replace("__TITLE__", html.escape(state.get("title", "Swarm")))
        .replace("__DATA_JSON__", payload)
    )

    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(out_path), "posts": len(posts), "lang": resolved_lang}, ensure_ascii=False))


if __name__ == "__main__":
    main()
