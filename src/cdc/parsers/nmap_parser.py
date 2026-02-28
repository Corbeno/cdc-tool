from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CredentialFinding:
    service: str
    username: str
    password: str
    raw_line: str
    confidence: float


USER_PATTERNS = [r"username", r"user", r"login"]
PASS_PATTERNS = [r"password", r"pass", r"pwd"]


def parse_credentials(output: str) -> list[CredentialFinding]:
    findings: list[CredentialFinding] = []
    user_key = "(?:" + "|".join(USER_PATTERNS) + ")"
    pass_key = "(?:" + "|".join(PASS_PATTERNS) + ")"

    patterns = [
        re.compile(
            rf"(?i){user_key}\s*[:=]\s*(?P<user>[^\s,;]+).{{0,60}}?{pass_key}\s*[:=]\s*(?P<pass>[^\s,;]+)"
        ),
        re.compile(
            rf"(?i){pass_key}\s*[:=]\s*(?P<pass>[^\s,;]+).{{0,60}}?{user_key}\s*[:=]\s*(?P<user>[^\s,;]+)"
        ),
        re.compile(
            r"(?i)(?P<service>ftp|smb|ssh|rdp|http|mysql|mssql)[^\n]*?(?P<user>[A-Za-z0-9_.-]{2,})/(?P<pass>\S+)"
        ),
    ]

    for line in output.splitlines():
        text = line.strip()
        if not text:
            continue
        for pattern in patterns:
            match = pattern.search(text)
            if not match:
                continue
            service = (match.groupdict().get("service") or "unknown").lower()
            username = match.group("user")
            password = match.group("pass")
            findings.append(
                CredentialFinding(
                    service=service,
                    username=username,
                    password=password,
                    raw_line=text,
                    confidence=0.6,
                )
            )
            break

    unique: dict[tuple[str, str, str], CredentialFinding] = {}
    for finding in findings:
        unique[(finding.service, finding.username, finding.password)] = finding

    return list(unique.values())
