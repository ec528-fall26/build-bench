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


def cell(row: dict | None) -> str:
    if row is None:
        return "-"
    controller = "controller" in str(row.get("agent_message") or "").lower()
    if row.get("repaired"):
        return f"OK {row.get('wall_seconds', 0):.0f}s" + (" (ctl)" if controller else "")
    return f"FAIL {row.get('termination_reason', '?')}"


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    root = Path(args[0]).expanduser() if args else Path.home() / "final-demo-runs"
    runs = load(root)
    if not runs:
        print(f"No records under {root}")
        return 1
    passes = sorted(runs)
    cases = [c for c in ORDER if any(c in runs[p] for p in passes)]
    cases += sorted({c for p in passes for c in runs[p]} - set(cases))
    width = max(len(c) for c in cases) + 4
    print("case".ljust(width) + "".join(p.ljust(26) for p in passes))
    for case in cases:
        mark = " *" if case in NOT_EVIDENCE else ""
        print((case + mark).ljust(width) + "".join(cell(runs[p].get(case)).ljust(26) for p in passes))
    print()
    for p in passes:
        rows = runs[p]
        counted = {c: r for c, r in rows.items() if c not in NOT_EVIDENCE}
        ok = sum(1 for r in counted.values() if r.get("repaired"))
        ctl = sum(1 for r in counted.values() if r.get("repaired")
                  and "controller" in str(r.get("agent_message") or "").lower())
        print(f"{p}: {ok}/{len(counted)} repaired (excluding html-xml-utils*), {ctl} by a controller-applied "
              f"recipe; html-xml-utils {'passed' if rows.get('html-xml-utils', {}).get('repaired') else 'not passed/not run'}")
    print("* unmodified source also builds in the local validator; not counted as a repair")
    if "--json" in argv:
        target = Path(argv[argv.index("--json") + 1])
        target.write_text(json.dumps({p: {c: {k: r.get(k) for k in (
            "repaired", "termination_reason", "wall_seconds", "turns", "agent_termination",
            "agent_message", "edits_applied", "edits_proposed")} for c, r in runs[p].items()}
            for p in passes}, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
