#!/usr/bin/env python3
"""Toy decider for the demo harness output."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval", required=True)
    parser.add_argument("--mutation", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    eval_result = json.loads(Path(args.eval).read_text(encoding="utf-8"))
    mutation = json.loads(Path(args.mutation).read_text(encoding="utf-8"))
    passed = bool(eval_result["passed"])

    decision = {
        "decision": "keep" if passed else "discard",
        "reviewer_summary": "Demo harness passed after adding required verification sections." if passed else "Demo harness still reports missing sections.",
        "primary_metric_before": "unknown",
        "primary_metric_after": str(eval_result["score"]),
        "dimension_scores_before": {},
        "dimension_scores_after": {"required_phrase_coverage": eval_result["score"]},
        "dimension_deltas": {},
        "blocker_regression": False,
        "cleared_failure_modes": [mutation.get("failure_cluster", "")] if passed else [],
        "new_failure_modes": eval_result.get("missing", []),
        "adversarial_result": "PASS" if passed else "FAIL",
        "keep_version": mutation.get("direction_fingerprint", "") if passed else "",
        "notes": "Toy demo only. Real runs should record a git commit hash for keep.",
    }
    Path(args.out).write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
