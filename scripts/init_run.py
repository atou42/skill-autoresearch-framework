#!/usr/bin/env python3
"""Create a skill autoresearch run bundle."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone


LEDGER_HEADER = [
    "timestamp",
    "experiment_id",
    "hypothesis",
    "changed_files",
    "decision",
    "primary_metric_before",
    "primary_metric_after",
    "blocker_regression",
    "cleared_failure_modes",
    "new_failure_modes",
    "reviewer_summary",
    "keep_version",
    "notes",
]


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-name", required=True)
    parser.add_argument("--target-type", required=True, choices=["skill", "workflow", "reviewer", "prompt", "checker"])
    parser.add_argument("--profile-name", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    run_dir = Path(args.output_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    for child in ["iterations", "reports", "patches", "profiles"]:
        (run_dir / child).mkdir(exist_ok=True)

    now = datetime.now(timezone.utc).isoformat()
    profile_id = args.profile_name.lower().replace(" ", "-").replace("_", "-")

    write_json(
        run_dir / "baseline.json",
        {
            "schema_version": "skill-autoresearch-baseline/v1",
            "created_at": now,
            "target_name": args.target_name,
            "target_type": args.target_type,
            "accepted_version": None,
            "primary_metric": None,
            "known_failure_modes": [],
            "frozen_harness": {
                "description": "Fill this before the first mutation.",
                "paths": [],
                "commands": [],
            },
        },
    )

    write_json(
        run_dir / "mutation-policy.json",
        {
            "schema_version": "skill-autoresearch-mutation-policy/v1",
            "mutable_paths": [],
            "frozen_paths": [],
            "must_preserve": [],
            "forbidden_drift_patterns": [],
            "max_consecutive_non_improving_iterations": 3,
        },
    )

    write_json(
        run_dir / "promotion-policy.json",
        {
            "schema_version": "skill-autoresearch-promotion-policy/v1",
            "keep_requires": [
                "blocker gates pass",
                "mutation policy respected",
                "evidence shows improvement or simplification without regression",
                "keep version is recorded",
            ],
            "discard_if": [
                "blocker regression appears",
                "severe new failure appears",
                "change is too large to attribute",
                "claimed gain lacks evidence",
            ],
        },
    )

    profile = {
        "schema_version": "skill-autoresearch-profile/v1",
        "profile_id": profile_id,
        "target": {
            "name": args.target_name,
            "type": args.target_type,
            "repo": ".",
        },
        "commands": {
            "prepare": [],
            "mutate": "",
            "evaluate": [],
            "decide": "",
            "on_keep": [],
            "on_discard": [],
            "on_blocked": [],
            "on_escalate": [],
            "on_stop": [],
        },
    }
    write_json(run_dir / "profiles" / f"{profile_id}.json", profile)
    write_json(
        run_dir / "experiments-manifest.json",
        {
            "schema_version": "skill-autoresearch-manifest/v1",
            "default_profile": profile_id,
            "profiles": [{"id": profile_id, "path": f"profiles/{profile_id}.json", "enabled": True}],
        },
    )

    ledger = run_dir / "experiment-ledger.tsv"
    if not ledger.exists():
        ledger.write_text("\t".join(LEDGER_HEADER) + "\n", encoding="utf-8")

    (run_dir / "README.md").write_text(
        f"# {args.target_name} Autoresearch Run\n\n"
        "Fill baseline, mutation policy, promotion policy, and profile commands before running mutations.\n",
        encoding="utf-8",
    )

    print(json.dumps({"run_dir": str(run_dir), "profile_id": profile_id}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
