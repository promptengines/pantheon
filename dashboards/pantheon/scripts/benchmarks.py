#!/usr/bin/env python3
"""
Pantheon Dashboard — Benchmarks data layer.

Reads:
  - ./benchmarks/tasks.json           (catalogue — curated, committed)
  - ~/.hermes/benchmarks/runs.jsonl   (runs log — one JSON object per line)

Emits one of:
  - scorecard      : per-Deity fitness summary (for the Benchmarks tab grid)
  - deity <id>     : full drill-down for one Deity (runs per task, latest stack)
  - tasks          : raw catalogue passthrough

Usage:
  python3 benchmarks.py scorecard
  python3 benchmarks.py deity thoth
  python3 benchmarks.py tasks

Runs are written via the /api/benchmarks/runs POST endpoint (serve.py), which
appends one JSON line. This file never mutates runs.jsonl — it's read-only here.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from pathlib import Path
from collections import defaultdict

HOME = Path.home()
ROOT = Path(__file__).resolve().parent.parent
TASKS_PATH = ROOT / "benchmarks" / "tasks.json"
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))
RUNS_PATH = HERMES_HOME / "benchmarks" / "runs.jsonl"


def load_tasks() -> list[dict]:
    if not TASKS_PATH.exists():
        return []
    data = json.loads(TASKS_PATH.read_text())
    return data.get("tasks", [])


def load_runs() -> list[dict]:
    if not RUNS_PATH.exists():
        return []
    runs: list[dict] = []
    for line in RUNS_PATH.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            runs.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    runs.sort(key=lambda r: r.get("ts", ""))
    return runs


def stack_fingerprint(run: dict) -> str:
    """Short human label for 'which stack ran this'."""
    s = run.get("model_stack", {})
    chat = s.get("chat", "?")
    prov = s.get("chat_provider", "?")
    return f"{chat} @ {prov}"


def compute_scorecard() -> dict:
    tasks = load_tasks()
    runs = load_runs()

    # Index tasks by deity and task_id.
    tasks_by_deity: dict[str, list[dict]] = defaultdict(list)
    for t in tasks:
        tasks_by_deity[t["deity"]].append(t)
    tasks_by_id = {t["task_id"]: t for t in tasks}

    runs_by_deity: dict[str, list[dict]] = defaultdict(list)
    runs_by_task: dict[str, list[dict]] = defaultdict(list)
    for r in runs:
        runs_by_deity[r.get("deity", "?")].append(r)
        runs_by_task[r.get("task_id", "?")].append(r)

    cards = []
    for deity, deity_tasks in tasks_by_deity.items():
        critical = next((t for t in deity_tasks if t.get("critical")), None)
        deity_runs = runs_by_deity.get(deity, [])

        # Role fitness: weighted by criticality — critical task's score counts 2x.
        fitness_components: list[tuple[float, float]] = []  # (score, weight)
        tasks_passing = 0
        tasks_with_runs = 0
        task_summaries = []
        for t in deity_tasks:
            tr = runs_by_task.get(t["task_id"], [])
            if not tr:
                task_summaries.append({
                    "task_id": t["task_id"], "title": t["title"],
                    "critical": bool(t.get("critical")),
                    "runs": 0, "latest_score": None, "latest_pass": None,
                    "latest_ts": None, "latest_stack": None,
                })
                continue
            latest = tr[-1]
            weight = 2.0 if t.get("critical") else 1.0
            score = float(latest.get("score", 0.0))
            fitness_components.append((score, weight))
            tasks_with_runs += 1
            if latest.get("pass"):
                tasks_passing += 1
            task_summaries.append({
                "task_id": t["task_id"], "title": t["title"],
                "critical": bool(t.get("critical")),
                "runs": len(tr),
                "latest_score": round(score, 3),
                "latest_pass": bool(latest.get("pass")),
                "latest_ts": latest.get("ts"),
                "latest_stack": stack_fingerprint(latest),
            })

        if fitness_components:
            total_w = sum(w for _, w in fitness_components)
            fitness = sum(s * w for s, w in fitness_components) / total_w
            fitness_100 = round(fitness * 100)
        else:
            fitness_100 = None

        # Regression: compare latest-stack avg vs prior-stack avg for critical task.
        regression_delta = None
        regression_stack_prev = None
        regression_stack_curr = None
        if critical:
            cruns = runs_by_task.get(critical["task_id"], [])
            if len(cruns) >= 2:
                latest_hash = cruns[-1].get("stack_hash")
                curr_runs = [r for r in cruns if r.get("stack_hash") == latest_hash]
                prev_runs = [r for r in cruns if r.get("stack_hash") != latest_hash]
                if prev_runs and curr_runs:
                    curr_avg = statistics.mean(float(r.get("score", 0.0)) for r in curr_runs)
                    prev_avg = statistics.mean(float(r.get("score", 0.0)) for r in prev_runs)
                    regression_delta = round((curr_avg - prev_avg) * 100, 1)
                    regression_stack_prev = stack_fingerprint(prev_runs[-1])
                    regression_stack_curr = stack_fingerprint(curr_runs[-1])

        # Cost-per-pass over all runs.
        passes = [r for r in deity_runs if r.get("pass")]
        total_cost = sum(float(r.get("cost_usd") or 0) for r in deity_runs)
        cost_per_pass = (total_cost / len(passes)) if passes else None

        # Fitness trend (rolling latest score across last 5 runs, any task).
        trend = [round(float(r.get("score", 0)) * 100) for r in deity_runs[-5:]]

        # Robustness: stddev across repeats of same (task, stack). 1 = identical, 0 = chaotic.
        robustness_samples = []
        buckets = defaultdict(list)
        for r in deity_runs:
            buckets[(r.get("task_id"), r.get("stack_hash"))].append(float(r.get("score", 0)))
        for _, scores in buckets.items():
            if len(scores) >= 2:
                robustness_samples.append(statistics.pstdev(scores))
        robustness = None
        if robustness_samples:
            # Map average stddev → 0..1 (stddev of 0 = 1.0; stddev of 0.25+ = 0)
            avg_std = statistics.mean(robustness_samples)
            robustness = max(0.0, 1.0 - (avg_std / 0.25))

        cards.append({
            "deity": deity,
            "deity_display": critical.get("deity_display") if critical else deity_tasks[0].get("deity_display", deity),
            "domain": critical.get("domain") if critical else None,
            "role_fitness": fitness_100,
            "fitness_trend": trend,
            "tasks_total": len(deity_tasks),
            "tasks_with_runs": tasks_with_runs,
            "tasks_passing": tasks_passing,
            "tasks_failing_latest": [
                ts["task_id"] for ts in task_summaries
                if ts.get("latest_pass") is False
            ],
            "regression_delta": regression_delta,
            "regression_stack_prev": regression_stack_prev,
            "regression_stack_curr": regression_stack_curr,
            "cost_per_pass_usd": round(cost_per_pass, 4) if cost_per_pass is not None else None,
            "last_run_at": deity_runs[-1].get("ts") if deity_runs else None,
            "robustness": round(robustness, 3) if robustness is not None else None,
            "tasks": task_summaries,
            "critical_task_id": critical.get("task_id") if critical else None,
        })

    # Sort with most-acting first, but keep deity-tab-ish alphabetical feel.
    order = ["default", "dzambhala", "thoth", "metis", "mahakala", "prometheus", "saraswati", "hephaestus"]
    cards.sort(key=lambda c: order.index(c["deity"]) if c["deity"] in order else 99)

    # Overall pantheon roll-up.
    with_fitness = [c["role_fitness"] for c in cards if c["role_fitness"] is not None]
    summary = {
        "deity_count": len(cards),
        "benchmarked_count": len(with_fitness),
        "pantheon_fitness": round(statistics.mean(with_fitness)) if with_fitness else None,
        "total_runs": len(runs),
        "last_run_at": runs[-1].get("ts") if runs else None,
    }

    return {"summary": summary, "cards": cards}


def compute_deity_drilldown(deity: str) -> dict:
    tasks = load_tasks()
    runs = load_runs()
    deity_tasks = [t for t in tasks if t["deity"] == deity]
    deity_runs = [r for r in runs if r.get("deity") == deity]
    if not deity_tasks:
        return {"ok": False, "error": f"no tasks registered for deity '{deity}'"}

    runs_by_task: dict[str, list[dict]] = defaultdict(list)
    for r in deity_runs:
        runs_by_task[r.get("task_id", "?")].append(r)

    task_blocks = []
    for t in deity_tasks:
        tr = runs_by_task.get(t["task_id"], [])
        task_blocks.append({
            "task": t,
            "runs": tr,
            "run_count": len(tr),
            "latest": tr[-1] if tr else None,
        })

    return {
        "ok": True,
        "deity": deity,
        "deity_display": deity_tasks[0].get("deity_display", deity),
        "tasks": task_blocks,
        "all_runs_count": len(deity_runs),
    }


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "scorecard"
    if cmd == "scorecard":
        out = compute_scorecard()
    elif cmd == "deity":
        if len(argv) < 3:
            print(json.dumps({"ok": False, "error": "deity id required"}))
            return 1
        out = compute_deity_drilldown(argv[2])
    elif cmd == "tasks":
        out = {"tasks": load_tasks()}
    else:
        print(json.dumps({"ok": False, "error": f"unknown cmd: {cmd}"}))
        return 1
    json.dump(out, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
