from __future__ import annotations

from dataclasses import dataclass


FQDN_TEMPLATE = "{label}.team{team}.isucdc.com"


@dataclass(frozen=True)
class Target:
    os_group: str
    raw_host: str
    team_id: int | None
    target_host: str


def resolve_targets(
    teams: list[int] | None,
    linux_hosts: list[str],
    windows_hosts: list[str],
    defaults: dict[str, list[str]],
) -> list[Target]:
    cli_linux_set = bool(linux_hosts)
    cli_windows_set = bool(windows_hosts)

    if cli_linux_set or cli_windows_set:
        resolved_linux = linux_hosts
        resolved_windows = windows_hosts
    else:
        resolved_linux = defaults.get("linux_hosts", [])
        resolved_windows = defaults.get("windows_hosts", [])

    if not resolved_linux and not resolved_windows:
        raise ValueError(
            "No hosts resolved. Pass --linux/--windows or configure defaults with --set-linux/--set-windows."
        )

    targets: list[Target] = []

    if teams:
        for team in teams:
            for host in resolved_linux:
                targets.append(
                    Target(
                        os_group="linux",
                        raw_host=host,
                        team_id=team,
                        target_host=FQDN_TEMPLATE.format(label=host, team=team),
                    )
                )
            for host in resolved_windows:
                targets.append(
                    Target(
                        os_group="windows",
                        raw_host=host,
                        team_id=team,
                        target_host=FQDN_TEMPLATE.format(label=host, team=team),
                    )
                )
    else:
        for host in resolved_linux:
            targets.append(
                Target(
                    os_group="linux",
                    raw_host=host,
                    team_id=None,
                    target_host=host,
                )
            )
        for host in resolved_windows:
            targets.append(
                Target(
                    os_group="windows",
                    raw_host=host,
                    team_id=None,
                    target_host=host,
                )
            )

    seen: set[tuple[str, str, int | None, str]] = set()
    unique_targets: list[Target] = []
    for target in targets:
        key = (
            target.os_group,
            target.raw_host.lower(),
            target.team_id,
            target.target_host.lower(),
        )
        if key not in seen:
            seen.add(key)
            unique_targets.append(target)

    return unique_targets
