from __future__ import annotations

import os
import sys

from cdc.core.runner import TaskResult


ANSI_RESET = "\x1b[0m"
ANSI_BOLD = "\x1b[1m"
ANSI_DIM = "\x1b[2m"
ANSI_RED = "\x1b[31m"
ANSI_GREEN = "\x1b[32m"
ANSI_YELLOW = "\x1b[33m"
ANSI_BLUE = "\x1b[34m"
ANSI_MAGENTA = "\x1b[35m"
ANSI_CYAN = "\x1b[36m"


def colors_enabled() -> bool:
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("TERM", "") == "dumb":
        return False
    return sys.stdout.isatty()


def colorize(text: str, code: str) -> str:
    if not colors_enabled():
        return text
    return f"{code}{text}{ANSI_RESET}"


def color_for_os(os_group: str) -> str:
    return ANSI_BLUE if os_group == "linux" else ANSI_MAGENTA


def status_text(returncode: int) -> str:
    if returncode == 0:
        return colorize("ok", ANSI_GREEN)
    return colorize(f"fail({returncode})", ANSI_RED)


def tag(name: str, code: str) -> str:
    return colorize(f"[{name}]", f"{ANSI_BOLD}{code}")


def task_prefix(result: TaskResult) -> str:
    module = tag("nmap", ANSI_CYAN)
    os_text = colorize(result.os_group, color_for_os(result.os_group))
    if result.team_id is None:
        return (
            f"{tag('host', ANSI_YELLOW)} {colorize(result.target_host, ANSI_BOLD)} "
            f"{tag('os', ANSI_BLUE)} {os_text} {module}"
        )
    team = colorize(f"{result.team_id:02d}", ANSI_BOLD)
    label = colorize(result.raw_host, ANSI_DIM)
    return f"{tag('team', ANSI_YELLOW)} {team} [{os_text}:{label}] {module}"


def print_task_output(result: TaskResult) -> None:
    prefix = task_prefix(result)
    if result.stdout:
        for line in result.stdout.splitlines():
            print(f"{prefix} {line}")
    if result.stderr:
        for line in result.stderr.splitlines():
            print(f"{prefix} {tag('stderr', ANSI_RED)} {line}")
    print(f"{prefix} {tag('exit', ANSI_YELLOW)} {status_text(result.returncode)}")
