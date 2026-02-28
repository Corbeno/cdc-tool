from __future__ import annotations

from shutil import which

from cdc.core.output import print_task_output
from cdc.core.runner import TaskResult, TaskSpec, run_tasks
from cdc.core.target_resolver import Target
from cdc.db.store import DbCredentialRow, insert_credentials
from cdc.parsers.nmap_parser import parse_credentials


def build_nmap_cmd(target: Target) -> list[str]:
    return ["nmap", "-sV", "-Pn", target.target_host]


def ensure_nmap_available() -> None:
    if which("nmap") is None:
        raise RuntimeError("nmap not found in PATH")


def run_nmap(
    targets: list[Target],
    testrun: bool,
    max_workers: int | None = None,
) -> int:
    specs = [
        TaskSpec(
            os_group=target.os_group,
            raw_host=target.raw_host,
            team_id=target.team_id,
            target_host=target.target_host,
            cmd=build_nmap_cmd(target),
        )
        for target in targets
    ]

    if testrun:
        print("[testrun] Commands that would execute:")
        for spec in specs:
            prefix = (
                f"team={spec.team_id} os={spec.os_group} label={spec.raw_host}"
                if spec.team_id is not None
                else f"host={spec.target_host} os={spec.os_group}"
            )
            print(f"[testrun] {prefix} -> {' '.join(spec.cmd)}")
        return 0

    ensure_nmap_available()
    results = run_tasks(specs, max_workers=max_workers)
    return handle_results(results)


def handle_results(results: list[TaskResult]) -> int:
    failed = 0
    rows: list[DbCredentialRow] = []

    for result in results:
        print_task_output(result)
        if result.returncode != 0:
            failed += 1

        for finding in parse_credentials(result.stdout):
            rows.append(
                DbCredentialRow(
                    team_id=result.team_id,
                    os_group=result.os_group,
                    host_label=result.raw_host,
                    target_host=result.target_host,
                    service=finding.service,
                    username=finding.username,
                    password=finding.password,
                    source_tool="nmap",
                    raw_line=finding.raw_line,
                    confidence=finding.confidence,
                )
            )

    inserted = insert_credentials(rows)
    print(
        f"[nmap] Completed {len(results)} target(s): "
        f"{len(results) - failed} succeeded, {failed} failed, {inserted} credential row(s) inserted"
    )
    return 1 if failed else 0
