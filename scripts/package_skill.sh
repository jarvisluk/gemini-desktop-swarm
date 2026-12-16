#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SKILL_DIR="$ROOT_DIR/skills/swarm"
DIST_DIR="$ROOT_DIR/dist"
OUT_ZIP="$DIST_DIR/swarm.zip"

mkdir -p "$DIST_DIR"
rm -f "$OUT_ZIP"

(
  cd "$SKILL_DIR"
  zip -r "$OUT_ZIP" SKILL.md references scripts -x "*.pyc" "*__pycache__*" "*.DS_Store"
)

echo "Packaged: $OUT_ZIP"
ls -lh "$OUT_ZIP"
