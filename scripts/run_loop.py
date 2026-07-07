#!/usr/bin/env python3
"""Run one or more skill autoresearch iterations from a profile."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def replace_placeholders(command: str, values: dict[str, str]) -> str:
    for key, value in values.items():
        command = command.replace(f"<{key}>", value)
    return command


def run_command(command: str, cwd: Path, log_path: Path, values: dict[str, str]) -> None:
    expanded = replace_placeholders(command, values)
    result = subprocess.run(expanded, cwd=cwd, shell=True, text=True, capture_output=True)
    record = {
        "ts": now(),
        "command": expanded,
        "cwd": str(cwd),
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
    existing = []
    if log_path.exists():
        existing = json.loads(log_path.read_text(encoding="utf-8"))
    existing.append(record)
    write_json(log_path, existing)
    if result.returncode != 0:
        raise SystemExit(f"Command failed: {expanded}\n{result.stderr}")


def git_snapshot(repo: Path) -> dict[str, Any]:
    def git(args: list[str]) -> str:
        result = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True)
        if result.returncode != 0:
            return ""
        return result.stdout.strip()

    return {
        "captured_at": now(),
        "repo": str(repo),
        "head": git(["rev-parse", "HEAD"]),
        "status_short": git(["status", "--short"]),
    }


def next_experiment_id(iterations_dir: Path) -> str:
    existing = sorted(path.name for path in iterations_dir.glob("exp-*") if path.is_dir())
    if not existing:
        return "exp-001"
    last = int(existing[-1].split("-")[-1])
    return f"exp-{last + 1:03d}"


def append_ledger(run_dir: Path, experiment_id: str, mutation: dict[str, Any], decision: dict[str, Any]) -> None:
    ledger = run_dir / "experiment-ledger.tsv"
    if not ledger.exists():
        ledger.write_text("\t".join(LEDGER_HEADER) + "\n", encoding="utf-8")

    row = {
        "timestamp": now(),
        "experiment_id": experiment_id,
        "hypothesis": mutation.get("hypothesis", ""),
        "changed_files": ";".join(mutation.get("changed_files", [])),
        "decision": decision.get("decision", ""),
        "primary_metric_before": str(decision.get("primary_metric_before", "")),
        "primary_metric_after": str(decision.get("primary_metric_after", "")),
        "blocker_regression": str(decision.get("blocker_regression", "")),
        "cleared_failure_modes": ";".join(decision.get("cleared_failure_modes", [])),
        "new_failure_modes": ";".join(decision.get("new_failure_modes", [])),
        "reviewer_summary": decision.get("reviewer_summary", ""),
        "keep_version": decision.get("keep_version", decision.get("keep_commit_hash", "")),
        "notes": decision.get("notes", ""),
    }
    ledger.write_text(
        ledger.read_text(encoding="utf-8") + "\t".join(row[column] for column in LEDGER_HEADER) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--profile-path", required=True)
    parser.add_argument("--max-iterations", type=int, default=1)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    profile = read_json(Path(args.profile_path).resolve())
    target_repo = Path(profile["target"].get("repo", ".")).resolve()
    commands = profile["commands"]
    limit = 1 if args.once else args.max_iterations

    for _ in range(limit):
        experiment_id = next_experiment_id(run_dir / "iterations")
        iteration_dir = run_dir / "iterations" / experiment_id
        results_dir = iteration_dir / "results"
        iteration_dir.mkdir(parents=True, exist_ok=True)
        results_dir.mkdir(exist_ok=True)

        paths = {
            "run-dir": str(run_dir),
            "experiment-id": experiment_id,
            "iteration-dir": str(iteration_dir),
            "results-dir": str(results_dir),
            "mutation-result-path": str(iteration_dir / "mutation-result.json"),
            "decision-path": str(iteration_dir / "decision.json"),
            "command-log-path": str(iteration_dir / "command-log.json"),
            "git-before-path": str(iteration_dir / "git-before.json"),
            "git-after-path": str(iteration_dir / "git-after.json"),
            "target-repo": str(target_repo),
        }

        write_json(iteration_dir / "git-before.json", git_snapshot(target_repo))

        for command in commands.get("prepare", []):
            run_command(command, target_repo, iteration_dir / "command-log.json", paths)

        if not commands.get("mutate"):
            raise SystemExit("Profile is missing commands.mutate")
        run_command(commands["mutate"], target_repo, iteration_dir / "command-log.json", paths)

        mutation_path = iteration_dir / "mutation-result.json"
        if not mutation_path.exists():
            raise SystemExit("Mutation command did not write mutation-result.json")
        mutation = read_json(mutation_path)

        for command in commands.get("evaluate", []):
            run_command(command, target_repo, iteration_dir / "command-log.json", paths)

        if not commands.get("decide"):
            raise SystemExit("Profile is missing commands.decide")
        run_command(commands["decide"], target_repo, iteration_dir / "command-log.json", paths)

        decision_path = iteration_dir / "decision.json"
        if not decision_path.exists():
            raise SystemExit("Decision command did not write decision.json")
        decision = read_json(decision_path)
        decision_name = decision.get("decision")

        hook_key = f"on_{decision_name}"
        for command in commands.get(hook_key, []):
            run_command(command, target_repo, iteration_dir / "command-log.json", paths)

        write_json(iteration_dir / "git-after.json", git_snapshot(target_repo))
        append_ledger(run_dir, experiment_id, mutation, decision)
        write_json(run_dir / "controller-state.json", {"status": "idle", "last_experiment_id": experiment_id, "updated_at": now()})

        print(json.dumps({"experiment_id": experiment_id, "decision": decision_name}, ensure_ascii=False))


if __name__ == "__main__":
    main()
