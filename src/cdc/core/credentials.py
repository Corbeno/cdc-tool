from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Credential:
    username: str
    password: str


def resolve_credentials(
    username: str | None,
    password: str | None,
    creds_file: str | None,
) -> list[Credential]:
    username = username.strip() if isinstance(username, str) else None
    password = password.strip() if isinstance(password, str) else None
    creds_file = creds_file.strip() if isinstance(creds_file, str) else None

    if not username and not password and not creds_file:
        return list()

    if creds_file and (username or password):
        raise ValueError("Provide either --creds OR (--user/--password)")

    if creds_file:
        return load_credentials_from_file(creds_file)

    if (username and not password) or (password and not username):
        raise ValueError("Provide both --user and --password")
    if not username or not password:
        raise ValueError("Provide either --creds OR (--user/--password)")

    return [Credential(username=username, password=password)]


def load_credentials_from_file(creds_file: str) -> list[Credential]:
    path = Path(creds_file).expanduser()
    if not path.exists() or not path.is_file():
        raise ValueError(f"Creds file not found: {creds_file}")

    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Unable to read creds file: {creds_file}") from exc

    rows: list[Credential] = []
    for idx, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.count(":") != 1:
            raise ValueError(
                f"Invalid creds line {idx}: {raw_line!r}\n"
                "Expected creds format: username:password (one per line)"
            )
        raw_user, raw_pass = line.split(":", maxsplit=1)
        user = raw_user.strip()
        parsed_password = raw_pass.strip()
        if not user or not parsed_password:
            raise ValueError(
                f"Invalid creds line {idx}: {raw_line!r}\n"
                "Expected creds format: username:password (one per line)"
            )
        rows.append(Credential(username=user, password=parsed_password))

    if not rows:
        raise ValueError(f"Creds file is empty: {creds_file}")

    return rows
