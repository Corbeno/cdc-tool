from __future__ import annotations

import os
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass


@dataclass(frozen=True)
class TaskSpec:
    os_group: str
    raw_host: str
    team_id: int | None
    target_host: str
    cmd: list[str]


@dataclass(frozen=True)
class TaskResult:
    os_group: str
    raw_host: str
    team_id: int | None
    target_host: str
    cmd: list[str]
    returncode: int
    stdout: str
    stderr: str


def run_tasks(
    task_specs: list[TaskSpec], max_workers: int | None = None
) -> list[TaskResult]:
    if not task_specs:
        return []

    worker_count = max_workers or min(len(task_specs), max(os.cpu_count() or 1, 1))
    results: list[TaskResult] = []

    with ProcessPoolExecutor(max_workers=worker_count) as executor:
        future_map = {executor.submit(_run_one, spec): spec for spec in task_specs}
        for future in as_completed(future_map):
            results.append(future.result())

    return results


def _run_one(spec: TaskSpec) -> TaskResult:
    proc = subprocess.run(spec.cmd, capture_output=True, text=True)
    return TaskResult(
        os_group=spec.os_group,
        raw_host=spec.raw_host,
        team_id=spec.team_id,
        target_host=spec.target_host,
        cmd=spec.cmd,
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
    )
