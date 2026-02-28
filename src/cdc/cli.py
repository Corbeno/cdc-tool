from __future__ import annotations

import argparse

from cdc.commands.nmap_cmd import run_nmap
from cdc.core.config_store import load_targets, parse_host_list, save_targets
from cdc.core.target_resolver import resolve_targets
from cdc.core.team_parser import parse_team_expr
from cdc.db.store import init_db


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cdc", description="CDC red-team helper CLI")
    parser.add_argument(
        "--nmap", action="store_true", help="Run nmap against resolved targets"
    )
    parser.add_argument(
        "--team",
        type=str,
        help="Team selector: single/list/range/mixed (e.g. 1-5,8,10-12)",
    )
    parser.add_argument(
        "--linux", type=str, help="Linux target labels/hosts: comma-separated"
    )
    parser.add_argument(
        "--windows", type=str, help="Windows target labels/hosts: comma-separated"
    )
    parser.add_argument(
        "--set-linux",
        type=str,
        help="Persist default Linux labels/hosts (comma-separated)",
    )
    parser.add_argument(
        "--set-windows",
        type=str,
        help="Persist default Windows labels/hosts (comma-separated)",
    )
    parser.add_argument(
        "--testrun",
        action="store_true",
        help="Print resolved commands without executing",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=None,
        help="Override process worker count",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.set_linux is not None or args.set_windows is not None:
        updated = save_targets(args.set_linux, args.set_windows)
        print("[config] Saved target defaults")
        print(f"[config] linux={','.join(updated['linux_hosts']) or '(empty)'}")
        print(f"[config] windows={','.join(updated['windows_hosts']) or '(empty)'}")
        return 0

    actions = [args.nmap]
    if sum(1 for flag in actions if flag) != 1:
        parser.error(
            "Select exactly one action flag (currently only --nmap is supported)"
        )

    teams: list[int] | None = None
    if args.team:
        try:
            teams = parse_team_expr(args.team)
        except ValueError as exc:
            parser.error(str(exc))

    linux_hosts = parse_host_list(args.linux)
    windows_hosts = parse_host_list(args.windows)
    defaults = load_targets()

    try:
        targets = resolve_targets(
            teams=teams,
            linux_hosts=linux_hosts,
            windows_hosts=windows_hosts,
            defaults=defaults,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if not args.testrun:
        init_db()

    return run_nmap(targets=targets, testrun=args.testrun, max_workers=args.max_workers)


if __name__ == "__main__":
    raise SystemExit(main())
