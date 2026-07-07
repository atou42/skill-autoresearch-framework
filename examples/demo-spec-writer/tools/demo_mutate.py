#!/usr/bin/env python3
"""Toy mutator that adds missing spec-writing obligations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


PATCH = """

Always include these sections:

- Observed facts
- Open questions
- Acceptance checks
- Failure paths
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    target = Path(args.target)
    text = target.read_text(encoding="utf-8")
    if "Acceptance checks" not in text:
        target.write_text(text.rstrip() + PATCH, encoding="utf-8")

    result = {
        "status": "candidate",
        "hypothesis": "Adding explicit acceptance and failure-path obligations should satisfy the executable-spec harness.",
        "failure_cluster": "missing-verification-sections",
        "direction_fingerprint": "demo-add-acceptance-failure-paths-v1",
        "changed_files": [str(target)],
    }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
