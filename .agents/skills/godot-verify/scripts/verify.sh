#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
GAME_DIR="${REPO_ROOT}/game"
GODOT_BIN="${GODOT_BIN:-godot}"

echo "[godot-verify] Using Godot: $(command -v "${GODOT_BIN}")"
"${GODOT_BIN}" --version

echo "[godot-verify] Step 1: Headless import & script validation..."
"${GODOT_BIN}" --headless --path "${GAME_DIR}" --import --quit

echo "[godot-verify] Step 2: Running GUT unit test suite..."
"${GODOT_BIN}" --headless --path "${GAME_DIR}" -s addons/gut/gut_cmdln.gd -gdir=res://tests/unit -gexit

echo "[godot-verify] ALL CHECKS PASSED."
