from __future__ import annotations

import json
from pathlib import Path


def config_path() -> Path:
    return Path.home() / ".config" / "cdc" / "targets.json"


def _normalize_csv(value: str | None) -> list[str]:
    if value is None:
        return []
    items = [entry.strip() for entry in value.split(",") if entry.strip()]
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(item)
    return ordered


def load_targets() -> dict[str, list[str]]:
    path = config_path()
    if not path.exists():
        return {"linux_hosts": [], "windows_hosts": []}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"linux_hosts": [], "windows_hosts": []}

    linux_hosts = data.get("linux_hosts", [])
    windows_hosts = data.get("windows_hosts", [])

    return {
        "linux_hosts": _normalize_csv(
            ",".join(linux_hosts) if isinstance(linux_hosts, list) else None
        ),
        "windows_hosts": _normalize_csv(
            ",".join(windows_hosts) if isinstance(windows_hosts, list) else None
        ),
    }


def save_targets(
    set_linux: str | None, set_windows: str | None
) -> dict[str, list[str]]:
    current = load_targets()

    if set_linux is not None:
        current["linux_hosts"] = _normalize_csv(set_linux)
    if set_windows is not None:
        current["windows_hosts"] = _normalize_csv(set_windows)

    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(path)
    return current


def parse_host_list(value: str | None) -> list[str]:
    return _normalize_csv(value)
