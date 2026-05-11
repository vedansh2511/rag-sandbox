"""CLI runner — loads eval_set.json, runs all four configs, prints the table.

Usage: python -m scripts.run_eval [path/to/eval_set.json]
"""
from __future__ import annotations

import sys
from pathlib import Path

from app.eval import evaluate_all, format_markdown_table, load_eval_set


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "eval_set.json")
    if not path.exists():
        print(f"eval set not found: {path}", file=sys.stderr)
        return 1
    items = load_eval_set(path)
    print(f"Running eval on {len(items)} items across 4 configs...\n", file=sys.stderr)
    results = evaluate_all(items)
    print(format_markdown_table(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
