#!/usr/bin/env python3
"""Toy deterministic harness for the demo skill."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED_PHRASES = [
    "observed facts",
    "open questions",
    "acceptance checks",
    "failure paths",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    text = Path(args.target).read_text(encoding="utf-8").lower()
    missing = [phrase for phrase in REQUIRED_PHRASES if phrase not in text]
    score = (len(REQUIRED_PHRASES) - len(missing)) / len(REQUIRED_PHRASES)
    result = {
        "schema_version": "demo-eval/v1",
        "score": score,
        "passed": not missing,
        "missing": missing,
        "required_phrases": REQUIRED_PHRASES,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
