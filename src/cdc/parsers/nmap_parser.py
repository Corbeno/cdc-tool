from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class OpenPortFinding:
    port: int
    protocol: str
    service: str
    version: str
    raw_line: str


OPEN_PORT_RE = re.compile(
    r"^(?P<port>\d{1,5})/(?P<proto>tcp|udp)\s+open\s+(?P<service>\S+)(?:\s+(?P<version>.*))?$",
    re.IGNORECASE,
)


def parse_open_ports(output: str) -> list[OpenPortFinding]:
    findings: list[OpenPortFinding] = []

    for line in output.splitlines():
        text = line.strip()
        if not text:
            continue
        match = OPEN_PORT_RE.match(text)
        if not match:
            continue
        findings.append(
            OpenPortFinding(
                port=int(match.group("port")),
                protocol=match.group("proto").lower(),
                service=match.group("service"),
                version=(match.group("version") or "").strip(),
                raw_line=text,
            )
        )

    unique: dict[tuple[int, str, str], OpenPortFinding] = {}
    for finding in findings:
        unique[(finding.port, finding.protocol, finding.service)] = finding

    return list(unique.values())
