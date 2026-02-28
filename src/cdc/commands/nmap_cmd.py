from __future__ import annotations

from shutil import which

from cdc.core.output import (
    ANSI_BOLD,
    ANSI_CYAN,
    ANSI_GREEN,
    ANSI_MAGENTA,
    ANSI_RED,
    ANSI_YELLOW,
    colorize,
    tag,
)
from cdc.core.runner import TaskResult, TaskSpec, run_tasks
from cdc.core.target_resolver import Target
from cdc.parsers.nmap_parser import parse_open_ports


def build_nmap_cmd(target: Target) -> list[str]:
    return ["nmap", "-Pn", target.target_host]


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
    specs = sorted(specs, key=task_spec_sort_key)

    example_cmd = " ".join(specs[0].cmd) if specs else "nmap -Pn <target>"
    print(f"{example_cmd}")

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

    if max_workers is not None:
        print(f"workers={max_workers}")

    ensure_nmap_available()
    results = run_tasks(specs, max_workers=max_workers)
    return handle_results(results)


def handle_results(results: list[TaskResult]) -> int:
    failed = 0

    ordered_results = sorted(results, key=task_result_sort_key)

    for result in ordered_results:
        findings = parse_open_ports(result.stdout)
        findings_sorted = sorted(findings, key=lambda f: (f.port, f.protocol))
        port_tokens = [
            format_port_token(finding.port, finding.protocol)
            for finding in findings_sorted
        ]
        ports_str = (
            " ".join(port_tokens)
            if port_tokens
            else colorize("no-open-ports", ANSI_YELLOW)
        )

        prefix_parts = [f"host={result.target_host}"]
        if result.team_id is not None:
            prefix_parts.insert(0, f"team={result.team_id}")
            prefix_parts.insert(1, f"label={result.raw_host}")

        host_text = colorize(result.target_host, f"{ANSI_BOLD}{ANSI_CYAN}")
        prefix = " ".join(prefix_parts[:-1])
        if prefix:
            prefix = f"{prefix} "
        print(f"{prefix}{host_text} {ports_str}")

        if result.stderr:
            for line in result.stderr.splitlines():
                print(f"{tag('stderr', ANSI_RED)} {result.target_host} {line}")

        if result.returncode != 0:
            failed += 1

    summary_color = ANSI_RED if failed else ANSI_GREEN
    print(
        f"Completed {len(results)} target(s): "
        f"{len(results) - failed} succeeded, {failed} failed"
    )
    return 1 if failed else 0


def task_spec_sort_key(spec: TaskSpec) -> tuple[int, int, str, str]:
    team_rank = spec.team_id if spec.team_id is not None else 10**9
    team_missing = 1 if spec.team_id is None else 0
    return (team_missing, team_rank, spec.raw_host.lower(), spec.target_host.lower())


def task_result_sort_key(result: TaskResult) -> tuple[int, int, str, str]:
    team_rank = result.team_id if result.team_id is not None else 10**9
    team_missing = 1 if result.team_id is None else 0
    return (
        team_missing,
        team_rank,
        result.raw_host.lower(),
        result.target_host.lower(),
    )


def format_port_token(port: int, protocol: str) -> str:
    token = f"{port}/{protocol}"
    if protocol == "udp":
        return colorize(token, ANSI_MAGENTA)
    return colorize(token, ANSI_GREEN)
