from __future__ import annotations

import argparse


def _add_targeting_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--team",
        dest="team",
        type=str,
        default=argparse.SUPPRESS,
        help="Team selector: single/list/range/mixed (e.g. 1-5,8,10-12)",
    )
    parser.add_argument(
        "--linux",
        dest="linux",
        type=str,
        default=argparse.SUPPRESS,
        help="Linux target labels/hosts: comma-separated",
    )
    parser.add_argument(
        "--windows",
        dest="windows",
        type=str,
        default=argparse.SUPPRESS,
        help="Windows target labels/hosts: comma-separated",
    )
    parser.add_argument(
        "--testrun",
        dest="testrun",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Print resolved commands without executing",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cdc", description="CDC red-team helper CLI")
    _add_targeting_args(parser)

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
        "--max-workers",
        type=int,
        default=None,
        help="Override process worker count",
    )

    subparsers = parser.add_subparsers(dest="command")
    nmap_parser = subparsers.add_parser(
        "nmap", help="Run nmap against resolved targets"
    )
    _add_targeting_args(nmap_parser)

    ssh_parser = subparsers.add_parser("ssh", help="Attempt SSH auth on targets")
    _add_targeting_args(ssh_parser)
    ssh_parser.add_argument(
        "--user",
        "--username",
        "-u",
        dest="username",
        type=str,
        help="SSH username",
    )
    ssh_parser.add_argument(
        "--password",
        "-p",
        dest="password",
        type=str,
        help="SSH password",
    )
    ssh_parser.add_argument(
        "--creds",
        dest="creds_file",
        type=str,
        help="Path to creds file (username:password per line)",
    )
    ssh_parser.add_argument(
        "--port",
        type=int,
        default=22,
        help="SSH port (default: 22)",
    )

    return parser
