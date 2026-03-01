from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from importlib import import_module

from cdc.core.credentials import Credential
from cdc.core.output import ANSI_BOLD, ANSI_CYAN, ANSI_GREEN, ANSI_YELLOW, colorize, tag
from cdc.core.target_resolver import Target


@dataclass(frozen=True)
class SSHSpec:
    os_group: str
    raw_host: str
    team_id: int | None
    target_host: str
    credentials: list[Credential]
    port: int


@dataclass(frozen=True)
class SSHResult:
    os_group: str
    raw_host: str
    team_id: int | None
    target_host: str
    username: str | None
    password: str | None
    port: int
    success: bool
    error: str | None


def run_ssh(
    targets: list[Target],
    credentials: list[Credential],
    port: int,
    testrun: bool,
    max_workers: int | None = None,
) -> int:
    if len(credentials) == 0:
        print("No credentials specified")
        return 0
    
    specs = [
        SSHSpec(
            os_group=target.os_group,
            raw_host=target.raw_host,
            team_id=target.team_id,
            target_host=target.target_host,
            credentials=credentials,
            port=port,
        )
        for target in targets
    ]
    specs = sorted(specs, key=ssh_spec_sort_key)

    if testrun:
        print(f"{tag('testrun', ANSI_YELLOW)} Commands that would execute:")
        for spec in specs:
            for cred in credentials:
                print(
                    f"{tag('testrun', ANSI_YELLOW)} "
                    f"target={spec.raw_host} port={spec.port} user={cred.username} pass={cred.password}"
                )
        return 0

    ensure_paramiko_available()
    results = run_ssh_tasks(specs=specs, max_workers=max_workers)
    return handle_ssh_results(results)


def ensure_paramiko_available() -> None:
    try:
        import_module("paramiko")
    except ImportError as exc:
        raise RuntimeError(
            "paramiko is not installed. Run `python -m pip install -e .` to install dependencies."
        ) from exc


def run_ssh_tasks(
    specs: list[SSHSpec], max_workers: int | None = None
) -> list[SSHResult]:
    if not specs:
        return []

    worker_count = max_workers or min(len(specs), max(os.cpu_count() or 1, 1))
    results: list[SSHResult] = []

    with ProcessPoolExecutor(max_workers=worker_count) as executor:
        futures = {executor.submit(run_one_ssh, spec): spec for spec in specs}
        for future in as_completed(futures):
            results.append(future.result())

    return results


def run_one_ssh(spec: SSHSpec) -> SSHResult:
    import paramiko

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    last_error = "all credentials failed"

    for cred in spec.credentials:
        try:
            client.connect(
                hostname=spec.target_host,
                port=spec.port,
                username=cred.username,
                password=cred.password,
                timeout=5,
                auth_timeout=5,
                banner_timeout=5,
                look_for_keys=False,
                allow_agent=False,
            )
            return SSHResult(
                os_group=spec.os_group,
                raw_host=spec.raw_host,
                team_id=spec.team_id,
                target_host=spec.target_host,
                username=cred.username,
                password=cred.password,
                port=spec.port,
                success=True,
                error=None,
            )
        except Exception as exc:
            last_error = str(exc)
        finally:
            client.close()

    return SSHResult(
        os_group=spec.os_group,
        raw_host=spec.raw_host,
        team_id=spec.team_id,
        target_host=spec.target_host,
        username=None,
        password=None,
        port=spec.port,
        success=False,
        error=last_error,
    )


def handle_ssh_results(results: list[SSHResult]) -> int:
    ordered = sorted(results, key=ssh_result_sort_key)
    success_count = 0

    for result in ordered:
        if not result.success:
            continue
        prefix = (
            f"team={result.team_id} label={result.raw_host} "
            if result.team_id is not None
            else ""
        )
        host_text = colorize(result.target_host, f"{ANSI_BOLD}{ANSI_CYAN}")
        user_text = colorize(result.username or "", ANSI_GREEN)
        pass_text = colorize(result.password or "", ANSI_YELLOW)
        print(f"{prefix}{host_text} user={user_text} pass={pass_text}")
        success_count += 1

    failed_count = len(ordered) - success_count
    print(
        f"Completed {len(ordered)} target(s): {success_count} succeeded, {failed_count} failed"
    )
    return 1 if failed_count else 0


def ssh_spec_sort_key(spec: SSHSpec) -> tuple[int, int, str, str]:
    team_rank = spec.team_id if spec.team_id is not None else 10**9
    team_missing = 1 if spec.team_id is None else 0
    return (team_missing, team_rank, spec.raw_host.lower(), spec.target_host.lower())


def ssh_result_sort_key(result: SSHResult) -> tuple[int, int, str, str]:
    team_rank = result.team_id if result.team_id is not None else 10**9
    team_missing = 1 if result.team_id is None else 0
    return (
        team_missing,
        team_rank,
        result.raw_host.lower(),
        result.target_host.lower(),
    )
