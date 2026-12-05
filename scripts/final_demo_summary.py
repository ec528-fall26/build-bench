"""Summarise the final-demo passes: one row per case, one column per pass.

    python3 scripts/final_demo_summary.py [~/final-demo-runs] [--json out.json]

Reads <root>/pass-*/<case>/record.json written by scripts/final_demo_runs.sh.
html-xml-utils is reported apart from the repair count: its unmodified source
also builds in the local validator, so a pass there is not evidence of a repair.
Standard library only.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

ORDER = ["rcran", "libunwind", "rust-subversion", "html-xml-utils", "ectrans", "pybigwig",
         "libmceliece", "libbpp-core", "libbpp-qt", "python-intbitset", "libevtx"]
NOT_EVIDENCE = {"html-xml-utils"}


def load(root: Path) -> dict:
    runs: dict = {}
    for record in sorted(root.glob("pass-*/*/record.json")):
        pass_name, case = record.parent.parent.name, record.parent.name
        try:
            runs.setdefault(pass_name, {})[case] = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return runs


PRE_APPLIED = "Stopped by the controller: the verified repair"
BASELINE = "[controller: baseline"


def how(row: dict) -> str:
    """Who made the repair: 'recipe' (a controller-applied recipe ended the run
    before any model turn), 'baseline' (the model, plus a baseline recipe the
    controller added afterwards) or 'model'. Read from the agent's exact stop
    messages (loop.py), not from the word "controller", which other notes use too."""
    message = str(row.get("agent_message") or "")
    if PRE_APPLIED in message:
        return "recipe"
    if BASELINE in message:
        return "baseline"
    return "model"


def count(value):
    """The records keep one entry per model turn (or attempt); show how many."""
    return len(value) if isinstance(value, list) else value


def cell(row: dict | None) -> str:
    if row is None:
        return "-"
    if not row.get("repaired"):
        return f"FAIL {row.get('termination_reason', '?')}"
    return f"OK {row.get('wall_seconds', 0):.0f}s {how(row)} t={count(row.get('turns', '?'))}"


def main(argv: list[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Summarise the final-demo passes.")
    parser.add_argument("root", nargs="?", type=Path, default=Path.home() / "final-demo-runs")
    parser.add_argument("--json", type=Path, help="also write the per-case records here")
    options = parser.parse_args(argv)
    root = options.root.expanduser()
    runs = load(root)
    if not runs:
        print(f"No records under {root}")
        return 1
    passes = sorted(runs)
    cases = [c for c in ORDER if any(c in runs[p] for p in passes)]
    cases += sorted({c for p in passes for c in runs[p]} - set(cases))
    width = max(len(c) for c in cases) + 4
    print("case".ljust(width) + "".join(p.ljust(30) for p in passes))
    for case in cases:
        mark = " *" if case in NOT_EVIDENCE else ""
        print((case + mark).ljust(width) + "".join(cell(runs[p].get(case)).ljust(30) for p in passes))
    print()
    for p in passes:
        rows = runs[p]
        counted = {c: r for c, r in rows.items() if c not in NOT_EVIDENCE}
        ok = sum(1 for r in counted.values() if r.get("repaired"))
        kinds = {kind: sum(1 for r in counted.values() if r.get("repaired") and how(r) == kind)
                 for kind in ("recipe", "baseline", "model")}
        print(f"{p}: {ok}/{len(counted)} repaired (excluding html-xml-utils*): {kinds['recipe']} by a recipe the "
              f"controller applied before any model turn, {kinds['model']} by the model, {kinds['baseline']} by the "
              f"model plus a baseline recipe; html-xml-utils "
              f"{'passed' if rows.get('html-xml-utils', {}).get('repaired') else 'not passed/not run'}")
    print("* unmodified source also builds in the local validator; not counted as a repair")
    if options.json:
        target = options.json.expanduser()
        target.write_text(json.dumps({p: {c: {k: r.get(k) for k in (
            "repaired", "termination_reason", "wall_seconds", "turns", "attempts", "agent_termination",
            "agent_message", "edits_applied", "edits_proposed")} | {"made_by": how(r), "turns": count(r.get("turns")), "attempts": count(r.get("attempts"))}
            for c, r in runs[p].items()}
            for p in passes}, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
