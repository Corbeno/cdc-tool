from __future__ import annotations
from argparse import ArgumentParser, Namespace

from cdc.commands.nmap_cmd import run_nmap
from cdc.commands.ssh_cmd import run_ssh
from cdc.core.arg_parser import build_parser
from cdc.core.config_store import load_targets, parse_host_list, save_targets
from cdc.core.credentials import resolve_credentials
from cdc.core.target_resolver import Target, resolve_targets
from cdc.core.team_parser import parse_team_expr


def get_targets(parser: ArgumentParser, args: Namespace) -> list[Target]:
    team_expr = getattr(args, "team", None)
    linux_expr = getattr(args, "linux", None)
    windows_expr = getattr(args, "windows", None)

    teams: list[int] | None = None
    if team_expr:
        try:
            teams = parse_team_expr(team_expr)
        except ValueError as exc:
            parser.error(str(exc))

    linux_hosts = parse_host_list(linux_expr)
    windows_hosts = parse_host_list(windows_expr)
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

    return targets


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.set_linux is not None or args.set_windows is not None:
        updated = save_targets(args.set_linux, args.set_windows)
        print("[config] Saved target defaults")
        print(f"[config] linux={','.join(updated['linux_hosts']) or '(empty)'}")
        print(f"[config] windows={','.join(updated['windows_hosts']) or '(empty)'}")
        return 0

    targets = get_targets(parser, args)
    credentials = resolve_credentials(
        username=getattr(args, "username", None),
        password=getattr(args, "password", None),
        creds_file=getattr(args, "cred_file", None),
    )
    is_testrun = bool(getattr(args, "testrun", False))

    if args.command == "nmap":
        return run_nmap(
            targets=targets, testrun=is_testrun, max_workers=args.max_workers
        )
    if args.command == "ssh":
        try:
            return run_ssh(
                targets=targets,
                credentials=credentials,
                port=args.port,
                testrun=is_testrun,
                max_workers=args.max_workers,
            )
        except ValueError as exc:
            parser.error(str(exc))
    else:
        parser.error(f"Unknown command {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
