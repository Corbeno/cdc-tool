from __future__ import annotations

from shutil import which

from cdc.core.output import (
    ANSI_CYAN,
    ANSI_GREEN,
    ANSI_RED,
    ANSI_YELLOW,
    colorize,
    tag,
)
from cdc.core.runner import TaskResult, TaskSpec, run_tasks
from cdc.core.target_resolver import Target
from cdc.parsers.nmap_parser import parse_open_ports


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

    print_execution_overview(specs=specs, testrun=testrun, max_workers=max_workers)

    if testrun:
        print(f"{tag('testrun', ANSI_YELLOW)} Commands that would execute:")
        for spec in specs:
            prefix = (
                f"team={spec.team_id} os={spec.os_group} label={spec.raw_host}"
                if spec.team_id is not None
                else f"host={spec.target_host} os={spec.os_group}"
            )
            print(f"{tag('testrun', ANSI_YELLOW)} {prefix} -> {' '.join(spec.cmd)}")
        return 0

    ensure_nmap_available()
    results = run_tasks(specs, max_workers=max_workers)
    return handle_results(results)


def print_execution_overview(
    specs: list[TaskSpec],
    testrun: bool,
    max_workers: int | None,
) -> None:
    linux_count = sum(1 for spec in specs if spec.os_group == "linux")
    windows_count = sum(1 for spec in specs if spec.os_group == "windows")
    teams = sorted({spec.team_id for spec in specs if spec.team_id is not None})
    team_str = ",".join(str(team) for team in teams) if teams else "none"
    mode = "testrun" if testrun else "execute"
    worker_str = str(max_workers) if max_workers is not None else "auto"

    print(
        f"{tag('overview', ANSI_CYAN)} module={colorize('nmap', ANSI_CYAN)} mode={mode} targets={len(specs)} "
        f"linux={linux_count} windows={windows_count} teams={team_str} workers={worker_str}"
    )
    for spec in specs:
        target_desc = (
            f"team={spec.team_id} os={spec.os_group} label={spec.raw_host} target={spec.target_host}"
            if spec.team_id is not None
            else f"os={spec.os_group} target={spec.target_host}"
        )
        print(f"{tag('overview', ANSI_CYAN)} {target_desc} cmd={' '.join(spec.cmd)}")


def handle_results(results: list[TaskResult]) -> int:
    failed = 0

    for result in results:
        findings = parse_open_ports(result.stdout)
        findings_sorted = sorted(findings, key=lambda f: (f.port, f.protocol))
        port_tokens = [
            f"{finding.port}/{finding.protocol}" for finding in findings_sorted
        ]
        ports_str = " ".join(port_tokens) if port_tokens else "no-open-ports"

        prefix_parts = [f"host={result.target_host}"]
        if result.team_id is not None:
            prefix_parts.insert(0, f"team={result.team_id}")
            prefix_parts.insert(1, f"label={result.raw_host}")
        print(f"{tag('nmap', ANSI_CYAN)} {' '.join(prefix_parts)} {ports_str}")

        if result.stderr:
            for line in result.stderr.splitlines():
                print(f"{tag('stderr', ANSI_RED)} host={result.target_host} {line}")

        if result.returncode != 0:
            failed += 1

    summary_color = ANSI_RED if failed else ANSI_GREEN
    print(
        f"{tag('nmap', summary_color)} Completed {len(results)} target(s): "
        f"{len(results) - failed} succeeded, {failed} failed"
    )
    return 1 if failed else 0
