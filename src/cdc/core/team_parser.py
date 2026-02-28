from __future__ import annotations


def parse_team_expr(team_expr: str) -> list[int]:
    if not team_expr or not team_expr.strip():
        raise ValueError("--team cannot be empty")

    teams: set[int] = set()
    tokens = [token.strip() for token in team_expr.split(",") if token.strip()]
    if not tokens:
        raise ValueError("--team must include at least one value")

    for token in tokens:
        if "-" in token:
            parts = token.split("-", maxsplit=1)
            if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
                raise ValueError(f"Invalid team range: {token}")
            start = int(parts[0])
            end = int(parts[1])
            if start > end:
                raise ValueError(f"Invalid descending team range: {token}")
            teams.update(range(start, end + 1))
        else:
            if not token.isdigit():
                raise ValueError(f"Invalid team value: {token}")
            teams.add(int(token))

    if not teams:
        raise ValueError("No valid teams resolved from --team")

    return sorted(teams)
