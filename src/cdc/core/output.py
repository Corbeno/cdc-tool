from __future__ import annotations

from cdc.core.runner import TaskResult


def task_prefix(result: TaskResult) -> str:
    if result.team_id is None:
        return f"[host {result.target_host}][{result.os_group}][nmap]"
    return f"[team {result.team_id:02d}][{result.os_group}:{result.raw_host}][nmap]"


def print_task_output(result: TaskResult) -> None:
    prefix = task_prefix(result)
    if result.stdout:
        for line in result.stdout.splitlines():
            print(f"{prefix} {line}")
    if result.stderr:
        for line in result.stderr.splitlines():
            print(f"{prefix} [stderr] {line}")
    print(f"{prefix} [exit={result.returncode}]")
