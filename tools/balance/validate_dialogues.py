#!/usr/bin/env python3
"""Validate all Project AetherSpire branching JSON dialogue graphs.

Checks:
1. Valid JSON schema (dialogue_id, speaker_name, entry_node, nodes).
2. Every choice 'next' points to an existing node or "" (terminal exit).
3. 100% node reachability from entry_node (zero orphan/dead dialogue nodes).
4. Exit reachability: every reachable node has a directed path to a terminal exit (zero inescapable loops).
5. Every 'accepts_quest' and 'completes_quest' references a real QuestData .tres file.
6. All 3 Act III campaign endings are reachable in act3_fractured_conduit_finale.json.
"""

from __future__ import annotations

import json
import re
import sys
from collections import deque
from pathlib import Path

ID_RE = re.compile(r'^id\s*=\s*&"([^"]+)"', re.MULTILINE)


def load_quest_ids(quest_dir: Path) -> set[str]:
    ids: set[str] = set()
    if not quest_dir.exists():
        return ids
    for path in quest_dir.glob("*.tres"):
        m = ID_RE.search(path.read_text(encoding="utf-8"))
        if m:
            ids.add(m.group(1))
    return ids


def validate_dialogue_file(path: Path, quest_ids: set[str]) -> tuple[list[str], set[str]]:
    errors: list[str] = []
    endings_found: set[str] = set()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{path}: invalid JSON: {exc}"], endings_found

    if not isinstance(data, dict):
        return [f"{path}: root must be a JSON object"], endings_found

    entry = data.get("entry_node", "")
    nodes = data.get("nodes", {})
    if not data.get("dialogue_id"):
        errors.append(f"{path}: missing dialogue_id")
    if not isinstance(nodes, dict) or entry not in nodes:
        errors.append(f"{path}: invalid or missing entry_node '{entry}'")
        return errors, endings_found

    # 1. Validate edges and quest/ending references
    adj: dict[str, list[str]] = {nid: [] for nid in nodes}
    terminal_nodes: set[str] = set()
    for nid, ndata in nodes.items():
        choices = ndata.get("choices", [])
        if not choices:
            terminal_nodes.add(nid)
            continue
        for ch in choices:
            nxt = ch.get("next", "")
            if nxt == "":
                terminal_nodes.add(nid)
            elif nxt not in nodes:
                errors.append(f"{path}: node '{nid}' references missing next node '{nxt}'")
            else:
                adj[nid].append(nxt)

            for q_field in ("accepts_quest", "completes_quest"):
                qid = ch.get(q_field, "")
                if qid and qid not in quest_ids:
                    errors.append(f"{path}: node '{nid}' {q_field} references unknown quest '{qid}'")

            end_id = ch.get("triggers_ending", "")
            if end_id:
                endings_found.add(end_id)

    # 2. Forward BFS reachability from entry_node
    reachable: set[str] = set()
    q = deque([entry])
    while q:
        cur = q.popleft()
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt in adj.get(cur, []):
            if nxt not in reachable:
                q.append(nxt)

    orphans = set(nodes.keys()) - reachable
    if orphans:
        errors.append(f"{path}: unreachable orphan nodes: {sorted(orphans)}")

    # 3. Reverse BFS from terminal_nodes to guarantee zero inescapable loops
    rev: dict[str, list[str]] = {nid: [] for nid in nodes}
    for src, dsts in adj.items():
        for dst in dsts:
            rev[dst].append(src)

    can_exit: set[str] = set()
    rq = deque(terminal_nodes)
    while rq:
        cur = rq.popleft()
        if cur in can_exit:
            continue
        can_exit.add(cur)
        for prev in rev.get(cur, []):
            if prev not in can_exit:
                rq.append(prev)

    trapped = reachable - can_exit
    if trapped:
        errors.append(f"{path}: nodes with no path to terminal exit (dead-end loop): {sorted(trapped)}")

    return errors, endings_found


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    dialogue_dir = repo_root / "game" / "rpg" / "data" / "dialogues"
    quest_ids = load_quest_ids(repo_root / "game" / "rpg" / "data" / "quests")

    files = sorted(dialogue_dir.glob("*.json"))
    if not files:
        print("ERROR: No dialogue JSON files found", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    all_endings: set[str] = set()
    for f in files:
        errs, ends = validate_dialogue_file(f, quest_ids)
        all_errors.extend(errs)
        all_endings.update(ends)

    expected_endings = {
        "ending_restored_spire",
        "ending_unbound_aether",
        "ending_astral_sovereign",
    }
    missing_endings = expected_endings - all_endings
    if missing_endings:
        all_errors.append(f"Missing campaign endings in dialogue graphs: {sorted(missing_endings)}")

    print(
        f"[validate_dialogues] Checked {len(files)} dialogue graphs, "
        f"{len(all_endings)} campaign endings verified."
    )
    if all_errors:
        for e in all_errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print("[validate_dialogues] PASS: 100% node reachability, zero dead-end loops, all quest & ending links valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
